import hashlib,json,pathlib,re,subprocess,unicodedata,urllib.request,time
from bs4 import BeautifulSoup
root=pathlib.Path('.')
slug='the-nutcracker'
title='The Nutcracker and the Mouse-King'
author='E. T. A. Hoffmann'
desc='On Christmas Eve, young Maria discovers an enchanted nutcracker and journeys into a magical kingdom of toys and sweets.'
names=['Christmas Eve','The Gifts','The Favorite','Wonders upon Wonders','The Battle','The Sickness','The Story of the Hard Nut','The Story of the Hard Nut Continued','Conclusion of the Story of the Hard Nut','The Uncle and Nephew','The Victory','The Puppet Kingdom','The Capital','The Conclusion']
def clean(t):
 return re.sub(r'\s+',' ',unicodedata.normalize('NFC',t).replace('\u200b','').replace('\ufeff','').replace('\u00ad','')).strip()
def key(t):return re.sub(r'[^a-z0-9]','',t.casefold())
def get(url):
 for attempt in range(3):
  try:
   req=urllib.request.Request(url,headers={'User-Agent':'OpheliasOpenBooks/1.0 (public-domain library; https://github.com/OpheliasOpenBooks/website)'})
   with urllib.request.urlopen(req,timeout=45) as r:return r.read()
  except Exception:
   if attempt==2:raise
   time.sleep(2*(attempt+1))
sections=[];sources=[]
for i,name in enumerate(names,1):
 url='https://en.wikisource.org/wiki/Nutcracker_and_Mouse-King/Chapter_'+str(i)
 data=get(url);soup=BeautifulSoup(data,'html5lib')
 content=soup.select_one('.mw-parser-output')
 if content is None:content=soup.select_one('.prp-pages-output')
 assert content is not None,url
 for e in list(content.select('script,style,table,figure,figcaption,.ws-noexport,.noprint,.pagenum,.page-number,.pagenumber,.mw-editsection,.reference,.references,.ws-pagenum,.prp-pagequality,.header,.footer,.thumb,.pagequality,.ws-header,.ws-footer')):
  if e.parent:e.decompose()
 ps=[]
 for e in content.find_all(['p','h1','h2','h3','h4','h5','h6']):
  if e.find_parent(['p','table','figure']):continue
  t=clean(e.get_text())
  t=re.sub(r'\[\s*\d+\s*\]','',t).strip()
  if not t or key(t) in {key(name),key(title),'nutcrackerandmouseking','thenutcracker','theend','end','chapter'+str(i),'storyofthehardnut','thestoryofthehardnut'} or re.fullmatch(r'[\s*·—._-]+',t):continue
  if e.name!='p':continue
  ps.append(t)
 if i==1:
  start=next(j for j,p in enumerate(ps) if p.startswith('During the long, long day'))
  ps=ps[start:]
 if i==7:
  starts=[j for j,p in enumerate(ps) if key(p).startswith('pirlipatsmotherwasthewifeofaking')]
  ends=[j for j,p in enumerate(ps) if 'notabletoinventamousetrap' in key(p)]
  assert starts and ends, (i,'Chapter 7 boundaries missing',len(ps),[p[:100] for p in ps[:5]], [p[-100:] for p in ps[-3:]])
  ps=ps[starts[0]:ends[-1]+1]
  assert 'It happened that once upon a time' in ' '.join(ps) and sum(len(p.split()) for p in ps)>1400, (i,'Incomplete chapter 7')
 if i==14:
  start=next(j for j,p in enumerate(ps) if key(p).startswith('prrpuffitwent'))
  ps=ps[start:]
  end=next(j for j,p in enumerate(ps) if 'thosewhowillonlyhaveeyesforthem' in key(p))
  ps=ps[:end+1]
  assert key(ps[-1]).endswith('thosewhowillonlyhaveeyesforthem'),repr(ps[-1][-300:])
 print('Chapter',i,'paragraphs',len(ps),'words',sum(len(p.split()) for p in ps),flush=True)
 assert len(ps)>=5 and sum(len(p.split()) for p in ps)>300,(i,name,len(ps))
 assert not any('\ufffd' in p or 'Retrieved from' in p or 'Wikisource' in p for p in ps),name
 sections.append(dict(name=name,paragraphs=ps));sources.append((url,hashlib.sha256(data).hexdigest()))
counts=[sum(len(p.split()) for p in x['paragraphs']) for x in sections]
assert len(sections)==14 and sum(counts)>12000,counts
assert sections[0]['paragraphs'][0].startswith('During the long, long day')
def write(path,s):
 p=root/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,encoding='utf-8')
