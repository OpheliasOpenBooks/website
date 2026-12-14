import json, re, pathlib, urllib.request, urllib.parse, hashlib, subprocess, unicodedata, time
from bs4 import BeautifulSoup
root=pathlib.Path('.')
slug='cuentos-de-la-selva-es'
title='Cuentos de la selva'
author='Horacio Quiroga'
desc='Ocho cuentos de aventuras, amistad y solidaridad entre los animales y los habitantes de la selva de Misiones.'
# First-edition order and revision IDs verified against the 1918 Wikisource index.
stories=[
 ('La tortuga gigante',1379993,'Había una vez un hombre','palmadita de cariño en el lomo'),
 ('Las medias de los flamencos',1212438,'Cierta vez las víboras','burlarse de ellos'),
 ('El loro pelado',1340003,'Había una vez una bandada','Y Pedrito también'),
 ('La guerra de los yacarés',1340002,'En un río muy grande','nada de buques de guerra'),
 ('La gama ciega',1470207,'Había una vez una venado','su amiga la gamita'),
 ('Historia de dos cachorros de coatí y de dos cachorros de hombre',1340019,'Había una vez una coatí','la vida de la selva'),
 ('El paso del Yabebirí',1669015,'En el río Yabebirí','una vez contra los tigres'),
 ('La abeja haragana',1340250,'Había una vez en una colmena','la vida de un hombre y de una abeja')]
def norm(s):return re.sub(r'\s+',' ',unicodedata.normalize('NFC',s)).strip()
def get(url):
 for i in range(3):
  try:
   req=urllib.request.Request(url,headers={'User-Agent':'OpheliasOpenBooks/1.0 (historical literature digitization; github.com/OpheliasOpenBooks/website)'})
   with urllib.request.urlopen(req,timeout=45) as res:return res.read().decode('utf-8')
  except Exception:
   if i==2:raise
   time.sleep(2**i)
def write(path,s):
 p=root/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,encoding='utf-8')
def clean(p):
 p=norm(p).replace('\u00ad','').replace('\u2060','').replace('—-','—')
 p=re.sub(r'\b(fué|Fué|dió|Dió|vió|Vió|oir|Oir|fuí|Fuí)\b',lambda m:dict(zip(['fué','Fué','dió','Dió','vió','Vió','oir','Oir','fuí','Fuí'],['fue','Fue','dio','Dio','vio','Vio','oír','Oír','fui','Fui']))[m[0]],p)
 fixes={'fuer zas':'fuerzas','gravemente enfermó':'gravemente enfermo','pegade escamas':'pegado escamas','an tes':'antes','tięnen':'tienen','ponen os':'ponemos','ponenos':'ponemos','víbo ras':'víboras','bíen':'bien','Efectivanmente':'Efectivamente','nuy bien':'muy bien','supie ron':'supieron','vivíam':'vivían','llaió':'llamó','sahio':'sabio','he cho':'hecho','melizos':'mellizos','an darán':'andarán','ningún hombre vivo a incomodarlo':'ningún hombre vino a incomodarlo','ori lla':'orilla','nomento':'momento','galinero':'gallinero','un vez':'una vez','dejo de respirar':'dejó de respirar','zo rro':'zorro','contáudoles':'contándoles','tieden':'tienden','una pobres abejas':'unas pobres abejas','Río - de - las - rayas':'Río de las rayas'}
 for old,new in fixes.items():p=re.sub(r'(?<!\w)'+re.escape(old)+r'(?!\w)',new,p)
 if re.fullmatch(r'[.…*\s]+',p):return ''
 return p
sections=[];raw=[];urls=[]
for name,rev,start,end in stories:
 url='https://es.wikisource.org/w/index.php?oldid='+str(rev)
 api='https://es.wikisource.org/w/api.php?'+urllib.parse.urlencode({'action':'parse','oldid':rev,'prop':'text','format':'json','formatversion':2})
 data=json.loads(get(api))
 soup=BeautifulSoup(data['parse']['text'],'html.parser')
 for el in soup.select('.pagenum, .mw-editsection, .reference, .noprint, sup.reference, .ws-pagenum, .mw-references-wrap'):el.decompose()
 ps=[]
 for el in soup.find_all('p'):
  if el.find_parent('table'):continue
  p=norm(el.get_text())
  if p:ps.append(p)
 idx=next((i for i,p in enumerate(ps) if p.startswith(start) or p.startswith(start[1:])),None)
 if idx is None:raise ValueError(f'{name}: opening missing; first paragraphs {ps[:5]}')
 ps=ps[idx:]
 if ps[0].startswith(start[1:]):ps[0]=start[0]+ps[0]
 # Require the known final sentence to prevent truncation or inclusion of navigation.
 last=next((i for i,p in enumerate(ps) if end.casefold() in p.casefold() and (name!='Las medias de los flamencos' or 'pescadito' in p)),None)
 if last is None:raise ValueError(f'{name}: ending missing')
 ps=ps[:last+1]
 raw.append(name+'\n\n'+'\n\n'.join(ps));urls.append(url)
 cleanps=[x for p in ps if (x:=clean(p))]
 if len(cleanps)<20 or sum(len(p.split()) for p in cleanps)<900:raise ValueError(f'{name}: unexpectedly short')
 # The four Roman-numbered rules in La gama ciega remain in their original order;
 # normalize standalone numerals for Spanish narration rather than speaking letters.
 cleanps=[{'I':'Primera.','II':'Segunda.','III':'Tercera.','IV':'Cuarta.'}.get(p,p) if name=='La gama ciega' else p for p in cleanps]
 sections.append({'name':name,'paragraphs':cleanps})
 print(name,len(cleanps),sum(len(p.split()) for p in cleanps),flush=True)
