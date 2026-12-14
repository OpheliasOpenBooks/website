import json,re,pathlib,urllib.request,hashlib,subprocess,unicodedata,time
from bs4 import BeautifulSoup
root=pathlib.Path('.')
slug='cuentos-morales-es'
title='Cuentos morales para niños formales'
author='Rafael Pombo'
desc='Veintidós cuentos y poemas de humor, imaginación y enseñanzas, según la edición de Fábulas y verdades de 1916.'
url='https://literaturacolombianabygermanherrerajimenez.wordpress.com/2012/09/20/fabulas-y-verdades-rafael-pombo/'
titles=['Tía Pasitrote','Juan Matachín','Perico Zanquituerto','Juaco el ballenero','Arrullo','El paseo','El rey Chumbipe','Un sarao pericante','Mirringa Mirronga','El rey Borrico','Un banquete de chupete','El conejo aventurero','Chanchito','La ovejita de Ada','El perro de Enrique','Las flores','El asno de Federico','María y Mariano','Fuño y Furaño','El cenador','La muñeca de Emma','Doña Pánfaga o el Sanalotodo']
def norm(s):return re.sub(r'\s+',' ',unicodedata.normalize('NFC',s)).strip()
def key(s):return ''.join(c for c in unicodedata.normalize('NFD',norm(s).casefold()) if unicodedata.category(c)!='Mn').strip(' .:;')
def get(url):
 for i in range(3):
  try:
   with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'OpheliasOpenBooks/1.0 historical literature'}),timeout=45) as res:return res.read().decode('utf-8-sig')
  except Exception:
   if i==2:raise
   time.sleep(2**i)
def write(path,s):
 p=root/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,encoding='utf-8')
raw=get(url)
soup=BeautifulSoup(raw,'html.parser')
content=soup.select_one('.entry-content') or soup.find('article') or soup
for el in content.select('script,style,nav,header,footer,figure'):el.decompose()
for br in content.find_all('br'):br.replace_with('\n')
for el in content.find_all(['p','h1','h2','h3','h4','h5','h6','blockquote','pre']):el.insert_before('\n');el.insert_after('\n\n')
lines=[norm(x) for x in content.get_text().splitlines()]
def locate(name,start):
 target=key(name)
 for j in range(start,len(lines)):
  if key(lines[j])==target:return j
 raise ValueError('Missing section: '+name)
starts=[];pos=0
for name in titles:
 j=locate(name,pos);starts.append(j);pos=j+1
end=locate('El nuevo método de lectura',pos)
sections=[];source=[]
prose={'La ovejita de Ada','Fuño y Furaño','La muñeca de Emma'}
fixes={'Lavándose antes lo ojos':'Lavándose antes los ojos','EJ niño':'El niño','Visitéronlo':'Vistiéronlo','inpertérrita':'impertérrita','la cosa esta buena':'la cosa está buena'}
roman={'I':'Primera parte.','II':'Segunda parte.','III':'Tercera parte.','IV':'Cuarta parte.','V':'Quinta parte.','VI':'Sexta parte.','VII':'Séptima parte.','VIII':'Octava parte.','IX':'Novena parte.','X':'Décima parte.'}
for i,name in enumerate(titles):
 body=lines[starts[i]+1:starts[i+1] if i+1<len(starts) else end]
 while body and not body[0]:body.pop(0)
 while body and not body[-1]:body.pop()
 assert len([x for x in body if x])>=10,(name,body)
 source.append(name+'\n\n'+'\n'.join(body))
 blocks=[];buf=[]
 def flush():
  if buf:
   blocks.append((' ' if name in prose else '\n').join(buf));buf.clear()
 for line in body:
  if not line:flush();continue
  for old,new in fixes.items():line=line.replace(old,new)
  if line in roman:
   flush();blocks.append(roman[line]);continue
  buf.append(line)
 flush()
 # The verse transcription retains line breaks; original prose is reflowed.
 if name in prose:blocks=[' '.join(blocks)]
 # Guard against broken headings, missing text and stray site material.
 assert blocks and not any(re.search(r'wordpress|deja un comentario|publicado por',p,re.I) for p in blocks),(name,'navigation')
 sections.append({'name':name,'paragraphs':blocks})
 print(name,len([x for x in body if x]),flush=True)
