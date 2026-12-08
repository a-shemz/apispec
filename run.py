"""Entry point: start Flask server and open browser."""

import threading
import time
import webbrowser

from app import create_app

HOST = "127.0.0.1"
PORT = 5000
URL = f"http://{HOST}:{PORT}"


def open_browser():
    time.sleep(1.2)
    webbrowser.open(URL)


if __name__ == "__main__":
    app = create_app()
    threading.Thread(target=open_browser, daemon=True).start()
    print(f"Propolis MS Search Tool running at {URL}")
    print("Press Ctrl+C to stop.")
    app.run(host=HOST, port=PORT, debug=False, use_reloader=False)