assert len(sections)==8
assert sum(len(p.split()) for s in sections for p in s['paragraphs'])>10000
source='\n\n'.join(raw)+'\n'
template=(root/'la-edad-de-oro-es.html').read_text()
reader=template.replace('La Edad de Oro',title).replace('José Martí',author).replace('1889','1918').replace('la-edad-de-oro-es',slug).replace('la-edad-de-oro-cover.webp','historical-cover-fallback.svg').replace('Nueva York, Estados Unidos','Buenos Aires, Argentina').replace('Cuentos, poemas e historias para los niños de América, publicados originalmente en cuatro números.',desc)
reader=re.sub(r'const EXPECTED_SECTIONS=\d+;', 'const EXPECTED_SECTIONS=8;',reader)
reader=re.sub(r'<div class="source">[\s\S]*?</div>','<div class="source">Autor uruguayo. Primera publicación: Buenos Aires, Argentina, 1918. Texto original en español, de dominio público en Estados Unidos. Transcripción de la primera edición: Wikisource (CC BY-SA 4.0). Véase la ficha de fuentes de esta edición. <a href="childrens-library.html#spanish-books">Volver a la biblioteca infantil</a>.</div>',reader,count=1)
reader=reader.replace("$('story-figure').hidden=state.page!==0;","$('story-figure').hidden=true;")
reader=reader.replace("v.lang.toLowerCase()==='es-us'","v.lang.toLowerCase()==='es-uy'").replace("u.lang=voice?.lang||'es-US'","u.lang=voice?.lang||'es-UY'")
for js in re.findall(r'<script>([\s\S]*?)</script>',reader):subprocess.run(['node','--check','-'],input=js,text=True,check=True)
assert 'spanishNarrationParts(paragraphs)' in reader and 'preserveLanguageText:true' in reader and 'EXPECTED_SECTIONS=8' in reader
page=(root/'childrens-library.html').read_text()
cat=(root/'catalog.html').read_text()
if slug+'.html' in page or (root/(slug+'.html')).exists():raise ValueError('Already imported; no overwrites')
card=f'<article class="book-card"><div class="book-info"><span class="genre">Uruguay · Español</span><h3>{title}</h3><p class="author">{author}</p><p class="publication">Buenos Aires, Argentina · 1918</p><p class="blurb">{desc}</p><div class="book-actions"><a class="read-button" href="{slug}.html">Leer y escuchar →</a></div></div></article>'
assert '<!-- SPANISH_BOOKS -->' in page
page=page.replace('<!-- SPANISH_BOOKS -->',card+'\n<!-- SPANISH_BOOKS -->',1)
entry=json.dumps(dict(title=title,author=author+' · 1918',href=slug+'.html',image='public/art/historical-cover-fallback.svg',alt='Portada provisional',description=desc,genre='International Literature · Español'),ensure_ascii=False)
assert 'const catalogOnlyBooks=[' in cat
cat=cat.replace('const catalogOnlyBooks=[','const catalogOnlyBooks=[\n '+entry+',',1)
write('public/books/'+slug+'.json',json.dumps(dict(title=title,author=author,language='es',readOnly=False,sections=sections),ensure_ascii=False,indent=2)+'\n')
write('sources/'+slug+'-wikisource.txt',source)
write('SOURCES-'+slug+'.md',f'# {title}\n\nHoracio Quiroga (Uruguay), Buenos Aires, Argentina, 1918. Original Spanish work, public domain in the United States. Transcription based on the 1918 edition at Spanish Wikisource (CC BY-SA 4.0 for transcription contributions). First-edition index: https://es.wikisource.org/wiki/Cuentos_de_la_selva\n\n'+'\n'.join(f'- {s[0]}: {u}' for s,u in zip(stories,urls))+'\n\nSource SHA256: '+hashlib.sha256(source.encode()).hexdigest()+'\n\nReading copy: obvious transcription errors corrected; dialogue rays remain in display but are silent in narration; no preliminary editorial material. Full line-by-line collation and audible narration review still required.\n')
write(slug+'.html',reader);write('childrens-library.html',page);write('catalog.html',cat)
print('Validated all eight stories and reader syntax.')
