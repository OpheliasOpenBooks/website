import json,re,pathlib,urllib.request,urllib.parse,hashlib,subprocess,unicodedata,time
from concurrent.futures import ThreadPoolExecutor
from bs4 import BeautifulSoup,Tag,NavigableString
root=pathlib.Path('.')
slug='cuentos-fernan-caballero-es'
title='Cuentos, adivinanzas y refranes populares'
author='Fernán Caballero'
desc='Cuentos de encantamiento, relatos religiosos, adivinanzas con soluciones, oraciones, coplas y refranes de la tradición popular española.'
index='https://es.wikisource.org/w/index.php?oldid=1544827'
groups=[
 ('Cuentos de encantamiento',['La hormiguita','El lobo bobo y la zorra astuta','Los caballeros del pez','La niña de los tres maridos','Bella Flor','El lirio azul','El pájaro de la verdad','Los deseos','El pícaro pajarillo','El Carlanco','Otra versión del Carlanco','Benibaire','La zorra y la vejeta','El gallo y el pato','La joroba','El galleguito','Juan Cigarrón','El zurrón que cantaba','Pico, pico, a ver si me pongo rico','Cuento de embustes','El duendecillo fraile','La gallina duende']),
 ('Cuentos infantiles religiosos y ejemplos',['El pan','Si Dios quiere','Una promesa','La tentación','Los dos caminitos','Cuento de bruja','Cómo le gusta al Niño Dios que le pidan','La Virgen costurera','San Pedro','San Lorenzo','El holgazán','Desprecio de las advertencias','Creación de la golondrina','Ejemplos','Señor, aquí está Juan','Adán','Justicia de Dios y desengaños de España']),
 ('Adivinas infantiles',['Adivinas infantiles: 1','Adivinas infantiles: 2','Adivinas infantiles: 3','Adivinas infantiles: 4','Solución a las adivinanzas infantiles']),
 ('Oraciones, relaciones y coplas infantiles',['Oraciones, relaciones y coplas infantiles','Máximas que repetía un excelente padre a sus hijos','Oraciones y relaciones infantiles','Asuntos religiosos','Jesús al alma','Conversión de San Agustín','La oración del simple','La pasión de Jesucristo','Al Ecce-Homo','Relaciones religiosas','Acto de amor compuesto por una monja','Saetas de Semana Santa','Coplas de Nochebuena']),
 ('Refranes y acertijos',['Refranes y máximas populares','Refranes agrícolas y observaciones meteorológicas','Locuciones populares andaluzas','Adivina','Acertijos populares 1','Acertijos populares 2','Soluciones de los acertijos populares'])]
names=[n for _,ns in groups for n in ns]
assert len(names)==64
def norm(s):return re.sub(r'[ \t\u00a0]+',' ',unicodedata.normalize('NFC',s)).strip()
def get(url):
 for i in range(4):
  try:
   req=urllib.request.Request(url,headers={'User-Agent':'OpheliasOpenBooks/1.0 (https://github.com/OpheliasOpenBooks/website; historical literature)'} )
   with urllib.request.urlopen(req,timeout=45) as res:return res.read().decode('utf-8')
  except Exception:
   if i==3:raise
   time.sleep(2**i)
def parse(**params):
 url='https://es.wikisource.org/w/api.php?'+urllib.parse.urlencode(dict(action='parse',prop='text|revid',format='json',formatversion=2,**params))
 return json.loads(get(url))['parse']
def write(path,s):
 p=root/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,encoding='utf-8')
idx=parse(oldid=1544827)
idxs=BeautifulSoup(idx['text'],'html.parser')
links={}
for a in idxs.find_all('a',href=True):
 label=norm(a.get_text())
 href=a['href']
 if label in names and href.startswith('/wiki/'):
  links[label]=urllib.parse.unquote(href.split('/wiki/',1)[1].split('#')[0]).replace('_',' ')
assert set(links)==set(names),('Missing index links',set(names)-set(links))
def textblock(el):
 for br in el.find_all('br'):br.replace_with('\n')
 return '\n'.join(norm(x) for x in el.get_text().splitlines()).strip()
