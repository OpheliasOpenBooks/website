import json,re,pathlib,urllib.request,hashlib,subprocess,unicodedata
from bs4 import BeautifulSoup,Tag
root=pathlib.Path('.')
slug='cuentos-para-ninos-coloma-es'
title='Cuentos para niños'
author='Luis Coloma'
desc='Seis cuentos clásicos de Luis Coloma, con aventuras maravillosas, humor popular y enseñanzas morales y religiosas.'
url='https://www.textos.info/luis-coloma/cuentos-para-ninos/ebook'
names=['Historia de un cuento','Las dos madres','Periquillo sin miedo','La camisa del hombre feliz','Las tres perlas','¡Porrita componte!...']
req=urllib.request.Request(url,headers={'User-Agent':'OpheliasOpenBooks/1.0 (https://github.com/OpheliasOpenBooks/website; historical literature)'})
with urllib.request.urlopen(req,timeout=60) as res: data=res.read()
soup=BeautifulSoup(data,'html.parser')
def clean(s):
 return re.sub(r'[ \t\u00a0]+',' ',unicodedata.normalize('NFC',s)).strip()
def key(s):return re.sub(r'[^\w]+','',s.casefold())
for el in soup.select('script,style,nav,footer,.pagenum,.pageNum,.nota,.footnote,.notas,.notes,sup'):
 if el.parent:el.decompose()
# Ignore navigation links; anchor to the actual six headings.
heads={}
for el in soup.find_all(['h1','h2','h3','h4','h5','h6']):
 k=key(el.get_text(' ',strip=True))
 for name in names:
  if k==key(name) and name not in heads:heads[name]=el
assert list(heads)==names,('Story headings',list(heads))
sections=[]
current=None
for el in soup.find_all(['h1','h2','h3','h4','h5','h6','p','blockquote','div']):
 if any(el is v for v in heads.values()):
  current={'name':next(k for k,v in heads.items() if el is v),'paragraphs':[]}
  sections.append(current)
  continue
 if current is None:continue
 if el.name in ['h1','h2'] and current['name']==names[-1]:break
 # Do not duplicate text from structural wrappers. Preserve verse and small subheadings.
 if el.find(['p','blockquote','div','h1','h2','h3','h4','h5','h6']):continue
 if el.name=='div' and not any(re.search(r'verse|verso|estrofa|poem|linea',str(cl),re.I) for cl in el.get('class',[])):continue
 if any(p.name in ['p','blockquote'] for p in el.parents if isinstance(p,Tag)):continue
 for br in el.find_all('br'):br.replace_with('\n')
 txt='\n'.join(clean(l) for l in el.get_text().splitlines() if clean(l))
 if not txt:continue
 if current['name']==names[-1] and (txt=='FIN' or txt.startswith('Publicado el ')):break
 txt=txt.replace('Eacute;sta','Ésta')
 if re.fullmatch(r'[\s*·—-]+',txt):continue
 txt=re.sub(r'\[\s*\d+\s*\]','',txt)
 txt=re.sub(r'(?m)^-\s*(?=\S)','—',txt)
 # Expand common historical honorific abbreviations only, without altering dialogue dialect.
 txt=re.sub(r'\bD\.\s*ª\s*(?:\(doña\)\s*)?','Doña ',txt)
 txt=re.sub(r'\bD\.\s*(?:\(don\)\s*)?(?=[A-ZÁÉÍÓÚÑ])','Don ',txt)
 txt=re.sub(r'\bV\.\s*\(usted\)','usted',txt)
 txt=re.sub(r'\bV\.(?=\s|[,;!?…])','usted',txt)
 txt=re.sub(r'\bSr\.\s*(?:\(señor\)\s*)?','señor ',txt)
 current['paragraphs'].append(txt)
 if current['name']==names[-1] and 'Y aquí se acabó mi cuento con pan y pimiento' in txt:break
assert [s['name'] for s in sections]==names
counts=[sum(len(p.split()) for p in s['paragraphs']) for s in sections]
assert min(counts)>500 and sum(counts)>12000,counts
assert 'Había en casa de mis padres' in '\n'.join(sections[0]['paragraphs'][:10])
assert 'Y aquí se acabó mi cuento con pan y pimiento' in '\n'.join(sections[-1]['paragraphs'][-8:])
assert not any('One fine body' in p or 'Ir a las notas' in p for s in sections for p in s['paragraphs'])
def write(path,s):
 p=root/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,encoding='utf-8')
