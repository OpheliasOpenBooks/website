#!/usr/bin/env python3
import pathlib, re, json, html, urllib.request, subprocess, hashlib
from concurrent.futures import ThreadPoolExecutor
root=pathlib.Path('.')
works=[
 ('raton-perez-es','Ratón Pérez','Luis Coloma',36558,'1911 (edición independiente)','Madrid, España','España','El pequeño ratón que recoge los dientes de los niños, en un cuento escrito para el joven Alfonso XIII.',900,'es-ES'),
 ('fabulas-literarias-es','Fábulas literarias','Tomás de Iriarte',29497,'1782','Madrid, España','España','Fábulas en verso sobre la literatura, el ingenio y las costumbres humanas.',3000,'es-ES'),
 ('la-edad-de-oro-es','La Edad de Oro','José Martí',19898,'1889','Nueva York, Estados Unidos','Cuba','Cuentos, poemas e historias para los niños de América, publicados originalmente en cuatro números.',10000,'es-US')
]
template=(root/'the-tale-of-peter-rabbit.html').read_text(encoding='utf-8')
def write(p,s):
 p=root/p;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,encoding='utf-8')
def esc(s):return html.escape(s,quote=True)
def fetch(w):
 slug,title,author,num,year,place,origin,desc,minimum,locale=w
 for url in [f'https://www.gutenberg.org/cache/epub/{num}/pg{num}.txt',f'https://www.gutenberg.org/files/{num}/{num}-0.txt',f'https://gutenberg.pglaf.org/cache/epub/{num}/pg{num}.txt']:
  try:
   req=urllib.request.Request(url,headers={'User-Agent':'OpheliasOpenBook/1.0 historical text'})
   with urllib.request.urlopen(req,timeout=40) as response: raw=response.read(4_000_000).decode('utf-8-sig')
   raw=raw.replace('\r\n','\n').replace('\r','\n')
   start=re.search(r'(?im)^\*{3}\s*START OF (?:THE|THIS) PROJECT GUTENBERG EBOOK[^\n]*\*{3}\s*$',raw)
   end=re.search(r'(?im)^\*{3}\s*END OF (?:THE|THIS) PROJECT GUTENBERG EBOOK[^\n]*\*{3}\s*$',raw)
   if not start or not end or end.start()<=start.end():raise ValueError('source boundaries missing')
   body=raw[start.end():end.start()].strip()
   if len(body.split())<minimum:raise ValueError('source too short')
   if author.split()[-1].casefold() not in raw[:start.end()+10000].casefold():raise ValueError('source author mismatch')
   return raw,body,url
  except Exception as e:print(slug,url,e,flush=True)
 raise ValueError('source unavailable')
def parse(body,title):
 # Retain verse line breaks and original wording, including front matter; only remove visual markup.
 body=re.sub(r'(?is)\[(?:Illustration|Ilustración)(?::.*?)?\]','',body)
 body=re.sub(r'_([^_\n]+)_',r'\1',body)
 parts=[];name='Páginas iniciales';paras=[]
 def flush():
  nonlocal paras
  if paras:parts.append({'name':name,'paragraphs':paras});paras=[]
 for block in re.split(r'\n[ \t]*\n+',body):
  block=block.strip()
  if not block:continue
  if re.fullmatch(r'(?i)(?:fábula|capítulo|número)\s+(?:[IVXLCDM]+|\d+)[. :—-]*',block) or (len(block)<100 and block.isupper() and len(block.split())>=2):
   flush();name=re.sub(r'\s+',' ',block)
  paras.append('\n'.join(line.strip() for line in block.splitlines()))
 flush()
 return parts
