import json,re,pathlib,urllib.request,hashlib,subprocess,unicodedata,time
from bs4 import BeautifulSoup,Tag
root=pathlib.Path('.')
slug='platero-y-yo-es'
title='Platero y yo'
author='Juan Ramón Jiménez'
desc='Elegía andaluza: la amistad entre un pequeño burro gris y el poeta, entre los paisajes, los niños y la vida cotidiana de Moguer.'
url='https://www.gutenberg.org/cache/epub/39209/pg39209-images.html'
def norm(s):return re.sub(r'\s+',' ',unicodedata.normalize('NFC',s)).strip()
def write(path,s):
 p=root/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,encoding='utf-8')
def get(url):
 for i in range(3):
  try:
   with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'OpheliasOpenBooks/1.0 historical text'}),timeout=45) as res:return res.read().decode('utf-8-sig')
  except Exception:
   if i==2:raise
   time.sleep(2**i)
raw=get(url)
soup=BeautifulSoup(raw,'html.parser')
assert 'Esta edición reproduce el texto de la primera, publicada en 1914' in norm(soup.get_text(' '))
def roman(n):
 vals=[(50,'L'),(40,'XL'),(10,'X'),(9,'IX'),(5,'V'),(4,'IV'),(1,'I')]
 out=''
 for val,s in vals:
  q,n=divmod(n,val);out+=s*q
 return out
def clean(s):
 s=unicodedata.normalize('NFC',s).replace('\u00ad','').strip()
 s=re.sub(r'(?<!\w)([áóéÁÓÉ])(?!\w)',lambda m:{'á':'a','ó':'o','é':'e','Á':'A','Ó':'O','É':'E'}[m[0]],s)
 s=re.sub(r'\b(fué|Fu é|Fué|fuí|Fuí|dió|Dió|vió|Vió)\b',lambda m:{'fué':'fue','Fu é':'Fue','Fué':'Fue','fuí':'fui','Fuí':'Fui','dió':'dio','Dió':'Dio','vió':'vio','Vió':'Vio'}[m[0]],s)
 s=s.replace('seiba','se iba').replace('contestó.-.','contestó...').replace('Camina,: María','Camina, María')
 if re.fullmatch(r'[\s.*·…]+',s):return ''
 return s
headings=soup.find_all(['h1','h2','h3','h4'])
starts=[]
for hd in headings:
 name=norm(hd.get_text(' ',strip=True))
 m=re.fullmatch(r'([IVXLCDM]+)[.\s]+(.+)',name)
 if m and len(starts)<63 and m[1]==roman(len(starts)+1):
  starts.append((hd,m[2]))
 elif len(starts)==63 and re.match(r'^A\s+PLATERO\s+EN\s+EL\s+CIELO\s+DE\s+MOGUER\.?$',name,re.I):
  starts.append((hd,'A Platero, en el cielo de Moguer'))
assert len(starts)==64,[(norm(x.get_text(' ',strip=True))) for x in headings[:80]]
sections=[]
for i,(hd,name) in enumerate(starts):
 end=starts[i+1][0] if i+1<len(starts) else next(x for x in headings if norm(x.get_text(' ',strip=True)).upper() in ('ÍNDICE','INDICE'))
 paras=[]
 # Capture paragraphs and verse blocks in document order, avoiding nested duplication.
 for el in hd.next_elements:
  if el is end:break
  if not isinstance(el,Tag):continue
  if el.name=='p' or (el.name=='div' and any(x in ('poem','poetry','stanza') for x in el.get('class',[])) and not el.find('p')):
   if el.find_parent(['h1','h2','h3','h4','table']):continue
   if el.find_parent('div',class_=['poem','poetry','stanza']) and el.name=='div':continue
   if el.name=='p':
    for br in el.find_all('br'):br.replace_with('\n')
    txt='\n'.join(norm(line) for line in el.get_text().split('\n'))
   else:
    for br in el.find_all('br'):br.replace_with('\n')
    txt='\n'.join(norm(line) for line in el.get_text().split('\n') if norm(line))
   txt=clean(txt)
   if not txt or re.fullmatch(r'(?:Al índice|FIN|MOGUER,\s*1907\.?)',txt,re.I):continue
   paras.append(txt)
 assert paras,(i,name)
 # Use literary titles without spoken Roman numerals; numbering remains inherent in order.
 if i<63:
  name=name.rstrip('.').capitalize()
  for before,after in [('Ultima','Última'),('Angelus','Ángelus'),('Ronsard','Ronsard')]:
   if name.startswith(before):name=after+name[len(before):]
  if name=='¡angelus!':name='¡Ángelus!'
 sections.append({'name':name,'paragraphs':paras})
