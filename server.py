import sys
import os
import re
import json
import queue
import threading
from flask import Flask, Response, request, jsonify, render_template
from concurrent.futures import ThreadPoolExecutor

import spotipy
from spotipy.oauth2 import SpotifyOAuth
from spotipy.cache_handler import CacheFileHandler
import yt_dlp

CLIENT_ID = ""
CLIENT_SECRET = ""
REDIRECT_URI = "http://127.0.0.1:9900/"
CACHE_PATH = os.path.join(os.path.expanduser("~"), ".ripify_cache")
CONFIG_PATH = os.path.join(os.path.expanduser("~"), ".ripify_config.json")

progress_clients = []
progress_lock = threading.Lock()
cancel_event = threading.Event()

def load_config():
    try:
        with open(CONFIG_PATH, "r") as f:
            return json.load(f)
    except:
        return {}

def save_config(data):
    try:
        cfg = load_config()
        cfg.update(data)
        with open(CONFIG_PATH, "w") as f:
            json.dump(cfg, f)
    except:
        pass

def get_sp():
    cfg = load_config()
    client_id = cfg.get("client_id", "")
    client_secret = cfg.get("client_secret", "")
    return spotipy.Spotify(auth_manager=SpotifyOAuth(
        client_id=client_id,
        client_secret=client_secret,
        redirect_uri=REDIRECT_URI,
        scope="playlist-read-private playlist-read-collaborative",
        cache_handler=CacheFileHandler(cache_path=CACHE_PATH),
        open_browser=True
    ))

def extract_playlist_id(url):
    match = re.search(r"playlist/([a-zA-Z0-9]+)", url)
    return match.group(1) if match else None

def get_existing_files(output_dir):
    if not os.path.exists(output_dir):
        return set()
    files = set()
    for f in os.listdir(output_dir):
        if f.endswith(".mp3"):
            files.add(os.path.splitext(f)[0].lower())
    return files

def track_exists(track, output_dir):
    existing = get_existing_files(output_dir)
    name = f"{track['artist']} - {track['title']}".lower()
    title_only = track['title'].lower()
    for f in existing:
        if name in f or title_only in f:
            return True
    return False

def get_playlist_info(playlist_id):
    sp = get_sp()
    pl = sp.playlist(playlist_id, fields="name,images")
    tracks = []
    results = sp.playlist_items(playlist_id)
    while results:
        for item in results["items"]:
            t = item.get("item") or item.get("track")
            if t and t.get("type") == "track":
                tracks.append({
                    "title": t["name"],
                    "artist": t["artists"][0]["name"],
                    "duration_ms": t.get("duration_ms", 0)
                })
        results = sp.next(results) if results.get("next") else None
    return pl.get("name", ""), tracks

