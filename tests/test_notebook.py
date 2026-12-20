"""Checks the model fallback (offline) and the fact judge (one or two Gemini requests). Run: python tests/test_notebook.py"""
import json, os, re, sys, tempfile
from pathlib import Path
from types import SimpleNamespace
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")
NOTEBOOK = next(ROOT.glob("gradium-voice-challenge*.ipynb"))
cells = {}
for c in json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"]:
    src = "".join(c["source"])
    if m := re.match(r"# CELL (\w+) —", src):
        cells[m[1]] = re.sub(r"(?m)^!.*$", "", src)
os.chdir(tempfile.mkdtemp())
ns = {"__name__": "__main__"}
for name in ("1", "2", "15", "16b"):
    exec(compile(cells[name], f"CELL {name}", "exec"), ns)


def test_fallback():
    real, models = ns["gem"], list(ns["GEMINI_MODELS"])
    replies = {"a": "429 GenerateRequestsPerDayPerProjectPerModel", "b": "503 busy", "c": None}
    asked = []

    def generate_content(model, **_):
        asked.append(model)
        if replies[model]:
            raise RuntimeError(replies[model])
        return SimpleNamespace(text='{"x": 1}')
    ns["gem"], ns["GEMINI_MODELS"][:] = SimpleNamespace(models=SimpleNamespace(generate_content=generate_content)), ["a", "b", "c"]
    try:
        assert ns["ask_gemini"](["hi"]) == {"x": 1, "model": "c"} and asked == ["a", "b", "c"]
        assert ns["GEMINI_MODELS"] == ["c", "b"]             # used-up model dropped, busy one asked last
    finally:
        ns["gem"], ns["GEMINI_MODELS"][:] = real, models


def test_judge():
    facts = json.loads((ROOT / "truth/roses.json").read_text(encoding="utf-8"))["moments"][0]["facts"]
    good = ("This supply and demand diagram has the number of roses along the horizontal axis and the price up the vertical axis. "
            "The teal demand curve falls from the top left to the lower right. The yellow supply curve climbs to the right. "
            "They meet at a price of 3 dollars and 600 roses.")
    change = {"supply direction": ("climbs to the right", "also slopes down to the right"),
              "swapped curves": ("The teal demand curve falls from the top left to the lower right. The yellow supply curve climbs to the right.",
                                 "The teal demand curve climbs to the right. The yellow supply curve falls to the lower right."),
              "price": ("3 dollars", "23 dollars"), "quantity": ("600 roses", "400 roses"),
              "swapped axes": ("roses along the horizontal axis and the price up the vertical", "roses up the vertical axis and the price along the horizontal"),
              "nothing on supply": (" The yellow supply curve climbs to the right.", "")}
    want = {"good": {}, "supply direction": {"supply slopes up": "wrong"},
            "swapped curves": {"supply slopes up": "wrong", "demand slopes down": "wrong"},
            "price": {"equilibrium price 3 dollars": "wrong"}, "quantity": {"equilibrium quantity 600": "wrong"},
            "swapped axes": {"price on the vertical axis": "wrong", "roses on the horizontal axis": "wrong"},
            "nothing on supply": {"supply slopes up": "missing"}}
    texts = {"good": good, **{k: good.replace(a, b) for k, (a, b) in change.items()}}
    assert len(set(texts.values())) == len(texts)
    verdicts, model = ns["judge_facts"](texts, facts)
    got = {n: {f: v for f, v in vs.items() if v != "stated"} for n, vs in verdicts.items()}
    print("judged by", model, json.dumps(got, indent=1))
    assert got == want


if __name__ == "__main__":
    test_fallback()
    test_judge()
    print("all passed")
