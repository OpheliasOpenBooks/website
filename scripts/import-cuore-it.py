import hashlib,io,json,pathlib,posixpath,re,subprocess,unicodedata,urllib.request,zipfile
from bs4 import BeautifulSoup
root=pathlib.Path('.')
slug='cuore-it'
title='Cuore'
author='Edmondo De Amicis'
desc='Il diario di Enrico Bottini, un ragazzo di Torino, tra scuola, amicizia, famiglia e racconti mensili.'
source='https://libridominiopubblico.it/scarica/cuore/txt/'
epub='https://libridominiopubblico.it/scarica/cuore/epub/'
groups=[
('Ottobre','Il primo giorno di scuola|Il nostro maestro|Una disgrazia|Il ragazzo calabrese|I miei compagni|Un tratto generoso|La mia maestra di prima superiore|In una soffitta|La scuola|Il piccolo patriotta padovano|Lo spazzacamino|Il giorno dei morti'),
('Novembre','Il mio amico Garrone|Il carbonaio e il signore|La maestra di mio fratello|Mia madre|Il mio compagno Coretti|Il Direttore|I soldati|Il protettore di Nelli|Il primo della classe|La piccola vedetta lombarda'),
('Dicembre','I poveri|Il trafficante|Vanità|La prima nevicata|Il muratorino|Una palla di neve|Le maestre|In casa del ferito|Il piccolo scrivano fiorentino|La volontà|Gratitudine'),
('Gennaio','Il maestro supplente|La libreria di Stardi|Il figliuolo del fabbro ferraio|Una bella visita|I funerali di Vittorio Emanuele|Franti, cacciato dalla scuola|Il tamburino sardo|L’amor di patria|Invidia|La madre di Franti|Speranza'),
('Febbraio','Una medaglia ben data|Buoni propositi|Il vaporino|Superbia|I feriti del lavoro|Il prigioniero|L’infermiere di Tata|L’officina|Il piccolo pagliaccio|L’ultimo giorno di carnevale|I ragazzi ciechi|Il maestro malato|La strada'),
('Marzo','Le scuole serali|La lotta|I parenti dei ragazzi|Il numero 78|Il piccolo morto|La vigilia del 14 marzo|La distribuzione dei premii|Litigio|Mia sorella|Sangue romagnolo|Il muratorino moribondo|Il conte Cavour'),
('Aprile','Primavera|Re Umberto|L’asilo infantile|Alla ginnastica|Il maestro di mio padre|Convalescenza|Gli amici operai|La madre di Garrone|Giuseppe Mazzini|Valor civile'),
('Maggio','I bambini rachitici|Sacrificio|L’incendio|Dagli Apennini alle Ande|Estate|Poesia|La sordomuta'),
('Giugno','Garibaldi|L’esercito|Italia|32 gradi|Mio padre|In campagna|La distribuzione dei premii agli operai|La mia maestra morta|Grazie!|Naufragio'),
('Luglio','L’ultima pagina di mia madre|Gli esami|L’ultimo esame|Addio')]
entries=[('','Prefazione')]+[(m,n) for m,ns in groups for n in ns.split('|')]
assert len(entries)==101,len(entries)
def key(s):
 return re.sub(r'[^a-z0-9]+','',unicodedata.normalize('NFKD',s.casefold()).encode('ascii','ignore').decode())
def variants(n):
 k=key(n)
 v={k,k.replace('premii','premi'),k.replace('apennini','appennini'),k.replace('patriotta','patriota')}
 if k=='ilpiccolomorto':v.add('unpiccolomorto')
 if k=='prefazione':v.update(['prefazionedellautore','dedicadellautore'])
 return v
def fetch(url):
 req=urllib.request.Request(url,headers={'User-Agent':'OpheliasOpenBooks/1.0 (historical literature library)'})
 with urllib.request.urlopen(req,timeout=50) as r:return r.read()
def clean(s):
 return re.sub(r'\s+',' ',unicodedata.normalize('NFC',s)).strip()
def txt_blocks(data):
 s=data.decode('utf-8-sig').replace('\r\n','\n').replace('\r','\n')
 # The text edition uses line-separated headings and paragraphs.
 return [clean(x) for x in s.splitlines() if clean(x)]
def epub_blocks(data):
 from xml.etree import ElementTree as ET
 with zipfile.ZipFile(io.BytesIO(data)) as z:
  c=ET.fromstring(z.read('META-INF/container.xml'))
  opf=c.find('.//{*}rootfile').attrib['full-path']
  doc=ET.fromstring(z.read(opf))
  manifest={e.attrib['id']:e.attrib['href'] for e in doc.findall('.//{*}manifest/{*}item')}
  result=[]
  for el in doc.findall('.//{*}spine/{*}itemref'):
   path=posixpath.normpath(posixpath.join(posixpath.dirname(opf),manifest[el.attrib['idref']]))
   soup=BeautifulSoup(z.read(path),'html.parser')
   for e in soup.select('nav,script,style,.footnote,.pagenum'):
    e.decompose()
   for e in soup.select('h1,h2,h3,h4,h5,h6,p,blockquote'):
    if e.find(['p','h1','h2','h3','h4','h5','h6']):continue
    if e.find_parent(['p','blockquote']):continue
    result.append(clean(e.get_text(' ',strip=True)))
  return result
