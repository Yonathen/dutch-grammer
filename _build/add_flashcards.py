"""Adds a flash-card deck to the top of every grammar topic in the HTML pages.

Each deck is made from that topic's own lesson (content/*.py):
  · Examples   — Dutch sentence ↔ English (with how to say it, Amharic letters, sound)
  · New words  — Dutch word ↔ English (de/het shown as a coloured tag)
  · Mistakes   — the wrong sentence → the right one and why
  · Practice   — the exercise → the answer

The widget is the same one used in Dutch Vocabulary (flip, 🔊 sound in the corner,
Dutch→English / English→Dutch, filter, shuffle, ✓/✗ score, swipe, mobile layout).

The script edits index.html and Dutch_Grammar_Level_B/C/D.html in place and can be run
again safely: an old deck, its CSS and its script are replaced, never doubled.

Run:  python3 _build/add_flashcards.py
"""
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import build  # noqa: E402  (lesson loader + audio file names)

PAGES = ["index.html", "Dutch_Grammar_Level_B.html", "Dutch_Grammar_Level_C.html", "Dutch_Grammar_Level_D.html"]


def sheet_id(name):
    return "s-" + re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def amharic_map(pages):
    """'How to say it' text -> the Amharic-letter line already shown on the page."""
    am = {}
    for p in pages:
        for say_, line in re.findall(r'>([^<>]*)<br><span class="am">(.*?)</span></td>', p):
            am.setdefault(html.unescape(say_).strip(), line)
    return am


def split_article(word):
    m = re.match(r"(de|het) (.+)", word)
    return (m.group(1), m.group(2)) if m else ("", word)


def deck(t, am):
    folder = t["sheet"].replace(" ", "_")
    cards = []

    def add(kind, word, en, extra="", say_="", speak="", tag=""):
        c = {"k": kind, "t": tag, "w": word, "en": en, "x": extra, "s": say_,
             "f": am.get(say_.strip(), "") if say_ else ""}
        if speak:
            rel = build.audio_path(folder, speak)
            c["a"], c["say"] = rel, build.AUDIO_JOBS[os.path.join(ROOT, rel)]
        cards.append(c)

    for ex in t["examples"]:
        nl, say_, en, wbw, note = (list(ex) + [""] * 5)[:5]
        extra = " · ".join(x for x in (f"word by word: {wbw}" if wbw and wbw.lower() != en.lower().rstrip(".?!") else "", note) if x)
        add("ex", nl, en, extra, say_, nl)
    for v in t["vocab"]:
        nl, say_, en, note = (list(v) + [""] * 4)[:4]
        tag, word = split_article(nl)
        add("word", word, en, note, say_, nl, tag)
    for m in t["mistakes"]:
        wrong, right, why = m[:3]
        speak = m[3] if len(m) > 3 else re.sub(r"\(.*?\)", "", right)
        add("fix", wrong, right, why, "", speak)
    for q, a in t["practice"]:
        add("q", q, a)
    return cards


