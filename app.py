
import os
import re
import uuid
import logging
import time

from functools import wraps

from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    session,
    redirect,
    url_for
)

from dotenv import load_dotenv

from werkzeug.utils import secure_filename

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from authlib.integrations.flask_client import OAuth

from pdf_processor import extract_text
from rag_pipeline import ask_flowmind
from chunking import split_text
from vector_store import store_pdf_chunks
from database import get_db_connection


# ==========================================================
# 1. ENVIRONMENT CONFIGURATION
# ==========================================================

load_dotenv()

app = Flask(__name__)

app.secret_key = os.getenv("FLASK_SECRET_KEY")

if not app.secret_key:
    raise RuntimeError(
        "FLASK_SECRET_KEY is missing in your .env file."
    )

app.config["SESSION_COOKIE_HTTPONLY"] = True

app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

app.config["SESSION_COOKIE_SECURE"] = (
    os.getenv("FLASK_ENV") == "production"
)

app.config["PERMANENT_SESSION_LIFETIME"] = 60 * 60 * 24 * 7

app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

UPLOAD_FOLDER = os.path.join(
    app.root_path,
    "uploads"
)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# ==========================================================
# 2. LOGGING
# ==========================================================

logging.basicConfig(level=logging.INFO)

app.logger.setLevel(logging.INFO)


# ==========================================================
# 3. GOOGLE OAUTH
# ==========================================================

oauth = OAuth(app)

GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")

GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")

google_configured = bool(
    GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET
)

if google_configured:

    oauth.register(
        name="google",

        client_id=GOOGLE_CLIENT_ID,

        client_secret=GOOGLE_CLIENT_SECRET,

        server_metadata_url=(
            "https://accounts.google.com/"
            ".well-known/openid-configuration"
        ),

        client_kwargs={
            "scope": "openid email profile"
        }
    )


# ==========================================================
# 4. DATABASE CONNECTION HELPER
# ==========================================================

def close_connection(connection):

    if connection:

        connection.close()


# ==========================================================
# 5. LOGIN REQUIRED
# ==========================================================

def login_required(route):

    @wraps(route)
    def wrapper(*args, **kwargs):

        if "user_id" not in session:

            return jsonify({

                "success": False,

                "error": "Please login first."

            }), 401

        return route(*args, **kwargs)

    return wrapper


# ==========================================================
# 6. HOME PAGE
# ==========================================================

@app.route("/")
def home():

    return render_template("index.html")


# ==========================================================
# 7. SIGNUP API
# ==========================================================

@app.route("/api/signup", methods=["POST"])
def signup():

    data = request.get_json(silent=True) or {}

    name = str(data.get("name") or "").strip()

    email = str(data.get("email") or "").strip().lower()

    password = data.get("password") or ""

    if not isinstance(password, str):

        return jsonify({
            "success": False,
            "error": "Invalid password."
        }), 400

    if not name or not email or not password:

        return jsonify({

            "success": False,

            "error": "All fields are required."

        }), 400

    if len(name) > 100:

        return jsonify({

            "success": False,

            "error": "Name is too long."

        }), 400

    if not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+",
        email
    ):

        return jsonify({

            "success": False,

            "error": "Enter a valid email address."

        }), 400

    if len(password) < 8:

        return jsonify({

            "success": False,

            "error": "Password must contain at least 8 characters."

        }), 400

    password_hash = generate_password_hash(password)

    connection = None

    try:

        connection = get_db_connection()

        with connection.cursor() as cursor:

            cursor.execute(
                """
                INSERT INTO users
                (name, email, password_hash)
                VALUES (%s, %s, %s)
                """,
                (
                    name,
                    email,
                    password_hash
                )
            )

        connection.commit()

        return jsonify({

            "success": True,

            "message": "Account created successfully! Please login."

        }), 201

    except Exception as error:

        if connection:

            connection.rollback()

        if getattr(error, "args", [None])[0] == 1062:

            return jsonify({

                "success": False,

                "error": "This email is already registered."

            }), 409

        app.logger.exception("Signup failed")

        return jsonify({

            "success": False,

            "error": "Registration failed. Please try again."

        }), 500

    finally:

        close_connection(connection)


# ==========================================================
# 8. LOGIN API
# ==========================================================

