import os
import json
import time
import sqlite3
import base64
import uuid
from datetime import datetime, timedelta
from flask import Flask, render_template, request, jsonify, session
from werkzeug.security import generate_password_hash, check_password_hash

try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
except ImportError:
    psycopg2 = None
    RealDictCursor = None

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "simpletalk.db")
UPLOAD_DIR = os.path.join(BASE_DIR, "static", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

DATABASE_URL = (os.environ.get("DATABASE_URL") or "").strip()

ALLOWED_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp",
    ".mp4", ".webm", ".mov",
    ".ogg", ".mp3", ".wav", ".m4a"
}
MAX_UPLOAD_BYTES = 50 * 1024 * 1024  # 50 MB

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "simpletalk-dev-secret-key-2026")
app.permanent_session_lifetime = timedelta(days=30)
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_BYTES
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

_secure_env = (os.environ.get("SESSION_COOKIE_SECURE") or "").strip().lower()
if _secure_env in {"1", "true", "yes"} or (
    os.environ.get("FLASK_ENV") == "production" and _secure_env != "false"
):
    app.config["SESSION_COOKIE_SECURE"] = True


def is_postgres():
    return bool(DATABASE_URL)


def adapt_sql(sql):
    if not is_postgres():
        return sql
    converted = sql.replace("?", "%s")
    if "INSERT OR IGNORE" in converted:
        converted = converted.replace("INSERT OR IGNORE", "INSERT")
        if "ON CONFLICT" not in converted:
            converted = converted.rstrip().rstrip(";") + " ON CONFLICT DO NOTHING"
    return converted


class DbCursorWrapper:
    def __init__(self, cur, postgres=False):
        self._cur = cur
        self._postgres = postgres
        self.lastrowid = getattr(cur, "lastrowid", None)

    def execute(self, sql, params=()):
        q = adapt_sql(sql)
        p = tuple(params) if params is not None else ()
        trimmed = q.strip().rstrip(";")
        is_insert = trimmed.upper().startswith("INSERT") and "ON CONFLICT DO NOTHING" not in trimmed.upper()
        if self._postgres and is_insert and "RETURNING" not in trimmed.upper():
            q_ret = trimmed + " RETURNING id"
            self._cur.execute(q_ret, p)
            row = self._cur.fetchone()
            if row:
                self.lastrowid = row["id"] if isinstance(row, dict) else row[0]
        else:
            self._cur.execute(q, p)
        return self

    def fetchone(self):
        return self._cur.fetchone()

    def fetchall(self):
        return self._cur.fetchall()


class DbConnWrapper:
    def __init__(self, raw_conn, postgres=False):
        self._conn = raw_conn
        self._postgres = postgres

    def execute(self, sql, params=()):
        cur = self._conn.cursor(cursor_factory=RealDictCursor) if self._postgres else self._conn.cursor()
        wrapper = DbCursorWrapper(cur, postgres=self._postgres)
        return wrapper.execute(sql, params)

    def commit(self):
        self._conn.commit()

    def rollback(self):
        self._conn.rollback()

    def close(self):
        self._conn.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        try:
            if exc_type:
                self._conn.rollback()
            else:
                self._conn.commit()
        finally:
            self._conn.close()


def get_db():
    if is_postgres():
        if psycopg2 is None:
            raise RuntimeError("psycopg2 yüklü değil; requirements.txt içine psycopg2-binary ekleyin.")
        dsn = DATABASE_URL
        if dsn.startswith("postgres://"):
            dsn = "postgresql://" + dsn[len("postgres://"):]
        if "sslmode=" not in dsn and ("render.com" in dsn or ("localhost" not in dsn and "127.0.0.1" not in dsn)):
            sep = "&" if "?" in dsn else "?"
            dsn = f"{dsn}{sep}sslmode=require"
        raw = psycopg2.connect(dsn)
        return DbConnWrapper(raw, postgres=True)

    raw = sqlite3.connect(DB_PATH)
    raw.row_factory = sqlite3.Row
    return DbConnWrapper(raw, postgres=False)


