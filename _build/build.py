"""Builds Dutch_Grammar.xlsx and the audio/ folder from the lesson files in content/.

Run:  python3 _build/build.py            (from the Dutch_Grammar folder or anywhere)
      python3 _build/build.py --no-audio (skip making sound files)
"""
import hashlib
import importlib.util
import math
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "Dutch_Grammar.xlsx")
AUDIO_DIR = os.path.join(ROOT, "audio")
VOICE, RATE = "Xander", 135

# ---------------------------------------------------------------- layout
# A Dutch | B How to say it | C English | D Word-by-word | E Note | F Sound
WIDTHS = {"A": 34, "B": 28, "C": 36, "D": 32, "E": 44, "F": 9}
TOTAL_W = sum(WIDTHS.values())
FONT = "Arial"

LEVEL_COLORS = {"A": "2E7D32", "B": "1565C0", "C": "EF6C00", "D": "6A1B9A"}
PART_COLORS = {
    "A": "FFF3E0",  # English first
    "B": "E3F2FD",  # Dutch rule
    "C": "E8F5E9",  # examples
    "D": "FFEBEE",  # mistakes
    "E": "F3E5F5",  # vocab
    "F": "FFFDE7",  # practice
}
thin = Side(style="thin", color="BDBDBD")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
WRAP = Alignment(wrap_text=True, vertical="top")
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)


def f(size=11, bold=False, color="212121", italic=False, underline=None):
    return Font(name=FONT, size=size, bold=bold, color=color, italic=italic, underline=underline)


def fill(hex_):
    return PatternFill("solid", start_color=hex_, end_color=hex_)


# ---------------------------------------------------------------- audio
AUDIO_JOBS = {}  # path -> text


def audio_path(sheet_folder, text):
    text = re.sub(r"\(.*?\)", "", text)   # drop English in brackets
    text = re.sub(r"=.*", "", text)        # drop "= HONT" style guides
    clean = re.sub(r"\s+", " ", text.replace("…", " ").replace("/", ", ")).strip()
    clean = re.sub(r"\s+([,.!?])", r"\1", clean)
    slug = re.sub(r"[^a-z0-9]+", "_", clean.lower())[:40].strip("_") or "x"
    h = hashlib.md5(clean.encode()).hexdigest()[:6]
    rel = f"audio/{sheet_folder}/{slug}_{h}.m4a"
    AUDIO_JOBS[os.path.join(ROOT, rel)] = clean
    return rel


def make_audio():
    todo = [(p, t) for p, t in AUDIO_JOBS.items() if not os.path.exists(p)]
    print(f"audio: {len(AUDIO_JOBS)} total, {len(todo)} new")

    def run(job):
        p, t = job
        os.makedirs(os.path.dirname(p), exist_ok=True)
        subprocess.run(["say", "-v", VOICE, "-r", str(RATE), "-o", p,
                        "--file-format=m4af", "--data-format=aac", t], check=True)

    with ThreadPoolExecutor(8) as ex:
        list(ex.map(run, todo))


