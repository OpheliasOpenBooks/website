import json,re,pathlib,urllib.request,hashlib,subprocess,unicodedata,time
from bs4 import BeautifulSoup
root=pathlib.Path('.')
slug='cuentos-pintados-es'
title='Cuentos pintados'
author='Rafael Pombo'
desc='Siete cuentos en verso llenos de humor, animales, travesuras y enseñanzas, según la edición de Fábulas y verdades de 1916.'
urls=['https://www.erostrate.org/lire/colombie-52/sec-000.html','https://www.erostrate.org/lire/colombie-52/sec-006.html']
# Exact verse counts, openings and endings checked against the transcription of the 1916 edition.
spec=[
 ('El pardillo','Este era el lindo PARDILLO','Con lágrimas de pesar.',[5]*8),
 ('El renacuajo paseador','El hijo de Rana, Rinrín Renacuajo,','¡Y mamá Ranita solita quedó!',[6]+[4]*12),
 ('Simón el Bobito','Simón el Bobito llamó al pastelero:','Seguirá su historia pintoresca y fiel.',[4,2]+[4]*14),
 ('Pastorcita','Pastorcita perdió sus ovejas','Y al verlas como antes se puso a bailar.',[6]*5),
 ('Juan Chunguero','Era Juan Chunguero insigne gaitero','Y él su corderito y ella su cordero.',[4]*7),
 ('La pobre viejecita','Erase una viejecita','Y morir del mismo mal.',[4]*14),
 ('El gato bandido','Michín dijo a su mamá:','«¡Pero dame qué comer!»',[10]*8)]
def norm(s):return re.sub(r'\s+',' ',unicodedata.normalize('NFC',s)).strip()
def key(s):return ''.join(c for c in unicodedata.normalize('NFD',norm(s).casefold()) if unicodedata.category(c)!='Mn')
def get(url):
 for i in range(3):
  try:
   with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'OpheliasOpenBooks/1.0 historical literature'}),timeout=45) as res:return res.read().decode('utf-8-sig')
  except Exception:
   if i==2:raise
   time.sleep(2**i)
def write(path,s):
 p=root/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,encoding='utf-8')
def clean(line):
 # Only transparent typographical and accent corrections; no rewriting or modern adaptations.
 return line.replace('rëales','reales').replace('Erase una viejecita','Érase una viejecita').replace('mama Leonor','mamá Leonor').replace('El se hizo Pastor','Él se hizo Pastor').replace('Luégo','Luego').replace('Fuéra','Fuera').replace('al són','al son').replace('tánto robón','tanto robón')
raws=[get(url) for url in urls]
linesets=[]
for raw in raws:
 soup=BeautifulSoup(raw,'html.parser')
 for el in soup.select('script,style,nav,header,footer'):el.decompose()
 linesets.append([norm(x) for x in soup.get_text('\n',strip=True).splitlines() if norm(x)])
sections=[];source=[]
for i,(name,start,end,groups) in enumerate(spec):
 lines=linesets[0 if i<6 else 1]
 first=next((j for j,line in enumerate(lines) if key(line)==key(start)),None)
 assert first is not None,(name,'missing opening')
 last=next((j for j in range(first,len(lines)) if key(lines[j])==key(end)),None)
 assert last is not None,(name,'missing ending')
 verses=lines[first:last+1]
 assert len(verses)==sum(groups),(name,len(verses),sum(groups))
 source.append(name+'\n\n'+'\n'.join(verses))
 paras=[];pos=0
 for n in groups:
  paras.append('\n'.join(clean(v) for v in verses[pos:pos+n]));pos+=n
 sections.append({'name':name,'paragraphs':paras})
 print(name,len(verses),flush=True)