reader=(root/'pollyanna.html').read_text(encoding='utf-8')
reader=reader.replace('Pollyanna',title).replace('Eleanor H. Porter',author).replace('1913','1853').replace('pollyanna-cover.webp','historical-cover-fallback.svg').replace('pollyanna',slug).replace('A spirited orphan introduces her neighbors to the Glad Game.',desc)
reader=reader.replace('1853 · United States','1816 · Germany · English translation, 1853')
reader=reader.replace('const EXPECTED_SECTIONS=31;','const EXPECTED_SECTIONS=14;').replace("$('story-figure').hidden=state.page!==0;","$('story-figure').hidden=true;")
reader=reader.replace('Watercolor cover for','Cover for').replace('return introduction.concat(body).map','return introduction.concat(body, state.page===pages.length-1?[\'The End.\']:[]).map')
reader=reader.replace('<meta property="og:type" content="article">','<meta property="og:type" content="article">\n<meta property="og:url" content="https://opheliasopenbooks.github.io/website/'+slug+'.html">') if 'property="og:url"' not in reader else reader
reader=re.sub(r'<div class="source">[\s\S]*?</div>','<div class="source">Original German work, 1816. English translation by Mrs. St. Simon, New York: D. Appleton &amp; Company, 1853. Complete public-domain text, transcribed by Wikisource contributors (CC BY-SA); source attribution in <a href="SOURCES-the-nutcracker.md">edition notes</a>. Text hosted by Ophelia’s Open Book. <a href="childrens-library.html#shelf-2">Return to Children’s Library</a>.</div>',reader,count=1)
assert 'Pollyanna' not in reader and 'pollyanna' not in reader and 'Eleanor H. Porter' not in reader
assert 'const EXPECTED_SECTIONS=14;' in reader and 'preferredEnglishVoices' in reader and 'The End.' in reader
for js in re.findall(r'<script>([\s\S]*?)</script>',reader):subprocess.run(['node','--check','-'],input=js,text=True,check=True)
page=(root/'childrens-library.html').read_text(encoding='utf-8')
cat=(root/'catalog.html').read_text(encoding='utf-8')
assert slug+'.html' not in page and slug+'.html' not in cat and not (root/(slug+'.html')).exists()
card=f'<article class="book-card"><a class="children-cover" href="{slug}.html" tabindex="-1" aria-hidden="true"><img src="public/art/historical-cover-fallback.svg" alt="" loading="lazy" decoding="async"></a><div class="book-info"><span class="genre">Germany · English translation</span><h3>{title}</h3><p class="author">{author} · Translated by Mrs. St. Simon</p><p class="publication">1816 · Germany; English edition 1853 · New York, United States</p><p class="blurb">{desc}</p><div class="book-actions"><a class="read-button" href="{slug}.html">Read &amp; Listen <span aria-hidden="true">→</span></a></div></div></article>'
m=re.search(r'(<section class="shelf" id="shelf-2"[^>]*>[\s\S]*?<div class="catalog-grid">)',page)
assert m,'Fairy tale shelf missing'
page=page[:m.end()]+card+'\n'+page[m.end():]
entry=json.dumps(dict(title=title,author=author+' · 1816 (English translation 1853)',href=slug+'.html',image='public/art/historical-cover-fallback.svg',alt='Temporary cover',description=desc,genre='Children’s Fiction · Fairy Tales'),ensure_ascii=False)
assert 'const catalogOnlyBooks=[' in cat
cat=cat.replace('const catalogOnlyBooks=[','const catalogOnlyBooks=[\n '+entry+',',1)
write('public/books/'+slug+'.json',json.dumps(dict(title=title,author=author,translator='Mrs. St. Simon',language='en',readOnly=False,sections=sections),ensure_ascii=False,indent=2)+'\n')
write('sources/'+slug+'-transcription.txt','\n\n'.join(x['name']+'\n\n'+'\n\n'.join(x['paragraphs']) for x in sections)+'\n')
write('SOURCES-'+slug+'.md','# '+title+'\n\nE. T. A. Hoffmann, 1816; Nutcracker and Mouse-King, translated from German by Mrs. St. Simon, New York: D. Appleton & Company, 1853. Public domain in the United States. Source transcription by Wikisource contributors, CC BY-SA 4.0, revision histories and attribution at the source links below. Complete 14 chapters; page furniture and illustrations excluded; original printed spelling retained. Narration review pending. Word counts: '+str(counts)+'.\n\n'+'\n'.join('- '+u+' (SHA256 '+h+')' for u,h in sources)+'\n')
write(slug+'.html',reader);write('childrens-library.html',page);write('catalog.html',cat)
print('Validated',len(sections),'sections:',counts,flush=True)