# ---------------------------------------------------------------- writer
class SheetWriter:
    def __init__(self, ws, folder):
        self.ws, self.folder, self.r = ws, folder, 1
        for col, w in WIDTHS.items():
            ws.column_dimensions[col].width = w
        ws.sheet_view.showGridLines = False

    def height(self, text, width_chars, base=15, size=11):
        lines = 0
        for part in str(text).split("\n"):
            lines += max(1, math.ceil(len(part) * (size / 11) / (width_chars * 1.05)))
        return lines * base * (size / 11) + 4

    def merged(self, text, c1="A", c2="F", font=None, bg=None, align=WRAP, h=None, border=False):
        ws, r = self.ws, self.r
        ws.merge_cells(f"{c1}{r}:{c2}{r}")
        cell = ws[f"{c1}{r}"]
        cell.value = text
        cell.font = font or f()
        cell.alignment = align
        cols = [chr(c) for c in range(ord(c1), ord(c2) + 1)]
        width = sum(WIDTHS[c] for c in cols)
        for c in cols:
            if bg:
                ws[f"{c}{r}"].fill = fill(bg)
            if border:
                ws[f"{c}{r}"].border = BORDER
        size = (font.sz if font else 11) or 11
        ws.row_dimensions[r].height = h or self.height(text, width, size=size)
        return cell

    def gap(self, n=1):
        self.r += n

    def part(self, letter, title):
        self.gap()
        self.merged(f"  PART {letter}   {title}", font=f(14, True, "FFFFFF"),
                    bg=self.level_color, align=Alignment(vertical="center"), h=26)
        self.gap()

    def para(self, item, bg):
        kind, text = ("p", item) if isinstance(item, str) else item
        if kind == "h":
            self.merged(text, font=f(12, True, "0D47A1"), bg=bg)
        elif kind == "tip":
            self.merged("💡 " + text, font=f(11, False, "5D4037", italic=True), bg="FFF8E1", border=True)
        elif kind == "key":
            self.merged("⭐ " + text, font=f(11, True, "B71C1C"), bg="FFFFFF", border=True)
        else:
            self.merged(text, font=f(), bg=bg)
        self.gap()

    def header_row(self, cols, bg="37474F"):
        """cols: list of (text, start_col, end_col)"""
        ws, r = self.ws, self.r
        for text, c1, c2 in cols:
            if c1 != c2:
                ws.merge_cells(f"{c1}{r}:{c2}{r}")
            cell = ws[f"{c1}{r}"]
            cell.value = text
            cell.font = f(11, True, "FFFFFF")
            cell.alignment = CENTER
            for c in range(ord(c1), ord(c2) + 1):
                ws[f"{chr(c)}{r}"].fill = fill(bg)
                ws[f"{chr(c)}{r}"].border = BORDER
        ws.row_dimensions[r].height = 22
        self.gap()

    def data_row(self, cols, bg="FFFFFF", sound=None, fonts=None):
        """cols: list of (text, start_col, end_col); sound: dutch text -> link in F"""
        ws, r = self.ws, self.r
        h = 18
        for i, (text, c1, c2) in enumerate(cols):
            if c1 != c2:
                ws.merge_cells(f"{c1}{r}:{c2}{r}")
            cell = ws[f"{c1}{r}"]
            cell.value = text
            cell.font = (fonts or {}).get(i, f())
            cell.alignment = WRAP
            width = 0
            for c in range(ord(c1), ord(c2) + 1):
                ws[f"{chr(c)}{r}"].fill = fill(bg)
                ws[f"{chr(c)}{r}"].border = BORDER
                width += WIDTHS[chr(c)]
            if text:
                h = max(h, self.height(text, width))
        if sound:
            self.sound_cell(f"F{r}", sound, bg)
        ws.row_dimensions[r].height = h
        self.gap()

    def sound_cell(self, ref, text, bg="FFFFFF"):
        cell = self.ws[ref]
        rel = audio_path(self.folder, text)
        cell.value = "🔊 Play"
        cell.hyperlink = rel
        cell.font = f(10, True, "1565C0", underline="single")
        cell.alignment = CENTER
        cell.fill = fill(bg)
        cell.border = BORDER


def band(t):
    """Workbook level A-D from the topic number (not the CEFR code)."""
    n = t["num"]
    return "A" if n <= 14 else "B" if n <= 27 else "C" if n <= 36 else "D"