FC_CSS = """
/* ---- flashcards (same widget as Dutch Vocabulary) ---- */
.fc{max-width:620px;margin:4px 0 24px;font-family:Arial,'Noto Sans Ethiopic',Kefa,sans-serif}
.fc-head{background:#2E7D32;color:#fff;font-weight:700;font-size:14pt;padding:8px 12px;border-radius:6px 6px 0 0}
.fc-help{font-size:9.5pt;color:#546E7A;padding:6px 2px 0}
.fc-bar{display:flex;flex-wrap:wrap;gap:6px;align-items:center;padding:8px 0}
.fc-bar select,.fc-bar button,.fc-nav button,.fc-judge button,.fc-end button{font:inherit;font-size:10.5pt;border:1px solid #B0BEC5;background:#fff;border-radius:6px;padding:6px 10px;cursor:pointer;color:#263238}
.fc-bar button:hover,.fc-nav button:hover,.fc-end button:hover{background:#ECEFF1}
.fc-count{margin-left:auto;font-size:10pt;color:#455A64;white-space:nowrap}
.fc-progress{height:5px;background:#E0E0E0;border-radius:3px;overflow:hidden}
.fc-progress div{height:100%;width:0;background:#43A047;transition:width .25s}
.fc-card{perspective:1200px;margin:10px 0;cursor:pointer;outline:none;-webkit-tap-highlight-color:transparent;touch-action:pan-y}
.fc-inner{position:relative;height:250px;transition:transform .45s;transform-style:preserve-3d}
.fc-card.flipped .fc-inner{transform:rotateY(180deg)}
.fc-face{position:absolute;inset:0;border:2px solid #CFD8DC;border-radius:14px;background:#fff;box-shadow:0 3px 10px rgba(0,0,0,.08);
 display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:50px 56px 26px;
 -webkit-backface-visibility:hidden;backface-visibility:hidden;overflow:auto}
.fc-back{transform:rotateY(180deg);background:#FAFFF6;border-color:#A5D6A7}
.fc-card:focus-visible .fc-face{border-color:#1565C0}
.fc-side{position:absolute;top:10px;left:14px;font-size:8.5pt;font-weight:700;letter-spacing:.06em;color:#90A4AE;text-transform:uppercase}
.fc button.play.fc-snd{position:absolute;top:8px;right:10px;width:44px;height:44px;border-radius:50%;border:0;background:#E3F2FD;font-size:20px;cursor:pointer;display:flex;align-items:center;justify-content:center;text-decoration:none}
.fc button.play.fc-snd:hover{background:#BBDEFB}.fc button.play.fc-snd.playing{background:#FFCDD2}
.fc-tag{display:inline-block;font-size:10pt;font-weight:700;color:#fff;background:#78909C;border-radius:4px;padding:2px 8px;margin-bottom:8px}
.fc-tag.de{background:#1565C0}.fc-tag.het{background:#C62828}
.fc-word{font-size:26pt;font-weight:700;color:#1B5E20;line-height:1.2;overflow-wrap:anywhere}
.fc-word.long{font-size:17pt}
.fc-word.xlong{font-size:14pt}
.fc-en{font-size:18pt;font-weight:700;color:#263238;line-height:1.25}
.fc-en.long{font-size:13pt}
.fc-en.xlong{font-size:11.5pt;font-weight:600}
.fc-wrong{font-size:17pt;font-weight:700;color:#C62828;text-decoration:line-through;text-decoration-thickness:2px;line-height:1.25}
.fc-wrong.long{font-size:13pt}
.fc-ask{font-size:10pt;color:#546E7A;margin-top:10px}
.fc-q{font-size:14pt;font-weight:700;color:#263238;line-height:1.35;white-space:pre-wrap}
.fc-q.long{font-size:12pt}
.fc-ans{font-size:16pt;font-weight:700;color:#1B5E20;line-height:1.3;white-space:pre-wrap}
.fc-ans.long{font-size:12.5pt}
.fc-x{font-size:11pt;color:#424242;margin-top:8px}
.fc-say{font-size:10.5pt;color:#616161;font-style:italic;margin-top:6px}
.fc-f{margin-top:2px}.fc-f .am{margin-top:0}
.fc-tap{position:absolute;bottom:8px;left:0;right:0;font-size:8.5pt;color:#B0BEC5}
.fc-nav,.fc-judge{display:flex;gap:8px}
.fc-nav button,.fc-judge button{flex:1;padding:10px;font-weight:700}
.fc-judge{margin-top:8px}
.fc-judge .again{border-color:#EF9A9A;color:#C62828;background:#FFF5F5}
.fc-judge .know{border-color:#A5D6A7;color:#2E7D32;background:#F5FFF5}
.fc-end{display:none;text-align:center;border:2px solid #A5D6A7;border-radius:14px;padding:22px;margin:10px 0;background:#F5FFF5}
.fc-end b{font-size:16pt;color:#2E7D32}
.fc-end p{margin:8px 0 14px;color:#37474F}
.fc-end button{margin:4px;font-weight:700}
.fc.finished .fc-card,.fc.finished .fc-nav,.fc.finished .fc-judge{display:none}
.fc.finished .fc-end{display:block}
@media (max-width:900px){
 .fc{max-width:none;margin:2px 0 18px}
 .fc-head{font-size:12.5pt}
 .fc-bar{gap:6px}
 .fc-bar label{flex:1 1 45%;display:flex;flex-direction:column;font-size:9pt;color:#546E7A}
 .fc-bar select{width:100%;padding:9px 8px;font-size:11pt}
 .fc-bar button{flex:1 1 45%;padding:10px 8px;font-size:11pt}
 .fc-count{flex:1 1 100%;margin:0;text-align:center}
 .fc-inner{height:min(62vw,280px);min-height:220px}
 .fc-face{padding:54px 16px 26px}
 .fc-word{font-size:22pt}.fc-word.long{font-size:15pt}.fc-word.xlong{font-size:13pt}
 .fc-en{font-size:16pt}.fc-en.long{font-size:12pt}.fc-en.xlong{font-size:10.5pt}
 .fc-wrong{font-size:15pt}.fc-wrong.long{font-size:12pt}
 .fc-q{font-size:12.5pt}.fc-q.long{font-size:11pt}
 .fc-ans{font-size:14pt}.fc-ans.long{font-size:11.5pt}
 .fc-nav button,.fc-judge button{padding:14px 6px;font-size:11.5pt}
 .fc button.play.fc-snd{width:48px;height:48px;padding:0;margin:0}
}
"""

