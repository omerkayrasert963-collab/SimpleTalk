import os
import sqlite3
import time
import base64
from flask import Flask, render_template, request, jsonify, session, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

# Render'da DATABASE_URL varsa PostgreSQL kullan
DATABASE_URL = os.environ.get("DATABASE_URL")
if DATABASE_URL and DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

USE_POSTGRES = bool(DATABASE_URL)

if USE_POSTGRES:
    import psycopg2
    import psycopg2.extras

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "simpletalk-super-gizli-anahtar-2026")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_NAME = os.path.join(BASE_DIR, "simpletalk.db")
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024  # Maks 50 MB

# Grup bazlı yazıyor... durumunu hafızada tutar
typing_status = {}


def get_db():
    if USE_POSTGRES:
        conn = psycopg2.connect(DATABASE_URL, cursor_factory=psycopg2.extras.RealDictCursor)
        return conn
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def q(query):
    """SQLite'taki '?' yer tutucularını PostgreSQL için '%s' yapar."""
    return query.replace("?", "%s") if USE_POSTGRES else query


def init_db():
    conn = get_db()
    c = conn.cursor()

    if USE_POSTGRES:
        c.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                avatar TEXT DEFAULT '',
                bio TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS posts (
                id SERIAL PRIMARY KEY,
                username TEXT NOT NULL,
                content TEXT NOT NULL,
                post_type TEXT DEFAULT 'post',
                media_url TEXT DEFAULT '',
                likes INTEGER DEFAULT 0,
                saves INTEGER DEFAULT 0,
                shares INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS comments (
                id SERIAL PRIMARY KEY,
                post_id INTEGER NOT NULL REFERENCES posts (id) ON DELETE CASCADE,
                username TEXT NOT NULL,
                text TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS groups_table (
                id SERIAL PRIMARY KEY,
                name TEXT UNIQUE NOT NULL,
                creator TEXT NOT NULL,
                description TEXT NOT NULL,
                is_online INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS group_members (
                id SERIAL PRIMARY KEY,
                group_id INTEGER NOT NULL,
                username TEXT NOT NULL,
                UNIQUE(group_id, username)
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS group_messages (
                id SERIAL PRIMARY KEY,
                group_id INTEGER NOT NULL,
                username TEXT NOT NULL,
                msg_type TEXT DEFAULT 'text',
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS notifications (
                id SERIAL PRIMARY KEY,
                username TEXT NOT NULL,
                message TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        # Eski tabloda avatar / bio sütunu yoksa güvenle ekle
        c.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS avatar TEXT DEFAULT ''")
        c.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS bio TEXT DEFAULT ''")
    else:
        c.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                avatar TEXT DEFAULT '',
                bio TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                content TEXT NOT NULL,
                post_type TEXT DEFAULT 'post',
                media_url TEXT DEFAULT '',
                likes INTEGER DEFAULT 0,
                saves INTEGER DEFAULT 0,
                shares INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS comments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                post_id INTEGER NOT NULL,
                username TEXT NOT NULL,
                text TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (post_id) REFERENCES posts (id) ON DELETE CASCADE
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS groups_table (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                creator TEXT NOT NULL,
                description TEXT NOT NULL,
                is_online INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS group_members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                group_id INTEGER NOT NULL,
                username TEXT NOT NULL,
                UNIQUE(group_id, username)
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS group_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                group_id INTEGER NOT NULL,
                username TEXT NOT NULL,
                msg_type TEXT DEFAULT 'text',
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                message TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        # Eski SQLite tablosunda avatar / bio sütunu yoksa güvenle ekle
        for col_sql in [
            "ALTER TABLE users ADD COLUMN avatar TEXT DEFAULT ''",
            "ALTER TABLE users ADD COLUMN bio TEXT DEFAULT ''",
        ]:
            try:
                c.execute(col_sql)
            except Exception:
                pass

    # Eğer hiç grup yoksa örnek 2 aktif grup ekle
    c.execute("SELECT COUNT(*) AS cnt FROM groups_table")
    row = c.fetchone()
    count = row["cnt"] if USE_POSTGRES else row[0]
    if count == 0:
        c.execute(
            q("INSERT INTO groups_table (name, creator, description, is_online) VALUES (?, ?, ?, 1)"),
            ("SimpleTalk Sohbet", "Kurucu", "Herkesin buluşup sohbet ettiği ana topluluk grubu.")
        )
        c.execute(
            q("INSERT INTO groups_table (name, creator, description, is_online) VALUES (?, ?, ?, 1)"),
            ("Kod ve Teknoloji", "Admin", "HTML, CSS, JS, Python ve oyun geliştirme paylaşımları.")
        )

    conn.commit()
    conn.close()


# Gunicorn (Render) ile çalışırken de tabloların otomatik oluşması için burada çağırıyoruz!
init_db()


def add_notification(username, message):
    conn = get_db()
    c = conn.cursor()
    c.execute(q("INSERT INTO notifications (username, message) VALUES (?, ?)"), (username, message))
    conn.commit()
    conn.close()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/static/uploads/<filename>")
def uploaded_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)


# --- OTURUM, HESAP & PROFİL ---
@app.route("/api/me", methods=["GET"])
def me():
    username = session.get("username")
    if not username:
        return jsonify({"username": None, "avatar": "", "bio": ""})

    conn = get_db()
    c = conn.cursor()
    c.execute(q("SELECT avatar, bio FROM users WHERE username = ?"), (username,))
    row = c.fetchone()
    conn.close()

    return jsonify({
        "username": username,
        "avatar": (row["avatar"] if row and row["avatar"] else ""),
        "bio": (row["bio"] if row and row["bio"] else "")
    })


@app.route("/api/profile", methods=["POST"])
def update_profile():
    username = session.get("username")
    if not username:
        return jsonify({"success": False, "message": "Önce giriş yapmalısın."}), 401

    data = request.get_json() or {}
    bio = (data.get("bio") or "").strip()
    avatar = data.get("avatar") or ""

    conn = get_db()
    c = conn.cursor()
    c.execute(
        q("UPDATE users SET bio = ?, avatar = ? WHERE username = ?"),
        (bio, avatar, username)
    )
    conn.commit()
    conn.close()
    return jsonify({"success": True})


@app.route("/api/register", methods=["POST"])
def register():
    data = request.get_json()
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    if not username or not password:
        return jsonify({"success": False, "message": "Kullanıcı adı ve şifre gerekli."}), 400

    conn = get_db()
    try:
        c = conn.cursor()
        c.execute(
            q("INSERT INTO users (username, password_hash) VALUES (?, ?)"),
            (username, generate_password_hash(password))
        )
        conn.commit()
        conn.close()
        session["username"] = username
        add_notification(username, f"SimpleTalk'a hoş geldin, {username}! 🎉")
        return jsonify({"success": True, "username": username})
    except Exception:
        conn.rollback()
        conn.close()
        return jsonify({"success": False, "message": "Bu kullanıcı adı zaten alınmış."}), 409


@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json()
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    conn = get_db()
    c = conn.cursor()
    c.execute(q("SELECT password_hash FROM users WHERE username = ?"), (username,))
    user = c.fetchone()
    conn.close()

    if user and check_password_hash(user["password_hash"], password):
        session["username"] = username
        return jsonify({"success": True, "username": username})
    return jsonify({"success": False, "message": "Kullanıcı adı veya şifre hatalı."}), 401


@app.route("/api/logout", methods=["POST"])
def logout():
    session.pop("username", None)
    return jsonify({"success": True})


# --- GÖNDERİLER & SHORTS ---
@app.route("/api/posts", methods=["GET"])
def get_posts():
    post_type = request.args.get("type", "post")
    conn = get_db()
    c = conn.cursor()
    c.execute(q("SELECT * FROM posts WHERE post_type = ? ORDER BY id DESC"), (post_type,))
    rows = c.fetchall()

    result = []
    for r in rows:
        c.execute(
            q("SELECT username, text, created_at FROM comments WHERE post_id = ? ORDER BY id ASC"),
            (r["id"],)
        )
        comments = c.fetchall()
        c.execute(q("SELECT avatar FROM users WHERE username = ?"), (r["username"],))
        u_row = c.fetchone()
        avatar = (u_row["avatar"] if u_row and u_row["avatar"] else "")

        result.append({
            "id": r["id"],
            "username": r["username"],
            "avatar": avatar,
            "content": r["content"],
            "post_type": r["post_type"],
            "media_url": r["media_url"],
            "likes": r["likes"],
            "saves": r["saves"],
            "shares": r["shares"],
            "created_at": str(r["created_at"]),
            "comments": [
                {"username": cm["username"], "text": cm["text"], "created_at": str(cm["created_at"])}
                for cm in comments
            ]
        })
    conn.close()
    return jsonify(result)


@app.route("/api/posts", methods=["POST"])
def create_post():
    username = session.get("username", "Misafir")
    content = ""
    post_type = "post"
    media_url = ""

    if request.content_type and "multipart/form-data" in request.content_type:
        content = (request.form.get("content") or "").strip()
        post_type = request.form.get("post_type", "post")
        file = request.files.get("media")
        if file and file.filename:
            file_bytes = file.read()
            mime_type = file.content_type or "application/octet-stream"
            b64_data = base64.b64encode(file_bytes).decode("utf-8")
            media_url = f"data:{mime_type};base64,{b64_data}"
    else:
        data = request.get_json() or {}
        content = (data.get("content") or "").strip()
        post_type = data.get("post_type", "post")

    if not content and not media_url:
        return jsonify({"success": False, "message": "İçerik veya medya gerekli."}), 400

    conn = get_db()
    c = conn.cursor()
    if USE_POSTGRES:
        c.execute(
            "INSERT INTO posts (username, content, post_type, media_url) VALUES (%s, %s, %s, %s) RETURNING id",
            (username, content, post_type, media_url)
        )
        post_id = c.fetchone()["id"]
    else:
        c.execute(
            "INSERT INTO posts (username, content, post_type, media_url) VALUES (?, ?, ?, ?)",
            (username, content, post_type, media_url)
        )
        post_id = c.lastrowid

    conn.commit()
    conn.close()

    add_notification(username, f"Yeni {'Shorts/Video' if post_type == 'short' else 'gönderi'} paylaştın! 🚀")
    return jsonify({"success": True, "id": post_id})


@app.route("/api/posts/<int:post_id>", methods=["DELETE"])
def delete_post(post_id):
    username = session.get("username")
    if not username:
        return jsonify({"success": False, "message": "Önce giriş yapmalısın."}), 401

    conn = get_db()
    c = conn.cursor()
    c.execute(q("SELECT username FROM posts WHERE id = ?"), (post_id,))
    row = c.fetchone()
    if not row or row["username"] != username:
        conn.close()
        return jsonify({"success": False, "message": "Bu gönderiyi silemezsin."}), 403

    c.execute(q("DELETE FROM comments WHERE post_id = ?"), (post_id,))
    c.execute(q("DELETE FROM posts WHERE id = ?"), (post_id,))
    conn.commit()
    conn.close()
    return jsonify({"success": True})


@app.route("/api/posts/<int:post_id>/action", methods=["POST"])
def post_action(post_id):
    data = request.get_json()
    action = data.get("action")  # like, save, share
    conn = get_db()
    c = conn.cursor()

    if action == "like":
        c.execute(q("UPDATE posts SET likes = likes + 1 WHERE id = ?"), (post_id,))
    elif action == "save":
        c.execute(q("UPDATE posts SET saves = saves + 1 WHERE id = ?"), (post_id,))
    elif action == "share":
        c.execute(q("UPDATE posts SET shares = shares + 1 WHERE id = ?"), (post_id,))
    else:
        conn.close()
        return jsonify({"success": False}), 400

    c.execute(q("SELECT likes, saves, shares, username FROM posts WHERE id = ?"), (post_id,))
    row = c.fetchone()
    conn.commit()
    conn.close()

    if row:
        actor = session.get("username", "Bir kullanıcı")
        if action == "like":
            add_notification(row["username"], f"❤️ {actor} gönderini beğendi.")
        return jsonify({"success": True, "likes": row["likes"], "saves": row["saves"], "shares": row["shares"]})
    return jsonify({"success": False}), 404


@app.route("/api/posts/<int:post_id>/comments", methods=["POST"])
def add_comment(post_id):
    data = request.get_json()
    text = (data.get("text") or "").strip()
    username = session.get("username", "Misafir")

    if not text:
        return jsonify({"success": False, "message": "Yorum boş olamaz."}), 400

    conn = get_db()
    c = conn.cursor()
    c.execute(
        q("INSERT INTO comments (post_id, username, text) VALUES (?, ?, ?)"),
        (post_id, username, text)
    )
    conn.commit()
    conn.close()
    return jsonify({"success": True, "username": username, "text": text})


# --- GRUPLAR & SOHBET ---
@app.route("/api/groups", methods=["GET"])
def get_groups():
    username = session.get("username", "Misafir")
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM groups_table ORDER BY id DESC")
    rows = c.fetchall()
    groups = []
    for r in rows:
        c.execute(q("SELECT COUNT(*) AS cnt FROM group_members WHERE group_id = ?"), (r["id"],))
        cnt_row = c.fetchone()
        count = cnt_row["cnt"] if USE_POSTGRES else cnt_row[0]

        c.execute(
            q("SELECT 1 FROM group_members WHERE group_id = ? AND username = ?"),
            (r["id"], username)
        )
        joined = c.fetchone() is not None
        groups.append({
            "id": r["id"],
            "name": r["name"],
            "creator": r["creator"],
            "description": r["description"],
            "is_online": bool(r["is_online"]),
            "member_count": count,
            "joined": joined
        })
    conn.close()
    return jsonify(groups)


@app.route("/api/groups", methods=["POST"])
def create_group():
    data = request.get_json()
    name = (data.get("name") or "").strip()
    creator = (data.get("creator") or session.get("username") or "Anonim").strip()
    description = (data.get("description") or "").strip()

    if not name or not creator or not description:
        return jsonify({"success": False, "message": "Grup adı, kurucu ve açıklama zorunludur."}), 400

    conn = get_db()
    try:
        c = conn.cursor()
        if USE_POSTGRES:
            c.execute(
                "INSERT INTO groups_table (name, creator, description, is_online) VALUES (%s, %s, %s, 1) RETURNING id",
                (name, creator, description)
            )
            group_id = c.fetchone()["id"]
            c.execute(
                "INSERT INTO group_members (group_id, username) VALUES (%s, %s) ON CONFLICT DO NOTHING",
                (group_id, creator)
            )
        else:
            c.execute(
                "INSERT INTO groups_table (name, creator, description, is_online) VALUES (?, ?, ?, 1)",
                (name, creator, description)
            )
            group_id = c.lastrowid
            c.execute(
                "INSERT OR IGNORE INTO group_members (group_id, username) VALUES (?, ?)",
                (group_id, creator)
            )
        conn.commit()
        conn.close()
        add_notification(creator, f"'{name}' grubunu oluşturdun! 👥")
        return jsonify({"success": True, "id": group_id})
    except Exception:
        conn.rollback()
        conn.close()
        return jsonify({"success": False, "message": "Bu isimde bir grup zaten var."}), 409


@app.route("/api/groups/<int:group_id>", methods=["DELETE"])
def delete_group(group_id):
    conn = get_db()
    c = conn.cursor()
    c.execute(q("DELETE FROM group_messages WHERE group_id = ?"), (group_id,))
    c.execute(q("DELETE FROM group_members WHERE group_id = ?"), (group_id,))
    c.execute(q("DELETE FROM groups_table WHERE id = ?"), (group_id,))
    conn.commit()
    conn.close()
    return jsonify({"success": True})


@app.route("/api/groups/<int:group_id>/join", methods=["POST"])
def join_group(group_id):
    username = session.get("username", "Misafir")
    conn = get_db()
    c = conn.cursor()
    if USE_POSTGRES:
        c.execute(
            "INSERT INTO group_members (group_id, username) VALUES (%s, %s) ON CONFLICT DO NOTHING",
            (group_id, username)
        )
    else:
        c.execute(
            "INSERT OR IGNORE INTO group_members (group_id, username) VALUES (?, ?)",
            (group_id, username)
        )
    conn.commit()
    conn.close()
    return jsonify({"success": True})


@app.route("/api/groups/<int:group_id>/typing", methods=["GET", "POST"])
def group_typing(group_id):
    user = session.get("username")
    now = time.time()

    if group_id not in typing_status:
        typing_status[group_id] = {}

    if request.method == "POST":
        if user:
            typing_status[group_id][user] = now
        return jsonify({"success": True})

    active_typers = [
        u for u, ts in list(typing_status[group_id].items())
        if now - ts < 4
    ]
    typing_status[group_id] = {
        u: ts for u, ts in typing_status[group_id].items()
        if now - ts < 4
    }
    return jsonify({"typing": active_typers})


@app.route("/api/groups/<int:group_id>/messages", methods=["GET"])
def get_messages(group_id):
    conn = get_db()
    c = conn.cursor()
    c.execute(q("SELECT * FROM group_messages WHERE group_id = ? ORDER BY id ASC"), (group_id,))
    rows = c.fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/groups/<int:group_id>/messages", methods=["POST"])
def send_message(group_id):
    username = session.get("username", "Misafir")
    msg_type = "text"
    content = ""

    if request.content_type and "multipart/form-data" in request.content_type:
        file = request.files.get("file")
        if file and file.filename:
            filename = secure_filename(file.filename)
            ext = filename.lower().split(".")[-1]
            if ext in ["mp4", "webm", "mov"]:
                msg_type = "video"
            elif ext == "gif":
                msg_type = "gif"
            else:
                msg_type = "image"

            file_bytes = file.read()
            mime_type = file.content_type or "application/octet-stream"
            b64_data = base64.b64encode(file_bytes).decode("utf-8")
            content = f"data:{mime_type};base64,{b64_data}"
    else:
        data = request.get_json() or {}
        content = (data.get("content") or "").strip()
        msg_type = data.get("msg_type", "text")

    if not content:
        return jsonify({"success": False}), 400

    conn = get_db()
    c = conn.cursor()
    c.execute(
        q("INSERT INTO group_messages (group_id, username, msg_type, content) VALUES (?, ?, ?, ?)"),
        (group_id, username, msg_type, content)
    )
    conn.commit()
    conn.close()
    return jsonify({"success": True})


@app.route("/api/messages/<int:msg_id>", methods=["DELETE"])
def delete_message(msg_id):
    username = session.get("username")
    conn = get_db()
    c = conn.cursor()
    c.execute(q("SELECT username FROM group_messages WHERE id = ?"), (msg_id,))
    row = c.fetchone()
    if not row or (username and row["username"] != username):
        conn.close()
        return jsonify({"success": False}), 403
    c.execute(q("DELETE FROM group_messages WHERE id = ?"), (msg_id,))
    conn.commit()
    conn.close()
    return jsonify({"success": True})


@app.route("/api/messages/<int:msg_id>", methods=["PUT"])
def edit_message(msg_id):
    username = session.get("username")
    data = request.get_json() or {}
    content = (data.get("content") or "").strip()
    if not content:
        return jsonify({"success": False}), 400

    conn = get_db()
    c = conn.cursor()
    c.execute(q("SELECT username FROM group_messages WHERE id = ?"), (msg_id,))
    row = c.fetchone()
    if not row or (username and row["username"] != username):
        conn.close()
        return jsonify({"success": False}), 403
    c.execute(q("UPDATE group_messages SET content = ? WHERE id = ?"), (content, msg_id))
    conn.commit()
    conn.close()
    return jsonify({"success": True})


# --- BİLDİRİMLER ---
@app.route("/api/notifications", methods=["GET"])
def get_notifications():
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM notifications ORDER BY id DESC LIMIT 15")
    rows = c.fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
