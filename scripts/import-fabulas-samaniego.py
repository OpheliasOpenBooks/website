import json,re,pathlib,urllib.request,hashlib,subprocess,unicodedata,time
root=pathlib.Path('.')
slug='fabulas-samaniego-es'
title='Fábulas de Samaniego'
author='Félix María Samaniego'
desc='Ciento cincuenta y siete fábulas en verso, reunidas en nueve libros, con animales, aventuras y enseñanzas morales.'
url='https://www.gutenberg.org/cache/epub/55206/pg55206.txt'
books=['PRIMERO','SEGUNDO','TERCERO','CUARTO','QUINTO','SEXTO','SÉPTIMO','OCTAVO','NONO']
counts=[20,20,15,25,25,12,12,9,19]
def write(path,s):
 p=root/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,encoding='utf-8')
def fetch():
 for i in range(3):
  try:
   with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'OpheliasOpenBooks/1.0 historical literature'}),timeout=45) as res:return res.read().decode('utf-8-sig')
  except Exception:
   if i==2:raise
   time.sleep(2**i)
raw=fetch()
raw=unicodedata.normalize('NFC',raw.replace('\r\n','\n').replace('\r','\n'))
assert 'Félix María Samaniego' in raw[:3000] and '1902' in raw[:3000]
start=re.search(r'(?m)^LIBRO PRIMERO[ \t]*$',raw)
assert start
end=re.search(r'(?m)^APÉNDICE[ \t]*$',raw[start.end():])
assert end
body=raw[start.start():start.end()+end.start()]
# Strip only print references and digitization markers, not the verse.
def clean(s):
 s=re.sub(r'\[\s*\d+\s*\]|\{\s*\d+\s*\}','',s)
 s=s.replace('_','').replace('--','—').replace('\u00ad','')
 s=re.sub(r'(?<!\w)[áéóÁÉÓ](?!\w)',lambda m:{'á':'a','é':'e','ó':'o','Á':'A','É':'E','Ó':'O'}[m[0]],s)
 s=re.sub(r'\b(fué|Fué|fuí|Fuí|dió|Dió|vió|Vió|rió|Rió)\b',lambda m:{'fué':'fue','Fué':'Fue','fuí':'fui','Fuí':'Fui','dió':'dio','Dió':'Dio','vió':'vio','Vió':'Vio','rió':'rio','Rió':'Rio'}[m[0]],s)
 s=re.sub(r'\bUd\.', 'usted',s)
 return s.strip()
bm=list(re.finditer(r'(?m)^LIBRO (PRIMERO|SEGUNDO|TERCERO|CUARTO|QUINTO|SEXTO|SÉPTIMO|OCTAVO|NONO)[ \t]*$',body))
assert [m[1] for m in bm]==books
sections=[]
for bi,b in enumerate(bm):
 part=body[b.end():bm[bi+1].start() if bi+1<len(bm) else len(body)]
 fm=list(re.finditer(r'(?m)^FÁBULA[ \t]+(PRIMERA|[IVXLCDM]+)[.]?[ \t]*$',part))
 assert len(fm)==counts[bi],(books[bi],len(fm),counts[bi])
 for fi,f in enumerate(fm):
  chunk=part[f.end():fm[fi+1].start() if fi+1<len(fm) else len(part)]
  lines=[l for l in chunk.splitlines() if not re.fullmatch(r'\s*\[(?:imagen|ilustraci[oó]n)(?::.*?)?\]\s*',l,re.I)]
  while lines and not lines[0].strip():lines.pop(0)
  assert lines,(bi,fi)
  titlelines=[]
  while lines and lines[0].strip():titlelines.append(lines.pop(0))
  name=clean(' '.join(x.strip() for x in titlelines)).rstrip('.')
  assert name and len(name)<180,(bi,fi,name)
  # Blank lines and the first-line indent in the printed verse delimit stanzas.
  verseindents=[len(x)-len(x.lstrip()) for x in lines if x.strip() and len(x)-len(x.lstrip())>=4]
  baseindent=min(verseindents) if verseindents else 4
  paras=[];buf=[]
  def flush():
   if buf:paras.append('\n'.join(buf));buf.clear()
  for line in lines:
   if not line.strip():flush();continue
   text=clean(line)
   if not text or re.fullmatch(r'[\s*·.…]+',text):continue
   if text in ('PRÓLOGO','ADVERTENCIA.'):continue
   indent=len(line)-len(line.lstrip())
   if buf and (indent>baseindent or sum(len(x.split()) for x in buf)>260):flush()
   buf.append(text)
  flush()
  assert paras and sum(len(p.split()) for p in paras)>=15,(bi,fi,name)
  sections.append({'name':f'Libro {books[bi].lower()} · Fábula {fi+1}: {name}','paragraphs':paras})
 print('Libro',books[bi],len(fm),flush=True)
