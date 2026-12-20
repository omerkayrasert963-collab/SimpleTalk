import os
import json
import sqlite3
import base64
import uuid
from datetime import datetime
from flask import Flask, render_template, request, jsonify, session
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "simpletalk.db")
UPLOAD_DIR = os.path.join(BASE_DIR, "static", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "simpletalk-dev-secret-key-2026")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def ensure_column(conn, table, column, col_def):
    cols = [r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()]
    if column not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {col_def}")


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                avatar TEXT DEFAULT '',
                bio TEXT DEFAULT '',
                created_at TEXT NOT NULL
            )
        """)
        ensure_column(conn, "users", "avatar", "TEXT DEFAULT ''")
        ensure_column(conn, "users", "bio", "TEXT DEFAULT ''")

        conn.execute("""
            CREATE TABLE IF NOT EXISTS posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                content TEXT DEFAULT '',
                media_url TEXT DEFAULT '',
                post_type TEXT DEFAULT 'post',
                likes INTEGER DEFAULT 0,
                shares INTEGER DEFAULT 0,
                saves INTEGER DEFAULT 0,
                favorites INTEGER DEFAULT 0,
                edited INTEGER DEFAULT 0,
                created_at TEXT NOT NULL
            )
        """)
        ensure_column(conn, "posts", "favorites", "INTEGER DEFAULT 0")
        ensure_column(conn, "posts", "edited", "INTEGER DEFAULT 0")

        conn.execute("""
            CREATE TABLE IF NOT EXISTS comments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                post_id INTEGER NOT NULL,
                username TEXT NOT NULL,
                text TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS groups_table (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                creator TEXT NOT NULL,
                description TEXT DEFAULT '',
                is_online INTEGER DEFAULT 1,
                member_count INTEGER DEFAULT 1,
                pinned_message TEXT DEFAULT '',
                created_at TEXT NOT NULL
            )
        """)
        ensure_column(conn, "groups_table", "pinned_message", "TEXT DEFAULT ''")

        conn.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                group_id INTEGER NOT NULL,
                username TEXT NOT NULL,
                content TEXT NOT NULL,
                msg_type TEXT DEFAULT 'text',
                reactions_json TEXT DEFAULT '{}',
                created_at TEXT NOT NULL
            )
        """)
        ensure_column(conn, "messages", "reactions_json", "TEXT DEFAULT '{}'")

        conn.execute("""
            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT DEFAULT '',
                message TEXT NOT NULL,
                is_read INTEGER DEFAULT 0,
                created_at TEXT NOT NULL
            )
        """)

        # Varsayılan grup yoksa ekle
        count = conn.execute("SELECT COUNT(*) AS c FROM groups_table").fetchone()["c"]
        if count == 0:
            conn.execute("""
                INSERT INTO groups_table (name, creator, description, is_online, member_count, pinned_message, created_at)
                VALUES (?, ?, ?, 1, 3, ?, ?)
            """, (
                "Genel Sohbet",
                "Sistem",
                "SimpleTalk topluluk sohbet odası.",
                "Sistem: Hoş geldiniz! Kurallara uyarak keyifli sohbetler.",
                datetime.now().strftime("%Y-%m-%d %H:%M")
            ))

        conn.commit()


init_db()

TYPING_STATE = {}


def current_username():
    return session.get("username") or "misafir"


def add_notification(message, target_user=""):
    with get_db() as conn:
        conn.execute("""
            INSERT INTO notifications (username, message, is_read, created_at)
            VALUES (?, ?, 0, ?)
        """, (target_user, message, datetime.now().strftime("%H:%M")))
        conn.commit()


def save_uploaded_file(file_storage):
    ext = os.path.splitext(file_storage.filename or "")[1].lower()
    if ext not in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".mp4", ".webm", ".mov", ".ogg", ".mp3", ".wav"}:
        ext = ".bin"
    fname = f"{uuid.uuid4().hex}{ext}"
    fpath = os.path.join(UPLOAD_DIR, fname)
    file_storage.save(fpath)
    return f"/static/uploads/{fname}"


