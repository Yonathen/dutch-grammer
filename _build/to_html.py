"""Turns Dutch_Grammar.xlsx into one HTML page that looks like the Excel file:
same sheets (as tabs at the bottom), same colours, merged cells, links and sound buttons.

Run on its own:  python3 _build/to_html.py
(build.py also calls it automatically after saving the workbook.)
"""
import html
import os
import re
import sys

from openpyxl import load_workbook

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
XLSX = os.path.join(ROOT, "Dutch_Grammar.xlsx")
CHAR_PX = 7.6  # Excel column width unit -> pixels (Arial 11)


def sheet_id(name):
    return "s-" + re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def color(c):
    if c is None or c.type != "rgb" or not isinstance(c.rgb, str):
        return None
    rgb = c.rgb[-6:]
    return None if rgb.upper() == "000000" and c.rgb.startswith("00") and False else "#" + rgb


def cell_style(cell):
    st = []
    fl = cell.fill
    if fl is not None and fl.fill_type == "solid":
        bg = color(fl.start_color)
        if bg:
            st.append(f"background:{bg}")
    ft = cell.font
    if ft is not None:
        if ft.sz:
            st.append(f"font-size:{float(ft.sz):g}pt")
        if ft.b:
            st.append("font-weight:700")
        if ft.i:
            st.append("font-style:italic")
        if ft.u:
            st.append("text-decoration:underline")
        fc = color(ft.color) if ft.color is not None else None
        if fc:
            st.append(f"color:{fc}")
    al = cell.alignment
    if al is not None:
        if al.horizontal == "center":
            st.append("text-align:center")
        if al.vertical == "center":
            st.append("vertical-align:middle")
        if al.indent:
            st.append(f"padding-left:{6 + al.indent * 9:g}px")
    b = cell.border
    if b is not None and b.left is not None and b.left.style:
        st.append("border:1px solid #BDBDBD")
    return ";".join(st)


def render_sheet(ws, where, here, audio_text):
    cols = [c for c in "ABCDEF"]
    widths = [ws.column_dimensions[c].width or 10 for c in cols]
    merged = {}
    covered = set()
    for rng in ws.merged_cells.ranges:
        r1, c1, r2, c2 = rng.min_row, rng.min_col, rng.max_row, rng.max_col
        merged[(r1, c1)] = (r2 - r1 + 1, c2 - c1 + 1)
        for r in range(r1, r2 + 1):
            for c in range(c1, c2 + 1):
                if (r, c) != (r1, c1):
                    covered.add((r, c))

    out = [f'<table class="grid"><colgroup>']
    out += [f'<col style="width:{w * CHAR_PX:.0f}px">' for w in widths]
    out.append("</colgroup><tbody>")
    for r in range(1, ws.max_row + 1):
        row_cells = []
        empty = True
        for c in range(1, len(cols) + 1):
            if (r, c) in covered:
                continue
            cell = ws.cell(r, c)
            rs, cs = merged.get((r, c), (1, 1))
            attrs = ""
            if cs > 1:
                attrs += f' colspan="{cs}"'
            if rs > 1:
                attrs += f' rowspan="{rs}"'
            val = cell.value
            text = "" if val is None else str(val)
            if text or (cell.fill is not None and cell.fill.fill_type == "solid"):
                empty = False
            inner = html.escape(text).replace("\n", "<br>")
            link = cell.hyperlink.target if cell.hyperlink is not None else None
            if link is None and cell.hyperlink is not None and cell.hyperlink.location:
                link = "#" + cell.hyperlink.location
            if link:
                if link.startswith("audio/"):
                    say = html.escape(audio_text.get(link, ""), quote=True)
                    inner = (f'<button class="play" data-src="{html.escape(link, quote=True)}" '
                             f'data-say="{say}" title="{say}">🔊 Play</button>')
                elif link.startswith("#"):
                    target = link[1:].split("!")[0].strip("'")
                    if target in where:
                        f_ = where[target]
                        pre = "" if f_ == here else f_
                        inner = f'<a href="{pre}#{sheet_id(target)}" class="sheetlink">{inner}</a>'
                else:
                    inner = f'<a href="{html.escape(link, quote=True)}">{inner}</a>'
            style = cell_style(cell)
            row_cells.append(f'<td{attrs} style="{style}">{inner}</td>')
        h = ws.row_dimensions[r].height
        if empty:
            out.append('<tr class="gap"><td colspan="6"></td></tr>')
        else:
            mh = f' style="height:{h * 1.0:.0f}px"' if h and h >= 26 else ""
            out.append(f"<tr{mh}>" + "".join(row_cells) + "</tr>")
    out.append("</tbody></table>")
    return "".join(out)


