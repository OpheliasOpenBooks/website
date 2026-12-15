import hashlib,json,pathlib,re,subprocess,unicodedata,urllib.request
root=pathlib.Path('.')
slug='corazon-diario-de-un-nino-es'
title='Corazón (Diario de un niño)'
author='Edmondo De Amicis'
desc='El diario escolar de Enrique, un niño de Turín, con relatos de amistad, familia, solidaridad y valor a lo largo de un curso escolar.'
months=['OCTUBRE','NOVIEMBRE','DICIEMBRE','ENERO','FEBRERO','MARZO','ABRIL','MAYO','JUNIO','JULIO']
urls=['https://www.gutenberg.org/cache/epub/73486/pg73486.txt','https://www.gutenberg.org/files/73486/73486-0.txt','https://www.gutenberg.org/ebooks/73486.txt.utf-8']
def normalize(s):
 return ''.join(c for c in unicodedata.normalize('NFD',s.casefold()) if not unicodedata.combining(c))
def heading(s):
 return re.compile(r'(?m)^[ \t]*'+re.escape(s)+r'[ \t]*$')
def paras(s):
 s=re.sub(r'\[\s*(?:Pg\.?\s*)?\d+\s*\]','',s,flags=re.I)
 s=re.sub(r'(?m)^\s*\[(?:Ilustraci[oó]n|Illustration)(?:[^\]]*)\]\s*$','',s,flags=re.I)
 s=re.sub(r'[_=]','',s)
 out=[]
 for p in re.split(r'\n[ \t]*\n+',s):
  p=re.sub(r'\s+',' ',p).strip()
  if not p or re.fullmatch(r'[\s*·—_-]+',p):continue
  out.append(p)
 return out
def parse(data):
 s=unicodedata.normalize('NFC',data.decode('utf-8-sig')).replace('\r\n','\n').replace('\r','\n')
 assert '\ufffd' not in s
 s=re.sub(r'[_=]','',s)
 # Work only with the narrative, after the author's warning (not the table of contents).
 starts=list(heading('ADVERTENCIA DEL AUTOR').finditer(s))
 assert starts,'Author warning not found'
 start=starts[-1].end()
 ends=list(heading('OCTUBRE').finditer(s,start))
 assert len(ends)==1,('October headings',len(ends))
 a=ends[0].start()
 warning=paras(s[start:a])
 assert 'historia de un curso' in normalize(' '.join(warning))
 sections=[{'name':'Advertencia del autor','paragraphs':warning}]
 pos=a
 marks=[]
 for m in months:
  match=heading(m).search(s,pos)
  assert match,m
  marks.append(match)
  pos=match.end()
 # Preserve last sentence, omit printer's colophon and electronic edition boilerplate.
 ending=re.search(r'Y yo\.\.\.\s*yo no pude decir nada\.',s[pos:],re.I)
 if not ending:ending=re.search(r'Y yo…\s*yo no pude decir nada\.',s[pos:],re.I)
 assert ending,'Missing last sentence'
 end=pos+ending.end()
 for i,match in enumerate(marks):
  stop=marks[i+1].start() if i+1<len(marks) else end
  p=paras(s[match.end():stop])
  sections.append({'name':months[i].capitalize(),'paragraphs':p})
 counts=[sum(len(p.split()) for p in x['paragraphs']) for x in sections]
 assert len(sections)==11 and min(counts[1:])>800 and sum(counts)>30000,counts
 opening=normalize(' '.join(sections[1]['paragraphs'][:5]))
 assert 'el primer dia de escuela' in opening and 'hoy' in opening and 'primer dia de clase' in opening,opening[:300]
 assert 'yo no pude decir nada' in normalize(sections[-1]['paragraphs'][-1])
 assert all('PROJECT GUTENBERG' not in p and '[Illustration' not in p for sec in sections for p in sec['paragraphs'])
 return sections,counts
for url in urls:
 try:
  req=urllib.request.Request(url,headers={'User-Agent':'OpheliasOpenBooks/1.0 (historical literature library)'})
  with urllib.request.urlopen(req,timeout=45) as res:data=res.read()
  sections,counts=parse(data)
  break
 except Exception as exc:print(url,repr(exc),flush=True)