def save_base64_audio(data_url):
    if not data_url.startswith("data:audio/"):
        return data_url
    header, b64 = data_url.split(",", 1)
    ext = ".webm"
    if "ogg" in header:
        ext = ".ogg"
    elif "mp4" in header or "m4a" in header:
        ext = ".m4a"
    elif "wav" in header:
        ext = ".wav"
    fname = f"voice_{uuid.uuid4().hex}{ext}"
    fpath = os.path.join(UPLOAD_DIR, fname)
    with open(fpath, "wb") as f:
        f.write(base64.b64decode(b64))
    return f"/static/uploads/{fname}"


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/me")
def api_me():
    uname = session.get("username")
    if not uname:
        return jsonify({"username": None, "avatar": "", "bio": ""})
    with get_db() as conn:
        row = conn.execute("SELECT username, avatar, bio FROM users WHERE username = ?", (uname,)).fetchone()
        if not row:
            session.pop("username", None)
            return jsonify({"username": None, "avatar": "", "bio": ""})
        return jsonify({
            "username": row["username"],
            "avatar": row["avatar"] or "",
            "bio": row["bio"] or ""
        })


@app.route("/api/users/<username>")
def api_user_profile(username):
    clean = (username or "").strip().lstrip("@")
    if not clean:
        return jsonify({"success": False, "message": "Geçersiz kullanıcı adı."}), 400
    with get_db() as conn:
        user_row = conn.execute(
            "SELECT username, avatar, bio, created_at FROM users WHERE LOWER(username) = LOWER(?)",
            (clean,)
        ).fetchone()
        posts_count = conn.execute(
            "SELECT COUNT(*) AS c FROM posts WHERE LOWER(username) = LOWER(?)",
            (clean,)
        ).fetchone()["c"]
        comments_count = conn.execute(
            "SELECT COUNT(*) AS c FROM comments WHERE LOWER(username) = LOWER(?)",
            (clean,)
        ).fetchone()["c"]
        if user_row:
            return jsonify({
                "success": True,
                "username": user_row["username"],
                "avatar": user_row["avatar"] or "",
                "bio": user_row["bio"] or "",
                "created_at": user_row["created_at"] or "",
                "posts_count": posts_count,
                "comments_count": comments_count
            })
        return jsonify({
            "success": True,
            "username": clean,
            "avatar": "",
            "bio": "",
            "created_at": "",
            "posts_count": posts_count,
            "comments_count": comments_count
        })


@app.route("/api/register", methods=["POST"])
def api_register():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip().lstrip("@")
    password = data.get("password") or ""
    if len(username) < 2 or len(password) < 4:
        return jsonify({"success": False, "message": "Kullanıcı adı en az 2, şifre en az 4 karakter olmalı."})
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM users WHERE LOWER(username) = LOWER(?)", (username,)).fetchone()
        if exists:
            return jsonify({"success": False, "message": "Bu kullanıcı adı zaten alınmış."})
        conn.execute("""
            INSERT INTO users (username, password_hash, avatar, bio, created_at)
            VALUES (?, ?, '', '', ?)
        """, (username, generate_password_hash(password), datetime.now().strftime("%Y-%m-%d %H:%M")))
        conn.commit()
    session["username"] = username
    add_notification(f"@{username} SimpleTalk'a katıldı!")
    return jsonify({"success": True, "username": username})


@app.route("/api/login", methods=["POST"])
def api_login():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip().lstrip("@")
    password = data.get("password") or ""
    with get_db() as conn:
        user = conn.execute("SELECT * FROM users WHERE LOWER(username) = LOWER(?)", (username,)).fetchone()
        if not user or not check_password_hash(user["password_hash"], password):
            return jsonify({"success": False, "message": "Kullanıcı adı veya şifre hatalı."})
    session["username"] = user["username"]
    return jsonify({"success": True, "username": user["username"]})