def parse(blocks):
 # Locate the actual preface by its opening, rather than a table-of-contents match.
 starts=[i for i,x in enumerate(blocks) if key(x) in variants('Prefazione')]
 sections=None
 for start in starts:
  if 'questolibro' not in key(' '.join(blocks[start+1:start+10])):continue
  current=[];pos=start+1;matches=[start]
  for month,name in entries[1:]:
   found=next((i for i in range(pos,len(blocks)) if key(blocks[i]) in variants(name)),None)
   if found is None:raise ValueError('Missing chapter '+name)
   matches.append(found);pos=found+1
  for j,(month,name) in enumerate(entries):
   ps=blocks[matches[j]+1:matches[j+1] if j+1<len(matches) else len(blocks)]
   if j==len(entries)-1:
    end=next((i for i,p in enumerate(ps) if 'iononpoteidirnulla' in key(p)),None)
    assert end is not None,'Final sentence not found'
    ps=ps[:end+1]
    ps[-1]=re.sub(r'(?is)(E io non potei dir nulla[.!?]).*$',r'\1',ps[-1])
   ps=[re.sub(r'\[\s*\d+\s*\]','',p).strip() for p in ps if key(p) not in {key(m) for m,_ in groups} and key(p) not in {'fine','indice',''}]
   ps=[p for p in ps if p]
   current.append({'name':(month+' — ' if month else '')+name,'paragraphs':ps})
  sections=current;break
 assert sections is not None,'Cannot locate preface'
 counts=[sum(len(p.split()) for p in s['paragraphs']) for s in sections]
 assert len(sections)==101 and min(counts)>40 and sum(counts)>65000,counts
 assert 'primogiornodiscuola' in key(' '.join(sections[1]['paragraphs'][:6]))
 assert 'iononpoteidirnulla' in key(sections[-1]['paragraphs'][-1])
 assert not any('\ufffd' in p or 'creativecommons.org' in p for s in sections for p in s['paragraphs'])
 return sections,counts
for url,extract in [(epub,epub_blocks),(source,txt_blocks)]:
 try:
  data=fetch(url);sections,counts=parse(extract(data));break
 except Exception as exc:print(url,repr(exc),flush=True)
else:raise RuntimeError('No complete validated Italian edition')
def write(path,s):
 p=root/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,encoding='utf-8')