def reader(w,n):
 slug,title,author,num,year,place,origin,desc,minimum,locale=w
 t=template.replace('The Tale of Peter Rabbit',title).replace('the-tale-of-peter-rabbit',slug).replace('Beatrix Potter',author).replace('1902 (privately printed 1901)',year)
 t=t.replace('Peter sneaks into Mr. McGregor’s garden, where a tempting feast becomes a perilous adventure.',desc)
 t=t.replace('<html lang="en">','<html lang="es">')
 t=re.sub(r'<p class="byline">.*?</p>',f'<p class="byline">{esc(author)} · {esc(year)} · {esc(place)}</p>',t,count=1)
 t=re.sub(r'<div class="source">[\s\S]*?</div>',f'<div class="source">Origen cultural: {esc(origin)}. Publicación: {esc(place)}, {esc(year)}. Texto histórico de dominio público en Estados Unidos. Fuente: Project Gutenberg, libro {num}. <a href="childrens-library.html#international-literature">Volver a International Literature</a>.</div>',t,count=1)
 t=t.replace('const EXPECTED_SECTIONS=1;',f'const EXPECTED_SECTIONS={n};')
 t=re.sub(r'function getNarrationParagraphs\(\)\{[\s\S]*?\n\}', 'function getNarrationParagraphs(){return pages[state.page]?.paragraphs||[];}',t,count=1)
 t=re.sub(r'function startupVoices\(synth\)\{[\s\S]*?\n\}',f"""function startupVoices(synth){{
 const spanish=synth.getVoices().filter(v=>/^es(?:[-_]|$)/i.test(v.lang));
 const selected=spanish.find(v=>v.voiceURI===state.voice);
 const preferred=spanish.filter(v=>v.lang.toLowerCase()==='{locale.lower()}');
 return [...new Set([selected,...preferred,...spanish].filter(Boolean))];
}}""",t,count=1)
 t=t.replace("const parts=narrator?.flowingProse?.(paragraphs,speechChunks)||speechChunks(paragraphs.join(' ')).map(text=>({text}));","const segmenter=new Intl.Segmenter('es',{granularity:'sentence'}); const parts=paragraphs.flatMap(p=>[...segmenter.segment(p)].map(s=>({text:s.segment.trim()}))).filter(s=>s.text);")
 t=t.replace('const voices=startupVoices(synth);','const voices=startupVoices(synth); if(!voices.length){note("No hay una voz en español instalada. Añade una voz en español en la configuración de tu dispositivo.");return;}')
 t=t.replace("u.lang=voice?.lang||'en-US';",f"u.lang=voice?.lang||'{locale}';")
 t=t.replace("u.__opheliaPauseMs=narrator?.flowingPauseAfter?.(part,chunks[i+1]);","u.__opheliaPauseMs=0;")
 t=re.sub(r'if\(window\.OpheliaNarration\?\.speakWithPauses\)\{[\s\S]*?else\{\s*for\(const u of speechQueue\)\{if\(token!==speechToken\)break;synth\.speak\(u\);\}\s*\}',"for(const u of speechQueue){if(token!==speechToken)break;synth.speak(u);}",t,count=1)
 t=t.replace("voiceList.filter(v=>/^en/i.test(v.lang))","voiceList.filter(v=>/^es(?:[-_]|$)/i.test(v.lang))")
 for a,b in [('Automatic English voice · prefers Sonia','Voz automática en español'),('No English voice responded. Check your device’s speech settings, then press Read aloud again.','No responde ninguna voz en español. Comprueba la configuración de tu dispositivo.'),('Trying another English voice…','Probando otra voz en español…'),('Read aloud','Leer en voz alta'),('Previous page','Página anterior'),('Next page','Página siguiente'),('Chapter or story','Capítulo o cuento'),('Select chapter or story','Seleccionar capítulo o cuento'),('Settings','Configuración'),('Narrator (device voice)','Narrador (voz del dispositivo)'),('Narration speed','Velocidad de lectura'),('Text size','Tamaño del texto'),('Evening theme','Modo nocturno'),('Auto-turn','Avance automático'),('Sound on','Sonido activado'),('Sound off','Sonido desactivado'),('Bookmark page','Marcar página'),('Bookmark this page','Marcar esta página'),('Bookmarked','Página marcada'),('The End','Fin'),('Page ','Página '),('Preparing the text…','Preparando el texto…'),('Your place and bookmark are saved on this device.','Tu lugar y marcador se guardan en este dispositivo.'),('Go to page','Ir a la página'),('The complete book could not be loaded. Refresh or read from the source linked below.','No se pudo cargar el libro. Actualiza la página para volver a intentarlo.'),('Please refresh this page to try again.','Actualiza la página para volver a intentarlo.')]:
  # Avoid replacing identifier names (e.g. applySettings and finishPage).
  if a in ['Settings','Page ']:continue
  t=t.replace(a,b)
 t=t.replace('>Settings<','>Configuración<').replace("'Page '","'Página '")
 t=t.replace('#prose p{margin:0 0 24px}', '#prose p{margin:0 0 24px;white-space:pre-line}')
 t=t.replace("for(const u of speechQueue){if(token!==speechToken)break;synth.speak(u);}","if(window.OpheliaNarration?.speakWithPauses){window.OpheliaNarration.speakWithPauses(synth,speechQueue,()=>token===speechToken,()=>paused,{sectionAnnouncement:false,voiceResolved:true,preserveLanguageText:true});}else{for(const u of speechQueue){if(token!==speechToken)break;synth.speak(u);}}")
 t=t.replace("public/js/ophelia-narration.js?v=1.4.31","public/js/ophelia-narration.js?v=20261210-international2")
 t=t.replace('<script defer src="public/js/ophelia-share.js">','<script defer src="public/js/ophelia-reading-shelf.js?v=2.4-bambi-cover" data-ophelia-reading-shelf="true"></script>\n<script defer src="public/js/ophelia-finished-shelf.js?v=2.0-separate-page" data-ophelia-finished-shelf="true"></script>\n<script defer src="public/js/ophelia-share.js">')
 # Spanish default tempo and one-time migration; preserve user-selected speeds.
 t=t.replace("id=\"speedview\">1×","id=\"speedview\">0.9×")
 t=t.replace("id=\"speed\" type=\"range\" min=\"0.5\" max=\"2\" value=\"1\"","id=\"speed\" type=\"range\" min=\"0.5\" max=\"2\" value=\"0.9\"")
 t=t.replace("speed:1, size:20","speed:0.9, size:20")
 t=t.replace("try{Object.assign(state,JSON.parse(localStorage.getItem(STORAGE)||'{}'));}catch{}","try{Object.assign(state,JSON.parse(localStorage.getItem(STORAGE)||'{}'));if(state.spanishTempoVersion!==1&&Number(state.speed)===1)state.speed=0.9;state.spanishTempoVersion=1;localStorage.setItem(STORAGE,JSON.stringify(state));}catch{}")
 # Validate executable code and guard against English-only startup.
 if 'function startupVoices(synth)' not in t or "u.lang=voice?.lang||'"+locale+"';" not in t or "voiceList.filter(v=>/^es" not in t:raise ValueError('Spanish voice configuration missing')
 for js in re.findall(r'<script>([\s\S]*?)</script>',t):subprocess.run(['node','--check','-'],input=js,text=True,check=True,capture_output=True)
 return t
