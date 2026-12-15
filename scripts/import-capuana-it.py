import hashlib,html,json,pathlib,re,subprocess,time,unicodedata,urllib.parse,urllib.request
from bs4 import BeautifulSoup
root=pathlib.Path('.')
slug='cera-una-volta-capuana-it'
title="C’era una volta… Fiabe"
author='Luigi Capuana'
desc='Diciannove fiabe italiane di Luigi Capuana, con re, principesse, fate, animali parlanti e avventure meravigliose.'
base="C'era una volta... Fiabe"
names=['Dedica','Prefazione','Spera di sole',"Le arance d'oro",'Ranocchino','Senza-orecchie','Il lupo mannaro','Cecina',"L'albero che parla",'I tre anelli','La vecchina','La fontana della bellezza','Il cavallo di bronzo',"L'uovo nero",'La figlia del re','Serpentina','Il soldo bucato','Tì, tìriti, tì','Testa-di-rospo','Topolino','Il racconta-fiabe']
def clean(s):
 return re.sub(r'[ \t\u00a0]+',' ',unicodedata.normalize('NFC',s)).strip()
def key(s):
 return re.sub(r'[^a-z0-9]+','',unicodedata.normalize('NFKD',s.casefold()).encode('ascii','ignore').decode())
def fetch(url):
 for attempt in range(3):
  try:
   req=urllib.request.Request(url,headers={'User-Agent':'OpheliasOpenBooks/1.0 (historical literature library; https://github.com/OpheliasOpenBooks/website)'})
   with urllib.request.urlopen(req,timeout=35) as r:return r.read()
  except Exception:
   if attempt==2:raise
   time.sleep(2*(attempt+1))
def page_url(name):
 return 'https://it.wikisource.org/wiki/'+urllib.parse.quote((base+'/'+name).replace(' ','_'),safe='/')
def extract(data,name):
 soup=BeautifulSoup(data,'html.parser')
 body=soup.select_one('.prp-pages-output') or soup.select_one('.mw-parser-output .pagetext') or soup.select_one('.pagetext')
 if body is None:
  body=soup.select_one('.mw-parser-output')
  if body is None:raise ValueError('Missing transcribed text container')
 for el in list(body.select('script,style,table,nav,.ws-pagenum,.pagenum,.prp-page-number,.prp-page-navigation,.mw-editsection,.noprint,.reference,.references,.reflist,.mw-references-wrap,.rh,.running-header,.headerTemplate,.ws-header,.ws-noexport,.noexport,.footnote,.thumb,.caption,.ws-footer')):
  if el.parent:el.decompose()
 # The opening decorative initial may be an image. Preserve its literal letter,
 # not an illustration filename. Other illustrations are intentionally omitted.
 for img in list(body.select('img')):
  alt=clean(img.get('alt',''))
  if len(alt)==1 and alt.isalpha():img.replace_with(alt)
  else:img.decompose()
 for br in body.select('br'):br.replace_with('\n')
 result=[]
 for p in body.select('p,div.poem,div.verse'):
  if p.find_parent(['p']) or any('poem' in x.get('class',[]) or 'verse' in x.get('class',[]) for x in p.parents if x is not body and hasattr(x,'get')):continue
  txt='\n'.join(clean(x) for x in p.get_text().splitlines() if clean(x))
  if 'poem' not in p.get('class',[]) and 'verse' not in p.get('class',[]):txt=re.sub(r'\s+',' ',txt)
  txt=re.sub(r'\[\s*\d+\s*\]','',txt).strip()
  if not txt or key(txt) in {key(name),'ceraunavolta','fine'} or re.fullmatch(r'[\s*·—._-]+',txt):continue
  result.append(txt)
 # Some editions place the dedication in a centered div instead of a paragraph.
 if name=='Dedica':
  assert 'miei cari nipotini' in body.get_text(' ',strip=True).casefold() or 'miei cari nipotini' in body.get_text(' ',strip=True).translate(str.maketrans('ΑΙΜΕ','AIME')).casefold(), 'Dedication missing'
  return ['Ai miei cari nipotini.']
 if name not in ['Prefazione'] and result:
  result[0]=re.sub(r"(?i)^era una volta\b","C’era una volta",result[0])
  result[0]=re.sub(r"(?i)^c\s+['’]?\s*era una volta\b","C’era una volta",result[0])
 return result
sections=[];sources=[]
for name in names:
 url=page_url(name)
 data=fetch(url)
 ps=extract(data,name)
 count=sum(len(p.split()) for p in ps)
 assert count>(3 if name=='Dedica' else 100 if name=='Prefazione' else 300),(name,count)
 assert not any('\ufffd' in p or 'Estratto da' in p or 'licenza Creative Commons' in p for p in ps),(name,'Navigation or invalid character')
 sections.append({'name':name,'paragraphs':ps})
 sources.append({'name':name,'url':url,'sha256':hashlib.sha256(data).hexdigest(),'words':count})
 print(name,count,flush=True)
 time.sleep(.3)
