#!/usr/bin/env python3
"""Import editor-approved children's classics. No external reader dependencies."""
import json, re, html, pathlib, urllib.request, hashlib, subprocess
from concurrent.futures import ThreadPoolExecutor
ROOT=pathlib.Path('.')
WORKS=json.loads("[[\"the-tale-of-peter-rabbit\",\"The Tale of Peter Rabbit\",\"Beatrix Potter\",14838,\"1902 (privately printed 1901)\",\"London, England, United Kingdom\",350,\"Peter sneaks into Mr. McGregor’s garden, where a tempting feast becomes a perilous adventure.\",1],[\"the-tale-of-squirrel-nutkin\",\"The Tale of Squirrel Nutkin\",\"Beatrix Potter\",14872,\"1903\",\"London, England, United Kingdom\",350,\"A mischievous squirrel tests the patience of an owl with riddles.\",1],[\"the-tailor-of-gloucester\",\"The Tailor of Gloucester\",\"Beatrix Potter\",14868,\"1903 (private edition 1902)\",\"London, England, United Kingdom\",800,\"A poor tailor receives unexpected help from tiny friends at Christmas.\",1],[\"the-tale-of-benjamin-bunny\",\"The Tale of Benjamin Bunny\",\"Beatrix Potter\",14407,\"1904\",\"London, England, United Kingdom\",350,\"Peter and Benjamin return to the garden to retrieve Peter’s clothes.\",1],[\"the-tale-of-two-bad-mice\",\"The Tale of Two Bad Mice\",\"Beatrix Potter\",45264,\"1904\",\"London, England, United Kingdom\",350,\"Two mice discover a dollhouse and wreak havoc when its miniature feast disappoints them.\",1],[\"the-tale-of-mrs-tiggy-winkle\",\"The Tale of Mrs. Tiggy-Winkle\",\"Beatrix Potter\",15137,\"1905\",\"London, England, United Kingdom\",350,\"Lucie discovers a little laundress who cares for the woodland animals.\",1],[\"the-tale-of-mr-jeremy-fisher\",\"The Tale of Mr. Jeremy Fisher\",\"Beatrix Potter\",15077,\"1906\",\"London, England, United Kingdom\",350,\"A frog’s fishing expedition takes an unexpected turn.\",1],[\"the-tale-of-tom-kitten\",\"The Tale of Tom Kitten\",\"Beatrix Potter\",14837,\"1907\",\"London, England, United Kingdom\",350,\"Three lively kittens struggle to keep their party clothes neat.\",1],[\"the-tale-of-jemima-puddle-duck\",\"The Tale of Jemima Puddle-Duck\",\"Beatrix Potter\",14814,\"1908\",\"London, England, United Kingdom\",350,\"A duck looking for a nesting place meets a suspiciously helpful stranger.\",1],[\"the-tale-of-the-flopsy-bunnies\",\"The Tale of the Flopsy Bunnies\",\"Beatrix Potter\",14220,\"1909\",\"London, England, United Kingdom\",350,\"A family of young rabbits falls asleep after a feast of lettuce.\",1],[\"little-men\",\"Little Men\",\"Louisa May Alcott\",2788,\"1871\",\"United States\",30000,\"Jo and her family open Plumfield to a lively group of boys learning kindness and responsibility.\",3],[\"jos-boys\",\"Jo’s Boys\",\"Louisa May Alcott\",3499,\"1886\",\"United States\",30000,\"The Plumfield children face the hopes and challenges of adulthood.\",3],[\"little-lord-fauntleroy\",\"Little Lord Fauntleroy\",\"Frances Hodgson Burnett\",479,\"1886\",\"United States\",25000,\"A generous American boy discovers that he is heir to an English earldom.\",3],[\"a-little-princess\",\"A Little Princess\",\"Frances Hodgson Burnett\",23711,\"1905\",\"United States\",30000,\"Sara Crewe holds on to her imagination and generosity when her fortunes change.\",3],[\"the-railway-children\",\"The Railway Children\",\"E. Nesbit\",1874,\"1906\",\"United Kingdom\",25000,\"Three children find friendship and adventure beside a country railway.\",3],[\"pollyanna\",\"Pollyanna\",\"Eleanor H. Porter\",1450,\"1913\",\"United States\",30000,\"A spirited orphan introduces her neighbors to the Glad Game.\",3],[\"pollyanna-grows-up\",\"Pollyanna Grows Up\",\"Eleanor H. Porter\",6100,\"1915\",\"United States\",30000,\"Pollyanna faces new friendships and responsibilities as she grows older.\",3],[\"a-wonder-book\",\"A Wonder-Book for Girls and Boys\",\"Nathaniel Hawthorne\",32242,\"1851 (title page dated 1852)\",\"United States\",20000,\"A storyteller shares imaginative retellings of Greek myths.\",2],[\"tanglewood-tales\",\"Tanglewood Tales\",\"Nathaniel Hawthorne\",976,\"1853\",\"United States\",25000,\"Greek heroes, monsters and ancient adventures come to life in six retold myths.\",2],[\"the-water-babies\",\"The Water-Babies\",\"Charles Kingsley\",1018,\"1863\",\"United Kingdom\",25000,\"A young chimney sweep discovers an extraordinary underwater world.\",2],[\"the-blue-fairy-book\",\"The Blue Fairy Book\",\"Andrew Lang (editor)\",503,\"1889\",\"United Kingdom\",30000,\"A treasury of traditional tales drawn from many places.\",2],[\"the-red-fairy-book\",\"The Red Fairy Book\",\"Andrew Lang (editor)\",540,\"1890\",\"United Kingdom\",30000,\"Enchanted journeys and magical adventures drawn from European and other traditions.\",2],[\"the-green-fairy-book\",\"The Green Fairy Book\",\"Andrew Lang (editor)\",7277,\"1892\",\"United Kingdom\",30000,\"A collection of wondrous stories, clever heroes and strange enchantments.\",2],[\"the-yellow-fairy-book\",\"The Yellow Fairy Book\",\"Andrew Lang (editor)\",640,\"1894\",\"United Kingdom\",30000,\"A collection of folktales from many cultures, including stories of Hans Christian Andersen.\",2],[\"the-story-of-doctor-dolittle\",\"The Story of Doctor Dolittle\",\"Hugh Lofting\",501,\"1920\",\"United States\",12000,\"A doctor learns to speak with animals and travels on an unusual expedition.\",2],[\"the-children-of-the-new-forest\",\"The Children of the New Forest\",\"Frederick Marryat\",6471,\"1847\",\"United Kingdom\",40000,\"Four children seek refuge in the forest during the English Civil War.\",4],[\"hans-brinker\",\"Hans Brinker; or, The Silver Skates\",\"Mary Mapes Dodge\",764,\"1865\",\"United States\",35000,\"In the Netherlands, Hans and Gretel dream of entering a skating race.\",4],[\"the-story-of-king-arthur-and-his-knights\",\"The Story of King Arthur and His Knights\",\"Howard Pyle\",60184,\"1903\",\"United States\",40000,\"Arthur and his knights undertake adventures of chivalry and courage.\",4]]")
TEMPLATE=(ROOT/'the-gift-of-the-magi.html').read_text()
def esc(s): return html.escape(str(s),quote=True)
def write(path,content):
 p=ROOT/path; p.parent.mkdir(parents=True,exist_ok=True); p.write_text(content,encoding='utf-8')