assert len(sections)==64
assert sections[0]['paragraphs'][0].casefold().startswith('platero es pequeño')
assert 'lirios amarillos' in sections[-1]['paragraphs'][-1]
words=sum(len(p.split()) for s in sections for p in s['paragraphs'])
assert words>10000,words
template=(root/'cuentos-de-la-selva-es.html').read_text(encoding='utf-8')
reader=template.replace('Cuentos de la selva',title).replace('Horacio Quiroga',author).replace('1918','1914').replace('cuentos-de-la-selva-es',slug).replace('cuentos-de-la-selva-cover.webp','historical-cover-fallback.svg').replace('Buenos Aires, Argentina','Madrid, España').replace('Ocho cuentos de aventuras, amistad y solidaridad entre los animales y los habitantes de la selva de Misiones.',desc)
reader=re.sub(r'const EXPECTED_SECTIONS=\d+;', 'const EXPECTED_SECTIONS=64;',reader)
reader=re.sub(r'<div class="source">[\s\S]*?</div>','<div class="source">España. Primera edición: Madrid, La Lectura, 1914 (Biblioteca de Juventud). 63 capítulos y dedicatoria final. Texto histórico de dominio público en Estados Unidos. <a href="childrens-library.html#spanish-books">Volver a la biblioteca infantil</a>.</div>',reader,count=1)
reader=reader.replace("$('story-figure').hidden=state.page!==0;","$('story-figure').hidden=true;").replace("'es-uy'","'es-es'").replace("'es-UY'","'es-ES'")
assert 'speed:0.9' in reader and 'spanishNarrationParts(paragraphs)' in reader and 'EXPECTED_SECTIONS=64' in reader
for js in re.findall(r'<script>([\s\S]*?)</script>',reader):subprocess.run(['node','--check','-'],input=js,text=True,check=True)
page=(root/'childrens-library.html').read_text(encoding='utf-8')
cat=(root/'catalog.html').read_text(encoding='utf-8')
assert slug+'.html' not in page and not (root/(slug+'.html')).exists()
card=f'<article class="book-card"><div class="book-info"><span class="genre">España · Español</span><h3>{title}</h3><p class="author">{author}</p><p class="publication">Madrid, España · 1914</p><p class="blurb">{desc}</p><div class="book-actions"><a class="read-button" href="{slug}.html">Leer y escuchar →</a></div></div></article>'
assert '<!-- SPANISH_BOOKS -->' in page
page=page.replace('<!-- SPANISH_BOOKS -->',card+'\n<!-- SPANISH_BOOKS -->',1)
entry=json.dumps(dict(title=title,author=author+' · 1914',href=slug+'.html',image='public/art/historical-cover-fallback.svg',alt='Portada provisional',description=desc,genre='International Literature · Español'),ensure_ascii=False)
assert 'const catalogOnlyBooks=[' in cat
cat=cat.replace('const catalogOnlyBooks=[','const catalogOnlyBooks=[\n '+entry+',',1)
write('public/books/'+slug+'.json',json.dumps(dict(title=title,author=author,language='es',readOnly=False,sections=sections),ensure_ascii=False,indent=2)+'\n')
# Retain the full unmodified source including license for editorial reference.
write('sources/'+slug+'-gutenberg.html',raw)
write('SOURCES-'+slug+'.md',f'# {title}\n\nJuan Ramón Jiménez. Madrid, La Lectura, 1914 (Biblioteca de Juventud). Original Spanish text, public domain in the United States. Copyright elsewhere may differ. Source: {url} (eBook 39209). Full source and license retained in sources/{slug}-gutenberg.html.\n\nSHA256: {hashlib.sha256(raw.encode()).hexdigest()}. Reading copy: 63 numbered chapters and the author’s closing dedication, {words} words. Preliminary warning, opening dedication and index excluded from the reader; source preserves them. Obsolete standalone accented conjunctions and a few clear spacing/punctuation artifacts normalized. Literary language retained; full collation and audible review remain pending.\n')
write(slug+'.html',reader);write('childrens-library.html',page);write('catalog.html',cat)
print('Validated',len(sections),'sections,',words,'words; Spanish reader syntax OK.')