assert len(sections)==22
assert 'Salió con Mita' in '\n'.join(sections[0]['paragraphs'][:8])
assert 'A Juan Matachín' in '\n'.join(sections[1]['paragraphs'])
assert 'eterno e infalible doctor' in '\n'.join(sections[-1]['paragraphs'][-8:])
words=sum(len(p.split()) for s in sections for p in s['paragraphs'])
assert words>5000,words
template=(root/'cuentos-pintados-es.html').read_text(encoding='utf-8')
reader=template.replace('Cuentos pintados',title).replace('1867','1869').replace('cuentos-pintados-es',slug).replace('cuentos-pintados-cover.webp?v=9d6cc576','historical-cover-fallback.svg').replace('Siete cuentos en verso llenos de humor, animales, travesuras y enseñanzas, según la edición de Fábulas y verdades de 1916.',desc)
reader=re.sub(r'const EXPECTED_SECTIONS=\d+;', 'const EXPECTED_SECTIONS=22;',reader)
reader=re.sub(r'<div class="source">[\s\S]*?</div>','<div class="source">Autor colombiano. Primera publicación: Nueva York, 1869. Texto de los 22 cuentos de Fábulas y verdades (Bogotá, Imprenta Nacional, 1916); transcripción digital pendiente de cotejo integral. Dominio público en Estados Unidos. <a href="childrens-library.html#spanish-books">Volver a la biblioteca infantil</a>.</div>',reader,count=1)
cover='public/art/cuentos-morales-cover.webp?v=ebbba0db'
assert (root/'public/art/cuentos-morales-cover.webp').is_file()
reader=reader.replace('public/art/historical-cover-fallback.svg',cover)
assert 'speed:0.9' in reader and 'spanishNarrationParts(paragraphs)' in reader and 'EXPECTED_SECTIONS=22' in reader and 'white-space:pre-line' in reader
for js in re.findall(r'<script>([\s\S]*?)</script>',reader):subprocess.run(['node','--check','-'],input=js,text=True,check=True)
page=(root/'childrens-library.html').read_text(encoding='utf-8')
cat=(root/'catalog.html').read_text(encoding='utf-8')
assert slug+'.html' not in page and not (root/(slug+'.html')).exists()
card=f'<article class="book-card"><a class="children-cover" href="{slug}.html" tabindex="-1" aria-hidden="true"><img src="{cover}" alt="" loading="lazy" decoding="async"></a><div class="book-info"><span class="genre">Colombia · Español</span><h3>{title}</h3><p class="author">{author}</p><p class="publication">Nueva York, Estados Unidos · 1869 (texto de 1916)</p><p class="blurb">{desc}</p><div class="book-actions"><a class="read-button" href="{slug}.html">Leer y escuchar →</a></div></div></article>'
assert '<!-- SPANISH_BOOKS -->' in page
page=page.replace('<!-- SPANISH_BOOKS -->',card+'\n<!-- SPANISH_BOOKS -->',1)
entry=json.dumps(dict(title=title,author=author+' · 1869 (ed. 1916)',href=slug+'.html',image=cover,alt='Portada ilustrada de Cuentos morales para niños formales',description=desc,genre='International Literature · Español'),ensure_ascii=False)
assert 'const catalogOnlyBooks=[' in cat
cat=cat.replace('const catalogOnlyBooks=[','const catalogOnlyBooks=[\n '+entry+',',1)
write('public/books/'+slug+'.json',json.dumps(dict(title=title,author=author,language='es',readOnly=False,sections=sections),ensure_ascii=False,indent=2)+'\n')
original='\n\n'.join(source)+'\n'
write('sources/'+slug+'-1916-transcription.txt',original)
write('SOURCES-'+slug+'.md',f'# {title}\n\nRafael Pombo (Colombia). First publication New York, 1869. Reading edition: the 22 pieces in Fábulas y verdades, Bogotá, Imprenta Nacional, 1916. U.S. public domain original text; not represented as a verified reproduction of the 1869 printing.\n\nHistorical facsimile and contents: https://archive.org/details/fabulasyverdades00pombuoft\n\nDigital transcription used: {url}\n\nOriginal collection record: https://babel.banrepcultural.org/digital/collection/p17054coll10/id/2718/\n\nSHA256 of extracted transcription: '+hashlib.sha256(original.encode()).hexdigest()+f'\n\n22 sections, {words} words. Verse line breaks retained; three prose pieces reflowed; obvious typographical errors corrected and standalone Roman section numerals expanded. Full comparison against historical facsimile and audible narration review remain pending.\n')
write(slug+'.html',reader);write('childrens-library.html',page);write('catalog.html',cat)
print('Validated 22 sections; reader syntax OK.',words)
