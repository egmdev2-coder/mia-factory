"""Optional Chromium integration test with dummy data. No network services needed."""
import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def main():
    chrome = os.environ.get("CHROME") or shutil.which("google-chrome")
    if not chrome:
        raise SystemExit("Set CHROME to the browser binary")
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["MIA_HOME"] = tmp
        from mia import config, factory, web

        config.init("mia", "minimal")
        config.register(config.read(), "example/app", "tester", ["qa"])
        db = factory.database()
        data = {"issues": [{"n": 9, "role": "qa", "state": "ready", "title": "Browser fixture <em>test</em>"}],
                "pulls": [23], "runs": [{"name": "CI checks", "sha": "abc123", "id": 29, "status": "failure"}]}
        db.execute("INSERT INTO snapshots VALUES(?,?,?,NULL)", ("example/app", int(time.time()), json.dumps(data)))
        db.commit()
        db.close()
        with web.server(0) as srv:
            thread = threading.Thread(target=srv.serve_forever, daemon=True)
            thread.start()
            try:
                for width in (390, 1280):
                    result = subprocess.run(
                        [chrome, "--headless", "--disable-background-networking", "--no-first-run",
                         f"--user-data-dir={tmp}/chrome-{width}", f"--window-size={width},950",
                         "--virtual-time-budget=1200", "--dump-dom", f"http://127.0.0.1:{srv.server_port}/"],
                        capture_output=True, timeout=30, check=True, text=True)
                    if "Browser fixture &lt;em&gt;test&lt;/em&gt;" not in result.stdout or "CI checks · abc123" not in result.stdout:
                        raise SystemExit("Dashboard did not render the expected text")
                    print("DOM OK", width)
            finally:
                srv.shutdown()
                thread.join()


if __name__ == "__main__":
    main()
