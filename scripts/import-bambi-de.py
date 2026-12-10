#!/usr/bin/env python3
"""Import Salten's original German novel (first published 1923) as local text.
Only the novel itself is imported, not later prefaces, covers or editorial material.
Source: Distributed Proofreaders Canada / Faded Page #20190921.
"""
import json, re
from pathlib import Path
import requests
from bs4 import BeautifulSoup

SOURCE="https://www.fadedpage.com/books/20190921/html.php"
DEST=Path("public/books/bambi-original-deutsch.json")
READER=Path("bambi-original-deutsch.html")
ENGLISH=Path("bambi.html")
TEMPLATE=Path("die-leiden-des-jungen-werther-original-deutsch.html")
START="Er kam mitten im Dickicht zur Welt"
END="Er ging weiter und verschwand im Walde."
def clean(s):
    return re.sub(r"\s+", " ", s.replace("\u00ad","")).strip()
def join_initial(s):
    return re.sub(r"^([A-ZÄÖÜ])\s+([a-zäöüß])",r"\1\2",s,count=1)
def fetch_sections():
    res=requests.get(SOURCE,timeout=90,headers={"User-Agent":"Mozilla/5.0 (Ophelia Open Books; public-domain literary edition)"})
    res.raise_for_status()
    soup=BeautifulSoup(res.content,"html.parser")
    for x in soup.select(".pagenum, .page-num, .page-number, .page_number"):
        x.decompose()
    chapters=[]; current=[]; active=False; ended=False; boundary=False
    for el in soup.find_all(["p","hr"]):
        if el.name=="hr":
            if active and current: boundary=True
            continue
        if el.find_parent("p"): continue
        value=clean(el.get_text())
        if not value: continue
        initial=join_initial(value)
        if not active:
            if not initial.startswith(START): continue
            active=True
        if boundary:
            chapters.append(current);current=[];boundary=False
        if not current: value=initial
        current.append(value)
        if value.endswith(END):
            chapters.append(current);ended=True;break
    if not ended or len(chapters)!=25:
        raise ValueError(f"Expected 25 complete chapters ending with the original final sentence; got {len(chapters)}, final sentence found={ended}")
    sections=[{"name":f"Kapitel {i}","kind":"chapter","number":i,"paragraphs":p} for i,p in enumerate(chapters,1)]
    counts=[len(" ".join(p).split()) for p in chapters]
    total=sum(counts)
    if min(counts)<150 or not 30000<=total<=50000:
        raise ValueError(f"Suspicious chapter lengths: {counts}, total={total}")
    print(f"Verified 25 chapters, {total} words; counts {counts}",flush=True)
    return sections,total