def create_app():
    app = Flask(__name__)

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.route("/check-credentials")
    def check_credentials():
        cfg = load_config()
        has = bool(cfg.get("client_id") and cfg.get("client_secret"))
        return jsonify({"ok": has})

    @app.route("/save-credentials", methods=["POST"])
    def save_credentials():
        data = request.json
        save_config({"client_id": data.get("client_id",""), "client_secret": data.get("client_secret","")})
        return jsonify({"ok": True})

    @app.route("/fetch-playlist", methods=["POST"])
    def fetch_playlist():
        data = request.json
        url = data.get("url", "").strip()
        output_dir = data.get("output_dir") or os.path.expanduser("~/Music")
        if not url:
            return jsonify({"error": "URL boş"}), 400

        playlist_id = extract_playlist_id(url)
        if not playlist_id:
            return jsonify({"error": "Geçersiz Spotify URL"}), 400

        try:
            name, tracks = get_playlist_info(playlist_id)
            if not tracks:
                return jsonify({"error": "Playlist boş veya erişilemiyor"}), 404
            for t in tracks:
                t["exists"] = track_exists(t, output_dir)
            return jsonify({"tracks": tracks, "count": len(tracks), "playlist_name": name})
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/check-existing", methods=["POST"])
    def check_existing():
        data = request.json
        tracks = data.get("tracks", [])
        output_dir = data.get("output_dir") or os.path.expanduser("~/Music")
        result = [track_exists(t, output_dir) for t in tracks]
        return jsonify({"exists": result})

    @app.route("/download", methods=["POST"])
    def download():
        data = request.json
        output_dir = data.get("output_dir") or os.path.expanduser("~/Music")
        bitrate = data.get("bitrate", "320")
        tracks = data.get("tracks", [])
        workers = int(data.get("workers", 5))

        if not tracks:
            return jsonify({"error": "Şarkı listesi boş"}), 400

        os.makedirs(output_dir, exist_ok=True)
        cancel_event.clear()

        thread = threading.Thread(
            target=run_download,
            args=(tracks, output_dir, bitrate, workers),
            daemon=True
        )
        thread.start()

        return jsonify({"status": "started"})

    @app.route("/cancel", methods=["POST"])
    def cancel():
        cancel_event.set()
        return jsonify({"ok": True})

    @app.route("/progress")
    def progress():
        def event_stream():
            q = queue.Queue()
            with progress_lock:
                progress_clients.append(q)
            try:
                while True:
                    try:
                        msg = q.get(timeout=30)
                        yield f"data: {json.dumps(msg)}\n\n"
                        if msg.get("type") in ("done", "cancelled"):
                            break
                    except queue.Empty:
                        yield "data: {\"type\":\"ping\"}\n\n"
            finally:
                with progress_lock:
                    if q in progress_clients:
                        progress_clients.remove(q)

        return Response(event_stream(), mimetype="text/event-stream",
                        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    @app.route("/load-config")
    def load_config_route():
        return jsonify(load_config())

    @app.route("/save-config", methods=["POST"])
    def save_config_route():
        save_config(request.json)
        return jsonify({"ok": True})

    @app.route("/select-folder", methods=["POST"])
    def select_folder():
        try:
            import webview
            windows = webview.windows
            if windows:
                result = windows[0].create_file_dialog(webview.FOLDER_DIALOG)
                if result:
                    return jsonify({"path": result[0]})
            return jsonify({"path": None})
        except Exception as e:
            return jsonify({"path": None, "error": str(e)})

    return app

def get_ffmpeg_path():
    if getattr(sys, 'frozen', False):
        base = os.path.dirname(sys.executable)
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    ffmpeg = os.path.join(base, 'ffmpeg.exe')
    if os.path.exists(ffmpeg):
        return ffmpeg
    return 'ffmpeg'

def broadcast(msg):
    with progress_lock:
        for q in progress_clients:
            q.put(msg)


def download_track(track, output_dir, bitrate):
    query = f"{track['artist']} - {track['title']} audio"
    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": os.path.join(output_dir, "%(title)s.%(ext)s"),
        "quiet": True,
        "no_warnings": True,
        "ffmpeg_location": get_ffmpeg_path(),
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
            },
            {
                "key": "FFmpegThumbnailsConvertor",
                "format": "jpg",
            },
            {
                "key": "EmbedThumbnail",
            },
        ],
        "postprocessor_args": {
            "FFmpegExtractAudio": ["-acodec", "libmp3lame", "-ar", "44100", "-ac", "2", "-b:a", f"{bitrate}k"],
        },
        "writethumbnail": True,
        "default_search": "ytsearch1",
        "noplaylist": True,
        "http_headers": {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        },
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([query])


def run_download(tracks, output_dir, bitrate, workers):
    total = len(tracks)
    broadcast({"type": "total", "count": total})

    downloaded = 0
    skipped = 0
    errors = 0

    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {}
        for track in tracks:
            if cancel_event.is_set():
                break
            f = executor.submit(download_track, track, output_dir, bitrate)
            futures[f] = track

        for future in list(futures.keys()):
            if cancel_event.is_set():
                future.cancel()
                continue
            track = futures[future]
            name = f"{track['artist']} - {track['title']}"
            try:
                future.result()
                downloaded += 1
                broadcast({"type": "track", "name": name, "downloaded": downloaded + skipped, "total": total})
            except Exception as e:
                errors += 1
                broadcast({"type": "error_line", "message": f"{name}: {str(e)}"})

    if cancel_event.is_set():
        broadcast({"type": "cancelled", "downloaded": downloaded, "total": total})
    else:
        broadcast({"type": "done", "downloaded": downloaded, "total": total, "errors": errors})
    for f in os.listdir(output_dir):
        if f.endswith((".webp", ".jpg", ".png")):
            try:
                os.remove(os.path.join(output_dir, f))
            except:
                pass
