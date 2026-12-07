"""
Gutenberg Word Cloud - TRIPPY Streamlit edition
Run locally:  streamlit run app.py
"""
import json
import re
from collections import Counter

import requests
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Melt a Book", page_icon="🌀", layout="wide")

# ---------------------------------------------------------------- data
STOP = set(("a about above after again all also am an and any are as at be because been before being below "
            "between both but by can cannot could did do does doing down during each few for from further had has "
            "have having he her here hers herself him himself his how i if in into is it its itself just me more "
            "most my myself no nor not now of off on once only or other our ours out over own same she should so "
            "some such than that the their theirs them then there these they this those through to too under until "
            "up very was we were what when where which while who whom why with would you your yours yourself com "
            "www http chapter mr mrs said one will shall upon thou thy thee hath").split())

POPULAR_BOOKS = [(1342, "Pride and Prejudice", "Austen, Jane"), (84, "Frankenstein", "Shelley, Mary"),
    (11, "Alice's Adventures in Wonderland", "Carroll, Lewis"), (1661, "The Adventures of Sherlock Holmes", "Doyle, Arthur Conan"),
    (244, "A Study in Scarlet", "Doyle, Arthur Conan"), (2701, "Moby Dick", "Melville, Herman"), (345, "Dracula", "Stoker, Bram"),
    (98, "A Tale of Two Cities", "Dickens, Charles"), (1400, "Great Expectations", "Dickens, Charles"),
    (46, "A Christmas Carol", "Dickens, Charles"), (174, "The Picture of Dorian Gray", "Wilde, Oscar"),
    (76, "Adventures of Huckleberry Finn", "Twain, Mark"), (74, "The Adventures of Tom Sawyer", "Twain, Mark"),
    (2554, "Crime and Punishment", "Dostoyevsky, Fyodor"), (2600, "War and Peace", "Tolstoy, Leo"),
    (1260, "Jane Eyre", "Bronte, Charlotte"), (768, "Wuthering Heights", "Bronte, Emily"),
    (5200, "Metamorphosis", "Kafka, Franz"), (120, "Treasure Island", "Stevenson, Robert Louis"),
    (1184, "The Count of Monte Cristo", "Dumas, Alexandre"), (36, "The War of the Worlds", "Wells, H. G."),
    (35, "The Time Machine", "Wells, H. G."), (1232, "The Prince", "Machiavelli, Niccolo"),
    (1524, "Hamlet", "Shakespeare, William"), (100, "The Complete Works of William Shakespeare", "Shakespeare, William")]
POPULAR_BOOKS = [{"id": i, "title": t, "author": a} for i, t, a in POPULAR_BOOKS]

SAMPLE = ("Alice was beginning to get very tired of sitting by her sister on the bank, and of having nothing to do: "
    "once or twice she had peeped into the book her sister was reading, but it had no pictures or conversations in it, "
    "and what is the use of a book, thought Alice, without pictures or conversations? So she was considering in her own "
    "mind whether the pleasure of making a daisy-chain would be worth the trouble of getting up and picking the daisies, "
    "when suddenly a White Rabbit with pink eyes ran close by her. There was nothing so very remarkable in that; nor did "
    "Alice think it so very much out of the way to hear the Rabbit say to itself, Oh dear! Oh dear! I shall be late! "
    "But when the Rabbit actually took a watch out of its waistcoat-pocket, and looked at it, and then hurried on, Alice "
    "started to her feet, and burning with curiosity, she ran across the field after it, and was just in time to see it "
    "pop down a large rabbit-hole under the hedge. In another moment down went Alice after it, never once considering how "
    "in the world she was to get out again. Down, down, down. Would the fall never come to an end? Alice wondered, and "
    "the well was either very deep, or she fell very slowly, for she had plenty of time as she went down to look about her.")

PALETTES = {"Acid rain": [75, 175, 300, 45], "Cosmic candy": [320, 280, 190, 50],
            "Oil slick": [160, 200, 260, 300], "Melted sunset": [10, 30, 50, 330]}

# ---------------------------------------------------------------- helpers (same logic as before)
@st.cache_data(ttl=3600, show_spinner=False)
def search_books(query, max_results=25):
    r = None
    for _ in range(2):
        try:
            r = requests.get("https://gutendex.com/books", params={"search": query}, timeout=10)
            break
        except requests.RequestException as e:
            err = e
    if r is None:
        raise err
    r.raise_for_status()
    return [{"id": b["id"], "title": b["title"],
             "author": ", ".join(a["name"] for a in b["authors"]) or "Unknown"}
            for b in r.json()["results"][:max_results]]


