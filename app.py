# ==========================================
# EasyShare - Realtime File Sharing Server
# EXE SAFE VERSION (NO EVENTLET)
# ==========================================

import os
import sys
import json
import socket
import io
import base64
import qrcode
import webbrowser
from threading import Timer

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    Response,
)
from werkzeug.utils import secure_filename
from flask_socketio import SocketIO

# ==========================================
# RESOURCE PATH (PYINSTALLER SAFE)
# ==========================================
def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# ==========================================
# GET LOCAL IP (WiFi + Hotspot Compatible)
# ==========================================
def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "127.0.0.1"

LOCAL_IP = get_local_ip()

# ==========================================
# FLASK INIT (EXE SAFE)
# ==========================================
if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)

    app = Flask(
        __name__,
        template_folder=resource_path("templates"),
        static_folder=resource_path("static"),
    )
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    app = Flask(__name__)

# ==========================================
# SOCKETIO (Realtime Engine)
# ==========================================
socketio = SocketIO(
    app,
    cors_allowed_origins="*"
)

# ==========================================
# STORAGE PATHS
# ==========================================
UPLOAD_FOLDER = os.path.join(BASE_DIR, "shared_files")
HISTORY_FILE = os.path.join(BASE_DIR, "history.json")

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

if not os.path.exists(HISTORY_FILE):
    with open(HISTORY_FILE, "w") as f:
        json.dump({}, f)

# ==========================================
# HISTORY FUNCTIONS
# ==========================================
def load_history():
    try:
        with open(HISTORY_FILE, "r") as f:
            return json.load(f)
    except:
        return {}

def save_history(data):
    with open(HISTORY_FILE, "w") as f:
        json.dump(data, f)

# ==========================================
# HOME PAGE
# ==========================================
@app.route("/")
def index():

    files = os.listdir(UPLOAD_FOLDER)
    history = load_history()

    display_files = [
        {"name": f, "source": history.get(f, "Computer")}
        for f in files
    ]

    phone_url = f"http://{LOCAL_IP}:5000"

    qr = qrcode.make(phone_url)
    buffer = io.BytesIO()
    qr.save(buffer, format="PNG")

    qr_base64 = base64.b64encode(buffer.getvalue()).decode()

    return render_template(
        "index.html",
        files=display_files,
        local_ip=LOCAL_IP,
        qr_code=qr_base64,
    )

# ==========================================
# UPLOAD FILE
# ==========================================
@app.route("/upload", methods=["POST"])
def upload():

    file = request.files.get("file")
    if not file:
        return redirect("/")

    filename = secure_filename(file.filename)
    file.save(os.path.join(UPLOAD_FOLDER, filename))

    ua = request.headers.get("User-Agent", "").lower()
    device = "Phone" if "mobi" in ua or "android" in ua else "Computer"

    history = load_history()
    history[filename] = device
    save_history(history)

    # realtime refresh
    socketio.emit("files_updated")

    return redirect("/")

# ==========================================
# FAST STREAM DOWNLOAD
# ==========================================
@app.route("/download/<filename>")
def download(filename):

    path = os.path.join(UPLOAD_FOLDER, filename)

    def generate():
        with open(path, "rb") as f:
            while True:
                chunk = f.read(1024 * 1024)  # 1MB chunks
                if not chunk:
                    break
                yield chunk

    return Response(
        generate(),
        headers={
            "Content-Disposition": f"attachment; filename={filename}",
            "Content-Type": "application/octet-stream",
        },
    )

# ==========================================
# DELETE FILE
# ==========================================
@app.route("/delete/<filename>", methods=["POST"])
def delete(filename):

    path = os.path.join(UPLOAD_FOLDER, filename)

    if os.path.exists(path):
        os.remove(path)

    history = load_history()
    history.pop(filename, None)
    save_history(history)

    socketio.emit("files_updated")

    return redirect("/")

# ==========================================
# AUTO OPEN BROWSER (LIKE REAL APP)
# ==========================================
def open_browser():
    webbrowser.open(f"http://localhost:5000")

# ==========================================
# RUN SERVER
# ==========================================
if __name__ == "__main__":

    print("\n" + "=" * 55)
    print("🚀 EasyShare - Realtime File Transfer")
    print("=" * 55)
    print(f"💻 PC     : http://localhost:5000")
    print(f"📱 PHONE  : http://{LOCAL_IP}:5000")
    print("✔ WiFi / Hotspot Supported")
    print("=" * 55 + "\n")

    # open browser automatically
    Timer(1.5, open_browser).start()

    socketio.run(
        app,
        host="0.0.0.0",
        port=5000,
        debug=False,
        use_reloader=False,
    )