def download(w):
 slug,title,author,num,year,country,minwords,desc,shelf=w
 urls=[f'https://www.gutenberg.org/cache/epub/{num}/pg{num}.txt',f'https://www.gutenberg.org/files/{num}/{num}-0.txt',f'https://gutenberg.pglaf.org/cache/epub/{num}/pg{num}.txt']
 for url in urls:
  try:
   req=urllib.request.Request(url,headers={'User-Agent':'OpheliasOpenBook/1.0 historic text import'})
   with urllib.request.urlopen(req,timeout=35) as response: raw=response.read(8_000_001).decode('utf-8-sig')
   raw=raw.replace('\r\n','\n').replace('\r','\n')
   start=re.search(r'(?im)^\*{3}\s*START OF (?:THE|THIS) PROJECT GUTENBERG EBOOK[^\n]*\*{3}\s*$',raw)
   end=re.search(r'(?im)^\*{3}\s*END OF (?:THE|THIS) PROJECT GUTENBERG EBOOK[^\n]*\*{3}\s*$',raw)
   if not start or not end or end.start()<=start.end(): raise ValueError('missing edition boundaries')
   body=raw[start.end():end.start()].strip()
   if len(body.split())<minwords: raise ValueError('source too short')
   # Verify identity in title/metadata; normalize punctuation to avoid variant typography.
   norm=lambda s: re.sub(r'[^a-z0-9]','',s.lower())
   head=norm(raw[:min(start.end()+10000,len(raw))])
   if norm(author.split(' (')[0].split()[-1]) not in head: raise ValueError('author not confirmed')
   if not any(norm(t) in head for t in [title,title.split(';')[0],title.split(' for ')[0],title.replace('’',"'")]): 
    if not all(norm(t) in head for t in re.findall(r'[A-Za-z]{4,}',title)[:3]): raise ValueError('title not confirmed')
   return w,raw,body,url
  except Exception as e: print(slug,url,e,flush=True)
 raise ValueError('no verified source for '+slug)