CSS = """
*{box-sizing:border-box}
html,body{margin:0;height:100%;font-family:Arial,Helvetica,sans-serif;font-size:11pt;color:#212121;background:#e9eef2}
#sheets{position:absolute;top:0;left:0;right:0;bottom:38px;overflow:auto;background:#fff}
.sheet{display:none;padding:14px 18px 60px}
.sheet.active{display:block}
table.grid{border-collapse:collapse;table-layout:fixed;width:max-content;max-width:none}
table.grid td{padding:3px 6px;vertical-align:top;line-height:1.35;overflow-wrap:anywhere}
tr.gap td{height:12px;padding:0}
a{color:inherit}
a.sheetlink{cursor:pointer}
button.play{all:unset;cursor:pointer;color:#1565C0;font-weight:700;font-size:10pt;text-decoration:underline;white-space:nowrap}
button.play:hover{color:#0D47A1}
button.play.playing{color:#C62828;background:#FFEBEE;border-radius:3px}
#tabs{position:absolute;left:0;right:0;bottom:0;height:38px;display:flex;align-items:stretch;background:#dfe3e6;border-top:1px solid #b0b8bf}
#tabnav{display:flex;align-items:center;padding:0 6px;gap:2px}
#tabnav button{border:0;background:none;font-size:14px;cursor:pointer;padding:4px 7px;color:#37474F}
#tabnav button:hover{background:#c9cfd4;border-radius:3px}
#tablist{display:flex;overflow-x:auto;scrollbar-width:thin;flex:1}
#tablist a{flex:0 0 auto;display:flex;align-items:center;padding:0 14px;font-size:10pt;text-decoration:none;color:#263238;
 border-right:1px solid #b0b8bf;border-bottom:4px solid transparent;white-space:nowrap;background:#eef1f3}
#tablist a:hover{background:#fff}
#tablist a.active{background:#fff;font-weight:700;border-bottom-color:var(--tab)}
#tablist a span{display:inline-block;width:8px;height:8px;border-radius:2px;margin-right:6px;background:var(--tab)}
#levels{display:flex;align-items:center;gap:4px;padding:0 8px;border-left:1px solid #b0b8bf;background:#d3d9dd}
#levels a{font-size:10pt;text-decoration:none;color:#263238;padding:4px 9px;border-radius:4px;white-space:nowrap}
#levels a:hover{background:#fff}
#levels a.cur{background:#263238;color:#fff;font-weight:700}
#toast{position:fixed;right:16px;bottom:50px;background:#263238;color:#fff;padding:8px 12px;border-radius:6px;font-size:10pt;display:none;max-width:360px}
@media print{#tabs{display:none}#sheets{position:static;overflow:visible}.sheet{display:block;page-break-after:always}}
"""

JS = """
const sheets=[...document.querySelectorAll('.sheet')];
const tabs=[...document.querySelectorAll('#tablist a')];
const box=document.getElementById('sheets');
function show(id,keepScroll){
  if(!document.getElementById(id)) id=sheets[0].id;
  sheets.forEach(s=>s.classList.toggle('active',s.id===id));
  tabs.forEach(t=>{const on=t.dataset.id===id;t.classList.toggle('active',on);if(on)t.scrollIntoView({block:'nearest',inline:'nearest'});});
  if(!keepScroll) box.scrollTop=0;
  document.title=document.querySelector('#'+id).dataset.name+' — Dutch Grammar';
}
window.addEventListener('hashchange',()=>show(location.hash.slice(1)));
show(location.hash.slice(1)||sheets[0].id,true);
function step(d){const i=sheets.findIndex(s=>s.classList.contains('active'));const n=sheets[Math.min(sheets.length-1,Math.max(0,i+d))];location.hash=n.id;}
document.getElementById('prev').onclick=()=>step(-1);
document.getElementById('next').onclick=()=>step(1);
document.getElementById('first').onclick=()=>{location.hash=sheets[0].id};
document.getElementById('last').onclick=()=>{location.hash=sheets[sheets.length-1].id};
document.addEventListener('keydown',e=>{if(e.altKey&&e.key==='ArrowRight')step(1);if(e.altKey&&e.key==='ArrowLeft')step(-1);});

// ---- sound
const player=new Audio();let current=null;const toast=document.getElementById('toast');
function note(msg){toast.textContent=msg;toast.style.display='block';clearTimeout(note.t);note.t=setTimeout(()=>toast.style.display='none',4000);}
function speak(text){
  if(!('speechSynthesis' in window)){note('This viewer cannot play sound. Open the file in Chrome or Safari.');return;}
  const u=new SpeechSynthesisUtterance(text);u.lang='nl-NL';
  const v=speechSynthesis.getVoices().find(v=>v.lang&&v.lang.toLowerCase().startsWith('nl'));if(v)u.voice=v;
  speechSynthesis.cancel();speechSynthesis.speak(u);
}
function done(){if(current){current.classList.remove('playing');current=null;}}
player.addEventListener('ended',done);
document.addEventListener('click',e=>{
  const b=e.target.closest('button.play');if(!b)return;
  if(current===b&&!player.paused){player.pause();done();return;}
  done();current=b;b.classList.add('playing');
  player.src=b.dataset.src;
  player.play().catch(()=>{done();note('Audio file could not play here — using the browser voice instead.');speak(b.dataset.say);});
});
player.addEventListener('error',()=>{const b=current;done();if(b){note('Audio file could not play here — using the browser voice instead.');speak(b.dataset.say);}});
"""


