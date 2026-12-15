import hashlib,json,pathlib,re,subprocess,unicodedata,urllib.request
from bs4 import BeautifulSoup
root=pathlib.Path('.')
slug='pinocchio-it'
title='Le avventure di Pinocchio'
author='Carlo Collodi'
desc='Le avventure di un burattino di legno, tra incontri straordinari, disavventure e il desiderio di diventare un bambino vero.'
urls=['https://www.gutenberg.org/cache/epub/52484/pg52484-images.html','https://www.gutenberg.org/files/52484/52484-h/52484-h.htm']
def clean(s):
 return re.sub(r'\s+',' ',unicodedata.normalize('NFC',s)).strip()
def roman(n):
 out=''
 for value,symbol in [(10,'X'),(9,'IX'),(5,'V'),(4,'IV'),(1,'I')]:
  while n>=value:out+=symbol;n-=value
 return out
romans=[roman(n) for n in range(1,37)]
def parse(data):
 soup=BeautifulSoup(data,'html.parser')
 for el in soup.select('script,style,nav,figure,figcaption,.figcenter,.figleft,.figright,.caption,.pagenum,.pageNum,.footnote,.fnanchor,.footnotes'):
  if el.parent:el.decompose()
 sections=[]
 for el in soup.find_all(['h2','h3','p']):
  txt=clean(el.get_text())
  txt=re.sub(r'\[\s*\d+\s*\]','',txt).strip()
  if not txt:continue
  if el.name in ('h2','h3'):
   if sections and re.match(r'^INDICE\b',txt,re.I):break
   m=re.match(r'^([IVXLCDM]+)\.?\s*(.*)$',txt,re.S)
   if not m:continue
   if len(sections)<36 and m.group(1)==romans[len(sections)]:
    n=len(sections)+1
    subtitle=m.group(2).strip(' .')
    sections.append({'name':f'Capitolo {n}'+(' — '+subtitle if subtitle else ''),'paragraphs':[]})
   elif sections:raise ValueError('Unexpected chapter: '+txt)
   continue
  if not sections:continue
  if len(sections)==36 and re.fullmatch(r'FINE\.?',txt,re.I):break
  if re.fullmatch(r'[\s*·—._-]+',txt):continue
  if el.find_parent(['figure','table','nav']):continue
  sections[-1]['paragraphs'].append(txt)
 counts=[sum(len(p.split()) for p in s['paragraphs']) for s in sections]
 assert len(sections)==36 and min(counts)>200 and sum(counts)>34000,counts
 assert "C'era una volta" in ' '.join(sections[0]['paragraphs'][:5])
 assert "ragazzino perbene" in sections[-1]['paragraphs'][-1],sections[-1]['paragraphs'][-1]
 assert not any('\ufffd' in p or 'PROJECT GUTENBERG' in p for s in sections for p in s['paragraphs'])
 return sections,counts
for url in urls:
 try:
  req=urllib.request.Request(url,headers={'User-Agent':'OpheliasOpenBooks/1.0 (historical literature library)'})
  with urllib.request.urlopen(req,timeout=50) as res:data=res.read()
  sections,counts=parse(data);break
 except Exception as exc:print(url,repr(exc),flush=True)
else:raise RuntimeError('No validated complete text')
def write(path,s):
 p=root/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,encoding='utf-8')
reader=(root/'cuore-it.html').read_text(encoding='utf-8')
old_desc='Il diario di Enrico Bottini, un ragazzo di Torino, tra scuola, amicizia, famiglia e racconti mensili.'
reader=reader.replace('Cuore',title).replace('Edmondo De Amicis',author).replace('1886','1883').replace('cuore-it',slug).replace(old_desc,desc)
reader=re.sub(r'const EXPECTED_SECTIONS=\d+;', 'const EXPECTED_SECTIONS=36;',reader)
reader=re.sub(r'(\.json)\?v=[0-9a-f]+',r'\1',reader)
reader=re.sub(r'<div class="source">[\s\S]*?</div>','<div class="source">Firenze, Italia, 1883. Testo integrale dell’edizione R. Bemporad &amp; Figlio, 1902, dalla trascrizione di Barbara Magni (Project Gutenberg, n. 52484). Trentasei capitoli; testo storico di pubblico dominio negli Stati Uniti. <a href="childrens-library.html#italian-books">Torna alla biblioteca per ragazzi</a>.</div>',reader,count=1)
assert 'EXPECTED_SECTIONS=36' in reader and "u.lang=voice?.lang||'it-IT'" in reader and 'Edmondo De Amicis' not in reader
for js in re.findall(r'<script>([\s\S]*?)</script>',reader):subprocess.run(['node','--check','-'],input=js,text=True,check=True)
page=(root/'childrens-library.html').read_text(encoding='utf-8')
cat=(root/'catalog.html').read_text(encoding='utf-8')
assert slug+'.html' not in page and slug+'.html' not in cat and not (root/(slug+'.html')).exists()
card=f'<article class="book-card"><a class="children-cover" href="{slug}.html" tabindex="-1" aria-hidden="true"><img src="public/art/historical-cover-fallback.svg" alt="" loading="lazy" decoding="async"></a><div class="book-info"><span class="genre">Italia · Italiano</span><h3>{title}</h3><p class="author">{author}</p><p class="publication">Firenze, Italia · 1883 (ed. 1902)</p><p class="blurb">{desc}</p><div class="book-actions"><a class="read-button" href="{slug}.html">Leggi e ascolta →</a></div></div></article>'
assert '<!-- ITALIAN_BOOKS -->' in page
page=page.replace('<!-- ITALIAN_BOOKS -->',card+'\n<!-- ITALIAN_BOOKS -->',1)
entry=json.dumps(dict(title=title,author=author+' · 1883',href=slug+'.html',image='public/art/historical-cover-fallback.svg',alt='Copertina provvisoria',description=desc,genre='International Literature · Italiano'),ensure_ascii=False)
assert 'const catalogOnlyBooks=[' in cat
cat=cat.replace('const catalogOnlyBooks=[','const catalogOnlyBooks=[\n '+entry+',',1)
write('public/books/'+slug+'.json',json.dumps(dict(title=title,author=author,language='it',readOnly=False,sections=sections),ensure_ascii=False,indent=2)+'\n')
write('sources/'+slug+'-transcription.txt','\n\n'.join(s['name']+'\n\n'+'\n\n'.join(s['paragraphs']) for s in sections)+'\n')
write('SOURCES-'+slug+'.md',f'# {title}\n\nCarlo Collodi (1826–1890). First book edition Florence, 1883; this text from Florence, R. Bemporad & Figlio, 1902. Public-domain text transcribed by Barbara Magni from Internet Archive scans, ebook 52484. Source {url}; SHA256 {hashlib.sha256(data).hexdigest()}. Original historical spelling retained; page markers, image captions, index and electronic edition apparatus omitted; Roman chapter numerals rendered as Arabic numerals for narration. Chapter word counts: {counts}. Device narration review pending.\n')
write(slug+'.html',reader);write('childrens-library.html',page);write('catalog.html',cat)
print('Validated 36 Italian chapters:',counts,flush=True)