def ensure_column(conn, table, column, col_def):
    if is_postgres():
        rows = conn.execute(
            """
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = ?
            """,
            (table,)
        ).fetchall()
        cols = [r["column_name"] for r in rows]
    else:
        cols = [r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()]
    if column not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {col_def}")


def init_db():
    pk_col = "SERIAL PRIMARY KEY" if is_postgres() else "INTEGER PRIMARY KEY AUTOINCREMENT"
    with get_db() as conn:
        conn.execute(f"""
            CREATE TABLE IF NOT EXISTS users (
                id {pk_col},
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                avatar TEXT DEFAULT '',
                bio TEXT DEFAULT '',
                created_at TEXT NOT NULL
            )
        """)
        ensure_column(conn, "users", "avatar", "TEXT DEFAULT ''")
        ensure_column(conn, "users", "bio", "TEXT DEFAULT ''")

        conn.execute(f"""
            CREATE TABLE IF NOT EXISTS posts (
                id {pk_col},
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

        conn.execute(f"""
            CREATE TABLE IF NOT EXISTS post_likes (
                id {pk_col},
                post_id INTEGER NOT NULL,
                actor_key TEXT NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(post_id, actor_key)
            )
        """)

        conn.execute(f"""
            CREATE TABLE IF NOT EXISTS post_saves (
                id {pk_col},
                post_id INTEGER NOT NULL,
                actor_key TEXT NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(post_id, actor_key)
            )
        """)

        conn.execute(f"""
            CREATE TABLE IF NOT EXISTS post_favorites (
                id {pk_col},
                post_id INTEGER NOT NULL,
                actor_key TEXT NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(post_id, actor_key)
            )
        """)

        conn.execute(f"""
            CREATE TABLE IF NOT EXISTS comments (
                id {pk_col},
                post_id INTEGER NOT NULL,
                username TEXT NOT NULL,
                text TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        conn.execute(f"""
            CREATE TABLE IF NOT EXISTS groups_table (
                id {pk_col},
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

        conn.execute(f"""
            CREATE TABLE IF NOT EXISTS messages (
                id {pk_col},
                group_id INTEGER NOT NULL,
                username TEXT NOT NULL,
                content TEXT NOT NULL,
                msg_type TEXT DEFAULT 'text',
                reactions_json TEXT DEFAULT '{{}}',
                reply_to_id INTEGER,
                reply_to_preview TEXT DEFAULT '',
                created_at TEXT NOT NULL
            )
        """)
        ensure_column(conn, "messages", "reactions_json", "TEXT DEFAULT '{}'")
        ensure_column(conn, "messages", "reply_to_id", "INTEGER")
        ensure_column(conn, "messages", "reply_to_preview", "TEXT DEFAULT ''")

        conn.execute(f"""
            CREATE TABLE IF NOT EXISTS notifications (
                id {pk_col},
                username TEXT DEFAULT '',
                message TEXT NOT NULL,
                is_read INTEGER DEFAULT 0,
                created_at TEXT NOT NULL
            )
        """)

        conn.execute(f"""
            CREATE TABLE IF NOT EXISTS reports (
                id {pk_col},
                reporter_key TEXT NOT NULL,
                target_type TEXT NOT NULL,
                target_id INTEGER,
                target_username TEXT DEFAULT '',
                reason TEXT NOT NULL,
                detail TEXT DEFAULT '',
                created_at TEXT NOT NULL
            )
        """)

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
LOGIN_ATTEMPTS = {}
MAX_LOGIN_ATTEMPTS = 8
LOGIN_WINDOW_SECONDS = 300


def current_username():
    return session.get("username") or "misafir"


def current_actor_key():
    if session.get("username"):
        return f"user:{session['username'].lower()}"
    session.permanent = True
    if "guest_actor_id" not in session:
        session["guest_actor_id"] = uuid.uuid4().hex
    return f"guest:{session['guest_actor_id']}"


def get_client_ip():
    forwarded = (request.headers.get("X-Forwarded-For") or "").split(",")[0].strip()
    return forwarded or (request.remote_addr or "unknown")


def is_login_rate_limited(ip_key):
    now = time.time()
    recent = [ts for ts in LOGIN_ATTEMPTS.get(ip_key, []) if now - ts < LOGIN_WINDOW_SECONDS]
    LOGIN_ATTEMPTS[ip_key] = recent
    return len(recent) >= MAX_LOGIN_ATTEMPTS


def record_failed_login(ip_key):
    now = time.time()
    recent = [ts for ts in LOGIN_ATTEMPTS.get(ip_key, []) if now - ts < LOGIN_WINDOW_SECONDS]
    recent.append(now)
    LOGIN_ATTEMPTS[ip_key] = recent


def clear_failed_logins(ip_key):
    LOGIN_ATTEMPTS.pop(ip_key, None)


def add_notification(message, target_user=""):
    with get_db() as conn:
        conn.execute("""
            INSERT INTO notifications (username, message, is_read, created_at)
            VALUES (?, ?, 0, ?)
        """, (target_user, message, datetime.now().strftime("%H:%M")))
        conn.commit()


def has_valid_magic_bytes(header_bytes, ext):
    if ext == ".png":
        return header_bytes.startswith(b"\x89PNG\r\n\x1a\n")
    if ext in {".jpg", ".jpeg"}:
        return header_bytes.startswith(b"\xff\xd8\xff")
    if ext == ".gif":
        return header_bytes.startswith((b"GIF87a", b"GIF89a"))
    if ext == ".webp":
        return len(header_bytes) >= 12 and header_bytes[:4] == b"RIFF" and header_bytes[8:12] == b"WEBP"
    if ext == ".wav":
        return len(header_bytes) >= 12 and header_bytes[:4] == b"RIFF" and header_bytes[8:12] == b"WAVE"
    if ext == ".ogg":
        return header_bytes.startswith(b"OggS")
    if ext == ".mp3":
        return header_bytes.startswith((b"ID3", b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"))
    if ext == ".webm":
        return header_bytes.startswith(b"\x1a\x45\xdf\xa3")
    if ext in {".mp4", ".mov", ".m4a"}:
        return len(header_bytes) >= 8 and header_bytes[4:8] == b"ftyp"
    return False


def save_uploaded_file(file_storage):
    ext = os.path.splitext(file_storage.filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError("Desteklenmeyen dosya türü.")
    head = file_storage.stream.read(16)
    file_storage.stream.seek(0)
    if not has_valid_magic_bytes(head, ext):
        raise ValueError("Dosya içeriği uzantısıyla uyuşmuyor.")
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
    raw = base64.b64decode(b64, validate=True)
    if len(raw) > MAX_UPLOAD_BYTES:
        raise ValueError("Ses dosyası çok büyük.")
    with open(fpath, "wb") as f:
        f.write(raw)
    return f"/static/uploads/{fname}"


@app.errorhandler(413)
def handle_large_file(e):
    return jsonify({"success": False, "message": "Dosya boyutu en fazla 50 MB olabilir."}), 413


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
    if len(username) < 2 or len(username) > 30 or len(password) < 4:
        return jsonify({"success": False, "message": "Kullanıcı adı 2-30 karakter, şifre en az 4 karakter olmalı."})
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM users WHERE LOWER(username) = LOWER(?)", (username,)).fetchone()
        if exists:
            return jsonify({"success": False, "message": "Bu kullanıcı adı zaten alınmış."})
        conn.execute("""
            INSERT INTO users (username, password_hash, avatar, bio, created_at)
            VALUES (?, ?, '', '', ?)
        """, (username, generate_password_hash(password), datetime.now().strftime("%Y-%m-%d %H:%M")))
        conn.commit()
    session.permanent = True
    session["username"] = username
    add_notification(f"@{username} SimpleTalk'a katıldı!")
    return jsonify({"success": True, "username": username})


@app.route("/api/login", methods=["POST"])
def api_login():
    ip_key = get_client_ip()
    if is_login_rate_limited(ip_key):
        return jsonify({"success": False, "message": "Çok fazla hatalı giriş denemesi. Lütfen birkaç dakika sonra tekrar dene."}), 429

    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip().lstrip("@")
    password = data.get("password") or ""
    with get_db() as conn:
        user = conn.execute("SELECT * FROM users WHERE LOWER(username) = LOWER(?)", (username,)).fetchone()
        if not user or not check_password_hash(user["password_hash"], password):
            record_failed_login(ip_key)
            return jsonify({"success": False, "message": "Kullanıcı adı veya şifre hatalı."})
    clear_failed_logins(ip_key)
    session.permanent = True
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

    if len(new_username) < 2 or len(new_username) > 30:
        return jsonify({"success": False, "message": "Kullanıcı adı 2-30 karakter olmalı."})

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

    session.permanent = True
    session["username"] = new_username
    return jsonify({"success": True, "username": new_username})


@app.route("/api/profile", methods=["POST"])
def api_profile():
    uname = session.get("username")
    if not uname:
        return jsonify({"success": False, "message": "Profil güncellemek için giriş yapmalısın."})
    data = request.get_json(silent=True) or {}
    bio = (data.get("bio") or "")[:200]
    avatar = (data.get("avatar") or "").strip()
    if avatar and not (
        avatar.startswith("/static/uploads/")
        or avatar.startswith("data:image/")
        or avatar.startswith("https://")
        or avatar.startswith("http://")
    ):
        return jsonify({"success": False, "message": "Geçersiz avatar bağlantısı."}), 400
    with get_db() as conn:
        conn.execute("UPDATE users SET bio = ?, avatar = ? WHERE username = ?", (bio, avatar, uname))
        conn.commit()
    return jsonify({"success": True, "bio": bio, "avatar": avatar})


@app.route("/api/posts", methods=["GET", "POST"])
def api_posts():
    actor = current_actor_key()
    with get_db() as conn:
        if request.method == "POST":
            content = (request.form.get("content") or "").strip()
            post_type = request.form.get("post_type") or "post"
            if post_type not in {"post", "short"}:
                post_type = "post"
            media_url = ""
            if "media" in request.files and request.files["media"].filename:
                try:
                    media_url = save_uploaded_file(request.files["media"])
                except ValueError as ve:
                    return jsonify({"success": False, "message": str(ve)}), 400

            if not content and not media_url:
                return jsonify({"success": False, "message": "İçerik veya medya gerekli."}), 400

            uname = current_username()
            created_at = datetime.now().strftime("%Y-%m-%d %H:%M")
            cur = conn.execute("""
                INSERT INTO posts (username, content, media_url, post_type, likes, shares, saves, favorites, edited, created_at)
                VALUES (?, ?, ?, ?, 0, 0, 0, 0, 0, ?)
            """, (uname, content[:2000], media_url, post_type, created_at))
            conn.commit()
            add_notification(f"@{uname} yeni bir {'Shorts' if post_type == 'short' else 'gönderi'} paylaştı.")
            return jsonify({"success": True, "id": cur.lastrowid})

        post_type = request.args.get("type")
        limit = max(1, min(100, int(request.args.get("limit", 10) or 10)))
        offset = max(0, int(request.args.get("offset", 0) or 0))

        if post_type:
            rows = conn.execute(
                "SELECT * FROM posts WHERE post_type = ? ORDER BY id DESC LIMIT ? OFFSET ?",
                (post_type, limit + 1, offset)
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM posts ORDER BY id DESC LIMIT ? OFFSET ?",
                (limit + 1, offset)
            ).fetchall()

        has_more = len(rows) > limit
        page_rows = rows[:limit]

        user_avatars = {
            r["username"]: (r["avatar"] or "")
            for r in conn.execute("SELECT username, avatar FROM users").fetchall()
        }

        liked_ids = {
            r["post_id"] for r in conn.execute(
                "SELECT post_id FROM post_likes WHERE actor_key = ?", (actor,)
            ).fetchall()
        }
        saved_ids = {
            r["post_id"] for r in conn.execute(
                "SELECT post_id FROM post_saves WHERE actor_key = ?", (actor,)
            ).fetchall()
        }
        fav_ids = {
            r["post_id"] for r in conn.execute(
                "SELECT post_id FROM post_favorites WHERE actor_key = ?", (actor,)
            ).fetchall()
        }

        result = []
        for r in page_rows:
            comments = [
                dict(c) for c in conn.execute(
                    "SELECT id, post_id, username, text, created_at FROM comments WHERE post_id = ? ORDER BY id ASC",
                    (r["id"],)
                ).fetchall()
            ]
            item = dict(r)
            item["avatar"] = user_avatars.get(r["username"], "")
            item["comments"] = comments
            item["liked_by_me"] = r["id"] in liked_ids
            item["saved_by_me"] = r["id"] in saved_ids
            item["favorited_by_me"] = r["id"] in fav_ids
            result.append(item)

        return jsonify({
            "posts": result,
            "has_more": has_more
        })


@app.route("/api/collections")
def api_collections():
    actor = current_actor_key()
    kind = (request.args.get("kind") or "").strip().lower()

    with get_db() as conn:
        saved_rows = conn.execute(
            "SELECT post_id FROM post_saves WHERE actor_key = ? ORDER BY id DESC", (actor,)
        ).fetchall()
        fav_rows = conn.execute(
            "SELECT post_id FROM post_favorites WHERE actor_key = ? ORDER BY id DESC", (actor,)
        ).fetchall()

        saved_ids = [r["post_id"] for r in saved_rows]
        favorite_ids = [r["post_id"] for r in fav_rows]

        target_ids = saved_ids if kind == "saved" else (favorite_ids if kind == "favorites" else [])
        items = []
        for pid in target_ids:
            row = conn.execute("SELECT * FROM posts WHERE id = ?", (pid,)).fetchone()
            if row:
                items.append(dict(row))

        return jsonify({
            "success": True,
            "saved_ids": saved_ids,
            "favorite_ids": favorite_ids,
            "items": items
        })


@app.route("/api/posts/<int:post_id>", methods=["PUT", "DELETE"])
def api_post_modify(post_id):
    with get_db() as conn:
        post = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
        if not post:
            return jsonify({"success": False, "message": "Gönderi bulunamadı."}), 404

        if request.method == "PUT":
            if not session.get("username") or post["username"] != session.get("username"):
                return jsonify({"success": False, "message": "Yalnızca kendi gönderini düzenleyebilirsin."}), 403
            data = request.get_json(silent=True) or {}
            new_content = (data.get("content") or "").strip()[:2000]
            if not new_content:
                return jsonify({"success": False, "message": "İçerik boş olamaz."}), 400
            conn.execute("UPDATE posts SET content = ?, edited = 1 WHERE id = ?", (new_content, post_id))
            conn.commit()
            return jsonify({"success": True, "content": new_content, "edited": 1})

        if not session.get("username") or post["username"] != session.get("username"):
            return jsonify({"success": False, "message": "Yalnızca kendi gönderini silebilirsin."}), 403
        conn.execute("DELETE FROM comments WHERE post_id = ?", (post_id,))
        conn.execute("DELETE FROM post_likes WHERE post_id = ?", (post_id,))
        conn.execute("DELETE FROM post_saves WHERE post_id = ?", (post_id,))
        conn.execute("DELETE FROM post_favorites WHERE post_id = ?", (post_id,))
        conn.execute("DELETE FROM posts WHERE id = ?", (post_id,))
        conn.commit()
        return jsonify({"success": True})


@app.route("/api/posts/<int:post_id>/action", methods=["POST"])
def api_post_action(post_id):
    data = request.get_json(silent=True) or {}
    act = data.get("action")
    actor = current_actor_key()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

    with get_db() as conn:
        post = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
        if not post:
            return jsonify({"success": False, "message": "Gönderi bulunamadı."}), 404

        active = True
        if act == "like":
            existing = conn.execute(
                "SELECT id FROM post_likes WHERE post_id = ? AND actor_key = ?", (post_id, actor)
            ).fetchone()
            if existing:
                conn.execute("DELETE FROM post_likes WHERE id = ?", (existing["id"],))
                active = False
            else:
                conn.execute(
                    "INSERT INTO post_likes (post_id, actor_key, created_at) VALUES (?, ?, ?)",
                    (post_id, actor, now_str)
                )
                active = True
                add_notification(f"@{current_username()}, @{post['username']} adlı kullanıcının gönderisini beğendi.")
            cnt = conn.execute("SELECT COUNT(*) AS c FROM post_likes WHERE post_id = ?", (post_id,)).fetchone()["c"]
            conn.execute("UPDATE posts SET likes = ? WHERE id = ?", (cnt, post_id))

        elif act == "save":
            existing = conn.execute(
                "SELECT id FROM post_saves WHERE post_id = ? AND actor_key = ?", (post_id, actor)
            ).fetchone()
            if existing:
                conn.execute("DELETE FROM post_saves WHERE id = ?", (existing["id"],))
                active = False
            else:
                conn.execute(
                    "INSERT INTO post_saves (post_id, actor_key, created_at) VALUES (?, ?, ?)",
                    (post_id, actor, now_str)
                )
                active = True
            cnt = conn.execute("SELECT COUNT(*) AS c FROM post_saves WHERE post_id = ?", (post_id,)).fetchone()["c"]
            conn.execute("UPDATE posts SET saves = ? WHERE id = ?", (cnt, post_id))

        elif act == "favorite":
            existing = conn.execute(
                "SELECT id FROM post_favorites WHERE post_id = ? AND actor_key = ?", (post_id, actor)
            ).fetchone()
            if existing:
                conn.execute("DELETE FROM post_favorites WHERE id = ?", (existing["id"],))
                active = False
            else:
                conn.execute(
                    "INSERT INTO post_favorites (post_id, actor_key, created_at) VALUES (?, ?, ?)",
                    (post_id, actor, now_str)
                )
                active = True
            cnt = conn.execute("SELECT COUNT(*) AS c FROM post_favorites WHERE post_id = ?", (post_id,)).fetchone()["c"]
            conn.execute("UPDATE posts SET favorites = ? WHERE id = ?", (cnt, post_id))

        elif act == "share":
            conn.execute("UPDATE posts SET shares = shares + 1 WHERE id = ?", (post_id,))

        else:
            return jsonify({"success": False, "message": "Geçersiz işlem."}), 400

        conn.commit()
        updated = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
        return jsonify({
            "success": True,
            "active": active,
            "likes": updated["likes"],
            "shares": updated["shares"],
            "saves": updated["saves"],
            "favorites": updated["favorites"]
        })


@app.route("/api/posts/<int:post_id>/comments", methods=["POST"])
def api_post_comments(post_id):
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()[:1000]
    if not text:
        return jsonify({"success": False, "message": "Yorum boş olamaz."}), 400
    uname = current_username()
    created_at = datetime.now().strftime("%H:%M")
    with get_db() as conn:
        post = conn.execute("SELECT id FROM posts WHERE id = ?", (post_id,)).fetchone()
        if not post:
            return jsonify({"success": False, "message": "Gönderi bulunamadı."}), 404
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
            name = (data.get("name") or "").strip()[:80]
            creator = (data.get("creator") or "").strip()[:30] or current_username()
            description = (data.get("description") or "").strip()[:240]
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
    session.permanent = True
    joined = set(session.get("joined_groups", []))
    first_time = group_id not in joined
    joined.add(group_id)
    session["joined_groups"] = list(joined)
    if first_time:
        with get_db() as conn:
            grp = conn.execute("SELECT id FROM groups_table WHERE id = ?", (group_id,)).fetchone()
            if not grp:
                return jsonify({"success": False, "message": "Grup bulunamadı."}), 404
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
                try:
                    url = save_uploaded_file(f)
                except ValueError as ve:
                    return jsonify({"success": False, "message": str(ve)}), 400
                mime = (f.mimetype or "").lower()
                ext = os.path.splitext(f.filename or "")[1].lower()
                if mime.startswith("video/") or ext in {".mp4", ".webm", ".mov"}:
                    msg_type = "video"
                elif mime.startswith("audio/") or ext in {".ogg", ".mp3", ".wav", ".m4a"}:
                    msg_type = "audio"
                elif ext == ".gif" or mime == "image/gif":
                    msg_type = "gif"
                else:
                    msg_type = "image"

                raw_reply_id = (request.form.get("reply_to_id") or "").strip()
                reply_to_id = int(raw_reply_id) if raw_reply_id.isdigit() else None
                reply_to_preview = (request.form.get("reply_to_preview") or "").strip()[:120]

                cur = conn.execute("""
                    INSERT INTO messages (group_id, username, content, msg_type, reactions_json, reply_to_id, reply_to_preview, created_at)
                    VALUES (?, ?, ?, ?, '{}', ?, ?, ?)
                """, (group_id, uname, url, msg_type, reply_to_id, reply_to_preview, created_at))
                conn.commit()
                add_notification(f"@{uname} grupta medya paylaştı.")
                return jsonify({"success": True, "id": cur.lastrowid})

            data = request.get_json(silent=True) or {}
            content = (data.get("content") or "").strip()
            msg_type = data.get("msg_type") or "text"
            if msg_type == "text":
                content = content[:2000]
            raw_reply_id = data.get("reply_to_id")
            reply_to_id = int(raw_reply_id) if isinstance(raw_reply_id, (int, str)) and str(raw_reply_id).isdigit() else None
            reply_to_preview = (data.get("reply_to_preview") or "").strip()[:120]

            if not content:
                return jsonify({"success": False, "message": "Mesaj boş olamaz."}), 400
            if msg_type == "audio" and content.startswith("data:audio/"):
                try:
                    content = save_base64_audio(content)
                except ValueError as ve:
                    return jsonify({"success": False, "message": str(ve)}), 400

            cur = conn.execute("""
                INSERT INTO messages (group_id, username, content, msg_type, reactions_json, reply_to_id, reply_to_preview, created_at)
                VALUES (?, ?, ?, ?, '{}', ?, ?, ?)
            """, (group_id, uname, content, msg_type, reply_to_id, reply_to_preview, created_at))
            conn.commit()
            add_notification(f"@{uname} grupta yeni mesaj gönderdi.")
            return jsonify({"success": True, "id": cur.lastrowid})

        grp = conn.execute("SELECT pinned_message FROM groups_table WHERE id = ?", (group_id,)).fetchone()
        pinned_message = grp["pinned_message"] if grp else ""

        total_count = conn.execute(
            "SELECT COUNT(*) AS c FROM messages WHERE group_id = ?", (group_id,)
        ).fetchone()["c"]

        limit = max(1, min(100, int(request.args.get("limit", 30) or 30)))
        before_id_arg = request.args.get("before_id")
        before_id = int(before_id_arg) if before_id_arg and before_id_arg.isdigit() else None

        if before_id is not None:
            desc_rows = conn.execute(
                "SELECT * FROM messages WHERE group_id = ? AND id < ? ORDER BY id DESC LIMIT ?",
                (group_id, before_id, limit + 1)
            ).fetchall()
        else:
            desc_rows = conn.execute(
                "SELECT * FROM messages WHERE group_id = ? ORDER BY id DESC LIMIT ?",
                (group_id, limit + 1)
            ).fetchall()

        has_more = len(desc_rows) > limit
        rows = list(reversed(desc_rows[:limit]))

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
            "messages": msgs,
            "has_more": has_more,
            "total_count": total_count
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
            new_content = (data.get("content") or "").strip()[:2000]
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
    if emoji not in {"❤️", "😂"}:
        return jsonify({"success": False, "message": "Geçersiz tepki emojisi."}), 400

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


@app.route("/api/reports", methods=["POST"])
def api_create_report():
    data = request.get_json(silent=True) or {}
    target_type = (data.get("target_type") or "").strip().lower()
    if target_type not in {"post", "short", "message"}:
        return jsonify({"success": False, "message": "Geçersiz şikayet türü."}), 400

    raw_id = data.get("target_id")
    target_id = int(raw_id) if isinstance(raw_id, (int, str)) and str(raw_id).isdigit() else None
    target_username = (data.get("target_username") or "").strip().lstrip("@")[:30]
    reason = (data.get("reason") or "other").strip()[:40]
    detail = (data.get("detail") or "").strip()[:500]
    reporter = current_actor_key()
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M")

    with get_db() as conn:
        conn.execute("""
            INSERT INTO reports (reporter_key, target_type, target_id, target_username, reason, detail, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (reporter, target_type, target_id, target_username, reason, detail, created_at))
        conn.commit()

    return jsonify({"success": True, "message": "Şikayetiniz alındı."})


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
