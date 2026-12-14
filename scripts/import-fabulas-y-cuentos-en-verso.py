import json,re,pathlib,urllib.request,hashlib,subprocess
from bs4 import BeautifulSoup,Tag,NavigableString
root=pathlib.Path('.')
slug='fabulas-y-cuentos-en-verso-es'
title='Fábulas y cuentos en verso'
author='María Goyri (selección)'
desc='Antología escolar de fábulas y cuentos en verso de autores hispánicos, desde Rafael Pombo hasta el Arcipreste de Hita.'
url='https://www.gutenberg.org/cache/epub/64058/pg64058-images.html'
req=urllib.request.Request(url,headers={'User-Agent':'OpheliasOpenBooks/1.0 (historical literature; https://github.com/OpheliasOpenBooks/website)'})
with urllib.request.urlopen(req,timeout=60) as res: data=res.read()
soup=BeautifulSoup(data,'html.parser')
for el in soup.select('.pagenum,.fnanchor,.footnote,.footnotes,.figcenter,.figleft,.figright,figure,img,script,style,.pgheader,.pgfooter'):
 if el.parent:el.decompose()
def clean(s):
 return re.sub(r'\s+',' ',s).strip()
def heading(e):return clean(e.get_text()).strip()
hs=soup.find_all(['h2','h3'])
print('Headings:',[(e.name,heading(e)) for e in hs],flush=True)
first=next(e for e in hs if heading(e).upper()=='ADVERTENCIA')
last=next(e for e in hs if heading(e).upper()=='ÍNDICE')
sections=[]; current=None; group=''; buf=[]
def finish():
 global buf,current
 if current is None:return
 text=''.join(buf)
 paras=[]
 for p in re.split(r'\n\s*\n',text):
  lines=[clean(l) for l in p.splitlines()]
  p='\n'.join(l for l in lines if l)
  p=re.sub(r'\[\d+\]','',p).strip()
  if p and not re.fullmatch(r'[\s*·—-]+',p):paras.append(p)
 assert sum(len(p.split()) for p in paras)>5,(current,len(paras))
 sections.append({'name':current,'paragraphs':paras})
 buf=[]
# Traverse document order: block boundaries preserve verse lines and stanza breaks,
# without splitting inline italic text or repeating heading text.
active=False
def walk(el):
 global active,current,group,buf
 if isinstance(el,NavigableString):
  if active and current is not None:
   s=str(el)
   if s.strip():buf.append(re.sub(r'\s+',' ',s))
  return
 if not isinstance(el,Tag):return
 if el is last:
  finish();current=None;active=False;return
 if el is first:
  active=True;current='Advertencia';return
 if active and el.name=='h2':
  finish();current=None;group=heading(el);return
 if active and el.name=='h3':
  finish();name=heading(el)
  assert group and name,(group,name)
  current=name+' · '+group
  return
 if active and el.name=='br':
  buf.append('\n');return
 if active and el.name=='hr':
  buf.append('\n\n');return
 cls=el.get('class',[])
 stanza='stanza' in cls
 poetry=any(c in ('poem','poetry','poem-container') for c in cls)
 verse=el.name in ('p','div') and (any(re.match(r'^(i\d+|verse|line)$',c) for c in cls) or any('stanza' in p.get('class',[]) for p in el.parents if isinstance(p,Tag)))
 boundary='\n' if verse else '\n\n' if el.name in ('p','blockquote','pre') or stanza or poetry else ''
 if active and current is not None and boundary:buf.append(boundary)
 for child in el.children:walk(child)
 if active and current is not None and boundary:buf.append('\n' if verse else boundary)
walk(soup.body or soup)
assert len(sections)==144,('143 indexed works plus Advertencia required',len(sections))
assert sections[1]['name'].startswith('EL PINZÓN Y LA URRACA') and sections[-1]['name'].startswith('LA RAPOSA E EL CUERVO'),(sections[1]['name'],sections[-1]['name'])
assert 'Enséñame una canción' in '\n'.join(sections[1]['paragraphs'])
assert 'Falsa honra' in '\n'.join(sections[-1]['paragraphs'])
words=sum(len(p.split()) for s in sections for p in s['paragraphs'])
assert words>15000,words
def write(path,s):
 p=root/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,encoding='utf-8')