# ---------------------------------------------------------------- topic sheet
def build_topic(wb, t):
    ws = wb.create_sheet(t["sheet"])
    w = SheetWriter(ws, t["sheet"].replace(" ", "_"))
    lvl = band(t)
    w.level_color = LEVEL_COLORS[lvl]

    w.merged(f"{t['num']}.  {t['title']}", font=f(20, True, "FFFFFF"), bg=w.level_color,
             align=Alignment(vertical="center", indent=1), h=40)
    w.gap()
    c = w.merged(f"Level {t['level']}   ·   {t['subtitle']}", c1="A", c2="E", font=f(11, italic=True, color="424242"))
    back = ws[f"F{w.r}"]
    back.value = "◀ Contents"
    back.hyperlink = "#'Contents'!A1"
    back.font = f(10, True, "1565C0", underline="single")
    back.alignment = CENTER
    w.gap()

    # ---------- PART A: English first
    w.part("A", "ENGLISH FIRST — what is this idea in English?")
    for p in t["english"]:
        w.para(p, PART_COLORS["A"])
    if t.get("english_examples"):
        w.header_row([("English example", "A", "B"), ("What it shows", "C", "F")], bg="8D6E63")
        for i, (ex, why) in enumerate(t["english_examples"]):
            w.data_row([(ex, "A", "B"), (why, "C", "F")], bg="FFFFFF" if i % 2 else "FFF8F0",
                       fonts={0: f(11, True)})

    # ---------- PART B: Dutch rule
    w.part("B", "THE DUTCH RULE — step by step")
    for block in t["dutch"]:
        if isinstance(block, dict):  # a table
            w.gap(0)
            if block.get("title"):
                w.merged(block["title"], font=f(12, True, "0D47A1"))
                w.gap()
            heads = block["headers"]
            ncol = len(heads)
            assert ncol <= 5, f"table too wide in {t['sheet']}"
            cols = "ABCDE"
            # spread columns over A..E (last one takes the rest)
            spans = []
            for i in range(ncol):
                end = cols[i] if i < ncol - 1 else "E"
                spans.append((cols[i], end))
            audio_col = block.get("audio")  # index of column to speak
            hdr = [(h_, s, e) for h_, (s, e) in zip(heads, spans)]
            if audio_col is not None:
                hdr.append(("Sound", "F", "F"))
            w.header_row(hdr, bg="1565C0")
            for i, row in enumerate(block["rows"]):
                bg = "FFFFFF" if i % 2 else "F1F8FF"
                snd = None
                if audio_col is not None and row[audio_col]:
                    snd = block.get("speak", {}).get(i) or row[audio_col]
                fonts = {0: f(11, True)} if block.get("bold_first", True) else {}
                w.data_row([(str(v), s, e) for v, (s, e) in zip(row, spans)], bg=bg, sound=snd, fonts=fonts)
                for ci, texts in block.get("play_cols", {}).items():  # extra sound column inside the table
                    if texts[i]:
                        w.sound_cell(f"{spans[ci][0]}{w.r - 1}", texts[i], bg)
            w.gap()
        else:
            w.para(block, PART_COLORS["B"])

    # ---------- PART C: examples
    w.part("C", "EXAMPLES — read, listen, repeat")
    w.header_row([("Dutch", "A", "A"), ("How to say it", "B", "B"), ("English", "C", "C"),
                  ("Word-by-word", "D", "D"), ("Note", "E", "E"), ("Sound", "F", "F")], bg="2E7D32")
    for i, ex in enumerate(t["examples"]):
        nl, say_, en, wbw, note = (list(ex) + [""] * 5)[:5]
        w.data_row([(nl, "A", "A"), (say_, "B", "B"), (en, "C", "C"), (wbw, "D", "D"), (note, "E", "E")],
                   bg="FFFFFF" if i % 2 else "F1F8E9", sound=nl,
                   fonts={0: f(12, True, "1B5E20"), 1: f(10, italic=True, color="616161"),
                          3: f(10, color="616161")})

    # ---------- PART D: mistakes
    w.part("D", "COMMON MISTAKES — wrong vs right")
    w.header_row([("❌ Wrong", "A", "A"), ("✅ Right", "B", "C"), ("Why?", "D", "E"), ("Sound", "F", "F")], bg="C62828")
    for i, m in enumerate(t["mistakes"]):
        wrong, right, why = m[:3]
        speak = m[3] if len(m) > 3 else re.sub(r"\(.*?\)", "", right)
        w.data_row([(wrong, "A", "A"), (right, "B", "C"), (why, "D", "E")],
                   bg="FFFFFF" if i % 2 else "FFF5F5", sound=speak or None,
                   fonts={0: f(11, color="C62828"), 1: f(11, True, "2E7D32")})

    # ---------- PART E: vocabulary
    w.part("E", "NEW WORDS ON THIS SHEET")
    w.header_row([("Dutch", "A", "A"), ("How to say it", "B", "B"), ("English", "C", "C"),
                  ("Note (de/het, plural, type…)", "D", "E"), ("Sound", "F", "F")], bg="6A1B9A")
    for i, v in enumerate(t["vocab"]):
        nl, say_, en, note = (list(v) + [""] * 4)[:4]
        w.data_row([(nl, "A", "A"), (say_, "B", "B"), (en, "C", "C"), (note, "D", "E")],
                   bg="FFFFFF" if i % 2 else "FAF5FC", sound=nl,
                   fonts={0: f(11, True, "4A148C"), 1: f(10, italic=True, color="616161")})

    # ---------- PART F: practice
    w.part("F", "PRACTICE — cover the answer column, try, then check")
    w.header_row([("#", "A", "A"), ("Exercise", "B", "D"), ("Answer (cover it!)", "E", "F")], bg="F9A825")
    for i, (q, a) in enumerate(t["practice"], 1):
        w.data_row([(str(i), "A", "A"), (q, "B", "D"), (a, "E", "F")],
                   bg="FFFFFF" if i % 2 else "FFFDE7",
                   fonts={0: f(11, True), 2: f(11, True, "2E7D32")})
    w.gap()
    w.merged("◀ Back to Contents", c1="A", c2="B", font=f(11, True, "1565C0", underline="single"), h=20)
    ws[f"A{w.r}"].hyperlink = "#'Contents'!A1"

    ws.freeze_panes = "A3"
    ws.sheet_properties.tabColor = LEVEL_COLORS[lvl]
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True


