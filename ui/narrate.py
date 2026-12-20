"""Runs the notebook's cells (copied to pipeline.ipynb) on one uploaded video. Started by server.py: python narrate.py <job folder>

The folder holds the upload as "upload". Progress goes to status.json, the finished clip to clip.json.
"""
import json, math, os, re, shutil, subprocess, sys, traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NOTEBOOK = Path(__file__).with_name("pipeline.ipynb")     # the notebook cells an upload needs, without outputs
DESIGNED = ROOT / "cache" / "designed_voices.json"
MAX_SECONDS = 90          # only the start of a longer video is used: every second costs credits

# (step shown on the page, cells it runs)
STEPS = [("Getting the video ready", ["4"]),
         ("Listening to the teacher", ["4b", "5", "6", "7"]),
         ("Finding the graphs", ["8"]),
         ("Reading the graphs", ["10", "11", "12"]),
         ("Recording the narration", ["13", "14", "15", "17", "17a"]),
         ("Checking the narration", [])]

# Fixes to the notebook's video export. They do nothing once the notebook itself has them.
FIXES = [('"-pix_fmt", "yuv420p",', '"-vf", "scale=out_range=tv,format=yuv420p", "-color_range", "tv",'),    # lecture looked grey next to the frozen graph
         ('["-shortest", seg]', '["-t", f"{CHIME_S + wav_seconds(wav):.3f}", seg]'),                        # frozen video ran past its audio
         ('"-c", "copy", "-c:s", "mov_text",', '"-c", "copy", "-movie_timescale", "1000", "-c:s", "mov_text",')]   # chapter times were wrong with 3 or more


class Problem(Exception):
    """A message the person who uploaded the video can act on."""


def save(name, data):
    tmp = Path(name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    tmp.replace(name)     # the server never reads a half-written file


def load_cells():
    cells = {}
    for c in json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"]:
        src = "".join(c["source"])
        m = re.match(r"# CELL (\w+) —", src)
        if c["cell_type"] == "code" and m:
            cells[m.group(1)] = src
    return cells


def prepare(ffmpeg):
    info = subprocess.run([ffmpeg, "-hide_banner", "-i", "upload"], capture_output=True, text=True, errors="replace").stderr
    if "Video:" not in info:
        raise Problem("This file isn’t a video we can read. Try an MP4.")
    if "Audio:" not in info:
        raise Problem("This video has no sound. The narrator needs to hear the teacher’s pauses.")
    r = subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-i", "upload", "-t", str(MAX_SECONDS), "-map", "0:v:0", "-map", "0:a:0",
                        "-vf", "scale=w='min(1280,iw)':h='min(720,ih)':force_original_aspect_ratio=decrease:force_divisible_by=2:out_range=tv,setsar=1",
                        "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-threads", "2", "-pix_fmt", "yuv420p", "-c:a", "aac", "clip_upload.mp4"],
                       capture_output=True, text=True, errors="replace")
    if r.returncode:
        raise Problem("The video couldn’t be converted. Try saving it as an MP4 first.")


def sentences(text, words, length):
    """[[start, sentence], ...]: starts from speech-to-text if the sentences line up, else shared out by length."""
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    starts = [0.0] + [words[i + 1][0] for i in range(len(words) - 1) if re.search(r"[.!?]$", words[i][1])]
    if len(starts) != len(parts):
        total, n, starts = sum(map(len, parts)), 0, []
        for p in parts:
            starts.append(length * n / total)
            n += len(p)
    return [[round(s, 2), p] for s, p in zip(starts, parts)]


def thumbnails(cv2, np, path, length, step):
    sheet, cap = np.zeros((560, 1600, 3), np.uint8), cv2.VideoCapture(path)
    for k in range(min(40, math.ceil(length / step))):
        cap.set(cv2.CAP_PROP_POS_MSEC, min(k * step + 0.5, length - 0.3) * 1000)
        ok, f = cap.read()
        if not ok:
            break
        s = min(200 / f.shape[1], 112 / f.shape[0])
        f = cv2.resize(f, (int(f.shape[1] * s), int(f.shape[0] * s)))
        y, x = k // 8 * 112 + (112 - f.shape[0]) // 2, k % 8 * 200 + (200 - f.shape[1]) // 2
        sheet[y:y + f.shape[0], x:x + f.shape[1]] = f
    cv2.imwrite("sheet.jpg", sheet, [cv2.IMWRITE_JPEG_QUALITY, 80])


