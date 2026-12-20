"""Serves the demo page and narrates uploaded videos. Run: python ui/server.py, then open http://127.0.0.1:8000

Uploads use the Gemini and Gradium keys in .env and cost credits, so this only listens on this computer.
"""
import hashlib, json, os, re, subprocess, sys, threading, webbrowser
from pathlib import Path
from flask import Flask, abort, jsonify, request, send_from_directory

UI = Path(__file__).resolve().parent
JOBS = UI / "jobs"
PORT = 8000
HOSTS = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}
TIME_LIMIT = 15 * 60

app = Flask(__name__, static_folder=None)
app.config["MAX_CONTENT_LENGTH"] = 300 * 1024 * 1024
busy = threading.Lock()                       # one video at a time
current = {"id": None}


@app.before_request
def only_this_page():                         # another website must not be able to spend the credits
    if request.host not in HOSTS:
        abort(403)
    origin = request.headers.get("Origin")
    if request.method == "POST" and origin not in {f"http://{h}" for h in HOSTS}:
        abort(403)


@app.errorhandler(413)
def too_big(_):
    return jsonify(error="This file is over 300 MB. Cut out the part with the graph and upload that."), 413


def status(job):
    try:
        s = json.loads((JOBS / job / "status.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"id": job, "state": "failed", "error": "This upload couldn’t be found. Please upload it again."}
    if s["state"] == "running" and current["id"] != job:      # the server was stopped in the middle
        s = {"state": "failed", "error": "This upload was interrupted. Upload it again to continue."}
    if s["state"] == "done":
        s["clip"] = json.loads((JOBS / job / "clip.json").read_text(encoding="utf-8"))
    return {"id": job, **s}


def work(job):
    folder, error = JOBS / job, None
    try:
        with open(folder / "log.txt", "w", encoding="utf-8") as out:
            subprocess.run([sys.executable, str(UI / "narrate.py"), str(folder)], stdout=out, stderr=subprocess.STDOUT,
                           timeout=TIME_LIMIT, env={**os.environ, "PYTHONUTF8": "1"})
        if json.loads((folder / "status.json").read_text(encoding="utf-8"))["state"] == "running":
            error = "The narration stopped unexpectedly. The details are in log.txt in this upload’s folder."
    except subprocess.TimeoutExpired:
        error = "This took too long and was stopped. Try a shorter video."
    finally:
        if error:
            (folder / "status.json").write_text(json.dumps({"state": "failed", "error": error}), encoding="utf-8")
        current["id"] = None
        busy.release()


@app.post("/api/jobs")
def upload():
    f = request.files.get("video")
    if not f or not f.filename:
        return jsonify(error="Choose a video first."), 400
    if not busy.acquire(blocking=False):
        return jsonify(error="Another video is being narrated. Wait for it to finish."), 409
    started = False
    try:
        JOBS.mkdir(exist_ok=True)
        tmp = JOBS / "incoming"
        f.save(tmp)
        with open(tmp, "rb") as fh:
            h = hashlib.sha256()
            while chunk := fh.read(1 << 20):
                h.update(chunk)
        job = h.hexdigest()[:16]              # same file, same folder: finished parts are never paid for twice
        folder = JOBS / job
        folder.mkdir(exist_ok=True)
        tmp.replace(folder / "upload")
        if (folder / "clip.json").exists() and status(job)["state"] == "done":
            return jsonify(status(job))
        title = re.sub(r"\s+", " ", Path(f.filename).stem).strip()[:60] or "Your video"
        (folder / "title.txt").write_text(title, encoding="utf-8")
        (folder / "status.json").write_text('{"state": "running", "step": 0}', encoding="utf-8")
        current["id"] = job
        threading.Thread(target=work, args=(job,), daemon=True).start()
        started = True
        return jsonify(status(job))
    finally:
        if not started:
            busy.release()


@app.get("/api/jobs")
def latest():                                 # lets a reloaded page pick up where it was
    done = sorted(JOBS.glob("*/status.json"), key=lambda p: p.stat().st_mtime) if JOBS.exists() else []
    job = current["id"] or (done[-1].parent.name if done else None)
    return jsonify(status(job) if job else {"id": None})


@app.get("/api/jobs/<job>")
def one(job):
    if not re.fullmatch(r"[0-9a-f]{16}", job):
        abort(404)
    return jsonify(status(job))


@app.get("/jobs/<job>/<name>")
def result(job, name):
    if not re.fullmatch(r"[0-9a-f]{16}", job) or name not in ("narrated.mp4", "sheet.jpg"):
        abort(404)
    return send_from_directory(JOBS / job, name, conditional=True)


@app.get("/")
def page():
    return send_from_directory(UI, "index.html", max_age=0)


@app.get("/media/<path:name>")
def media(name):
    return send_from_directory(UI / "media", name, conditional=True)


if __name__ == "__main__":
    print(f"Open http://127.0.0.1:{PORT}  (Ctrl+C to stop)")
    if "--no-browser" not in sys.argv:
        threading.Timer(1, webbrowser.open, [f"http://127.0.0.1:{PORT}"]).start()
    app.run("127.0.0.1", PORT, threaded=True)
