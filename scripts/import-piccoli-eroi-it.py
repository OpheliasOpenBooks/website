import hashlib,json,pathlib,re,subprocess,unicodedata,urllib.request
from bs4 import BeautifulSoup
root=pathlib.Path('.')
slug='piccoli-eroi-it'
title='Piccoli eroi'
author='Virginia Treves (Cordelia)'
desc='I ragazzi della famiglia Morandi trascorrono l’autunno in campagna, imparando dalla sorella Maria il valore del coraggio, della generosità e dei piccoli eroismi quotidiani.'
names=["La famiglia Morandi","Gli esami","Mario e Vittorio","La cucitrice di biancheria","In campagna","L'ideale di Carlo","I racconti di Maria","La figlia del cantoniere","Una passeggiata","Serate in famiglia","Il procaccia","La fiera","Lettera di Angiola alla signora Merli","Ricordi della fiera","Tom e Frida","Le ricette di Maria","Eroismo di Vittorio","La famiglia Guerini","Una piccola fata","La festa campestre","Dopo la festa","Carmela","Visita allo stabilimento Guerini","La macchina fotografica","Partenza di Angiolina","L'eroe della montagna","Sciopero allo stabilimento Guerini","Don Vincenzo","Dopo la burrasca","L'eroe dell'officina","Ultimi giorni"]
urls=['https://www.gutenberg.org/cache/epub/22503/pg22503-images.html','https://www.gutenberg.org/files/22503/22503-h/22503-h.htm']
def clean(t):return re.sub(r'\s+',' ',unicodedata.normalize('NFC',t)).strip()
def key(t):return re.sub(r'[^a-z0-9]','',unicodedata.normalize('NFKD',t.casefold()).encode('ascii','ignore').decode())
def parse(data):
 soup=BeautifulSoup(data,'html.parser')
 for el in list(soup.select('script,style,nav,figure,figcaption,.figcenter,.figleft,.figright,.caption,.pagenum,.pageNum,.footnote,.fnanchor,.footnotes')):
  if el.parent:el.decompose()
 sections=[];pref=[]
 for el in soup.find_all(['h1','h2','h3','h4','h5','h6','p','div','pre','blockquote']):
  if el.name in ('div','blockquote') and el.find(['p','div','pre','blockquote','h1','h2','h3','h4','h5','h6']):continue
  if el.find_parent(['p','pre','table','figure']):continue
  txt=clean(el.get_text())
  txt=re.sub(r'\[\s*\d+\s*\]','',txt).replace('_','').strip()
  if not txt:continue
  k=key(txt)
  if not sections and (txt.startswith('Questo libro è la semplice storia') or txt.startswith('Le allegre scampagnate') or txt.startswith('Questo libro è dedicato')):pref.append(txt);continue
  if sections and k in ('fine','indice') and (el.name.startswith('h') or len(sections)==len(names)):break
  if len(sections)<len(names):
   expected=names[len(sections)]
   valid={key(expected)}
   if expected=='Ricordi della fiera':valid.add(key('Ricordi della fiera (dal taccuino di Vittorio)'))
   if k in valid:
    label=expected+(' (dal taccuino di Vittorio)' if expected=='Ricordi della fiera' else '')
    sections.append({'name':label,'paragraphs':[]})
    continue
  if not sections:continue
  if re.fullmatch(r'[\s*·—._-]+',txt):continue
  if el.name=='pre':
   sections[-1]['paragraphs'].extend(re.sub(r'\s+',' ',p).replace('_','').strip() for p in re.split(r'\n\s*\n',el.get_text()) if p.strip())
  elif 'poem' in el.get('class',[]):
   sections[-1]['paragraphs'].append('\n'.join(clean(x) for x in el.get_text('\n').splitlines() if clean(x)))
  else:sections[-1]['paragraphs'].append(txt)
 assert len(sections)==len(names),(len(sections),[x['name'] for x in sections])
 counts=[sum(len(p.split()) for p in x['paragraphs']) for x in sections]
 assert min(counts)>100 and sum(counts)>30000,counts
 assert [key(x['name'].split(' (dal taccuino')[0]) for x in sections]==[key(n) for n in names]
 assert 'Il ciarlatano' in ' '.join(sections[13]['paragraphs'][:3]).title().replace('Il Ciarlatano','Il ciarlatano')
 assert 'Prima di spedirti la lettera' in ' '.join(sections[12]['paragraphs'])
 assert 'Appena il signor Morandi' in sections[0]['paragraphs'][0]
 assert 'sono tanto felice' in sections[-1]['paragraphs'][-1]
 assert len(pref)>=2 and 'nove ai quattordici' in ' '.join(pref)
 assert not any('\ufffd' in p or 'PROJECT GUTENBERG' in p for x in sections for p in x['paragraphs'])
 return [{'name':'Prefazione','paragraphs':pref}]+sections,counts