reader=(root/'cuentos-de-navidad-y-reyes-es.html').read_text(encoding='utf-8')
old_desc='Dieciocho relatos de Navidad, Reyes y Semana Santa sobre la compasión, la fe y la vida humana. Literatura clásica para lectores mayores; algunos cuentos abordan temas difíciles.'
reader=reader.replace('Cuentos de Navidad y Reyes',title).replace('Emilia Pardo Bazán',author).replace('1902','1886').replace('España','Italia').replace('cuentos-de-navidad-y-reyes-es',slug).replace(old_desc,desc)
reader=re.sub(r'const EXPECTED_SECTIONS=\d+;', 'const EXPECTED_SECTIONS=101;',reader)
reader=re.sub(r'(\.json)\?v=[0-9a-f]+',r'\1',reader)
reader=reader.replace('lang="es"','lang="it"').replace("new Intl.Segmenter('es'","new Intl.Segmenter('it'").replace("new Intl.Segmenter('en'","new Intl.Segmenter('it'").replace('/^es(?:[-_]|$)/i','/^it(?:[-_]|$)/i').replace("'es-ES'","'it-IT'").replace("'es-es'","'it-it'").replace('spanishNarrationParts','italianNarrationParts').replace('spanishTempoVersion','italianTempoVersion').replace('20261214-spanish','1.4.31-italian').replace('español','italiano').replace('spanish-books','italian-books')
translations={'Preparando el texto…':'Preparazione del testo…','>Fin<':'>Fine<','Página anterior':'Pagina precedente','Página siguiente':'Pagina successiva','Capítulo o cuento':'Capitolo o racconto','Seleccionar capítulo o cuento':'Seleziona un capitolo','Leer en voz alta':'Leggi ad alta voce','Sonido activado':'Audio attivo','Sonido desactivado':'Audio disattivato','Avance automático':'Avanzamento automatico','Configuración':'Impostazioni','Ir a la página':'Vai alla pagina','Narrador (voz del dispositivo)':'Narratore (voce del dispositivo)','Voz automática en italiano':'Voce italiana automatica','Velocidad de lectura':'Velocità di lettura','Tamaño del texto':'Dimensione del testo','Modo nocturno':'Modalità notturna','Marcar página':'Aggiungi segnalibro','Marcar esta página':'Aggiungi segnalibro','Página marcada':'Pagina segnata','Tu lugar y marcador se guardan en este dispositivo.':'La posizione e il segnalibro vengono salvati su questo dispositivo.','Continuar':'Continua','Pausar':'Pausa','Página ':'Pagina ','Ampliar portada':'Ingrandisci copertina','Portada ilustrada de':'Copertina illustrata di','Actualiza la página para volver a intentarlo.':'Aggiorna la pagina per riprovare.','No se pudo cargar el libro.':'Impossibile caricare il libro.','No hay una voz en italiano instalada. Añade una voz en italiano en la configuración de tu dispositivo.':'Nessuna voce italiana installata. Aggiungi una voce italiana nelle impostazioni del dispositivo.','No responde ninguna voz en italiano. Comprueba la configuración de tu dispositivo.':'Nessuna voce italiana risponde. Controlla le impostazioni del dispositivo.','Probando otra voz en italiano…':'Prova di un’altra voce italiana…'}
for x,y in translations.items():reader=reader.replace(x,y)
reader=re.sub(r'<div class="source">[\s\S]*?</div>','<div class="source">Italia, Milano, 1886; edizione Fratelli Treves, 1889. Testo storico di pubblico dominio; trascrizione Wikisource (CC BY-SA 4.0), ripresa da Libri di dominio pubblico, con impaginazione adattata. Crediti e licenza della trascrizione: <a href="sources/cuore-it-credits.txt">fonti</a>. <a href="childrens-library.html#italian-books">Torna alla biblioteca per ragazzi</a>.</div>',reader,count=1)
assert 'EXPECTED_SECTIONS=101' in reader and "u.lang=voice?.lang||'it-IT'" in reader and 'Pardo Bazán' not in reader
for js in re.findall(r'<script>([\s\S]*?)</script>',reader):subprocess.run(['node','--check','-'],input=js,text=True,check=True)
page=(root/'childrens-library.html').read_text(encoding='utf-8')
cat=(root/'catalog.html').read_text(encoding='utf-8')
assert slug+'.html' not in page and slug+'.html' not in cat and not (root/(slug+'.html')).exists()
card=f'<article class="book-card"><a class="children-cover" href="{slug}.html" tabindex="-1" aria-hidden="true"><img src="public/art/historical-cover-fallback.svg" alt="" loading="lazy" decoding="async"></a><div class="book-info"><span class="genre">Italia · Italiano</span><h3>{title}</h3><p class="author">{author}</p><p class="publication">Milano, Italia · 1886</p><p class="blurb">{desc}</p><div class="book-actions"><a class="read-button" href="{slug}.html">Leggi e ascolta →</a></div></div></article>'
if '<!-- ITALIAN_BOOKS -->' in page:
 page=page.replace('<!-- ITALIAN_BOOKS -->',card+'\n<!-- ITALIAN_BOOKS -->',1)
else:
 assert '<!-- INTERNATIONAL_LANGUAGES -->' in page
 page=page.replace('<!-- INTERNATIONAL_LANGUAGES -->','<section aria-labelledby="italian-heading"><h3 id="italian-heading" class="language-heading">Letteratura italiana</h3><p class="international-intro">Classici per ragazzi da leggere e ascoltare in italiano.</p><div class="catalog-grid" id="italian-books">'+card+'\n<!-- ITALIAN_BOOKS --></div></section><!-- INTERNATIONAL_LANGUAGES -->',1)
entry=json.dumps(dict(title=title,author=author+' · 1886',href=slug+'.html',image='public/art/historical-cover-fallback.svg',alt='Copertina provvisoria',description=desc,genre='International Literature · Italiano'),ensure_ascii=False)
assert 'const catalogOnlyBooks=[' in cat
cat=cat.replace('const catalogOnlyBooks=[','const catalogOnlyBooks=[\n '+entry+',',1)
write('public/books/'+slug+'.json',json.dumps(dict(title=title,author=author,language='it',readOnly=False,sections=sections),ensure_ascii=False,indent=2)+'\n')
credits=f'{title} — {author} (1846–1908). Milano, Fratelli Treves, first published 1886; 1889 edition. Historical text public domain. Transcription: Wikisource contributors, https://it.wikisource.org/wiki/Cuore_(1889) and revision history; distribution via https://libridominiopubblico.it/libri/cuore/ ; transcription licensed CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/). Adaptations: chapter organization by historical printed index, whitespace and pagination, removal of page markers; adapted transcription shared under the same license. Source {url}; SHA256 {hashlib.sha256(data).hexdigest()}. Counts: {counts}. Actual narration pronunciation depends on device voice.\n'
write('sources/'+slug+'-credits.txt',credits)
write('SOURCES-'+slug+'.md',credits)
write(slug+'.html',reader);write('childrens-library.html',page);write('catalog.html',cat)
print('Validated preface and 100 chapters:',counts,flush=True)