@app.route("/api/login", methods=["POST"])
def login():

    data = request.get_json(silent=True) or {}

    email = str(data.get("email") or "").strip().lower()

    password = data.get("password") or ""

    if not isinstance(password, str):
        password = ""

    if not email or not password:

        return jsonify({

            "success": False,

            "error": "Email and password are required."

        }), 400

    connection = None

    try:

        connection = get_db_connection()

        with connection.cursor() as cursor:

            cursor.execute(
                """
                SELECT id, name, email, password_hash
                FROM users
                WHERE email = %s
                """,
                (email,)
            )

            user = cursor.fetchone()

        if (
            user
            and user.get("password_hash")
            and check_password_hash(
                user["password_hash"],
                password
            )
        ):

            session.clear()

            session["user_id"] = user["id"]

            session["user_name"] = user["name"]

            session["user_email"] = user["email"]

            session.permanent = True

            return jsonify({

                "success": True,

                "message": "Login successful!",

                "user": {

                    "id": user["id"],

                    "name": user["name"],

                    "email": user["email"]

                }

            })

        return jsonify({

            "success": False,

            "error": "Invalid email or password."

        }), 401

    except Exception:

        app.logger.exception("Login failed")

        return jsonify({

            "success": False,

            "error": "Unable to login. Please try again."

        }), 500

    finally:

        close_connection(connection)


# ==========================================================
# 9. GOOGLE LOGIN
# ==========================================================

@app.route("/auth/google")
def google_login():

    if not google_configured:

        return "Google OAuth is not configured.", 503

    redirect_uri = url_for(
        "google_callback",
        _external=True
    )

    return oauth.google.authorize_redirect(
        redirect_uri
    )


# ==========================================================
# 10. GOOGLE CALLBACK
# ==========================================================

@app.route("/auth/google/callback")
def google_callback():

    if not google_configured:

        return "Google OAuth is not configured.", 503

    connection = None

    try:

        token = oauth.google.authorize_access_token()

        google_user = token.get("userinfo")

        if not google_user:

            google_user = oauth.google.userinfo()

        google_id = google_user.get("sub")

        email = str(
            google_user.get("email") or ""
        ).strip().lower()

        name = str(
            google_user.get("name") or ""
        ).strip()

        if (
            not google_id
            or not email
            or not google_user.get("email_verified")
        ):

            return "Google account verification failed.", 400

        connection = get_db_connection()

        with connection.cursor() as cursor:

            cursor.execute(
                """
                SELECT id, name, email, google_id
                FROM users
                WHERE google_id = %s OR email = %s
                LIMIT 1
                """,
                (google_id, email)
            )

            user = cursor.fetchone()

            if user:

                if (
                    user.get("google_id")
                    and user["google_id"] != google_id
                ):

                    connection.rollback()

                    return (
                        "This email is linked to another Google account.",
                        409
                    )

                cursor.execute(
                    """
                    UPDATE users
                    SET google_id = %s
                    WHERE id = %s
                    """,
                    (
                        google_id,
                        user["id"]
                    )
                )

                user_id = user["id"]

                user_name = user["name"]

                user_email = user["email"]

            else:

                user_name = name or email.split("@")[0]

                cursor.execute(
                    """
                    INSERT INTO users
                    (name, email, password_hash, google_id)
                    VALUES (%s, %s, NULL, %s)
                    """,
                    (
                        user_name,
                        email,
                        google_id
                    )
                )

                user_id = cursor.lastrowid

                user_email = email

        connection.commit()

        session.clear()

        session["user_id"] = user_id

        session["user_name"] = user_name

        session["user_email"] = user_email

        session.permanent = True

        return redirect(url_for("home"))

    except Exception:

        if connection:

            connection.rollback()

        app.logger.exception("Google authentication failed")

        return "Google login failed. Please try again.", 500

    finally:

        close_connection(connection)


# ==========================================================
# 11. CURRENT USER
# ==========================================================

@app.route("/api/me", methods=["GET"])
def current_user():

    if "user_id" not in session:

        return jsonify({

            "success": True,

            "logged_in": False,

            "user": None

        })

    return jsonify({

        "success": True,

        "logged_in": True,

        "user": {

            "id": session["user_id"],

            "name": session.get("user_name"),

            "email": session.get("user_email")

        }

    })


# ==========================================================
# 12. LOGOUT
# ==========================================================

@app.route("/api/logout", methods=["POST"])
def logout():

    session.clear()

    return jsonify({

        "success": True,

        "message": "Logged out successfully."

    })


# ==========================================================
# 13. AI CHAT API
# ==========================================================

@app.route("/api/chat", methods=["POST"])
@login_required
def chat():

    try:

        data = request.get_json(silent=True) or {}

        message = data.get("message", "")

        if not isinstance(message, str):

            return jsonify({

                "success": False,

                "error": "Invalid message."

            }), 400

        message = message.strip()

        if not message:

            return jsonify({

                "success": False,

                "error": "Please enter a message."

            }), 400

        answer = ask_flowmind(message)

        return jsonify({

            "success": True,

            "answer": str(answer)

        })

    except Exception:

        app.logger.exception("AI chat failed")

        return jsonify({

            "success": False,

            "error": "Unable to generate an answer."

        }), 500