def read_graphs(cell, ns):
    for _ in range(3):                       # finished pictures load from cache, so only the failed ones are asked again
        try:
            cell("11")
        except AssertionError:               # CELL 11's own "no visual moments" check
            pass
        if all(t in ns["results"] for t in ns["MOMENT_TIMES"]):
            break
    if not ns["results"]:
        raise Problem("Gemini didn’t answer. It may be busy or over its limit. Upload the same file again in a few minutes to continue.")
    if not ns["VISUAL_TIMES"]:
        raise Problem("No graph was found in this video. Pick a part where a graph, chart or table is on screen for a few seconds.")


def run(title):
    cells, ns = load_cells(), {"__name__": "__main__"}

    def cell(name):
        src = cells[name]
        if name in ("17", "17a"):
            for old, new in FIXES:
                src = src.replace(old, new)
        exec(compile(src, f"CELL {name}", "exec"), ns)

    def step(i):
        save("status.json", {"state": "running", "step": i})

    step(0)
    cells["1"] = re.sub(r"(?m)^!.*$", "", cells["1"])            # no pip install here
    cell("1")
    ns.update(CLIP_ID="upload", CLIP_OFFSET_S=0, VIDEO="clip_upload.mp4", AUDIO="cache/clip_upload.wav",
              display=lambda *a, **k: None, Audio=lambda *a, **k: None, Image=lambda *a, **k: None)
    cell("2")
    ns["gem"] = ns["genai"].Client(api_key=os.environ["GEMINI_API_KEY"], http_options=ns["types"].HttpOptions(
        api_version="v1beta", timeout=60_000, retry_options=ns["types"].HttpRetryOptions(attempts=1)))   # give up sooner: retried below
    prepare(ns["FFMPEG"])
    if DESIGNED.exists():
        ns["VOICES"] = {g: (f"Designed narrator ({g})", d["voice_id"])
                        for g, d in json.loads(DESIGNED.read_text(encoding="utf-8")).items() if d.get("voice_id")}
    for i, (_, names) in enumerate(STEPS):
        step(i)
        for name in names:
            if name == "11":
                read_graphs(cell, ns)
                continue
            try:
                cell(name)
            except Exception as e:
                if name != "4b":
                    raise
                print("voice check failed, using the default narrator:", e)     # a busy Gemini must not stop the upload here
                ns["VOICE_ID"] = ns["VOICES"]["male"][1]
            if name == "8" and not ns["words"]:
                raise Problem("No speech was heard in this video, so there is no lesson to describe.")
            if name == "17" and not ns["plan"]:
                raise Problem("This part only has text or equations on the board that the teacher doesn’t point to. Pick a part with a graph.")

    # listen back to every description, and time its sentences for the popup
    import asyncio
    cues, missing = [], []
    for k, ((a, b, text), (_, _, name)) in enumerate(zip(ns["captions"], ns["items"])):
        words, r = [], {}
        if name != "intro":
            path = asyncio.run(ns["speak"](text))                # cached by CELL 17
            r = ns["results"][int(name[1:])]
            # the text with digits: the spoken one has its numbers written as words
            missing += asyncio.run(ns["self_check"](r["spoken_checked"], path))["missing"]
            words = [(s["start"], w) for s in asyncio.run(ns["transcribe"](path.replace(".wav", "_24k.wav"))) for w in s["text"].split()]    # self_check made this file
        lines = [[round(s + ns["CHIME_S"], 2) if i else 0, t] for i, (s, t) in enumerate(sentences(text, words, b - a - ns["CHIME_S"]))]
        label = "Introduction" if name == "intro" else ("What changed: " if "change_of" in r else "Graph: ") + (r.get("title") or r.get("type") or "untitled")
        cues.append([round(a, 2), round(b, 2), label, lines])

    length = round(ns["out_t"], 2)
    grid = max(4, math.ceil(length / 40))
    thumbnails(ns["cv2"], ns["np"], ns["ACCESSIBLE"], length, grid)
    shutil.copy(ns["ACCESSIBLE"], "narrated.mp4")
    save("clip.json", {"name": title, "len": length, "step": grid, "cues": cues, "missing": missing})
    save("status.json", {"state": "done"})


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
    os.chdir(sys.argv[1])
    try:
        run(Path("title.txt").read_text(encoding="utf-8"))
    except Exception as e:
        traceback.print_exc()
        save("status.json", {"state": "failed", "error": str(e) if isinstance(e, Problem)
                             else f"Something went wrong ({type(e).__name__}). The details are in log.txt in this upload’s folder."})
        sys.exit(1)