@app.route("/api/logout", methods=["POST"])
def api_logout():
    session.pop("username", None)
    return jsonify({"success": True})


@app.route("/api/account", methods=["PUT"])
def api_update_account():
    uname = session.get("username")
    if not uname:
        return jsonify({"success": False, "message": "Önce giriş yapmalısın."}), 401
    data = request.get_json(silent=True) or {}
    new_username = (data.get("username") or "").strip().lstrip("@")
    current_password = data.get("current_password") or ""
    new_password = data.get("new_password") or ""

    if len(new_username) < 2:
        return jsonify({"success": False, "message": "Kullanıcı adı en az 2 karakter olmalı."})

    with get_db() as conn:
        user = conn.execute("SELECT * FROM users WHERE username = ?", (uname,)).fetchone()
        if not user:
            return jsonify({"success": False, "message": "Kullanıcı bulunamadı."}), 404

        if new_password:
            if not current_password or not check_password_hash(user["password_hash"], current_password):
                return jsonify({"success": False, "message": "Şifre değiştirmek için mevcut şifreni doğru girmelisin."})
            if len(new_password) < 4:
                return jsonify({"success": False, "message": "Yeni şifre en az 4 karakter olmalı."})
            new_hash = generate_password_hash(new_password)
        else:
            new_hash = user["password_hash"]

        if new_username.lower() != uname.lower():
            taken = conn.execute("SELECT id FROM users WHERE LOWER(username) = LOWER(?)", (new_username,)).fetchone()
            if taken:
                return jsonify({"success": False, "message": "Bu kullanıcı adı zaten kullanımda."})
            conn.execute("UPDATE posts SET username = ? WHERE username = ?", (new_username, uname))
            conn.execute("UPDATE comments SET username = ? WHERE username = ?", (new_username, uname))
            conn.execute("UPDATE messages SET username = ? WHERE username = ?", (new_username, uname))

        conn.execute(
            "UPDATE users SET username = ?, password_hash = ? WHERE id = ?",
            (new_username, new_hash, user["id"])
        )
        conn.commit()

    session["username"] = new_username
    return jsonify({"success": True, "username": new_username})


@app.route("/api/profile", methods=["POST"])
def api_profile():
    uname = session.get("username")
    if not uname:
        return jsonify({"success": False, "message": "Profil güncellemek için giriş yapmalısın."})
    data = request.get_json(silent=True) or {}
    bio = (data.get("bio") or "")[:200]
    avatar = data.get("avatar") or ""
    with get_db() as conn:
        conn.execute("UPDATE users SET bio = ?, avatar = ? WHERE username = ?", (bio, avatar, uname))
        conn.commit()
    return jsonify({"success": True, "bio": bio, "avatar": avatar})