for url in urls:
 try:
  req=urllib.request.Request(url,headers={'User-Agent':'OpheliasOpenBooks/1.0 (historical literature library)'})
  with urllib.request.urlopen(req,timeout=50) as r:data=r.read()
  sections,counts=parse(data);break
 except Exception as e:print(url,repr(e),flush=True)
else:raise RuntimeError('No validated complete text')
def write(path,s):
 p=root/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,encoding='utf-8')
reader=(root/'cuore-it.html').read_text(encoding='utf-8')
reader=reader.replace('Cuore',title).replace('Edmondo De Amicis',author).replace('1886','1892').replace('cuore-it',slug).replace('Il diario di Enrico Bottini, un ragazzo di Torino, tra scuola, amicizia, famiglia e racconti mensili.',desc)
reader=re.sub(r'const EXPECTED_SECTIONS=\d+;',f'const EXPECTED_SECTIONS={len(sections)};',reader)
reader=re.sub(r'(\.json)\?v=[0-9a-f]+',r'\1',reader)
reader=re.sub(r'<div class="source">[\s\S]*?</div>','<div class="source">Milano, Italia, Fratelli Treves, 1892. Testo storico integrale di Virginia Treves, nota come Cordelia, da Project Gutenberg n. 22503, di pubblico dominio negli Stati Uniti. <a href="childrens-library.html#italian-books">Torna alla biblioteca per ragazzi</a>.</div>',reader,count=1)
assert "u.lang=voice?.lang||'it-IT'" in reader and 'Edmondo De Amicis' not in reader
for js in re.findall(r'<script>([\s\S]*?)</script>',reader):subprocess.run(['node','--check','-'],input=js,text=True,check=True)
page=(root/'childrens-library.html').read_text(encoding='utf-8')
cat=(root/'catalog.html').read_text(encoding='utf-8')
assert slug+'.html' not in page and slug+'.html' not in cat and not (root/(slug+'.html')).exists()
card=f'<article class="book-card"><a class="children-cover" href="{slug}.html" tabindex="-1" aria-hidden="true"><img src="public/art/historical-cover-fallback.svg" alt="" loading="lazy" decoding="async"></a><div class="book-info"><span class="genre">Italia · Italiano</span><h3>{title}</h3><p class="author">{author}</p><p class="publication">Milano, Italia · ed. 1892</p><p class="blurb">{desc}</p><div class="book-actions"><a class="read-button" href="{slug}.html">Leggi e ascolta →</a></div></div></article>'
assert '<!-- ITALIAN_BOOKS -->' in page
page=page.replace('<!-- ITALIAN_BOOKS -->',card+'\n<!-- ITALIAN_BOOKS -->',1)
entry=json.dumps(dict(title=title,author=author+' · 1892',href=slug+'.html',image='public/art/historical-cover-fallback.svg',alt='Copertina provvisoria',description=desc,genre='International Literature · Italiano'),ensure_ascii=False)
assert 'const catalogOnlyBooks=[' in cat
cat=cat.replace('const catalogOnlyBooks=[','const catalogOnlyBooks=[\n '+entry+',',1)
write('public/books/'+slug+'.json',json.dumps(dict(title=title,author=author,language='it',readOnly=False,sections=sections),ensure_ascii=False,indent=2)+'\n')
write('sources/'+slug+'-transcription.txt','\n\n'.join(x['name']+'\n\n'+'\n\n'.join(x['paragraphs']) for x in sections)+'\n')
write('SOURCES-'+slug+'.md',f'# {title}\n\nVirginia Treves (Cordelia), Milano, Fratelli Treves, 1892 edition. Public-domain text from Project Gutenberg ebook 22503, produced by Carlo Traverso, Claudio Paganelli and the Online Distributed Proofreading Team from Biblioteca Nazionale Braidense scans. Source: {url}; SHA256: {hashlib.sha256(data).hexdigest()}. Preface and all {len(names)} entries in the historical index; advertising, page furniture and illustrations excluded. Original prose preserved. Narration review pending. Section counts: {counts}.\n')
write(slug+'.html',reader);write('childrens-library.html',page);write('catalog.html',cat)
print('Validated',len(sections),'sections:',counts,flush=True)