def card(w):
 slug,title,author,num,year,place,origin,desc,minimum,locale=w
 return f'<article class="book-card"><div class="book-info"><span class="genre">{esc(origin)} · Español</span><h3>{esc(title)}</h3><p class="author">{esc(author)}</p><p class="publication">{esc(place)} · {esc(year)}</p><p class="blurb">{esc(desc)}</p><div class="book-actions"><a class="read-button" href="{slug}.html">Leer y escuchar →</a></div></div></article>'
def main():
 page=(root/'childrens-library.html').read_text();cat=(root/'catalog.html').read_text()
 completed=[];failed=[]
 with ThreadPoolExecutor(max_workers=3) as pool:
  futures=[pool.submit(fetch,w) for w in works]
  for w,f in zip(works,futures):
   slug,title,author,num,year,place,origin,desc,minimum,locale=w
   try:
    if (root/(slug+'.html')).exists():continue
    raw,body,url=f.result();parts=parse(body,title)
    count=sum(len(p.split()) for s in parts for p in s['paragraphs'])
    if count<minimum:raise ValueError('reading text too short')
    t=reader(w,len(parts))
    write('public/books/'+slug+'.json',json.dumps({'title':title,'author':author,'language':'es','readOnly':False,'sections':parts},ensure_ascii=False))
    write('sources/'+slug+'-gutenberg.txt',raw)
    write('SOURCES-'+slug+'.md',f'# {title}\n\n{author}. {year}; {place}. Cultural origin: {origin}. Original Spanish text. Public domain in the United States.\n\nSource: {url}\n\nSource SHA256: {hashlib.sha256(raw.encode()).hexdigest()}. Reading copy: {count} words. Verse line breaks retained; chapter segmentation and transcription presentation require editorial review.\n')
    write(slug+'.html',t)
    page=page.replace('<!-- SPANISH_BOOKS -->',card(w)+'\n<!-- SPANISH_BOOKS -->')
    entry=json.dumps({'title':title,'author':author+' · '+year,'href':slug+'.html','image':'public/art/historical-cover-fallback.svg','alt':'Decorative title placeholder','description':desc,'genre':'International Literature · Español'},ensure_ascii=False)
    cat=cat.replace('const catalogOnlyBooks=[','const catalogOnlyBooks=[\n '+entry+',',1)
    completed.append(slug);print('Imported',slug,count,flush=True)
   except Exception as e:failed.append(slug);print('FAILED',slug,str(e),flush=True)
 if completed:page=re.sub(r'<p id="spanish-empty">[\s\S]*?</p>','',page,count=1)
 page=re.sub(r'(<p id="count" aria-live="polite">)\d+',lambda m:m.group(1)+str(page.count('class="book-card"')),page,count=1)
 write('childrens-library.html',page);write('catalog.html',cat)
 write('editorial/international-import-results.json',json.dumps({'imported':completed,'failed':failed},indent=2))
 if not completed:raise SystemExit('No new Spanish titles imported')
if __name__=='__main__':main()
