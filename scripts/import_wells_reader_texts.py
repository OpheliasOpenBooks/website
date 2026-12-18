#!/usr/bin/env python3
"""Download complete public-domain HTML editions and prepare local reader JSON."""
from __future__ import annotations
import json, re, sys, time
from pathlib import Path
import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "public" / "books" / "wells"
OUT.mkdir(parents=True, exist_ok=True)
BOOKS = [
 {"slug":"kipps","title":"Kipps: The Story of a Simple Soul","author":"H. G. Wells","year":"1905","url":"https://www.gutenberg.org/cache/epub/39162/pg39162-images.html"},
 {"slug":"a-modern-utopia","title":"A Modern Utopia","author":"H. G. Wells","year":"1905","url":"https://www.gutenberg.org/cache/epub/6424/pg6424-images.html"},
 {"slug":"in-the-days-of-the-comet","title":"In the Days of the Comet","author":"H. G. Wells","year":"1906","url":"https://www.gutenberg.org/cache/epub/3797/pg3797-images.html"},
 {"slug":"the-war-in-the-air","title":"The War in the Air","author":"H. G. Wells","year":"1908","url":"https://www.gutenberg.org/cache/epub/780/pg780-images.html"},
 {"slug":"tono-bungay","title":"Tono-Bungay","author":"H. G. Wells","year":"1909","url":"https://www.gutenberg.org/cache/epub/718/pg718-images.html"},
 {"slug":"ann-veronica","title":"Ann Veronica","author":"H. G. Wells","year":"1909","url":"https://www.gutenberg.org/cache/epub/524/pg524-images.html"},
 {"slug":"the-history-of-mr-polly","title":"The History of Mr. Polly","author":"H. G. Wells","year":"1910","url":"https://www.gutenberg.org/cache/epub/7308/pg7308-images.html"},
 {"slug":"the-new-machiavelli","title":"The New Machiavelli","author":"H. G. Wells","year":"1911","url":"https://www.gutenberg.org/cache/epub/1047/pg1047-images.html"},
 {"slug":"marriage","title":"Marriage","author":"H. G. Wells","year":"1912","url":"https://www.gutenberg.org/cache/epub/35338/pg35338-images.html"},
 {"slug":"the-passionate-friends","title":"The Passionate Friends","author":"H. G. Wells","year":"1913","url":"https://www.gutenberg.org/files/30340/30340-h/30340-h.htm","min_words":30000},
 {"slug":"the-wife-of-sir-isaac-harman","title":"The Wife of Sir Isaac Harman","author":"H. G. Wells","year":"1914","url":"https://www.gutenberg.org/cache/epub/30855/pg30855-images.html"},
 {"slug":"the-world-set-free","title":"The World Set Free","author":"H. G. Wells","year":"1914","url":"https://www.gutenberg.org/cache/epub/1059/pg1059-images.html"},
 {"slug":"bealby-a-holiday","title":"Bealby: A Holiday","author":"H. G. Wells","year":"1915","url":"https://www.gutenberg.org/cache/epub/59769/pg59769-images.html"},
 {"slug":"boon","title":"Boon","author":"H. G. Wells (published as Reginald Bliss)","year":"1915","url":"https://www.gutenberg.org/cache/epub/34962/pg34962-images.html"},
 {"slug":"the-research-magnificent","title":"The Research Magnificent","author":"H. G. Wells","year":"1915","url":"https://www.gutenberg.org/cache/epub/1138/pg1138-images.html"},
 {"slug":"mr-britling-sees-it-through","title":"Mr. Britling Sees It Through","author":"H. G. Wells","year":"1916","url":"https://www.gutenberg.org/cache/epub/14060/pg14060-images.html"},
 {"slug":"the-soul-of-a-bishop","title":"The Soul of a Bishop","author":"H. G. Wells","year":"1917","url":"https://www.gutenberg.org/cache/epub/1269/pg1269-images.html"},
 {"slug":"joan-and-peter","title":"Joan and Peter: The Story of an Education","author":"H. G. Wells","year":"1918","url":"https://www.gutenberg.org/cache/epub/61426/pg61426-images.html"},
 {"slug":"the-undying-fire","title":"The Undying Fire","author":"H. G. Wells","year":"1919","url":"https://www.gutenberg.org/cache/epub/61547/pg61547-images.html"},
 {"slug":"the-secret-places-of-the-heart","title":"The Secret Places of the Heart","author":"H. G. Wells","year":"1922","url":"https://www.gutenberg.org/cache/epub/1734/pg1734-images.html"},
 {"slug":"men-like-gods","title":"Men Like Gods","author":"H. G. Wells","year":"1923","url":"https://www.gutenberg.net.au/ebooks02/0200221h.html"},
 {"slug":"the-dream","title":"The Dream","author":"H. G. Wells","year":"1924","url":"https://www.gutenberg.org/cache/epub/69394/pg69394-images.html"},
 {"slug":"christina-albertas-father","title":"Christina Alberta's Father","author":"H. G. Wells","year":"1925","url":"https://www.gutenberg.org/files/69410/69410-h/69410-h.htm"},
 {"slug":"the-world-of-william-clissold","title":"The World of William Clissold","author":"H. G. Wells","year":"1926","url":"https://mail.gutenberg.net.au/ebooks15/1500551h.html"},
 {"slug":"dante-alighieri","title":"Dante Alighieri","author":"Mary Shelley","year":"1835","url":"https://www.gutenberg.org/files/65030/old/65030-h/65030-h.htm","start_heading":"DANTE ALIGHIERI","end_heading":"PETRARCH","min_words":5000}
]
HEAD_RE = re.compile(r"^(?:CHAPTER|BOOK|PART|VOLUME|ACT|SCENE|PROLOGUE|EPILOGUE|PREFACE|INTRODUCTION|CONCLUSION|APPENDIX)\b", re.I)
def clean(s):
 s = re.sub(r"\s+", " ", s).strip()
 s = re.sub(r"\s*\{Pg\s*\d+\}\s*", " ", s, flags=re.I)
 s = re.sub(r"\s*\[\d+\]\s*", "", s)
 return s.strip()
