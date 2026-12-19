import os
import sqlite3
import time
from flask import Flask, render_template, request, jsonify, session, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "simpletalk-super-gizli-anahtar-2026")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_NAME = os.path.join(BASE_DIR, "simpletalk.db")
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024  # Maks 50 MB


def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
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
            FOREIGN KEY (post_id) REFERENCES posts (id)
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

    # Eğer hiç grup yoksa örnek 2 aktif grup ekle
    c.execute("SELECT COUNT(*) FROM groups_table")
    if c.fetchone()[0] == 0:
        c.execute(
            "INSERT INTO groups_table (name, creator, description, is_online) VALUES (?, ?, ?, 1)",
            ("SimpleTalk Sohbet", "Kurucu", "Herkesin buluşup sohbet ettiği ana topluluk grubu.")
        )
        c.execute(
            "INSERT INTO groups_table (name, creator, description, is_online) VALUES (?, ?, ?, 1)",
            ("Kod ve Teknoloji", "Admin", "HTML, CSS, JS, Python ve oyun geliştirme paylaşımları.")
        )

    conn.commit()
    conn.close()


# Gunicorn (Render) ile çalışırken de tabloların otomatik oluşması için burada çağırıyoruz!
init_db()


def add_notification(username, message):
    conn = get_db()
    conn.execute("INSERT INTO notifications (username, message) VALUES (?, ?)", (username, message))
    conn.commit()
    conn.close()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/static/uploads/<filename>")
def uploaded_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)


# --- OTURUM & HESAP ---
@app.route("/api/me", methods=["GET"])
def me():
    return jsonify({"username": session.get("username")})


@app.route("/api/register", methods=["POST"])
def register():
    data = request.get_json()
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    if not username or not password:
        return jsonify({"success": False, "message": "Kullanıcı adı ve şifre gerekli."}), 400

    try:
        conn = get_db()
        conn.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (username, generate_password_hash(password))
        )
        conn.commit()
        conn.close()
        session["username"] = username
        add_notification(username, f"SimpleTalk'a hoş geldin, {username}! 🎉")
        return jsonify({"success": True, "username": username})
    except sqlite3.IntegrityError:
        return jsonify({"success": False, "message": "Bu kullanıcı adı zaten alınmış."}), 409


@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json()
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    conn = get_db()
    user = conn.execute("SELECT password_hash FROM users WHERE username = ?", (username,)).fetchone()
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
    rows = conn.execute(
        "SELECT * FROM posts WHERE post_type = ? ORDER BY id DESC", (post_type,)
    ).fetchall()

    result = []
    for r in rows:
        comments = conn.execute(
            "SELECT username, text, created_at FROM comments WHERE post_id = ? ORDER BY id ASC",
            (r["id"],)
        ).fetchall()
        result.append({
            "id": r["id"],
            "username": r["username"],
            "content": r["content"],
            "post_type": r["post_type"],
            "media_url": r["media_url"],
            "likes": r["likes"],
            "saves": r["saves"],
            "shares": r["shares"],
            "created_at": r["created_at"],
            "comments": [dict(c) for c in comments]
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
            filename = f"{int(time.time())}_{secure_filename(file.filename)}"
            file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
            media_url = f"/static/uploads/{filename}"
    else:
        data = request.get_json() or {}
        content = (data.get("content") or "").strip()
        post_type = data.get("post_type", "post")

    if not content and not media_url:
        return jsonify({"success": False, "message": "İçerik veya medya gerekli."}), 400

    conn = get_db()
    cur = conn.execute(
        "INSERT INTO posts (username, content, post_type, media_url) VALUES (?, ?, ?, ?)",
        (username, content, post_type, media_url)
    )
    post_id = cur.lastrowid
    conn.commit()
    conn.close()

    add_notification(username, f"Yeni {'Shorts/Video' if post_type == 'short' else 'gönderi'} paylaştın! 🚀")
    return jsonify({"success": True, "id": post_id})


@app.route("/api/posts/<int:post_id>/action", methods=["POST"])
def post_action(post_id):
    data = request.get_json()
    action = data.get("action")  # like, save, share
    conn = get_db()

    if action == "like":
        conn.execute("UPDATE posts SET likes = likes + 1 WHERE id = ?", (post_id,))
    elif action == "save":
        conn.execute("UPDATE posts SET saves = saves + 1 WHERE id = ?", (post_id,))
    elif action == "share":
        conn.execute("UPDATE posts SET shares = shares + 1 WHERE id = ?", (post_id,))
    else:
        conn.close()
        return jsonify({"success": False}), 400

    row = conn.execute("SELECT likes, saves, shares, username FROM posts WHERE id = ?", (post_id,)).fetchone()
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
    conn.execute(
        "INSERT INTO comments (post_id, username, text) VALUES (?, ?, ?)",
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
    rows = conn.execute("SELECT * FROM groups_table ORDER BY id DESC").fetchall()
    groups = []
    for r in rows:
        count = conn.execute("SELECT COUNT(*) FROM group_members WHERE group_id = ?", (r["id"],)).fetchone()[0]
        joined = conn.execute(
            "SELECT 1 FROM group_members WHERE group_id = ? AND username = ?", (r["id"], username)
        ).fetchone() is not None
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

    try:
        conn = get_db()
        cur = conn.execute(
            "INSERT INTO groups_table (name, creator, description, is_online) VALUES (?, ?, ?, 1)",
            (name, creator, description)
        )
        group_id = cur.lastrowid
        conn.execute("INSERT OR IGNORE INTO group_members (group_id, username) VALUES (?, ?)", (group_id, creator))
        conn.commit()
        conn.close()
        add_notification(creator, f"'{name}' grubunu oluşturdun! 👥")
        return jsonify({"success": True, "id": group_id})
    except sqlite3.IntegrityError:
        return jsonify({"success": False, "message": "Bu isimde bir grup zaten var."}), 409


@app.route("/api/groups/<int:group_id>/join", methods=["POST"])
def join_group(group_id):
    username = session.get("username", "Misafir")
    conn = get_db()
    conn.execute("INSERT OR IGNORE INTO group_members (group_id, username) VALUES (?, ?)", (group_id, username))
    conn.commit()
    conn.close()
    return jsonify({"success": True})


@app.route("/api/groups/<int:group_id>/messages", methods=["GET"])
def get_messages(group_id):
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM group_messages WHERE group_id = ? ORDER BY id ASC", (group_id,)
    ).fetchall()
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
            filename = f"msg_{int(time.time())}_{secure_filename(file.filename)}"
            file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
            content = f"/static/uploads/{filename}"
            ext = filename.lower().split(".")[-1]
            if ext in ["mp4", "webm", "mov"]:
                msg_type = "video"
            elif ext == "gif":
                msg_type = "gif"
            else:
                msg_type = "image"
    else:
        data = request.get_json() or {}
        content = (data.get("content") or "").strip()
        msg_type = data.get("msg_type", "text")

    if not content:
        return jsonify({"success": False}), 400

    conn = get_db()
    conn.execute(
        "INSERT INTO group_messages (group_id, username, msg_type, content) VALUES (?, ?, ?, ?)",
        (group_id, username, msg_type, content)
    )
    conn.commit()
    conn.close()
    return jsonify({"success": True})


# --- BİLDİRİMLER ---
@app.route("/api/notifications", methods=["GET"])
def get_notifications():
    conn = get_db()
    rows = conn.execute("SELECT * FROM notifications ORDER BY id DESC LIMIT 15").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
