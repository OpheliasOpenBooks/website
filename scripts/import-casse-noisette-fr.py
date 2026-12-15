import json,pathlib,re,subprocess,unicodedata,urllib.request,urllib.parse,hashlib,time
from bs4 import BeautifulSoup
root=pathlib.Path('.')
slug='casse-noisette-fr'
title='Histoire d’un casse-noisette'
author='Alexandre Dumas'
desc='Le soir de Noël, Marie découvre un casse-noisette enchanté et entre dans un monde merveilleux de jouets, de souris et de royaumes féeriques.'
names=['Préface','Le parrain Drosselmayer','L’arbre de Noël','Le petit homme au manteau de bois','Choses merveilleuses','La bataille','La maladie','Histoire de la noisette Krakatuk et de la princesse Pirlipate','L’oncle et le neveu','La capitale','Le royaume des poupées','Le voyage','Conclusion']
base='https://fr.wikisource.org/wiki/'
def clean(t):return re.sub(r'\s+',' ',unicodedata.normalize('NFC',t)).strip()
def key(t):return re.sub(r'[^a-z0-9]','',unicodedata.normalize('NFKD',t.casefold()).encode('ascii','ignore').decode())
def get(url):
 for attempt in range(3):
  try:
   req=urllib.request.Request(url,headers={'User-Agent':'OpheliasOpenBooks/1.0 (public-domain literary edition; https://github.com/OpheliasOpenBooks/website)'})
   with urllib.request.urlopen(req,timeout=45) as r:return r.read()
  except Exception:
   if attempt==2:raise
   time.sleep(3*(attempt+1))
sections=[];sources=[]
for i,name in enumerate(names):
 url=base+urllib.parse.quote('Histoire_d’un_casse-noisette/'+('Préface' if i==0 else 'Chapitre_'+str(i)))
 data=get(url);soup=BeautifulSoup(data,'html.parser')
 content=soup.select_one('.prp-pages-output')
 if content is None:content=soup.select_one('.mw-parser-output')
 assert content is not None,url
 for e in list(content.select('script,style,table,figure,figcaption,.ws-noexport,.noprint,.pagenum,.page-number,.pagenumber,.mw-editsection,.reference,.references,.ws-pagenum,.prp-pagequality,.prp-pagequality-banner,.header,.footer,.thumb,.pagequality')):
  if e.parent:e.decompose()
 ps=[]
 for e in content.find_all(['p','h1','h2','h3','h4','h5','h6']):
  if e.find_parent(['p','table','figure']):continue
  t=clean(e.get_text()).replace('M. (Monsieur)', 'Monsieur').replace('Mme (Madame)', 'Madame').replace('Mlle (Mademoiselle)', 'Mademoiselle').replace('dejouer comme auparavant','de jouer comme auparavant')
  t=re.sub(r'\[\s*\d+\s*\]','',t).strip()
  if not t or key(t)==key(name) or re.fullmatch(r'[\s*·—._-]+',t):continue
  if key(t).startswith('findelhistoireduncassenoisette'):continue
  if key(t) in ('histoireduncassenoisette','preface','conclusion') and not ps:continue
  ps.append(t)
 # Strip only navigation/edition material before the confirmed opening of the preface and chapter one.
 if i in (0,1):
  first='Il y avait une grande soirée' if i==0 else 'Il y avait une fois'
  start=next(j for j,p in enumerate(ps) if p.startswith(first))
  if i==0:ps=['Où il est expliqué comment l’auteur fut contraint de raconter l’histoire du Casse-Noisette de Nuremberg.']+ps[start:]
  else:ps=ps[start:]
 if i==12:
  # Match the verified final words even when the source joins paragraphs.
  ends=[j for j,p in enumerate(ps) if 'yeuxpourlesvoir' in key(p)]
  if not ends:
   print('Final chapter tail:',repr(ps[-6:]),flush=True)
   raise ValueError('Confirmed final sentence not found')
  ps=ps[:ends[-1]+1]
  ps[-1]=re.split(r"\bFIN\s+DE\s+L[’']\s*HISTOIRE\b",ps[-1],maxsplit=1,flags=re.I)[0].strip()
  assert key(ps[-1]).endswith('yeuxpourlesvoir'),repr(ps[-1][-400:])
 assert len(ps)>5 and sum(len(p.split()) for p in ps)>250,(name,len(ps))
 assert not any('\ufffd' in p or 'Wikisource' in p or 'Récupérée de' in p for p in ps),name
 sections.append(dict(name=name,paragraphs=ps))
 sources.append((url,hashlib.sha256(data).hexdigest()))