FC_JS = r"""
// ---- flashcards (same widget as Dutch Vocabulary)
(function(){
const FCK={ex:'Examples',word:'New words',fix:'Mistakes',q:'Practice'};
function esc(t){return String(t??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));}
// when a tab is opened, let its deck measure itself again
addEventListener('hashchange',()=>setTimeout(()=>dispatchEvent(new Event('resize')),0));
document.querySelectorAll('.fc').forEach(root=>{
  const all=JSON.parse(root.dataset.cards);
  const kinds=[...new Set(all.map(c=>c.k))];
  root.innerHTML=`<div class="fc-head">🃏 FLASH CARDS — test yourself on this topic</div>
  <div class="fc-help">Tap the card to turn it over · 🔊 plays the Dutch · swipe or use ◀ ▶ · keyboard: space = turn, ← → = move</div>
  <div class="fc-bar">
   <label>Show first <select class="fc-mode"><option value="nl">Dutch → English</option><option value="en">English → Dutch</option></select></label>
   <label>Cards <select class="fc-kind"><option value="all">All (${all.length})</option>${kinds.map(k=>`<option value="${k}">${FCK[k]} (${all.filter(c=>c.k===k).length})</option>`).join('')}</select></label>
   <button class="fc-shuffle" type="button">🔀 Shuffle</button><button class="fc-restart" type="button">↺ Start again</button>
   <span class="fc-count"></span></div>
  <div class="fc-progress"><div></div></div>
  <div class="fc-card" tabindex="0" role="button" aria-label="Flash card — press to turn over"><div class="fc-inner">
   <div class="fc-face fc-front"></div><div class="fc-face fc-back"></div></div></div>
  <div class="fc-nav"><button class="fc-prev" type="button">◀ Previous</button><button class="fc-flip" type="button">Turn over</button><button class="fc-next" type="button">Next ▶</button></div>
  <div class="fc-judge"><button class="again" type="button">✗ Again</button><button class="know" type="button">✓ I knew it</button></div>
  <div class="fc-end"></div>`;
  const $=s=>root.querySelector(s);
  const cardEl=$('.fc-card'),front=$('.fc-front'),back=$('.fc-back');
  let deck=[],i=0,known=new Set(),missed=new Set();
  function build(list){deck=list.slice();i=0;known=new Set();missed=new Set();root.classList.remove('finished');draw();}
  function filtered(){const k=$('.fc-kind').value;return all.filter(c=>k==='all'||c.k===k);}
  const sz=(t,a,b)=>t.length>a?' xlong':t.length>b?' long':'';
  function snd(c){return c.a?`<button class="play fc-snd" type="button" title="Play" aria-label="Play sound" data-src="${esc(c.a)}" data-say="${esc(c.say)}">🔊</button>`:'';}
  function dutch(c){return `${c.t?`<span class="fc-tag ${esc(c.t)}">${esc(c.t)}</span>`:''}<div class="fc-word${sz(c.w,34,18)}">${esc(c.w)}</div>`;}
  function english(c){return `<div class="fc-en${sz(c.en,90,40)}">${esc(c.en)}</div>`;}
  function details(c){return `${c.x?`<div class="fc-x">${esc(c.x)}</div>`:''}${c.s?`<div class="fc-say">${esc(c.s)}</div>`:''}${c.f?`<div class="fc-f"><span class="am">${c.f}</span></div>`:''}`;}
  function draw(){
    const c=deck[i];cardEl.classList.remove('flipped');
    if(c.k==='fix'){            // common mistake: wrong → right
      front.innerHTML=`<span class="fc-side">Find the mistake</span><div class="fc-wrong${c.w.length>40?' long':''}">${esc(c.w)}</div><div class="fc-ask">What is the right sentence?</div><span class="fc-tap">tap to see the answer</span>`;
      back.innerHTML=`<span class="fc-side">Right</span>${snd(c)}<div class="fc-ans${c.en.length>45?' long':''}">${esc(c.en)}</div>${c.x?`<div class="fc-x">${esc(c.x)}</div>`:''}`;
    }else if(c.k==='q'){        // practice exercise → answer
      front.innerHTML=`<span class="fc-side">Exercise</span><div class="fc-q${c.w.length>70?' long':''}">${esc(c.w)}</div><span class="fc-tap">try it, then tap to see the answer</span>`;
      back.innerHTML=`<span class="fc-side">Answer</span><div class="fc-ans${c.en.length>45?' long':''}">${esc(c.en)}</div>`;
    }else{                      // example sentence or new word
      const nlFirst=$('.fc-mode').value==='nl';
      front.innerHTML=`<span class="fc-side">${nlFirst?'Dutch':'English'}</span>${snd(c)}`+(nlFirst?dutch(c):english(c))+`<span class="fc-tap">tap to see the ${nlFirst?'meaning':'Dutch'}</span>`;
      back.innerHTML=`<span class="fc-side">${nlFirst?'Meaning':'Dutch'}</span>${snd(c)}`+(nlFirst?english(c)+`<div class="fc-x" style="color:#1B5E20;font-weight:700">${c.t?esc(c.t)+' ':''}${esc(c.w)}</div>`:dutch(c))+details(c);
    }
    $('.fc-count').textContent=`Card ${i+1} of ${deck.length} · ✓ ${known.size} · ✗ ${missed.size}`;
    $('.fc-progress div').style.width=`${100*(known.size+missed.size)/deck.length}%`;
    $('.fc-prev').disabled=i===0;
    fit();
  }
  // grow the card when the text needs more room (long sentences on a phone)
  const inner=$('.fc-inner');
  function contentH(face){let h=0;for(const c of face.children){const cs=getComputedStyle(c);if(cs.position==='absolute')continue;h+=c.offsetHeight+parseFloat(cs.marginTop)+parseFloat(cs.marginBottom);}
    const fs=getComputedStyle(face);return h+parseFloat(fs.paddingTop)+parseFloat(fs.paddingBottom)+parseFloat(fs.borderTopWidth)*2+6;}
  function fit(){inner.style.height='';const need=Math.max(contentH(front),contentH(back));if(need>inner.clientHeight+2)inner.style.height=Math.ceil(need)+'px';}
  addEventListener('resize',()=>{if(root.offsetParent)fit();});
  function flip(){cardEl.classList.toggle('flipped');}
  function go(d){const n=i+d;if(n<0)return;if(n>=deck.length){finish();return;}i=n;draw();}
  function judge(ok){const c=deck[i];(ok?known:missed).add(c);(ok?missed:known).delete(c);go(1);}
  function finish(){
    root.classList.add('finished');
    const m=[...missed];
    $('.fc-end').innerHTML=`<b>Finished! ✓ ${known.size} of ${deck.length} known</b><p>${m.length?`You marked ${m.length} card${m.length>1?'s':''} “Again”.`:'Well done — veel succes!'}</p>`+
      (m.length?`<button class="fc-missed" type="button">Practise the ${m.length} I missed</button>`:'')+`<button class="fc-again-all" type="button">↺ Start again</button>`;
    const bm=$('.fc-missed');if(bm)bm.onclick=()=>build(m);
    $('.fc-again-all').onclick=()=>build(filtered());
    $('.fc-progress div').style.width='100%';
  }
  cardEl.addEventListener('click',e=>{if(e.target.closest('button.play'))return;flip();});
  $('.fc-flip').onclick=flip;$('.fc-next').onclick=()=>go(1);$('.fc-prev').onclick=()=>go(-1);
  $('.again').onclick=()=>judge(false);$('.know').onclick=()=>judge(true);
  $('.fc-shuffle').onclick=()=>{const d=filtered();for(let k=d.length-1;k>0;k--){const j=Math.floor(Math.random()*(k+1));[d[k],d[j]]=[d[j],d[k]];}build(d);};
  $('.fc-restart').onclick=()=>build(filtered());
  $('.fc-kind').onchange=()=>build(filtered());
  $('.fc-mode').onchange=draw;
  root.addEventListener('keydown',e=>{
    if(e.altKey||e.ctrlKey||e.metaKey||/SELECT|BUTTON/.test(e.target.tagName)&&e.key===' ')return;
    if(e.key===' '||e.key==='Enter'){if(e.target.tagName==='SELECT')return;e.preventDefault();flip();}
    else if(e.key==='ArrowRight'){e.preventDefault();go(1);}else if(e.key==='ArrowLeft'){e.preventDefault();go(-1);}
  });
  // swipe on phones
  let sx=null,sy=null;
  cardEl.addEventListener('touchstart',e=>{sx=e.touches[0].clientX;sy=e.touches[0].clientY;},{passive:true});
  cardEl.addEventListener('touchend',e=>{if(sx===null)return;const dx=e.changedTouches[0].clientX-sx,dy=e.changedTouches[0].clientY-sy;sx=null;
    if(Math.abs(dx)>50&&Math.abs(dx)>Math.abs(dy)*1.5){e.preventDefault();go(dx<0?1:-1);}},{passive:false});
  build(all);
});
})();
"""