else:raise RuntimeError('No validated complete narrative')
def write(path,s):
 p=root/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,encoding='utf-8')
template=(root/'cuentos-de-navidad-y-reyes-es.html').read_text(encoding='utf-8')
old_desc='Dieciocho relatos de Navidad, Reyes y Semana Santa sobre la compasión, la fe y la vida humana. Literatura clásica para lectores mayores; algunos cuentos abordan temas difíciles.'
reader=template.replace('Cuentos de Navidad y Reyes',title).replace('Emilia Pardo Bazán',author).replace('1902','1886').replace('España','Italia').replace('cuentos-de-navidad-y-reyes-es',slug).replace(old_desc,desc)
reader=re.sub(r'const EXPECTED_SECTIONS=\d+;', 'const EXPECTED_SECTIONS=11;',reader)
reader=re.sub(r'(\.json)\?v=[0-9a-f]+',r'\1',reader)
reader=re.sub(r'<div class="source">[\s\S]*?</div>','<div class="source">Italia, 1886 (Cuore). Traducción histórica al español publicada en México por la Secretaría de Educación Pública, 1925. Incluye la advertencia del autor y los diez meses del diario; se omiten el prólogo editorial, el índice impreso y el colofón. Dominio público en Estados Unidos. <a href="childrens-library.html#spanish-books">Volver a la biblioteca infantil</a>.</div>',reader,count=1)
assert 'EXPECTED_SECTIONS=11' in reader and 'Pardo Bazán' not in reader and old_desc not in reader
for js in re.findall(r'<script>([\s\S]*?)</script>',reader):subprocess.run(['node','--check','-'],input=js,text=True,check=True)
page=(root/'childrens-library.html').read_text(encoding='utf-8')
cat=(root/'catalog.html').read_text(encoding='utf-8')
assert slug+'.html' not in page and slug+'.html' not in cat and not (root/(slug+'.html')).exists()
card=f'<article class="book-card"><a class="children-cover" href="{slug}.html" tabindex="-1" aria-hidden="true"><img src="public/art/historical-cover-fallback.svg" alt="" loading="lazy" decoding="async"></a><div class="book-info"><span class="genre">Italia · Español</span><h3>{title}</h3><p class="author">{author}</p><p class="publication">Italia · 1886 (edición española: México, 1925)</p><p class="blurb">{desc}</p><div class="book-actions"><a class="read-button" href="{slug}.html">Leer y escuchar →</a></div></div></article>'
assert '<!-- SPANISH_BOOKS -->' in page
page=page.replace('<!-- SPANISH_BOOKS -->',card+'\n<!-- SPANISH_BOOKS -->',1)
entry=json.dumps(dict(title=title,author=author+' · 1886',href=slug+'.html',image='public/art/historical-cover-fallback.svg',alt='Portada provisional',description=desc,genre='International Literature · Español'),ensure_ascii=False)
assert 'const catalogOnlyBooks=[' in cat
cat=cat.replace('const catalogOnlyBooks=[','const catalogOnlyBooks=[\n '+entry+',',1)
write('public/books/'+slug+'.json',json.dumps(dict(title=title,author=author,language='es',readOnly=False,sections=sections),ensure_ascii=False,indent=2)+'\n')
write('sources/'+slug+'-transcription.txt','\n\n'.join(s['name']+'\n\n'+'\n\n'.join(s['paragraphs']) for s in sections)+'\n')
write('SOURCES-'+slug+'.md',f'# {title}\n\nEdmondo De Amicis (1846–1908). Original Italian work Cuore, 1886. Spanish edition: México, Secretaría de Educación Pública, 1925. Proofread digital transcription of public-domain edition, ebook 73486; source {url}; SHA256 {hashlib.sha256(data).hexdigest()}. Includes author warning and ten months, excludes editorial preface, table of contents, pagination and printer colophon. Original prose retained; paragraph wrapping normalized. Word counts: {counts}. Narration review pending.\n')
write(slug+'.html',reader);write('childrens-library.html',page);write('catalog.html',cat)
print('Validated author warning and ten months:',counts,flush=True)