template=(root/'fabulas-y-cuentos-en-verso-es.html').read_text(encoding='utf-8')
reader=template.replace('Fábulas y cuentos en verso',title).replace('María Goyri (selección)',author).replace('1922','siglo XIX').replace('fabulas-y-cuentos-en-verso-es',slug).replace('fabulas-y-cuentos-en-verso-cover.webp?v=04a5414a','historical-cover-fallback.svg').replace('Madrid, España','España').replace('Antología escolar de fábulas y cuentos en verso de autores hispánicos, desde Rafael Pombo hasta el Arcipreste de Hita.',desc)
reader=re.sub(r'const EXPECTED_SECTIONS=\d+;', 'const EXPECTED_SECTIONS=6;',reader)
reader=re.sub(r'<div class="source">[\s\S]*?</div>','<div class="source">España. Texto histórico según la transcripción digital de textos.info (2019); cotejo bibliográfico con la sexta edición de Bilbao, sin fecha. Seis cuentos completos; sin notas editoriales. Obra original de dominio público en Estados Unidos. <a href="childrens-library.html#spanish-books">Volver a la biblioteca infantil</a>.</div>',reader,count=1)
reader=reader.replace("$('story-figure').hidden=state.page!==0;","$('story-figure').hidden=true;")
assert 'speed:0.9' in reader and 'EXPECTED_SECTIONS=6' in reader
for js in re.findall(r'<script>([\s\S]*?)</script>',reader):subprocess.run(['node','--check','-'],input=js,text=True,check=True)
page=(root/'childrens-library.html').read_text(encoding='utf-8')
cat=(root/'catalog.html').read_text(encoding='utf-8')
assert slug+'.html' not in page and not (root/(slug+'.html')).exists()
card=f'<article class="book-card"><div class="book-info"><span class="genre">España · Español</span><h3>{title}</h3><p class="author">{author}</p><p class="publication">España · siglo XIX (transcripción digital de 2019)</p><p class="blurb">{desc}</p><div class="book-actions"><a class="read-button" href="{slug}.html">Leer y escuchar →</a></div></div></article>'
assert '<!-- SPANISH_BOOKS -->' in page
page=page.replace('<!-- SPANISH_BOOKS -->',card+'\n<!-- SPANISH_BOOKS -->',1)
entry=json.dumps(dict(title=title,author=author+' · siglo XIX',href=slug+'.html',image='public/art/historical-cover-fallback.svg',alt='Portada provisional',description=desc,genre='International Literature · Español'),ensure_ascii=False)
assert 'const catalogOnlyBooks=[' in cat
cat=cat.replace('const catalogOnlyBooks=[','const catalogOnlyBooks=[\n '+entry+',',1)
write('public/books/'+slug+'.json',json.dumps(dict(title=title,author=author,language='es',readOnly=False,sections=sections),ensure_ascii=False,indent=2)+'\n')
write('sources/'+slug+'-transcription.txt','\n\n'.join(s['name']+'\n\n'+'\n\n'.join(s['paragraphs']) for s in sections)+'\n')
write('SOURCES-'+slug+'.md',f'# {title}\n\nLuis Coloma (1851–1915). Historical Spanish collection; the six titles match the sixth Bilbao edition, but the precise print edition underlying this alternative transcription is unspecified. Underlying historical text is public domain in the United States. Digital source: textos.info, Edu Robsy, 10 January 2019, {url}. Bibliographic comparison: Biblioteca Virtual Miguel de Cervantes, https://www.cervantesvirtual.com/obra/cuentos-para-ninos--0/. The Cervantes server returned HTTP 403, so its transcription was not imported. Only original historical text is reused, not modern editorial annotations or site design. SHA256 of retrieved HTML: {hashlib.sha256(data).hexdigest()}.\n\nSix stories: '+', '.join(names)+f'. Word counts: {counts}. Dialogue spelling and original dialect retained; honorific abbreviations expanded; footnotes and print furniture excluded. Full narration review pending.\n')
write(slug+'.html',reader);write('childrens-library.html',page);write('catalog.html',cat)
print('Validated six stories:',counts,flush=True)