# ---------------------------------------------------------------- front sheets
def build_start(wb, start):
    ws = wb.active
    ws.title = "Start Here"
    w = SheetWriter(ws, "Start_Here")
    w.level_color = "263238"
    w.merged(start["title"], font=f(22, True, "FFFFFF"), bg="263238",
             align=Alignment(vertical="center", indent=1), h=44)
    w.gap()
    c = w.merged("▶ Go to the Contents (list of all topics)", c1="A", c2="C",
                 font=f(12, True, "1565C0", underline="single"), h=22)
    c.hyperlink = "#'Contents'!A1"
    w.gap()
    for sec in start["sections"]:
        w.gap()
        w.merged("  " + sec["title"], font=f(14, True, "FFFFFF"), bg="455A64",
                 align=Alignment(vertical="center"), h=26)
        w.gap()
        for p in sec.get("paras", []):
            w.para(p, "ECEFF1")
        if sec.get("table"):
            tb = sec["table"]
            heads = tb["headers"]
            spans = tb["spans"]
            hdr = [(h_, s, e) for h_, (s, e) in zip(heads, spans)]
            if tb.get("audio") is not None:
                hdr.append(("Sound", "F", "F"))
            w.header_row(hdr)
            for i, row in enumerate(tb["rows"]):
                snd = row[tb["audio"]] if tb.get("audio") is not None and row[tb["audio"]] else None
                w.data_row([(v, s, e) for v, (s, e) in zip(row, spans)],
                           bg="FFFFFF" if i % 2 else "F5F5F5", sound=snd, fonts={0: f(11, True)})
    ws.sheet_properties.tabColor = "263238"


def build_contents(wb, topics):
    ws = wb.create_sheet("Contents", 1)
    w = SheetWriter(ws, "Contents")
    w.level_color = "263238"
    w.merged("CONTENTS — click a topic to open it", font=f(20, True, "FFFFFF"), bg="263238",
             align=Alignment(vertical="center", indent=1), h=40)
    w.gap(2)
    level_names = {"A": "LEVEL A — Foundations (A1)", "B": "LEVEL B — Elementary (A2)",
                   "C": "LEVEL C — Intermediate (B1)", "D": "LEVEL D — Advanced (B2–C1)"}
    cur = None
    for t in topics:
        lv = band(t)
        if lv != cur:
            cur = lv
            w.gap()
            w.merged("  " + level_names[lv], font=f(14, True, "FFFFFF"), bg=LEVEL_COLORS[lv],
                     align=Alignment(vertical="center"), h=26)
            w.gap()
            w.header_row([("#  Topic (click)", "A", "B"), ("What you will learn", "C", "E"), ("Level", "F", "F")])
        w.data_row([(f"{t['num']}.  {t['title']}", "A", "B"), (t["subtitle"], "C", "E"), (t["level"], "F", "F")],
                   fonts={0: f(11, True, "1565C0", underline="single")})
        ws[f"A{w.r - 1}"].hyperlink = f"#'{t['sheet']}'!A1"
    w.gap()
    done = max(t["num"] for t in topics) >= 44
    w.merged("All 44 topics are complete — from your first Dutch sound to advanced grammar. Veel succes! (Good luck!)" if done
             else "More levels will be added to this same workbook as they are finished.", font=f(10, italic=True, color="757575"))
    ws.sheet_properties.tabColor = "263238"


# ---------------------------------------------------------------- main
def load_content():
    topics, start = [], None
    cdir = os.path.join(HERE, "content")
    for name in sorted(os.listdir(cdir)):
        if not name.endswith(".py"):
            continue
        spec = importlib.util.spec_from_file_location(name[:-3], os.path.join(cdir, name))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        topics += getattr(mod, "TOPICS", [])
        start = getattr(mod, "START", start)
    topics.sort(key=lambda t: t["num"])
    return start, topics


def main():
    start, topics = load_content()
    wb = Workbook()
    build_start(wb, start)
    for t in topics:
        assert len(t["sheet"]) <= 31, t["sheet"]
        build_topic(wb, t)
    build_contents(wb, topics)
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for c in row:
                if c.font and c.font.name != FONT:
                    c.font = f()
    wb.save(OUT)
    print(f"saved {OUT} with {len(wb.sheetnames)} sheets")
    if "--no-audio" not in sys.argv:
        make_audio()
    if "--no-html" not in sys.argv:
        import to_html
        to_html.export(audio_text={os.path.relpath(p, ROOT): t for p, t in AUDIO_JOBS.items()})


if __name__ == "__main__":
    main()
