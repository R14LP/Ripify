import webview
import threading
import signal
import os

def on_closed():
    os.kill(os.getpid(), signal.SIGTERM)

if __name__ == "__main__":
    from server import create_app

    flask_app = create_app()

    def start_server():
        flask_app.run(host="127.0.0.1", port=5050, debug=False, use_reloader=False)

    server_thread = threading.Thread(target=start_server, daemon=True)
    server_thread.start()

    window = webview.create_window(
        "Ripify",
        "http://127.0.0.1:5050",
        width=900,
        height=660,
        resizable=True,
        frameless=False,
    )
    window.events.closed += on_closed
    webview.start()