counts=[sum(len(p.split()) for p in x['paragraphs']) for x in sections]
assert len(sections)==13 and sum(counts)>22000,counts
assert 'Nuremberg' in sections[1]['paragraphs'][0]
assert 'miraculeuses' in ' '.join(sections[-1]['paragraphs'][-3:])
def write(path,s):
 p=root/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,encoding='utf-8')
reader=(root/'piccoli-eroi-it.html').read_text(encoding='utf-8')
replacements={
'Piccoli eroi':title,'Virginia Treves (Cordelia)':author,'1892':'1845','piccoli-eroi-it-cover.webp?v=5f11f459':'historical-cover-fallback.svg','piccoli-eroi-it':slug,
'I ragazzi della famiglia Morandi trascorrono l’autunno in campagna, imparando dalla sorella Maria il valore del coraggio, della generosità e dei piccoli eroismi quotidiani.':desc,
'lang="it"':'lang="fr"',' · Italia':' · France','italian-books':'french-books','italianTempoVersion':'frenchTempoVersion','italianNarrationParts':'frenchNarrationParts','1.4.31-italian':'1.4.31-french','it-IT':'fr-FR','it-it':'fr-fr','/^it(?:':'/^fr(?:',"Intl.Segmenter('it'":"Intl.Segmenter('fr'",
'Ingrandisci copertina':'Agrandir la couverture','Copertina illustrata di':'Couverture illustrée de','Preparazione del testo…':'Préparation du texte…','hidden>Fine':'hidden>Fin','Pagina precedente':'Page précédente','Pagina successiva':'Page suivante','Capitolo o racconto':'Chapitre','Seleziona un capitolo':'Choisir un chapitre','Leggi ad alta voce':'Lire à voix haute','Audio attivo':'Son activé','Audio disattivato':'Son désactivé','Avanzamento automatico':'Défilement automatique','Impostazioni':'Paramètres','Vai alla pagina':'Aller à la page','Narratore (voce del dispositivo)':'Narrateur (voix de votre appareil)','Voce italiana automatica':'Voix française automatique','Velocità di lettura':'Vitesse de lecture','Dimensione del testo':'Taille du texte','Modalità notturna':'Mode nuit','Aggiungi segnalibro':'Ajouter un marque-page','La posizione e il segnalibro vengono salvati su questo dispositivo.':'Votre progression et votre marque-page sont enregistrés sur cet appareil.','Aggiorna la pagina per riprovare.':'Actualisez la page pour réessayer.','Impossibile caricare il libro.':'Impossible de charger le livre.','Nessuna voce italiana installata. Aggiungi una voce italiana nelle impostazioni del dispositivo.':'Aucune voix française installée. Ajoutez une voix française dans les paramètres de votre appareil.','Nessuna voce italiana risponde. Controlla le impostazioni del dispositivo.':'Aucune voix française ne répond. Vérifiez les paramètres de votre appareil.','Prova di un’altra voce italiana…':'Essai d’une autre voix française…','Pagina ':'Page ','Pagina segnata':'Page marquée','▶ Continua':'▶ Reprendre','Ⅱ Pausa':'Ⅱ Pause','% read':'% lu','Complete story':'Conte intégral','Preparing the complete work…':'Préparation du texte intégral…','Unable to load the local text':'Impossible de charger le texte local','Preparing ':'Préparation : ','You have finished ':'Vous avez terminé ','Starting narration…':'Début de la narration…','Saved bookmark: page ':'Marque-page : page ','No bookmark set':'Aucun marque-page','Sound is on.':'Son activé.','Sound is off.':'Son désactivé.','Voice selected. Press ':'Voix sélectionnée. Appuyez sur ','The complete text is ready. Press ':'Le texte intégral est prêt. Appuyez sur ','Speed changed. Press ':'Vitesse modifiée. Appuyez sur ',' to begin.':' pour commencer.',' to hear this page.':' pour écouter cette page.',' to resume this spoken sentence.':' pour reprendre cette phrase.'}
for old,new in replacements.items():reader=reader.replace(old,new)
reader=reader.replace("+' of '+pages.length", "+' sur '+pages.length")
reader=reader.replace('Pagina segnata','Page marquée').replace('Page segnata','Page marquée')
reader=reader.replace('const EXPECTED_SECTIONS=32;','const EXPECTED_SECTIONS=13;').replace("$('story-figure').hidden=state.page!==0;","$('story-figure').hidden=true;")
reader=reader.replace('return first?[heading,...page.paragraphs]:page.paragraphs;', "return [...(first?[heading]:[]),...page.paragraphs,...(state.page===pages.length-1?['Fin.']:[])];")
reader=re.sub(r'<div class="source">[\s\S]*?</div>','<div class="source">France, 1845. Édition de Paris, Michel Lévy Frères, 1860. Texte intégral du conte, transcrit par les contributeurs de Wikisource (CC BY-SA 4.0), œuvre du domaine public aux États-Unis. Attribution détaillée : SOURCES-casse-noisette-fr.md. <a href="childrens-library.html#french-books">Retour à la bibliothèque pour enfants</a>.</div>',reader,count=1)
# French honorifics in speech only; preserve the printed text and sentence structure.
reader=reader.replace("const text=p.replace(","const text=p.replace(/\\bMM\\.\\s+/g,'Messieurs ').replace(/\\bM\\.\\s+/g,'Monsieur ').replace(/\\bMmes\\.?\\s+/g,'Mesdames ').replace(/\\bMme\\.?\\s+/g,'Madame ').replace(/\\bMlles\\.?\\s+/g,'Mesdemoiselles ').replace(/\\bMlle\\.?\\s+/g,'Mademoiselle ').replace(/\\bLouis XV\\b/g,'Louis quinze').replace(/\\bLouis XIV\\b/g,'Louis quatorze').replace(")
assert "u.lang=voice?.lang||'fr-FR'" in reader and "Intl.Segmenter('fr'" in reader and "const EXPECTED_SECTIONS=13;" in reader
assert 'piccoli-eroi' not in reader and 'Virginia Treves' not in reader and '/^it(?:' not in reader
for js in re.findall(r'<script>([\s\S]*?)</script>',reader):subprocess.run(['node','--check','-'],input=js,text=True,check=True)
page=(root/'childrens-library.html').read_text(encoding='utf-8')
cat=(root/'catalog.html').read_text(encoding='utf-8')
assert slug+'.html' not in page and slug+'.html' not in cat and not (root/(slug+'.html')).exists()
card=f'<article class="book-card"><a class="children-cover" href="{slug}.html" tabindex="-1" aria-hidden="true"><img src="public/art/historical-cover-fallback.svg" alt="" loading="lazy" decoding="async"></a><div class="book-info"><span class="genre">France · Français</span><h3>{title}</h3><p class="author">{author}</p><p class="publication">France · 1845 (éd. Paris, 1860)</p><p class="blurb">{desc}</p><div class="book-actions"><a class="read-button" href="{slug}.html">Lire et écouter →</a></div></div></article>'
section='<section aria-labelledby="french-heading"><h3 id="french-heading" class="language-heading">Littérature française</h3><p class="international-intro">Des classiques pour enfants à lire et à écouter en français.</p><div class="catalog-grid" id="french-books">'+card+'\n<!-- FRENCH_BOOKS --></div></section>'
assert '<!-- INTERNATIONAL_LANGUAGES -->' in page
page=page.replace('<!-- INTERNATIONAL_LANGUAGES -->',section+'<!-- INTERNATIONAL_LANGUAGES -->',1)
entry=json.dumps(dict(title=title,author=author+' · 1845',href=slug+'.html',image='public/art/historical-cover-fallback.svg',alt='Couverture provisoire',description=desc,genre='International Literature · Français'),ensure_ascii=False)
assert 'const catalogOnlyBooks=[' in cat
cat=cat.replace('const catalogOnlyBooks=[','const catalogOnlyBooks=[\n '+entry+',',1)
write('public/books/'+slug+'.json',json.dumps(dict(title=title,author=author,language='fr',readOnly=False,sections=sections),ensure_ascii=False,indent=2)+'\n')
write('sources/'+slug+'-transcription.txt','\n\n'.join(x['name']+'\n\n'+'\n\n'.join(x['paragraphs']) for x in sections)+'\n')
write('SOURCES-'+slug+'.md','# '+title+'\n\nAlexandre Dumas, Paris, Michel Lévy Frères, 1860 edition (first published 1845). Original work public domain in the US. Wikisource contributors, transcription available under CC BY-SA 4.0; attribution and page revision histories at the URLs below. Preface and all 12 chapters, excluding unrelated tales. Section word counts: '+str(counts)+'.\n\n'+'\n'.join('- '+u+' (SHA256 '+h+')' for u,h in sources)+'\n')
write(slug+'.html',reader);write('childrens-library.html',page);write('catalog.html',cat)
print('Validated',len(sections),'sections:',counts,flush=True)