def make_reader():
    html=TEMPLATE.read_text(encoding="utf-8")
    html=html.replace("Die Leiden des jungen Werther","Bambi").replace("Johann Wolfgang von Goethe","Felix Salten").replace("die-leiden-des-jungen-werther-original-deutsch","bambi-original-deutsch").replace("the-sorrows-of-young-werther.html","bambi.html").replace("ophelia-werther-original-deutsch-v1","ophelia-bambi-original-deutsch-v1").replace("1774","1923")
    html=re.sub(r'<meta name="description" content="[^"]*">','<meta name="description" content="Felix Saltens vollständiger deutscher Originalroman Bambi: Eine Lebensgeschichte aus dem Walde (1923). Alle 25 Kapitel, ohne Audio.">',html)
    html=re.sub(r'<meta property="og:description" content="[^"]*">','<meta property="og:description" content="Felix Saltens deutscher Originaltext in 25 Kapiteln, zum Lesen.">',html)
    html=re.sub(r'<meta property="og:image" content="[^"]*">','<meta property="og:image" content="https://opheliasopenbooks.github.io/website/public/art/bambi-page-001.png">',html)
    html=re.sub(r'<header>.*?</header>', '<header><div class="kicker">DEUTSCHER ORIGINALTEXT · 1923</div><h1>Bambi</h1><p class="byline">Eine Lebensgeschichte aus dem Walde · Felix Salten</p><p class="note"><strong>Vollständiger deutscher Originaltext · 25 Kapitel · nur zum Lesen.</strong> Erstveröffentlichung 1923; nach der digitalisierten deutschen Ausgabe von 1931, ohne späteres Vorwort. <a href="bambi.html">Englische Übersetzung mit Vorlesefunktion</a>.</p></header>',html,flags=re.S)
    html=re.sub(r'<p class="hint">Quellen:.*?</p>', '<p class="hint">Quelle: <a href="https://www.fadedpage.com/showbook.php?pid=20190921" target="_blank" rel="noopener noreferrer">Faded Page #20190921</a> · Distributed Proofreaders Canada. Der Roman von 1923 wird hier vollständig als lokaler Text bereitgestellt.</p>',html,flags=re.S)
    html=html.replace('aria-label="Уменьшить шрифт"','aria-label="Schrift verkleinern"').replace('aria-label="Увеличить шрифт"','aria-label="Schrift vergrößern"')
    html=html.replace('const heading=document.createElement','if(state.page===0){const fig=document.createElement("figure");fig.className="chapter-watercolor";const img=document.createElement("img");img.src="public/art/bambi-page-001.png";img.alt="Bambi und seine Mutter im geschützten Dickicht";const cap=document.createElement("figcaption");cap.textContent="Bambi und seine Mutter im verborgenen Dickicht.";fig.append(img,cap);box.append(fig);}\n const heading=document.createElement')
    html=html.replace('</style>','#reading .chapter-watercolor{background:#f4edda;padding:6px;margin:0 0 20px;border-radius:3px}#reading .chapter-watercolor img{display:block;width:100%;height:auto;max-height:none;object-fit:contain;margin:0 auto}#reading .chapter-watercolor figcaption{font:italic 12px Georgia,serif;color:#67563e;text-align:center;margin:10px 0 2px}\n</style>')
    begin=html.index("  if(data.language")
    finish=html.index("  sections=data.sections;",begin)
    html=html[:begin]+'''  if(data.language!=='de'||data.sections?.length!==25||!data.readOnly||data.sections.some((s,i)=>s.number!==i+1||!s.name||!Array.isArray(s.paragraphs)||!s.paragraphs.length)||data.wordCount<30000)throw Error('Der vollständige Originalroman mit 25 Kapiteln fehlt.');
  if(!data.sections[0].paragraphs[0].startsWith('Er kam mitten im Dickicht zur Welt')||!data.sections.at(-1).paragraphs.at(-1).endsWith('Er ging weiter und verschwand im Walde.'))throw Error('Anfang oder Ende des Romans fehlt.');
'''+html[finish:]
    html=html.replace("Не хватает стихотворного текста.","Ein Textabschnitt fehlt.").replace("Текст может быть неполным.","Der Text ist möglicherweise unvollständig.").replace("pages.length<110","pages.length<100").replace("Deutscher Originaltext vollständig · zwei Bücher · ohne Audio","Deutscher Originaltext vollständig · 25 Kapitel · ohne Audio")
    return html

def link_english():
    old=ENGLISH.read_text(encoding="utf-8")
    url="https://projekt-gutenberg.org/authors/felix-salten/books/bambi/"
    if url not in old: raise ValueError("Expected English edition source link missing")
    new=re.sub(r'<a href="'+re.escape(url)+r'"[^>]*>German original · external source</a>', '<a href="bambi-original-deutsch.html" lang="de" hreflang="de">Deutsch · Originaltext</a>',old)
    new=re.sub(r'<a href="'+re.escape(url)+r'"[^>]*>Read the original German text</a>', '<a href="bambi-original-deutsch.html" hreflang="de">Read the original German text</a>',new)
    new=re.sub(r'<a href="'+re.escape(url)+r'"[^>]*>Read the German original</a>', '<a href="bambi-original-deutsch.html" hreflang="de">Read the German original on Ophelia’s Open Book</a>',new)
    if url in new or new.count('href="bambi-original-deutsch.html"')<3: raise ValueError("Not all English edition language links were updated")
    return new

def main():
    sections,total=fetch_sections()
    reader=make_reader()
    english=link_english()
    data={"title":"Bambi: Eine Lebensgeschichte aus dem Walde","author":"Felix Salten","language":"de","readOnly":True,"firstPublished":1923,"sourceEdition":1931,"source":SOURCE,"wordCount":total,"sections":sections}
    DEST.parent.mkdir(parents=True,exist_ok=True)
    DEST.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    READER.write_text(reader,encoding="utf-8")
    ENGLISH.write_text(english,encoding="utf-8")
    print("Complete locally hosted German edition and language links prepared.",flush=True)

if __name__=="__main__": main()