def extract(name):
 data=parse(page=links[name])
 soup=BeautifulSoup(data['text'],'html.parser')
 doc=soup.select_one('.mw-parser-output') or soup
 for el in doc.select('.mw-editsection,.pagenum,.ws-pagenum,.reference,.references,.mw-references-wrap,.noprint,.navbox,.ws-header,.headertemplate,.ws-footer,.ws-noexport,.licenseContainer,script,style,figure,.thumb'):
  if el.parent:el.decompose()
 # The historical work header is metadata, not reading text. Preserve actual data tables.
 for table in list(doc.find_all('table')):
  if table.parent and author in norm(table.get_text(' ')) and len(norm(table.get_text(' ')))<600:table.decompose()
 for br in doc.find_all('br'):br.replace_with('\n')
 blocks=[]
 def add(s):
  s='\n'.join(norm(x) for x in s.splitlines()).strip()
  if not s or s in (name,author) or s==name+' '+author:return
  if re.fullmatch(r'[\s.*·—-]+',s):return
  blocks.append(s)
 def walk(el):
  if isinstance(el,NavigableString):
   if str(el).strip():add(str(el))
   return
  if not isinstance(el,Tag):return
  if el.name in ('p','pre','blockquote','li','h2','h3','h4','h5','h6','dt','dd'):
   add(textblock(el));return
  if el.name=='table':
   for tr in el.find_all('tr'):
    cells=[norm(td.get_text(' ',strip=True)) for td in tr.find_all(['td','th'],recursive=False)]
    if any(cells):add(' — '.join(c for c in cells if c))
   return
  if el.name=='div' and ('poem' in el.get('class',[]) or 'poetry' in el.get('class',[])):
   add(textblock(el));return
  if not el.find(['p','pre','blockquote','li','h2','h3','h4','h5','h6','dt','dd','table','div','ul','ol','dl']):
   add(textblock(el));return
  for child in el.children:walk(child)
 walk(doc)
 raw=blocks[:]
 cleaned=[]
 for p in raw:
  p=p.replace('\u00ad','').replace('\u2060','')
  # Convert typographic dialogue hyphens, not ordinary word hyphens.
  p=re.sub(r'(?m)^-(?=\S)','—',p)
  p=re.sub(r'(?<=\s)-(?=\S)','—',p)
  p=re.sub(r'\[\s*\d+\s*\]','',p)
  p=re.sub(r'(?<!\w)[áóé](?!\w)',lambda m:{'á':'a','ó':'o','é':'e'}[m[0]],p)
  if p.strip():cleaned.append(p.strip())
 words=sum(len(p.split()) for p in cleaned)
 assert words>=10,(name,words)
 assert not any('Obtenido de «https://' in p or 'Esta página se editó' in p for p in cleaned),name
 print(name,len(cleaned),words,flush=True)
 return {'name':name,'paragraphs':cleaned},raw,data['revid']
with ThreadPoolExecutor(max_workers=4) as pool:
 results=list(pool.map(extract,names))