template=(root/'cuentos-fernan-caballero-es.html').read_text(encoding='utf-8')
reader=template.replace('Cuentos, adivinanzas y refranes populares',title).replace('Fernán Caballero',author).replace('1877','1922').replace('cuentos-fernan-caballero-es',slug).replace('cuentos-fernan-caballero-cover.webp?v=371e97c7','historical-cover-fallback.svg').replace('Cuentos de encantamiento, relatos religiosos, adivinanzas con soluciones, oraciones, coplas y refranes de la tradición popular española.',desc)
reader=re.sub(r'const EXPECTED_SECTIONS=\d+;', 'const EXPECTED_SECTIONS=144;',reader)
reader=re.sub(r'<div class="source">[\s\S]*?</div>','<div class="source">España. Madrid, Instituto-Escuela, 1922. Selección de María Goyri de Menéndez Pidal. Advertencia y 143 composiciones; sin notas de pie ni índice impreso repetido. Texto histórico de dominio público en Estados Unidos. <a href="childrens-library.html#spanish-books">Volver a la biblioteca infantil</a>.</div>',reader,count=1)
reader=reader.replace("$('story-figure').hidden=state.page!==0;","$('story-figure').hidden=true;")
assert 'speed:0.9' in reader and 'EXPECTED_SECTIONS=144' in reader and 'white-space:pre-line' in reader
for js in re.findall(r'<script>([\s\S]*?)</script>',reader):subprocess.run(['node','--check','-'],input=js,text=True,check=True)
page=(root/'childrens-library.html').read_text(encoding='utf-8')
cat=(root/'catalog.html').read_text(encoding='utf-8')
assert slug+'.html' not in page and not (root/(slug+'.html')).exists()
card=f'<article class="book-card"><div class="book-info"><span class="genre">España · Español</span><h3>{title}</h3><p class="author">{author}</p><p class="publication">Madrid, España · 1922</p><p class="blurb">{desc}</p><div class="book-actions"><a class="read-button" href="{slug}.html">Leer y escuchar →</a></div></div></article>'
assert '<!-- SPANISH_BOOKS -->' in page
page=page.replace('<!-- SPANISH_BOOKS -->',card+'\n<!-- SPANISH_BOOKS -->',1)
entry=json.dumps(dict(title=title,author=author+' · 1922',href=slug+'.html',image='public/art/historical-cover-fallback.svg',alt='Portada provisional',description=desc,genre='International Literature · Español'),ensure_ascii=False)
assert 'const catalogOnlyBooks=[' in cat
cat=cat.replace('const catalogOnlyBooks=[','const catalogOnlyBooks=[\n '+entry+',',1)
write('public/books/'+slug+'.json',json.dumps(dict(title=title,author=author,language='es',readOnly=False,sections=sections),ensure_ascii=False,indent=2)+'\n')
write('sources/'+slug+'-transcription.txt','\n\n'.join(s['name']+'\n\n'+'\n\n'.join(s['paragraphs']) for s in sections)+'\n')
write('SOURCES-'+slug+'.md',f'# {title}\n\nMaría Goyri de Menéndez Pidal, compiler. Madrid, Instituto-Escuela, 1922. Biblioteca Literaria del Estudiante, tomo I. U.S. public domain. Proofread digital text prepared by Ramón Pajares Box and volunteers of the Online Distributed Proofreading Team; source identifier 64058, HTML retrieved for import from {url}. SHA256 of source HTML: {hashlib.sha256(data).hexdigest()}.\n\n144 reading sections (Advertencia and all 143 indexed works), {words} words. Author credited in each selection heading. Page numbers, ornamental illustrations, footnote references and repeated printed index omitted. Verse breaks retained. Historical spellings retained; full narration review pending.\n')
write(slug+'.html',reader);write('childrens-library.html',page);write('catalog.html',cat)
print('Validated',len(sections),'sections;',words,'words.',flush=True)
print('First poem sample:',sections[1],flush=True)
