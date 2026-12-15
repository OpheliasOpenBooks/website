import hashlib,json,pathlib,re,subprocess,unicodedata,urllib.request
from bs4 import BeautifulSoup
root=pathlib.Path('.')
slug='cuentos-de-navidad-y-reyes-es'
title='Cuentos de Navidad y Reyes'
author='Emilia Pardo Bazán'
desc='Dieciocho relatos de Navidad, Reyes y Semana Santa sobre la compasión, la fe y la vida humana. Literatura clásica para lectores mayores; algunos cuentos abordan temas difíciles.'
urls=['https://www.gutenberg.org/files/55812/55812-h/55812-h.htm','https://www.gutenberg.org/cache/epub/55812/pg55812-images.html']
names=['La Nochebuena del Papa','La tentación de Sor María','La Navidad del Peludo','Jesusa','Nochebuena de jugador','De Navidad','Jesús en la tierra','El Belén','Página suelta','Dos cenas','La Nochebuena del carpintero','El ciego','Los Magos','Sueños regios','La visión de los Reyes Magos','El rompecabezas','En Semana Santa','La oración de Semana Santa']
def key(s):
 return re.sub(r'[^\w]+','',''.join(c for c in unicodedata.normalize('NFD',s.casefold()) if not unicodedata.combining(c)))
def clean(s):
 return re.sub(r'\s+',' ',unicodedata.normalize('NFC',s)).strip()
def parse(data):
 soup=BeautifulSoup(data,'html.parser')
 for el in soup.select('script,style,.pagenum,.footnote,.fnanchor,.pageNum'):
  if el.parent:el.decompose()
 sections=[]
 for el in soup.find_all(['h2','h3','p']):
  if el.name=='h2' and key(el.get_text())==key('Cuentos de la Patria') and sections:break
  if el.name=='h3':
   k=key(re.sub(r'\{\s*\d+\s*\}','',el.get_text()))
   if len(sections)<len(names) and k==key(names[len(sections)]):
    sections.append({'name':names[len(sections)],'paragraphs':[]})
   elif sections:
    raise ValueError('Unexpected heading '+el.get_text())
   continue
  if not sections or el.name!='p':continue
  for br in el.find_all('br'):br.replace_with('\n')
  txt=clean(el.get_text())
  txt=re.sub(r'\{\s*\d+\s*\}|\[\s*\d+\s*\]','',txt).strip()
  if not txt or re.fullmatch(r'[\s.·*—_-]+',txt):continue
  txt=re.sub(r'\bD\.\s*(?=[A-ZÁÉÍÓÚÑ])','Don ',txt)
  txt=re.sub(r'\bSr\.\s*(?=[A-ZÁÉÍÓÚÑ])','Señor ',txt)
  txt=re.sub(r'\bPío IX\b','Pío noveno',txt)
  sections[-1]['paragraphs'].append(txt)
 assert [s['name'] for s in sections]==names
 counts=[sum(len(p.split()) for p in s['paragraphs']) for s in sections]
 assert min(counts)>200 and sum(counts)>16000,counts
 assert sections[0]['paragraphs'][0].startswith('Bajo el manto de estrellas')
 assert 'También debo hacerlo' in sections[-1]['paragraphs'][-1]
 assert not any('PROJECT GUTENBERG' in p or '\ufffd' in p for s in sections for p in s['paragraphs'])
 return sections,counts
for url in urls:
 try:
  req=urllib.request.Request(url,headers={'User-Agent':'OpheliasOpenBooks/1.0 (historical literature library)'})
  with urllib.request.urlopen(req,timeout=50) as res:data=res.read()
  sections,counts=parse(data)
  break
 except Exception as e:print(url,repr(e),flush=True)
else:raise RuntimeError('No validated source')
def write(path,s):
 p=root/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,encoding='utf-8')
template=(root/'cuentos-para-ninos-coloma-es.html').read_text(encoding='utf-8')
reader=template.replace('Cuentos para niños',title).replace('Luis Coloma',author).replace('siglo XIX','1902').replace('cuentos-para-ninos-coloma-es',slug).replace('cuentos-para-ninos-coloma-cover.webp?v=ba162154','historical-cover-fallback.svg').replace('Seis cuentos clásicos de Emilia Pardo Bazán, con aventuras maravillosas, humor popular y enseñanzas morales y religiosas.',desc)
reader=re.sub(r'const EXPECTED_SECTIONS=\d+;', 'const EXPECTED_SECTIONS=18;',reader)
reader=re.sub(r'<div class="source">[\s\S]*?</div>','<div class="source">España, 1902. Dieciocho cuentos de la colección original, según la transcripción histórica de Project Gutenberg (n.º 55812). Se han excluido los otros dos libros del volumen, las notas y los números de página. Dominio público en Estados Unidos. <a href="childrens-library.html#spanish-books">Volver a la biblioteca infantil</a>.</div>',reader,count=1)
reader=reader.replace("$('story-figure').hidden=state.page!==0;","$('story-figure').hidden=true;")
assert 'EXPECTED_SECTIONS=18' in reader and 'coloma' not in reader.lower()
for js in re.findall(r'<script>([\s\S]*?)</script>',reader):subprocess.run(['node','--check','-'],input=js,text=True,check=True)
page=(root/'childrens-library.html').read_text(encoding='utf-8')
cat=(root/'catalog.html').read_text(encoding='utf-8')
assert slug+'.html' not in page and slug+'.html' not in cat and not (root/(slug+'.html')).exists()
card=f'<article class="book-card"><div class="book-info"><span class="genre">España · Español</span><h3>{title}</h3><p class="author">{author}</p><p class="publication">España · 1902</p><p class="blurb">{desc}</p><div class="book-actions"><a class="read-button" href="{slug}.html">Leer y escuchar →</a></div></div></article>'
assert '<!-- SPANISH_BOOKS -->' in page
page=page.replace('<!-- SPANISH_BOOKS -->',card+'\n<!-- SPANISH_BOOKS -->',1)
entry=json.dumps(dict(title=title,author=author+' · 1902',href=slug+'.html',image='public/art/historical-cover-fallback.svg',alt='Portada provisional',description=desc,genre='International Literature · Español'),ensure_ascii=False)
assert 'const catalogOnlyBooks=[' in cat
cat=cat.replace('const catalogOnlyBooks=[','const catalogOnlyBooks=[\n '+entry+',',1)
write('public/books/'+slug+'.json',json.dumps(dict(title=title,author=author,language='es',readOnly=False,sections=sections),ensure_ascii=False,indent=2)+'\n')
write('sources/'+slug+'-transcription.txt','\n\n'.join(s['name']+'\n\n'+'\n\n'.join(s['paragraphs']) for s in sections)+'\n')
write('SOURCES-'+slug+'.md',f'# {title}\n\n{author} (1851–1921). First published 1902, Spain. Public-domain historical text from Project Gutenberg ebook 55812, proofread by the Online Distributed Proofreading Team. Source: {url}. SHA256: {hashlib.sha256(data).hexdigest()}. Only the first collection, 18 complete stories, is included. Print page numbers and note markers removed, common honorifics expanded, and original spelling retained. Narration review pending. Story word counts: {counts}.\n')
write(slug+'.html',reader);write('childrens-library.html',page);write('catalog.html',cat)
print('Validated 18 stories:',counts,flush=True)