@st.cache_data(ttl=3600, show_spinner=False)
def get_book_text(book_id):
    for url in (f"https://www.gutenberg.org/cache/epub/{book_id}/pg{book_id}.txt",
                f"https://www.gutenberg.org/files/{book_id}/{book_id}-0.txt"):
        try:
            r = requests.get(url, timeout=60)
            if r.status_code == 200:
                return r.content.decode("utf-8", errors="ignore").lstrip("\ufeff")
        except requests.RequestException:
            continue
    raise ValueError(f"Could not download book {book_id}.")


def strip_boilerplate(text):
    s = re.search(r"\*\*\*\s*START OF.*?\*\*\*", text, re.I | re.S)
    if s:
        text = text[s.end():]
    e = re.search(r"\*\*\*\s*END OF", text, re.I)
    return text[:e.start()] if e else text


def get_words(text, extra=(), min_len=3):
    stop = STOP | {w.lower() for w in extra}
    words = [w.strip("'") for w in re.findall(r"[a-z']+", text.lower())]
    return [w for w in words if len(w) >= min_len and w not in stop]


# ---------------------------------------------------------------- the TRIP: CSS
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Rubik+Wet+Paint&family=Monoton&family=Rubik+Glitch&family=Faster+One&family=Syne:wght@500;800&display=swap');
html,body,.stApp,[data-testid="stAppViewContainer"]{font-family:'Syne','Trebuchet MS',sans-serif!important}
.stApp{isolation:isolate;background:#1a0636}
[data-testid="stAppViewContainer"],[data-testid="stHeader"]{background:transparent!important}
.stApp::before{content:"";position:fixed;inset:0;z-index:-2;pointer-events:none;
 background:radial-gradient(circle at 20% 20%,#ff2bd6,transparent 40%),radial-gradient(circle at 80% 30%,#00f0ff,transparent 38%),
 radial-gradient(circle at 50% 90%,#ff8a00,transparent 45%),radial-gradient(circle at 10% 80%,#c6ff00,transparent 30%),#7a1fff;
 background-size:200% 200%;animation:drift 18s ease-in-out infinite alternate,hue 14s linear infinite}
.stApp::after{content:"";position:fixed;inset:0;z-index:-1;pointer-events:none;mix-blend-mode:soft-light;
 background:radial-gradient(circle 340px at var(--mx,50%) var(--my,30%),#fff,transparent 70%)}
@keyframes drift{to{background-position:100% 100%}}
@keyframes hue{to{filter:hue-rotate(360deg)}}
@keyframes flow{to{background-position:300% 0}}
.trip-title{font-family:'Rubik Wet Paint','Impact',fantasy!important;font-weight:400;font-size:clamp(2.4rem,8vw,5.4rem);line-height:.95;
 margin:0 0 6px;filter:url(#wobbleP);background:linear-gradient(90deg,#c6ff00,#00f0ff,#ff2bd6,#ff8a00,#c6ff00);background-size:300% 100%;
 -webkit-background-clip:text;background-clip:text;color:transparent;animation:flow 6s linear infinite}
.trip-sub{font-size:1.15rem;margin:0 0 18px;text-shadow:0 2px 12px #000a}
h2,h3,[data-testid="stSidebar"] h1,[data-testid="stSidebar"] h2,[data-testid="stSidebar"] h3{font-family:'Monoton','Impact',fantasy!important;
 font-weight:400!important;letter-spacing:.05em;color:#00f0ff!important}
[data-testid="stSidebar"]{background:#12032dd9!important;backdrop-filter:blur(8px);
 border-right:4px solid transparent;border-image:linear-gradient(180deg,#ff2bd6,#c6ff00,#00f0ff,#ff8a00) 1}
label,[data-testid="stWidgetLabel"] p{font-weight:800!important;color:#c6ff00!important}
.stButton>button,.stDownloadButton>button{font-family:'Rubik Glitch','Syne',sans-serif;font-size:1.05rem;color:#1a0636;border:0;
 padding:.5rem 1.4rem;border-radius:40px 10px 40px 10px;background:linear-gradient(120deg,#c6ff00,#00f0ff,#ff2bd6,#c6ff00);
 background-size:300% 100%;animation:flow 4s linear infinite;transition:transform .2s,box-shadow .2s}
.stButton>button:hover,.stDownloadButton>button:hover{transform:scale(1.08) rotate(-2deg);box-shadow:0 0 28px 6px #ff2bd6;color:#1a0636}
[data-testid="stMetricValue"]{font-family:'Faster One','Impact',fantasy!important;color:#c6ff00;font-size:2.6rem}
[data-testid="stAlert"]{border-radius:24px 6px 24px 6px;border:2px solid #ff8a00}
iframe{border:0!important}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
</style>
"""

# ---------------------------------------------------------------- the TRIP: cursor effects (run in the PARENT page)
PARENT_JS = r"""
(()=>{ if(window.__tripOn)return; window.__tripOn=true;
const D=document,still=matchMedia("(prefers-reduced-motion:reduce)").matches;
const fx=D.createElement("canvas");fx.style.cssText="position:fixed;inset:0;z-index:99999;pointer-events:none";D.body.appendChild(fx);
const fc=fx.getContext("2d"),parts=[];let px=innerWidth/2,py=innerHeight/3,speed=0;
const fit=()=>{fx.width=innerWidth;fx.height=innerHeight};fit();addEventListener("resize",fit);
D.body.insertAdjacentHTML("beforeend",'<svg width="0" height="0" style="position:absolute" aria-hidden="true"><filter id="wobbleP"><feTurbulence type="fractalNoise" baseFrequency="0.012 0.03" numOctaves="2" result="n"><animate attributeName="baseFrequency" dur="9s" values="0.012 0.03;0.02 0.012;0.012 0.03" repeatCount="indefinite"/></feTurbulence><feDisplacementMap id="dmP" in="SourceGraphic" in2="n" scale="16"/></filter></svg>');
const dm=D.getElementById("dmP");
window.__trip=(x,y)=>{
  speed=Math.min(90,Math.hypot(x-px,y-py));px=x;py=y;
  D.documentElement.style.setProperty("--mx",x+"px");D.documentElement.style.setProperty("--my",y+"px");
  if(still)return;
  for(let i=0;i<3;i++)parts.push({x,y,vx:(Math.random()-.5)*3.2,vy:(Math.random()-.5)*3.2-.4,l:1,h:(performance.now()/5+i*50)%360});
  if(parts.length>260)parts.splice(0,parts.length-260);
};
addEventListener("pointermove",e=>window.__trip(e.clientX,e.clientY));
if(!still)(function loop(){
  fc.clearRect(0,0,fx.width,fx.height);fc.globalCompositeOperation="lighter";
  for(let i=parts.length-1;i>=0;i--){const p=parts[i];p.x+=p.vx;p.y+=p.vy;p.vx*=.97;p.l-=.02;
    if(p.l<=0){parts.splice(i,1);continue}
    fc.fillStyle="hsla("+p.h+",100%,60%,"+(p.l*.85)+")";fc.beginPath();fc.arc(p.x,p.y,2+p.l*9,0,6.283);fc.fill()}
  fc.strokeStyle="hsl("+((performance.now()/6)%360)+" 100% 65%)";fc.lineWidth=3;fc.beginPath();fc.arc(px,py,16+speed*.5,0,6.283);fc.stroke();
  speed*=.93;if(dm)dm.setAttribute("scale",(16+speed*1.1).toFixed(1));
  requestAnimationFrame(loop)})();
})();
"""

# Tiny invisible component whose only job is to plant PARENT_JS into the main page.
INSTALLER = "<script>try{const s=parent.document.createElement('script');s.textContent=%s;parent.document.head.appendChild(s)}catch(e){}</script>" % json.dumps(PARENT_JS)

# ---------------------------------------------------------------- the cloud (lives in its own iframe)
CLOUD_HTML = r"""<!DOCTYPE html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Monoton&family=Rubik+Glitch&family=Rubik+Wet+Paint&family=Faster+One&family=Creepster&family=Shojumaru&family=Rubik+Puddles&family=Bungee+Shade&family=Syne:wght@800&display=swap" rel="stylesheet">
<style>
*{box-sizing:border-box}body{margin:0;padding:6px;color:#fff;font:800 15px/1.4 'Syne',sans-serif;background:transparent}
.wrap{display:grid;grid-template-columns:3fr 2fr;gap:22px}@media(max-width:760px){.wrap{grid-template-columns:1fr}}
.panel{position:relative;padding:14px;border-radius:48px 90px 48px 90px;isolation:isolate}
.panel::before{content:"";position:absolute;inset:-4px;z-index:-1;border-radius:inherit;background:conic-gradient(from 0deg,#ff2bd6,#c6ff00,#00f0ff,#ff8a00,#ff2bd6);animation:spin 7s linear infinite}
.panel::after{content:"";position:absolute;inset:0;z-index:-1;border-radius:inherit;background:#12032d}
@keyframes spin{to{transform:rotate(360deg)}}@keyframes hue{to{filter:hue-rotate(360deg)}}@keyframes grow{from{transform:scaleX(0)}}@keyframes flow{to{background-position:300% 0}}
canvas{width:100%;height:auto;display:block;border-radius:30px;cursor:crosshair;animation:hue 9s linear infinite reverse}
h3{font:400 1.8rem 'Monoton',Impact,fantasy;color:#00f0ff;margin:0 0 8px}
.bar{display:grid;grid-template-columns:90px 1fr 40px;gap:8px;align-items:center;margin:6px 0}.bar span:first-child{text-align:right;overflow:hidden;text-overflow:ellipsis}
.bar i{display:block;height:20px;border-radius:0 20px 20px 0;transform-origin:left;animation:grow 1s cubic-bezier(.2,1.6,.4,1) both}
button{font:400 1.05rem 'Rubik Glitch',sans-serif;color:#1a0636;border:0;cursor:pointer;margin-top:12px;padding:10px 22px;border-radius:40px 10px 40px 10px;
 background:linear-gradient(120deg,#c6ff00,#00f0ff,#ff2bd6,#c6ff00);background-size:300% 100%;animation:flow 4s linear infinite}
button:hover{box-shadow:0 0 24px 5px #ff2bd6}
@media(prefers-reduced-motion:reduce){*{animation:none!important}}
</style></head><body>
<div class="wrap"><div class="panel"><canvas id="cv" width="1000" height="620"></canvas><button id="dl">Download PNG</button></div>
<div class="panel"><h3>Top 15</h3><div id="bars"></div></div></div>
<script>
const DATA=__DATA__,HUES=__HUES__,TITLE=__TITLE__;
const FONTS=["Monoton","Rubik Glitch","Rubik Wet Paint","Faster One","Creepster","Shojumaru","Rubik Puddles","Bungee Shade"];
const hashw=w=>[...w].reduce((a,c)=>(a*31+c.charCodeAt(0))>>>0,7);
const cv=document.getElementById("cv"),ctx=cv.getContext("2d"),W=cv.width,H=cv.height;
let cloud=[],raf=0;const cm={x:0,y:0,on:false};

function layout(){
  const hi=Math.sqrt(DATA[0][1]),lo=Math.sqrt(DATA[DATA.length-1][1]),placed=[];
  DATA.forEach(([w,c],i)=>{
    const size=18+(hi===lo?1:(Math.sqrt(c)-lo)/(hi-lo))*110,vert=i>2&&Math.random()<.22;
    const font=size+'px "'+FONTS[hashw(w)%FONTS.length]+'",Impact,sans-serif';ctx.font=font;
    const tw=ctx.measureText(w).width+10,th=size*1.1,bw=vert?th:tw,bh=vert?tw:th;
    for(let t=0;t<900;t+=.12){
      const r=4*t,x=W/2+r*Math.cos(t)*1.35-bw/2,y=H/2+r*Math.sin(t)-bh/2;
      if(x<4||y<4||x+bw>W-4||y+bh>H-4)continue;
      if(placed.some(p=>x<p.x+p.w&&x+bw>p.x&&y<p.y+p.h&&y+bh>p.y))continue;
      placed.push({x,y,w:bw,h:bh});
      cloud.push({w,font,vert,cx:x+bw/2,cy:y+bh/2,h:(HUES[i%HUES.length]+i*7)%360,ox:0,oy:0});break}
  });
}
function render(){
  const g=ctx.createLinearGradient(0,0,W,H);g.addColorStop(0,"#12032d");g.addColorStop(1,"#2b0a5a");ctx.fillStyle=g;ctx.fillRect(0,0,W,H);
  let moving=false;
  for(const c of cloud){
    const dx=c.cx-cm.x,dy=c.cy-cm.y,d=Math.hypot(dx,dy)||1,R=230;let tx=0,ty=0,boost=0;
    if(cm.on&&d<R){const f=(R-d)/R;tx=dx/d*f*110;ty=dy/d*f*110;boost=f*160}
    c.ox+=(tx-c.ox)*.16;c.oy+=(ty-c.oy)*.16;if(Math.abs(c.ox-tx)>.3||Math.abs(c.oy-ty)>.3)moving=true;
    ctx.save();ctx.translate(c.cx+c.ox,c.cy+c.oy);if(c.vert)ctx.rotate(-Math.PI/2);
    const h=(c.h+boost)%360;ctx.font=c.font;ctx.fillStyle="hsl("+h+" 100% 62%)";ctx.shadowColor="hsl("+h+" 100% 60%)";ctx.shadowBlur=14+boost/8;
    ctx.textAlign="center";ctx.textBaseline="middle";ctx.fillText(c.w,0,0);ctx.restore();
  }
  raf=(moving||cm.on)?requestAnimationFrame(render):0;
}
const kick=()=>{if(!raf)raf=requestAnimationFrame(render)};
cv.addEventListener("pointermove",e=>{const r=cv.getBoundingClientRect();cm.x=(e.clientX-r.left)*W/r.width;cm.y=(e.clientY-r.top)*H/r.height;cm.on=true;kick()});
cv.addEventListener("pointerleave",()=>{cm.on=false;kick()});
// keep the page-wide cursor trail alive while the mouse is over this iframe
addEventListener("pointermove",e=>{try{const r=window.frameElement.getBoundingClientRect();parent.__trip&&parent.__trip(r.left+e.clientX,r.top+e.clientY)}catch(_){}});

const mx=DATA[0][1];
document.getElementById("bars").innerHTML=DATA.slice(0,15).map(([w,c],i)=>'<div class="bar"><span>'+w+'</span><i style="width:'+(c/mx*100)+'%;background:hsl('+((HUES[i%HUES.length]+i*9)%360)+' 100% 60%);animation-delay:'+(i*60)+'ms"></i><span>'+c+'</span></div>').join("");
document.getElementById("dl").onclick=()=>{const a=document.createElement("a");a.download="trippy-wordcloud.png";a.href=cv.toDataURL("image/png");a.click()};
Promise.all(FONTS.map(f=>document.fonts.load('40px "'+f+'"').catch(()=>0))).then(()=>{layout();render()});
</script></body></html>"""

# ---------------------------------------------------------------- the page
st.markdown(CSS, unsafe_allow_html=True)
components.html(INSTALLER, height=0)
st.markdown('<h1 class="trip-title">Melt a Book<br>into a Cloud</h1>'
            '<p class="trip-sub">Pick any Project Gutenberg book. We count its words and let the biggest ones float.</p>',
            unsafe_allow_html=True)

with st.sidebar:
    st.header("1. Text")
    source = st.radio("Where from?", ["Gutenberg book", "Sample passage", "My own text"])
    query, manual_id, own_text = "", 0, ""
    if source == "Gutenberg book":
        query = st.text_input("Search title or author", placeholder="Sherlock Holmes (empty = popular)")
        manual_id = st.number_input("...or Gutenberg book ID", min_value=0, value=0, step=1)
    elif source == "My own text":
        own_text = st.text_area("Paste text", height=120)
        up = st.file_uploader("...or upload a .txt file", type=["txt"])
        if up is not None:
            own_text = up.getvalue().decode("utf-8", errors="ignore")
    st.header("2. Bend the colors")
    palette = st.selectbox("Palette", list(PALETTES))
    max_words = st.slider("Max words", 20, 300, 150, step=10)
    min_len = st.slider("Minimum word length", 2, 8, 3)
    ignore = st.text_input("Words to hide (commas)", placeholder="elizabeth, darcy")

title, raw = "", ""
if source == "Sample passage":
    title, raw = "Sample passage", SAMPLE
elif source == "My own text":
    title, raw = "Your own text", own_text
    if not raw.strip():
        st.info("Paste some text or upload a .txt file in the sidebar.")
        st.stop()
else:
    if manual_id > 0:
        book_id, title = int(manual_id), f"Book #{int(manual_id)}"
    else:
        try:
            books = search_books(query.strip()) or POPULAR_BOOKS
        except Exception:
            st.warning("The Gutendex search service is slow or blocked, so here is a built-in list of popular books.")
            books = POPULAR_BOOKS
        labels = {b["id"]: f"{b['title']} — {b['author']}" for b in books}
        book_id = st.selectbox("Choose a book", list(labels), format_func=lambda i: labels[i])
        title = labels[book_id]
    with st.spinner("Downloading..."):
        try:
            raw = strip_boilerplate(get_book_text(book_id))
        except Exception:
            st.error("Could not download that book. Switch the sidebar to “Sample passage” or “My own text”.")
            st.stop()

words = get_words(raw, [w.strip() for w in ignore.split(",") if w.strip()], min_len)
if not words:
    st.warning("No words left to show. Try a lower minimum word length.")
    st.stop()

counts = Counter(words)
st.subheader(title)
c1, c2 = st.columns(2)
c1.metric("Words kept", f"{len(words):,}")
c2.metric("Different words", f"{len(counts):,}")

page = (CLOUD_HTML.replace("__DATA__", json.dumps(counts.most_common(max_words)))
        .replace("__HUES__", json.dumps(PALETTES[palette]))
        .replace("__TITLE__", json.dumps(title).replace("</", "<\\/")))
components.html(page, height=720, scrolling=True)
