"""Jalankan ZIP atau folder hasil ekstraksi dengan Python dari .venv."""
import argparse
import os
import sys
import threading
import time
import webbrowser
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description="CampusCare dengan IndoBERT lokal")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    home = Path(sys.argv[0]).resolve().parent
    for folder in (Path.cwd(), home, home.parent):
        if (folder / "Models/indobert_intent_model").is_dir() and (folder / "Datasets").is_dir():
            os.environ["CAMPUSCARE_ROOT"] = str(folder)
            break
    else:
        sys.exit("Folder model belum ditemukan. Jalankan dari folder LagiBeengung yang berisi Models dan Datasets.")

    import uvicorn
    from backend.main import app
    url = "http://127.0.0.1:" + str(args.port) + "/"
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=args.port, workers=1))

    def on_ready():
        while not server.started:
            time.sleep(0.2)
        print("CampusCare siap. Buka", url, flush=True)
        if not args.no_browser:
            webbrowser.open(url)

    threading.Thread(target=on_ready, daemon=True).start()
    server.run()
    if not server.started:
        sys.exit(1)

if __name__ == "__main__":
    main()