# ==========================================================
# 14. PDF UPLOAD API - WITH TIMING LOGS
# ==========================================================

@app.route("/api/upload", methods=["POST"])
@login_required
def upload():

    file_path = None
    text_path = None

    upload_start = time.perf_counter()

    try:

        app.logger.info("UPLOAD: Started")

        file = request.files.get("file")

        if not file or not file.filename:

            return jsonify({

                "success": False,

                "error": "Please select a PDF file."

            }), 400

        filename = secure_filename(file.filename)

        if not filename or not filename.lower().endswith(".pdf"):

            return jsonify({

                "success": False,

                "error": "Only PDF files are allowed."

            }), 400

        unique_name = f"{uuid.uuid4().hex}_{filename}"

        file_path = os.path.join(
            UPLOAD_FOLDER,
            unique_name
        )

        # Stage 1: Save PDF

        stage_start = time.perf_counter()

        file.save(file_path)

        app.logger.info(
            "UPLOAD: File save took %.2f seconds",
            time.perf_counter() - stage_start
        )

        # Stage 2: Extract PDF text

        stage_start = time.perf_counter()

        extracted_text = extract_text(file_path)

        app.logger.info(
            "UPLOAD: PDF extraction took %.2f seconds",
            time.perf_counter() - stage_start
        )

        if not extracted_text or not extracted_text.strip():

            raise ValueError(
                "No readable text found in the PDF."
            )

        # Stage 3: Split text into chunks

        stage_start = time.perf_counter()

        chunks = split_text(extracted_text)

        app.logger.info(
            "UPLOAD: Chunking took %.2f seconds; chunks=%d",
            time.perf_counter() - stage_start,
            len(chunks)
        )

        if not chunks:

            raise ValueError(
                "Unable to create document chunks."
            )

        # Stage 4: Generate embeddings and store in ChromaDB

        stage_start = time.perf_counter()

        store_pdf_chunks(
            chunks,
            unique_name
        )

        app.logger.info(
            "UPLOAD: ChromaDB indexing took %.2f seconds",
            time.perf_counter() - stage_start
        )

        # Stage 5: Save extracted text

        stage_start = time.perf_counter()

        text_path = file_path + ".txt"

        with open(
            text_path,
            "w",
            encoding="utf-8"
        ) as text_file:

            text_file.write(extracted_text)

        app.logger.info(
            "UPLOAD: Text save took %.2f seconds",
            time.perf_counter() - stage_start
        )

        # Total upload time

        app.logger.info(
            "UPLOAD: Total time %.2f seconds",
            time.perf_counter() - upload_start
        )

        return jsonify({

            "success": True,

            "message": "PDF uploaded and indexed successfully!",

            "filename": unique_name,

            "characters": len(extracted_text),

            "chunks": len(chunks),

            "indexed": True

        })

    except Exception:

        app.logger.exception("PDF upload failed")

        # Remove failed upload files

        for path in (file_path, text_path):

            if path and os.path.exists(path):

                try:

                    os.remove(path)

                except OSError:

                    app.logger.exception(
                        "Could not remove failed upload file."
                    )

        return jsonify({

            "success": False,

            "error": "PDF processing failed. Please try again."

        }), 500


# ==========================================================
# 15. DOCUMENT LIST API
# ==========================================================

@app.route("/api/documents", methods=["GET"])
@login_required
def documents():

    try:

        files = [

            filename

            for filename in os.listdir(UPLOAD_FOLDER)

            if filename.lower().endswith(".pdf")

        ]

        files.sort(key=str.lower)

        return jsonify({

            "success": True,

            "documents": files

        })

    except Exception:

        app.logger.exception("Document listing failed")

        return jsonify({

            "success": False,

            "error": "Unable to load documents."

        }), 500


# ==========================================================
# 16. FILE SIZE ERROR
# ==========================================================

@app.errorhandler(413)
def file_too_large(error):

    return jsonify({

        "success": False,

        "error": "PDF file exceeds the 10 MB limit."

    }), 413


# ==========================================================
# 17. GENERAL SERVER ERROR
# ==========================================================

@app.errorhandler(500)
def internal_server_error(error):

    app.logger.exception("Internal server error")

    return jsonify({

        "success": False,

        "error": "Internal server error."

    }), 500


# ==========================================================
# 18. RUN APPLICATION
# ==========================================================

if __name__ == "__main__":

    app.run(

        host="127.0.0.1",

        port=5000,

        debug=os.getenv("FLASK_DEBUG") == "1"

    )