assert len(sections)==21 and sum(x['words'] for x in sources)>25000
assert 'fornaia' in ' '.join(sections[2]['paragraphs'][:3]).casefold()
assert 'quando sarete più grandi' in ' '.join(sections[-1]['paragraphs'][-3:]).casefold()
def write(path,s):
 p=root/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,encoding='utf-8')
reader=(root/'cuore-it.html').read_text(encoding='utf-8')
old_desc='Il diario di Enrico Bottini, un ragazzo di Torino, tra scuola, amicizia, famiglia e racconti mensili.'
# Use typographic apostrophes in the title to keep JavaScript string literals valid.
reader=reader.replace('Cuore',title).replace('Edmondo De Amicis',author).replace('1886','1882').replace('cuore-it',slug).replace(old_desc,desc)
reader=re.sub(r'const EXPECTED_SECTIONS=\d+;', 'const EXPECTED_SECTIONS=21;',reader)
reader=re.sub(r'(\.json)\?v=[0-9a-f]+',r'\1',reader)
reader=re.sub(r'<div class="source">[\s\S]*?</div>','<div class="source">Italia, 1882. Settima edizione, Firenze, R. Bemporad &amp; Figlio, 1902. Testo storico di pubblico dominio; trascrizione Wikisource, CC BY-SA 3.0, con impaginazione adattata. <a href="sources/'+slug+'-credits.txt">Crediti e licenza della trascrizione</a>. <a href="childrens-library.html#italian-books">Torna alla biblioteca per ragazzi</a>.</div>',reader,count=1)
assert 'EXPECTED_SECTIONS=21' in reader and "u.lang=voice?.lang||'it-IT'" in reader and 'Edmondo De Amicis' not in reader
for js in re.findall(r'<script>([\s\S]*?)</script>',reader):subprocess.run(['node','--check','-'],input=js,text=True,check=True)
page=(root/'childrens-library.html').read_text(encoding='utf-8')
cat=(root/'catalog.html').read_text(encoding='utf-8')
assert slug+'.html' not in page and slug+'.html' not in cat and not (root/(slug+'.html')).exists()
card=f'<article class="book-card"><a class="children-cover" href="{slug}.html" tabindex="-1" aria-hidden="true"><img src="public/art/historical-cover-fallback.svg" alt="" loading="lazy" decoding="async"></a><div class="book-info"><span class="genre">Italia · Italiano</span><h3>{title}</h3><p class="author">{author}</p><p class="publication">Italia · 1882 (ed. Firenze, 1902)</p><p class="blurb">{desc}</p><div class="book-actions"><a class="read-button" href="{slug}.html">Leggi e ascolta →</a></div></div></article>'
assert '<!-- ITALIAN_BOOKS -->' in page
page=page.replace('<!-- ITALIAN_BOOKS -->',card+'\n<!-- ITALIAN_BOOKS -->',1)
entry=json.dumps(dict(title=title,author=author+' · 1882',href=slug+'.html',image='public/art/historical-cover-fallback.svg',alt='Copertina provvisoria',description=desc,genre='International Literature · Italiano'),ensure_ascii=False)
assert 'const catalogOnlyBooks=[' in cat
cat=cat.replace('const catalogOnlyBooks=[','const catalogOnlyBooks=[\n '+entry+',',1)
write('public/books/'+slug+'.json',json.dumps(dict(title=title,author=author,language='it',readOnly=False,sections=sections),ensure_ascii=False,indent=2)+'\n')
credits=f'{title} — {author} (1839–1915). First published 1882; seventh edition, Florence, R. Bemporad & Figlio, 1902. Historical text public domain. Transcription by Italian Wikisource contributors, licensed CC BY-SA 3.0 (https://creativecommons.org/licenses/by-sa/3.0/). Individual source URLs and hashes below; contributor histories at each source. Adaptations: reading pagination, whitespace normalization, removal of page furniture and illustrations, restoration of decorative opening initials where identified; adapted transcription remains CC BY-SA 3.0. Complete dedication, preface, 19 stories. Device narration review pending.\n\n'+json.dumps(sources,ensure_ascii=False,indent=2)+'\n'
write('sources/'+slug+'-credits.txt',credits)
write('SOURCES-'+slug+'.md',credits)
write(slug+'.html',reader);write('childrens-library.html',page);write('catalog.html',cat)
print('Validated 19 fairy tales, dedication and preface.',flush=True)