assert len(sections)==7 and sum(len(p.splitlines()) for s in sections for p in s['paragraphs'])==350
template=(root/'fabulas-literarias-es.html').read_text(encoding='utf-8')
reader=template.replace('Fábulas literarias',title).replace('Tomás de Iriarte',author).replace('1782','1867').replace('fabulas-literarias-es',slug).replace('fabulas-literarias-cover.webp','historical-cover-fallback.svg').replace('Madrid, España','Nueva York, Estados Unidos').replace('Fábulas en verso sobre la literatura, el ingenio y las costumbres humanas.',desc)
reader=re.sub(r'const EXPECTED_SECTIONS=\d+;', 'const EXPECTED_SECTIONS=7;',reader)
reader=re.sub(r'<div class="source">[\s\S]*?</div>','<div class="source">Autor colombiano. Primera publicación de la colección: Nueva York, D. Appleton y Cía., 1867. Esta lectura reproduce los siete cuentos de la sección Cuentos pintados de Fábulas y verdades (Bogotá, Imprenta Nacional, 1916), no una reconstrucción completa de la tirada de 1867. Texto histórico de dominio público en Estados Unidos. <a href="childrens-library.html#spanish-books">Volver a la biblioteca infantil</a>.</div>',reader,count=1)
reader=reader.replace("$('story-figure').hidden=state.page!==0;","$('story-figure').hidden=true;").replace("'es-es'","'es-co'").replace("'es-ES'","'es-CO'")
# Keep the reader's display verse line breaks; narrate sentences naturally, with the number in the rhyme spoken in Spanish.
reader=reader.replace("const text=p.replace(","const text=p.replace(/\\bcomo un 3\\b/g,'como un tres').replace(",1)
assert 'speed:0.9' in reader and 'spanishNarrationParts(paragraphs)' in reader and 'EXPECTED_SECTIONS=7' in reader and 'white-space:pre-line' in reader
for js in re.findall(r'<script>([\s\S]*?)</script>',reader):subprocess.run(['node','--check','-'],input=js,text=True,check=True)
page=(root/'childrens-library.html').read_text(encoding='utf-8')
cat=(root/'catalog.html').read_text(encoding='utf-8')
assert slug+'.html' not in page and not (root/(slug+'.html')).exists()
card=f'<article class="book-card"><div class="book-info"><span class="genre">Colombia · Español</span><h3>{title}</h3><p class="author">{author}</p><p class="publication">Nueva York, Estados Unidos · 1867 (texto de 1916)</p><p class="blurb">{desc}</p><div class="book-actions"><a class="read-button" href="{slug}.html">Leer y escuchar →</a></div></div></article>'
assert '<!-- SPANISH_BOOKS -->' in page
page=page.replace('<!-- SPANISH_BOOKS -->',card+'\n<!-- SPANISH_BOOKS -->',1)
entry=json.dumps(dict(title=title,author=author+' · 1867 (ed. 1916)',href=slug+'.html',image='public/art/historical-cover-fallback.svg',alt='Portada provisional',description=desc,genre='International Literature · Español'),ensure_ascii=False)
assert 'const catalogOnlyBooks=[' in cat
cat=cat.replace('const catalogOnlyBooks=[','const catalogOnlyBooks=[\n '+entry+',',1)
write('public/books/'+slug+'.json',json.dumps(dict(title=title,author=author,language='es',readOnly=False,sections=sections),ensure_ascii=False,indent=2)+'\n')
original='\n\n'.join(source)+'\n'
write('sources/'+slug+'-1916.txt',original)
write('SOURCES-'+slug+'.md',f'# {title}\n\nRafael Pombo (Colombia). Collection first published New York, D. Appleton & Co., 1867. Reading edition: the seven poems in Fábulas y verdades, Bogotá, Imprenta Nacional, 1916. Original Spanish poems are U.S. public domain. This is not claimed to be a complete reproduction of the 1867 printing.\n\nHistorical facsimile: https://archive.org/details/fabulasyverdades00pombuoft\n\nTranscription: Erostrate, https://www.erostrate.org/es/lire/colombie-52/index.html (source credits transcription collated against the 1916 scan). Source pages: '+'; '.join(urls)+'\n\n1867 collection record: https://www.bibliotecadigitaldebogota.gov.co/resources/3681491/\n\nSHA256 of retained verse transcription: '+hashlib.sha256(original.encode()).hexdigest()+'\n\nSeven poems, 350 verses validated by opening, ending and verse count. Stanzas grouped according to verse form. Minor accents/obvious transcription artifacts normalized, original vocabulary and rhyme preserved. Full independent collation and audible narration review pending.\n')
write(slug+'.html',reader);write('childrens-library.html',page);write('catalog.html',cat)
print('Validated seven poems, 350 verses; reader syntax OK.')
