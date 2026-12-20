"""Checks the model fallback (offline) and the fact judge (one or two Gemini requests). Run: python tests/test_notebook.py"""
import json, os, re, sys, tempfile
from pathlib import Path
from types import SimpleNamespace
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")
NOTEBOOK = ROOT / "gradium-voice-challenge (10).ipynb"
cells = {}
for c in json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"]:
    src = "".join(c["source"])
    if m := re.match(r"# CELL (\w+) —", src):
        cells[m[1]] = re.sub(r"(?m)^!.*$", "", src)
os.chdir(tempfile.mkdtemp())
ns = {"__name__": "__main__"}
for name in ("1", "2", "14", "15", "16b"):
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


def test_numbers_in_words():
    for text, spoken in {"from 0 to 1,000": "from zero to one thousand", "$3 and 600 roses": "three dollars and six hundred roses",
                         "1990-2006": "nineteen ninety to two thousand and six", "fell 5.4%": "fell five point four percent",
                         "S2 and E1 stay": "S2 and E1 stay", "2,500,000 people": "two million five hundred thousand people"}.items():
        assert ns["speakable"](text) == spoken, ns["speakable"](text)
        assert ns["canonical"](text.replace("-", " to ")) == ns["canonical"](spoken)     # the self-check still matches


def test_judge_quotes():
    real = ns["ask_gemini"]
    quote = {"up": "supply curve ... slopes up", "down": "demand ... slopes up", "left": "shifts left"}
    ns["ask_gemini"] = lambda _: {"a": {f: {"verdict": "stated", "quote": q} for f, q in quote.items()}, "model": "fake"}
    try:
        text = "The supply curve labeled S1 slopes up to the right."
        verdicts, _ = ns["judge_facts"]({"a": text, "b": text.replace("S1", "S 1")}, {f: [f] for f in quote})
        assert verdicts["a"] == verdicts["b"] == {"up": "stated", "down": "missing", "left": "missing"}, verdicts
    finally:
        ns["ask_gemini"] = real


def test_judge():
    facts = json.loads((ROOT / "truth/roses.json").read_text(encoding="utf-8"))["moments"][0]["facts"]
    good = ("This supply and demand diagram has the number of roses along the horizontal axis and the price up the vertical axis. "
            "The teal demand curve falls from the top left to the lower right. The yellow supply curve climbs to the right. "
            "They meet at a price of 3 dollars and 600 roses.")
    change = {"supply direction": ("climbs to the right", "also slopes down to the right"),
              "swapped curves": ("The teal demand curve falls from the top left to the lower right. The yellow supply curve climbs to the right.",
                                 "The teal demand curve climbs to the right. The yellow supply curve falls to the lower right."),
              "price": ("3 dollars", "23 dollars"), "quantity": ("600 roses", "400 roses"), "stray dollar sign": ("600 roses", "a quantity of $600"),
              "swapped axes": ("roses along the horizontal axis and the price up the vertical", "roses up the vertical axis and the price along the horizontal"),
              "nothing on supply": (" The yellow supply curve climbs to the right.", "")}
    want = {"good": {}, "supply direction": {"supply slopes up": "wrong"},
            "swapped curves": {"supply slopes up": "wrong", "demand slopes down": "wrong"},
            "price": {"equilibrium price 3 dollars": "wrong"}, "quantity": {"equilibrium quantity 600": "wrong"}, "stray dollar sign": {},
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
    test_numbers_in_words()
    test_judge_quotes()
    test_judge()
    print("all passed")