def extract(book, html):
 soup = BeautifulSoup(html, "html.parser")
 nodes = soup.find_all(["h1","h2","h3","h4","h5","h6","p","blockquote"])
 items=[]
 active = not any("START OF THE PROJECT GUTENBERG EBOOK" in n.get_text(" ",strip=True).upper() for n in nodes)
 started = False if book.get("start_heading") else active
 stopped = False
 for node in nodes:
  txt=clean(node.get_text(" ",strip=True))
  if not txt: continue
  upper=txt.upper().strip(" .:*—-")
  if "START OF THE PROJECT GUTENBERG EBOOK" in upper:
   started=True; continue
  if "END OF THE PROJECT GUTENBERG EBOOK" in upper: break
  if book.get("start_heading") and upper == book["start_heading"]:
   started=True; items=[]; continue
  if not started: continue
  if book.get("end_heading") and upper == book["end_heading"]:
   stopped=True; break
  if re.fullmatch(r"(?:\{?PG\s*\d+\}?|\d{1,4})", upper): continue
  is_heading = node.name in {"h1","h2","h3","h4","h5","h6"} or (len(txt)<100 and HEAD_RE.match(txt))
  items.append(("heading" if is_heading else "p",txt))
 if book.get("start_heading") and not stopped:
  raise RuntimeError(f"Could not find end heading {book['end_heading']} for {book['title']}")
 sections=[]; current={"kind":"front","name":"Opening","paragraphs":[]}
 def flush():
  nonlocal current
  if current["paragraphs"]:
   sections.append(current)
  current={"kind":"chapter","name":"","paragraphs":[]}
 for kind,txt in items:
  if kind=="heading":
   if current["paragraphs"]: flush()
   current={"kind":"chapter","name":txt,"paragraphs":[]}
  else:
   if not current["name"]: current["name"]="Complete text"
   current["paragraphs"].append(txt)
 if current["paragraphs"]: sections.append(current)
 if not sections:
  raise RuntimeError(f"No readable paragraphs extracted for {book['title']}")
 words=sum(len(p.split()) for s in sections for p in s["paragraphs"])
 minimum=book.get("min_words",3000)
 if words < minimum:
  raise RuntimeError(f"{book['title']} looks incomplete: {words} words (minimum {minimum})")
 return sections,words

session=requests.Session()
session.headers.update({"User-Agent":"OpheliasOpenBooks/1.0 (public-domain literary reader; contact via GitHub repository)"})
for n,book in enumerate(BOOKS,1):
 target=OUT/f"{book['slug']}.json"
 print(f"[{n}/{len(BOOKS)}] Fetching {book['title']}",flush=True)
 response=session.get(book["url"],timeout=90)
 response.raise_for_status()
 sections,words=extract(book,response.text)
 data={"title":book["title"],"author":book["author"],"publication":book["year"],"source":book["url"],"word_count":words,"sections":sections}
 target.write_text(json.dumps(data,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
 print(f"  validated {words:,} words in {len(sections)} sections",flush=True)
 time.sleep(0.4)
print(f"Imported {len(BOOKS)} complete reading texts.")