@app.route("/api/posts", methods=["GET", "POST"])
def api_posts():
    with get_db() as conn:
        if request.method == "POST":
            content = (request.form.get("content") or "").strip()
            post_type = request.form.get("post_type") or "post"
            media_url = ""
            if "media" in request.files and request.files["media"].filename:
                media_url = save_uploaded_file(request.files["media"])

            uname = current_username()
            created_at = datetime.now().strftime("%Y-%m-%d %H:%M")
            cur = conn.execute("""
                INSERT INTO posts (username, content, media_url, post_type, likes, shares, saves, favorites, edited, created_at)
                VALUES (?, ?, ?, ?, 0, 0, 0, 0, 0, ?)
            """, (uname, content, media_url, post_type, created_at))
            conn.commit()
            add_notification(f"@{uname} yeni bir {'Shorts' if post_type == 'short' else 'gönderi'} paylaştı.")
            return jsonify({"success": True, "id": cur.lastrowid})

        post_type = request.args.get("type")
        if post_type:
            rows = conn.execute("SELECT * FROM posts WHERE post_type = ? ORDER BY id DESC", (post_type,)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM posts ORDER BY id DESC").fetchall()

        user_avatars = {
            r["username"]: (r["avatar"] or "")
            for r in conn.execute("SELECT username, avatar FROM users").fetchall()
        }

        result = []
        for r in rows:
            comments = [
                dict(c) for c in conn.execute(
                    "SELECT id, post_id, username, text, created_at FROM comments WHERE post_id = ? ORDER BY id ASC",
                    (r["id"],)
                ).fetchall()
            ]
            item = dict(r)
            item["avatar"] = user_avatars.get(r["username"], "")
            item["comments"] = comments
            result.append(item)
        return jsonify(result)


@app.route("/api/posts/<int:post_id>", methods=["PUT", "DELETE"])
def api_post_modify(post_id):
    uname = current_username()
    with get_db() as conn:
        post = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
        if not post:
            return jsonify({"success": False, "message": "Gönderi bulunamadı."}), 404

        if request.method == "PUT":
            if not session.get("username") or post["username"] != session.get("username"):
                return jsonify({"success": False, "message": "Yalnızca kendi gönderini düzenleyebilirsin."}), 403
            data = request.get_json(silent=True) or {}
            new_content = (data.get("content") or "").strip()
            if not new_content:
                return jsonify({"success": False, "message": "İçerik boş olamaz."}), 400
            conn.execute("UPDATE posts SET content = ?, edited = 1 WHERE id = ?", (new_content, post_id))
            conn.commit()
            return jsonify({"success": True, "content": new_content, "edited": 1})

        if not session.get("username") or post["username"] != session.get("username"):
            return jsonify({"success": False, "message": "Yalnızca kendi gönderini silebilirsin."}), 403
        conn.execute("DELETE FROM comments WHERE post_id = ?", (post_id,))
        conn.execute("DELETE FROM posts WHERE id = ?", (post_id,))
        conn.commit()
        return jsonify({"success": True})


@app.route("/api/posts/<int:post_id>/action", methods=["POST"])
def api_post_action(post_id):
    data = request.get_json(silent=True) or {}
    act = data.get("action")
    col_map = {"like": "likes", "share": "shares", "save": "saves", "favorite": "favorites"}
    col = col_map.get(act)
    if not col:
        return jsonify({"success": False, "message": "Geçersiz işlem."}), 400

    with get_db() as conn:
        post = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
        if not post:
            return jsonify({"success": False, "message": "Gönderi bulunamadı."}), 404
        conn.execute(f"UPDATE posts SET {col} = {col} + 1 WHERE id = ?", (post_id,))
        conn.commit()
        updated = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
        if act == "like":
            add_notification(f"@{current_username()}, @{post['username']} adlı kullanıcının gönderisini beğendi.")
        return jsonify({
            "success": True,
            "likes": updated["likes"],
            "shares": updated["shares"],
            "saves": updated["saves"],
            "favorites": updated["favorites"]
        })


@app.route("/api/posts/<int:post_id>/comments", methods=["POST"])
def api_post_comments(post_id):
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()
    if not text:
        return jsonify({"success": False, "message": "Yorum boş olamaz."}), 400
    uname = current_username()
    created_at = datetime.now().strftime("%H:%M")
    with get_db() as conn:
        conn.execute(
            "INSERT INTO comments (post_id, username, text, created_at) VALUES (?, ?, ?, ?)",
            (post_id, uname, text, created_at)
        )
        conn.commit()
    add_notification(f"@{uname} bir gönderiye yorum yaptı.")
    return jsonify({"success": True, "username": uname, "text": text, "created_at": created_at})


@app.route("/api/groups", methods=["GET", "POST"])
def api_groups():
    with get_db() as conn:
        if request.method == "POST":
            data = request.get_json(silent=True) or {}
            name = (data.get("name") or "").strip()
            creator = (data.get("creator") or "").strip() or current_username()
            description = (data.get("description") or "").strip()
            if not name:
                return jsonify({"success": False, "message": "Grup adı zorunludur."})
            cur = conn.execute("""
                INSERT INTO groups_table (name, creator, description, is_online, member_count, pinned_message, created_at)
                VALUES (?, ?, ?, 1, 1, '', ?)
            """, (name, creator, description, datetime.now().strftime("%Y-%m-%d %H:%M")))
            conn.commit()
            add_notification(f"'{name}' grubu oluşturuldu.")
            return jsonify({"success": True, "id": cur.lastrowid})

        rows = conn.execute("SELECT * FROM groups_table ORDER BY id DESC").fetchall()
        joined = set(session.get("joined_groups", []))
        items = []
        for r in rows:
            d = dict(r)
            d["joined"] = r["id"] in joined
            items.append(d)
        return jsonify(items)


@app.route("/api/groups/<int:group_id>/join", methods=["POST"])
def api_join_group(group_id):
    joined = set(session.get("joined_groups", []))
    first_time = group_id not in joined
    joined.add(group_id)
    session["joined_groups"] = list(joined)
    if first_time:
        with get_db() as conn:
            conn.execute("UPDATE groups_table SET member_count = member_count + 1 WHERE id = ?", (group_id,))
            conn.commit()
    return jsonify({"success": True})


@app.route("/api/groups/<int:group_id>/pin", methods=["POST", "DELETE"])
def api_group_pin(group_id):
    with get_db() as conn:
        grp = conn.execute("SELECT id FROM groups_table WHERE id = ?", (group_id,)).fetchone()
        if not grp:
            return jsonify({"success": False, "message": "Grup bulunamadı."}), 404
        if request.method == "DELETE":
            conn.execute("UPDATE groups_table SET pinned_message = '' WHERE id = ?", (group_id,))
            conn.commit()
            return jsonify({"success": True, "pinned_message": ""})
        data = request.get_json(silent=True) or {}
        pin_text = (data.get("pinned_message") or "").strip()[:240]
        conn.execute("UPDATE groups_table SET pinned_message = ? WHERE id = ?", (pin_text, group_id))
        conn.commit()
        return jsonify({"success": True, "pinned_message": pin_text})


@app.route("/api/groups/<int:group_id>", methods=["DELETE"])
def api_delete_group(group_id):
    with get_db() as conn:
        conn.execute("DELETE FROM messages WHERE group_id = ?", (group_id,))
        conn.execute("DELETE FROM groups_table WHERE id = ?", (group_id,))
        conn.commit()
    return jsonify({"success": True})


@app.route("/api/groups/<int:group_id>/messages", methods=["GET", "POST"])
def api_group_messages(group_id):
    with get_db() as conn:
        if request.method == "POST":
            uname = current_username()
            created_at = datetime.now().strftime("%H:%M")
            if "file" in request.files and request.files["file"].filename:
                f = request.files["file"]
                url = save_uploaded_file(f)
                mime = f.mimetype or ""
                msg_type = "video" if mime.startswith("video/") else "image"
                cur = conn.execute("""
                    INSERT INTO messages (group_id, username, content, msg_type, reactions_json, created_at)
                    VALUES (?, ?, ?, ?, '{}', ?)
                """, (group_id, uname, url, msg_type, created_at))
                conn.commit()
                add_notification(f"@{uname} grupta medya paylaştı.")
                return jsonify({"success": True, "id": cur.lastrowid})

            data = request.get_json(silent=True) or {}
            content = (data.get("content") or "").strip()
            msg_type = data.get("msg_type") or "text"
            if not content:
                return jsonify({"success": False, "message": "Mesaj boş olamaz."}), 400
            if msg_type == "audio" and content.startswith("data:audio/"):
                content = save_base64_audio(content)

            cur = conn.execute("""
                INSERT INTO messages (group_id, username, content, msg_type, reactions_json, created_at)
                VALUES (?, ?, ?, ?, '{}', ?)
            """, (group_id, uname, content, msg_type, created_at))
            conn.commit()
            add_notification(f"@{uname} grupta yeni mesaj gönderdi.")
            return jsonify({"success": True, "id": cur.lastrowid})

        grp = conn.execute("SELECT pinned_message FROM groups_table WHERE id = ?", (group_id,)).fetchone()
        pinned_message = grp["pinned_message"] if grp else ""

        rows = conn.execute(
            "SELECT * FROM messages WHERE group_id = ? ORDER BY id ASC",
            (group_id,)
        ).fetchall()
        msgs = []
        for r in rows:
            d = dict(r)
            try:
                d["reactions"] = json.loads(r["reactions_json"] or "{}")
            except Exception:
                d["reactions"] = {}
            msgs.append(d)

        return jsonify({
            "pinned_message": pinned_message,
            "messages": msgs
        })


@app.route("/api/messages/<int:msg_id>", methods=["PUT", "DELETE"])
def api_message_modify(msg_id):
    uname = session.get("username")
    with get_db() as conn:
        msg = conn.execute("SELECT * FROM messages WHERE id = ?", (msg_id,)).fetchone()
        if not msg:
            return jsonify({"success": False, "message": "Mesaj bulunamadı."}), 404
        if not uname or msg["username"] != uname:
            return jsonify({"success": False, "message": "Yalnızca kendi mesajını değiştirebilirsin."}), 403
        if request.method == "PUT":
            data = request.get_json(silent=True) or {}
            new_content = (data.get("content") or "").strip()
            if not new_content:
                return jsonify({"success": False, "message": "Mesaj boş olamaz."}), 400
            conn.execute("UPDATE messages SET content = ? WHERE id = ?", (new_content, msg_id))
            conn.commit()
            return jsonify({"success": True, "content": new_content})

        conn.execute("DELETE FROM messages WHERE id = ?", (msg_id,))
        conn.commit()
        return jsonify({"success": True})


@app.route("/api/messages/<int:msg_id>/react", methods=["POST"])
def api_message_react(msg_id):
    data = request.get_json(silent=True) or {}
    emoji = (data.get("emoji") or "").strip()
    if not emoji:
        return jsonify({"success": False, "message": "Emoji gerekli."}), 400

    with get_db() as conn:
        msg = conn.execute("SELECT reactions_json FROM messages WHERE id = ?", (msg_id,)).fetchone()
        if not msg:
            return jsonify({"success": False, "message": "Mesaj bulunamadı."}), 404
        try:
            reactions = json.loads(msg["reactions_json"] or "{}")
        except Exception:
            reactions = {}
        reactions[emoji] = int(reactions.get(emoji, 0)) + 1
        conn.execute(
            "UPDATE messages SET reactions_json = ? WHERE id = ?",
            (json.dumps(reactions, ensure_ascii=False), msg_id)
        )
        conn.commit()
        return jsonify({"success": True, "reactions": reactions, "count": reactions[emoji]})


@app.route("/api/groups/<int:group_id>/typing", methods=["GET", "POST"])
def api_typing(group_id):
    now = datetime.now().timestamp()
    group_map = TYPING_STATE.setdefault(group_id, {})
    if request.method == "POST":
        group_map[current_username()] = now
        return jsonify({"success": True})
    active = [u for u, ts in group_map.items() if now - ts < 3.0]
    TYPING_STATE[group_id] = {u: ts for u, ts in group_map.items() if now - ts < 3.0}
    return jsonify({"typing": active})


@app.route("/api/notifications", methods=["GET", "DELETE"])
def api_notifications():
    with get_db() as conn:
        if request.method == "DELETE":
            conn.execute("DELETE FROM notifications")
            conn.commit()
            return jsonify({"success": True})
        rows = conn.execute("SELECT * FROM notifications ORDER BY id DESC LIMIT 25").fetchall()
        return jsonify([dict(r) for r in rows])


@app.route("/api/notifications/read-all", methods=["POST"])
def api_notifications_read_all():
    with get_db() as conn:
        conn.execute("UPDATE notifications SET is_read = 1")
        conn.commit()
    return jsonify({"success": True})


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