def sections_for(body,title):
 # Preserve a complete archival transcription separately; omit only visual labels,
 # modern transcriber notes, and plain-text emphasis marks from spoken copy.
 body=re.sub(r'(?is)\[Illustration(?::.*?)?\]','',body)
 body=re.sub(r'(?im)^\s*\[?Transcriber[’\x27]s notes?\]?\s*:?\s*$[\s\S]*\Z','',body) if re.search(r'(?im)^\s*\[?Transcriber[’\x27]s notes?\]?\s*:?\s*$',body[max(0,len(body)*9//10):]) else body
 body=re.sub(r'_([^_\n]+)_',r'\1',body)
 blocks=[x.strip() for x in re.split(r'\n\s*\n+',body) if x.strip()]
 parts=[]; name='Opening pages'; paras=[]
 def flush():
  nonlocal paras
  if paras: parts.append({'name':name,'paragraphs':paras});paras=[]
 for block in blocks:
  p=re.sub(r'\s+',' ',block).strip()
  if not p: continue
  if re.fullmatch(r'(?i)(?:chapter\s+(?:[ivxlcdm]+|\d+)(?:[. :—-]+[^.]{0,90})?|preface|introduction|dedication|epilogue)',p) and len(p)<115:
   flush();name=p
  # Keep all original paragraph content, including headings and front matter.
  paras.append(p)
 flush()
 return parts
def reader(w,n):
 slug,title,author,num,year,country,minwords,desc,shelf=w
 # Reuse existing narration engine, controls and storage behavior; no new reader implementation.
 t=TEMPLATE
 t=re.sub(r'<figure id="story-figure">[\s\S]*?</figure>', '<figure id="story-figure" hidden><img src="public/art/historical-cover-fallback.svg" alt="" loading="lazy"></figure>',t,count=1)
 t=re.sub(r' // Page 2: Della[\s\S]*?(?= \$\(\x27poem-end\x27\))','\n ',t,count=1)
 t=t.replace("$('story-figure').hidden=state.page!==0;","$('story-figure').hidden=true;")
 t=t.replace('The Gift of the Magi',esc(title)).replace('the-gift-of-the-magi',slug).replace('O. Henry',esc(author)).replace('1905',esc(year))
 t=t.replace('On Christmas Eve, a young couple each makes a secret sacrifice to buy a gift for the other.',esc(desc))
 t=re.sub(r'<p class="byline">.*?</p>',f'<p class="byline">{esc(author)} · {esc(year)} · {esc(country)}</p>',t,count=1)
 t=re.sub(r'<div class="source">[\s\S]*?</div>',f'<div class="source">Original publication: {esc(country)}, {esc(year)}. Source: Project Gutenberg ebook {num}. Public domain in the United States. Text hosted by Ophelia’s Open Book. <a href="childrens-library.html">Return to Children’s Library</a>.</div>',t,count=1)
 t=re.sub(r'<div class="load hidden" id="loadbox">[\s\S]*?</div>','<div class="load hidden" id="loadbox"><strong>Unable to load the local text</strong><p>Please refresh this page to try again.</p></div>',t,count=1)
 t=t.replace('const EXPECTED_SECTIONS=1;',f'const EXPECTED_SECTIONS={n};')
 t=t.replace('Select story','Select chapter or story').replace('for="section">Story','for="section">Chapter or story')
 t=t.replace('public/art/'+slug+'-title-plate.svg','public/art/historical-cover-fallback.svg')
 t=re.sub(r'\.json\?v=[a-z0-9]+', '.json',t)
 t=t.replace('clamp(29px,3.6vw,12px)','clamp(29px,3.6vw,48px)')
 # JS literals may contain apostrophes: title replacement within JS is escaped below.
 if title.find("'")>=0: raise ValueError('ASCII apostrophe in title')
 return t
def card(w):
 slug,title,author,num,year,country,minwords,desc,shelf=w
 return f'<article class="book-card"><a class="children-cover" href="{slug}.html" tabindex="-1" aria-hidden="true"><img src="public/art/historical-cover-fallback.svg" alt="" loading="lazy" decoding="async"></a><div class="book-info"><h3>{esc(title)}</h3><p class="author">{esc(author)}</p><p class="publication">{esc(year)} · {esc(country)}</p><p class="blurb">{esc(desc)}</p><div class="book-actions"><a class="read-button" href="{slug}.html">Read &amp; Listen <span aria-hidden="true">→</span></a></div></div></article>'
def main():
 page=(ROOT/'childrens-library.html').read_text()
 cat=(ROOT/'catalog.html').read_text()
 completed=[]; failures=[]
 with ThreadPoolExecutor(max_workers=4) as pool:
  futures=[pool.submit(download,w) for w in WORKS]
  for w,f in zip(WORKS,futures):
   slug,title,author,num,year,country,minwords,desc,shelf=w
   try:
    if (ROOT/(slug+'.html')).exists(): raise ValueError('existing reader; will not overwrite')
    _,raw,body,url=f.result()
    parts=sections_for(body,title)
    count=sum(len(p.split()) for s in parts for p in s['paragraphs'])
    if not parts or count<minwords: raise ValueError('cleaned text too short')
    # Validate reader JS syntax before writing its public listing.
    rendered=reader(w,len(parts))
    scripts=re.findall(r'<script>([\s\S]*?)</script>',rendered)
    if not scripts: raise ValueError('reader script missing')
    for js in scripts:
     subprocess.run(['node','--check','-'],input=js,text=True,check=True,capture_output=True)
    write('public/books/'+slug+'.json',json.dumps({'title':title,'author':author,'language':'en','readOnly':False,'sections':parts},ensure_ascii=False))
    write('sources/'+slug+'-gutenberg.txt',raw)
    write('SOURCES-'+slug+'.md',f'# {title}\n\nAuthor: {author}\n\nFirst publication: {year}, {country}.\n\nSource: {url} (Project Gutenberg ebook {num}; U.S. public domain).\n\nOriginal source SHA-256: {hashlib.sha256(raw.encode()).hexdigest()}.\n\nReading copy: {count} words, {len(parts)} sections; original transcription preserved separately. Visual placeholders and emphasis markup removed; chapter and story segmentation requires editorial review.\n\nNo external reading dependency.\n')
    write(slug+'.html',rendered)
    # Add to the appropriate shelf and to catalog-only list.
    anchor=f'<section class="shelf" id="shelf-{shelf}"'
    i=page.index(anchor); j=page.index('</div></section>',i)
    page=page[:j]+'\n'+card(w)+page[j:]
    entry=json.dumps({'title':title,'author':author+' · '+year,'href':slug+'.html','image':'public/art/historical-cover-fallback.svg','alt':'Decorative title placeholder','description':desc,'genre':'Children’s Classics'},ensure_ascii=False)
    cat=cat.replace('const catalogOnlyBooks=[','const catalogOnlyBooks=[\n '+entry+',',1)
    completed.append(slug);print('Imported',title,count,len(parts),flush=True)
   except Exception as e: failures.append(slug);print('FAILED',slug,str(e),flush=True)
 if 'the-tale-of-peter-rabbit' in completed:
  page=re.sub(r'<section class="upcoming">[\s\S]*?</section>','',page,count=1)
 if 'merry-adventures-of-robin-hood.html' not in page and (ROOT/'merry-adventures-of-robin-hood.html').exists():
  robin=['merry-adventures-of-robin-hood','The Merry Adventures of Robin Hood','Howard Pyle',964,'1883','United States',0,'Robin Hood gathers his Merry Men in Sherwood Forest.',4]
  i=page.index('<section class="shelf" id="shelf-4"');j=page.index('</div></section>',i);page=page[:j]+'\n'+card(robin)+page[j:]
 page=re.sub(r'(<p id="count" aria-live="polite">)\d+',lambda m:m.group(1)+str(page.count('class="book-card"')),page,count=1)
 write('childrens-library.html',page);write('catalog.html',cat)
 write('editorial/children-import-results.json',json.dumps({'imported':completed,'failed':failures,'deferred':['the-swiss-family-robinson (original German edition and exact English translation require separate verification)']},indent=2))
 if not completed: raise SystemExit('No new books passed source and reader checks')
if __name__=='__main__':main()