sections=[x[0] for x in results]
assert len(sections)==64 and [x['name'] for x in sections]==names
assert 'Había vez y vez una hormiguita' in '\n'.join(sections[0]['paragraphs'])
assert 'pescador muy pobre' in '\n'.join(sections[6]['paragraphs'])
assert 'platito de avellanas' in '\n'.join(sections[39]['paragraphs'])
assert 'Una mano lava la otra' in '\n'.join(sections[57]['paragraphs'])
words=sum(len(p.split()) for s in sections for p in s['paragraphs'])
assert words>25000,words
source='\n\n'.join(n+'\n\n'+'\n\n'.join(x[1]) for n,x in zip(names,results))+'\n'
template=(root/'fabulas-samaniego-es.html').read_text(encoding='utf-8')
reader=template.replace('Fábulas de Samaniego',title).replace('Félix María Samaniego',author).replace('1781–1784','1877').replace('fabulas-samaniego-es',slug).replace('fabulas-samaniego-cover.webp?v=d4aa10b4','historical-cover-fallback.svg').replace('Valencia y Madrid, España','Madrid, España').replace('Ciento cincuenta y siete fábulas en verso, reunidas en nueve libros, con animales, aventuras y enseñanzas morales.',desc)
reader=re.sub(r'const EXPECTED_SECTIONS=\d+;', 'const EXPECTED_SECTIONS=64;',reader)
reader=re.sub(r'<div class="source">[\s\S]*?</div>','<div class="source">España. Colección original: Cuentos, oraciones, adivinas y refranes populares e infantiles, Madrid, 1877. Esta lectura sigue la edición Cuentos, adivinanzas y refranes populares, Madrid, Sáenz de Jubera, Hermanos, [1921]. Texto histórico de dominio público en Estados Unidos. Transcripción de Wikisource, CC BY-SA 4.0; detalles y atribución en la ficha de fuentes. <a href="childrens-library.html#spanish-books">Volver a la biblioteca infantil</a>.</div>',reader,count=1)
reader=reader.replace("$('story-figure').hidden=state.page!==0;","$('story-figure').hidden=true;")
assert 'speed:0.9' in reader and 'spanishNarrationParts(paragraphs)' in reader and 'EXPECTED_SECTIONS=64' in reader and 'white-space:pre-line' in reader
for js in re.findall(r'<script>([\s\S]*?)</script>',reader):subprocess.run(['node','--check','-'],input=js,text=True,check=True)
page=(root/'childrens-library.html').read_text(encoding='utf-8')
cat=(root/'catalog.html').read_text(encoding='utf-8')
assert slug+'.html' not in page and not (root/(slug+'.html')).exists()
card=f'<article class="book-card"><div class="book-info"><span class="genre">España · Español</span><h3>{title}</h3><p class="author">{author}</p><p class="publication">Madrid, España · 1877 (edición de 1921)</p><p class="blurb">{desc}</p><div class="book-actions"><a class="read-button" href="{slug}.html">Leer y escuchar →</a></div></div></article>'
assert '<!-- SPANISH_BOOKS -->' in page
page=page.replace('<!-- SPANISH_BOOKS -->',card+'\n<!-- SPANISH_BOOKS -->',1)
entry=json.dumps(dict(title=title,author=author+' · 1877 (ed. 1921)',href=slug+'.html',image='public/art/historical-cover-fallback.svg',alt='Portada provisional',description=desc,genre='International Literature · Español'),ensure_ascii=False)
assert 'const catalogOnlyBooks=[' in cat
cat=cat.replace('const catalogOnlyBooks=[','const catalogOnlyBooks=[\n '+entry+',',1)
write('public/books/'+slug+'.json',json.dumps(dict(title=title,author=author,language='es',readOnly=False,sections=sections),ensure_ascii=False,indent=2)+'\n')
write('sources/'+slug+'-wikisource.txt',source)
write('SOURCES-'+slug+'.md',f'# {title}\n\nFernán Caballero (Cecilia Böhl de Faber). Original collection: Cuentos, oraciones, adivinas y refranes populares e infantiles, Madrid, 1877. Reading edition: Madrid, Sáenz de Jubera, Hermanos, [1921]. Historical text public domain in the United States; not represented as an exact reproduction of the 1877 printing.\n\nBibliographic record: https://www.cervantesvirtual.com/obra/cuentos-adivinanzas-y-refranes-populares--0/\n\nWikisource index: {index}. Wikisource contributors credited via revision links below. Transcription and modifications distributed under CC BY-SA 4.0: https://creativecommons.org/licenses/by-sa/4.0/.\n\n'+'\n'.join(f'- {n}: https://es.wikisource.org/w/index.php?oldid={x[2]}' for n,x in zip(names,results))+'\n\nSHA256 of extracted transcription: '+hashlib.sha256(source.encode()).hexdigest()+f'\n\n64 indexed sections, {words} words. Verse line breaks, numbered riddles, solutions and religious material retained. Page furniture, footnote markers and duplicate metadata excluded. Limited punctuation cleanup; full collation and audible narration review remain pending.\n')
write(slug+'.html',reader);write('childrens-library.html',page);write('catalog.html',cat)
print('Validated all 64 indexed sections and reader syntax.',words)