assert len(sections)==157
assert 'Asno y el Cochino' in sections[0]['name']
assert 'Envidiando la suerte del Cochino' in '\n'.join(sections[0]['paragraphs'])
assert 'Cigarra y la Hormiga' in sections[1]['name']
assert 'Elefante' in sections[-1]['name'] and '¡Qué preocupación tan peligrosa!' in sections[-1]['paragraphs'][-1]
words=sum(len(p.split()) for s in sections for p in s['paragraphs'])
assert words>20000,words
template=(root/'fabulas-literarias-es.html').read_text(encoding='utf-8')
reader=template.replace('Fábulas literarias',title).replace('Tomás de Iriarte',author).replace('1782','1781–1784').replace('fabulas-literarias-es',slug).replace('fabulas-literarias-cover.webp','historical-cover-fallback.svg').replace('Madrid, España','Valencia y Madrid, España').replace('Fábulas en verso sobre la literatura, el ingenio y las costumbres humanas.',desc)
reader=re.sub(r'const EXPECTED_SECTIONS=\d+;', 'const EXPECTED_SECTIONS=157;',reader)
reader=re.sub(r'<div class="source">[\s\S]*?</div>','<div class="source">España. Publicación original: 1781–1784. Texto de la edición de Miguel de Toro Gómez, París, Armand Colin, 1902. Los nueve libros y sus 157 fábulas; sin notas editoriales ni apéndices. Dominio público en Estados Unidos. <a href="childrens-library.html#spanish-books">Volver a la biblioteca infantil</a>.</div>',reader,count=1)
reader=reader.replace("$('story-figure').hidden=state.page!==0;","$('story-figure').hidden=true;")
assert 'speed:0.9' in reader and 'spanishNarrationParts(paragraphs)' in reader and 'EXPECTED_SECTIONS=157' in reader and 'white-space:pre-line' in reader
for js in re.findall(r'<script>([\s\S]*?)</script>',reader):subprocess.run(['node','--check','-'],input=js,text=True,check=True)
page=(root/'childrens-library.html').read_text(encoding='utf-8')
cat=(root/'catalog.html').read_text(encoding='utf-8')
assert slug+'.html' not in page and not (root/(slug+'.html')).exists()
card=f'<article class="book-card"><div class="book-info"><span class="genre">España · Español</span><h3>{title}</h3><p class="author">{author}</p><p class="publication">España · 1781–1784 (edición de 1902)</p><p class="blurb">{desc}</p><div class="book-actions"><a class="read-button" href="{slug}.html">Leer y escuchar →</a></div></div></article>'
assert '<!-- SPANISH_BOOKS -->' in page
page=page.replace('<!-- SPANISH_BOOKS -->',card+'\n<!-- SPANISH_BOOKS -->',1)
entry=json.dumps(dict(title=title,author=author+' · 1781–1784',href=slug+'.html',image='public/art/historical-cover-fallback.svg',alt='Portada provisional',description=desc,genre='International Literature · Español'),ensure_ascii=False)
assert 'const catalogOnlyBooks=[' in cat
cat=cat.replace('const catalogOnlyBooks=[','const catalogOnlyBooks=[\n '+entry+',',1)
write('public/books/'+slug+'.json',json.dumps(dict(title=title,author=author,language='es',readOnly=False,sections=sections),ensure_ascii=False,indent=2)+'\n')
write('sources/'+slug+'-gutenberg.txt',raw)
write('SOURCES-'+slug+'.md',f'# {title}\n\n{author}. Original publication 1781–1784, Spain. Reading source: annotated edition by Miguel de Toro Gómez, Paris, Armand Colin, 1902. Project Gutenberg 55206: {url}. Original work and historical edition public domain in the United States. Source retained including license.\n\nSHA256: {hashlib.sha256(raw.encode()).hexdigest()}\n\n157 fables in nine books, {words} words. Count by book: {counts}. Editor introduction, numbered notes, appendix, lexicon, and index excluded from reading copy. Authorial verse dedications embedded in the fables retained. Standalone accented conjunctions and selected historical monosyllabic accents normalized, dialogue rays retained for display, verse line breaks retained. Full independent collation and audible narration review remain pending.\n')
write(slug+'.html',reader);write('childrens-library.html',page);write('catalog.html',cat)
print('Validated all 157 fables in 9 books; reader syntax OK.',words)