LEVELS = [("A", "Level A — Foundations (A1)", 1, 14),
          ("B", "Level B — Elementary (A2)", 15, 27),
          ("C", "Level C — Intermediate (B1)", 28, 36),
          ("D", "Level D — Advanced (B2–C1)", 37, 99)]


def level_file(letter):
    return f"Dutch_Grammar_Level_{letter}.html"


def topic_num(name):
    m = re.match(r"(\d+) ", name)
    return int(m.group(1)) if m else None


def export(xlsx=XLSX, out_dir=ROOT, audio_text=None):
    audio_text = audio_text or {}
    wb = load_workbook(xlsx)
    common = [n for n in wb.sheetnames if topic_num(n) is None]  # Start Here, Contents
    groups = []
    for letter, label, lo, hi in LEVELS:
        topics = [n for n in wb.sheetnames if topic_num(n) is not None and lo <= topic_num(n) <= hi]
        if topics:
            groups.append((letter, label, topics))
    # where does each sheet live? (common sheets: in the current file)
    owner = {}
    for letter, _, topics in groups:
        for n in topics:
            owner[n] = level_file(letter)
    rendered_common = {}
    for letter, label, topics in groups:
        here = level_file(letter)
        where = dict(owner)
        where.update({n: here for n in common})
        parts, tabs = [], []
        for name in common + topics:
            ws = wb[name]
            sid = sheet_id(name)
            tc = ws.sheet_properties.tabColor
            tab_color = "#" + tc.rgb[-6:] if tc is not None and isinstance(tc.rgb, str) else "#90A4AE"
            parts.append(f'<section class="sheet" id="{sid}" data-name="{html.escape(name, quote=True)}">'
                         + render_sheet(ws, where, here, audio_text) + "</section>")
            tabs.append(f'<a href="#{sid}" data-id="{sid}" style="--tab:{tab_color}"><span></span>{html.escape(name)}</a>')
        others = "".join(
            f'<a class="lvl{" cur" if l == letter else ""}" href="{level_file(l)}">{"● " if l == letter else ""}Level {l}</a>'
            for l, _, _ in groups)
        page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Dutch Grammar — {html.escape(label)}</title><style>{CSS}</style></head>
<body>
<div id="sheets">{''.join(parts)}</div>
<div id="tabs"><div id="tabnav"><button id="first" title="First sheet">⏮</button><button id="prev" title="Previous sheet (Alt+←)">◀</button><button id="next" title="Next sheet (Alt+→)">▶</button><button id="last" title="Last sheet">⏭</button></div>
<div id="tablist">{''.join(tabs)}</div><div id="levels">{others}</div></div>
<div id="toast"></div>
<script>{JS}</script>
</body></html>"""
        path = os.path.join(out_dir, here)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(page)
        print(f"saved {path} ({len(common) + len(topics)} sheets)")


if __name__ == "__main__":
    sys.path.insert(0, HERE)
    import build  # noqa: E402  (rebuilds the workbook, then calls export())
    sys.argv = ["build", "--no-audio"]
    build.main()