CSS_RE = re.compile(r"<style id=\"fc-css\">.*?</style>", re.S)
JS_RE = re.compile(r"<script id=\"fc-js\">.*?</script>", re.S)
DECK_RE = re.compile(r'<div class="fc" data-cards="[^"]*"></div>')


def main():
    _, topics = build.load_content()
    texts = {p: open(os.path.join(ROOT, p), encoding="utf-8").read() for p in PAGES}
    am = amharic_map(texts.values())
    total = missing = 0
    for p, s in texts.items():
        s = DECK_RE.sub("", CSS_RE.sub("", JS_RE.sub("", s)))  # remove an earlier run
        n = 0
        for t in topics:
            head = f'<section class="sheet" id="{sheet_id(t["sheet"])}" data-name="{html.escape(t["sheet"], quote=True)}">'
            if head not in s:
                continue
            cards = deck(t, am)
            missing += sum(1 for c in cards if c.get("a") and not os.path.exists(os.path.join(ROOT, c["a"])))
            div = f'<div class="fc" data-cards="{html.escape(json.dumps(cards, ensure_ascii=False), quote=True)}"></div>'
            s = s.replace(head, head + div, 1)
            n += 1
            total += len(cards)
        s = s.replace("</head>", f'<style id="fc-css">{FC_CSS}</style></head>', 1)
        s = s.replace("</body>", f'<script id="fc-js">{FC_JS}</script></body>', 1)
        with open(os.path.join(ROOT, p), "w", encoding="utf-8") as fh:
            fh.write(s)
        print(f"{p}: {n} decks")
    print(f"{total} cards, {missing} missing sound files")


if __name__ == "__main__":
    main()
