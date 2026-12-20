'use strict';
/* All source is editable. Narration reuses Alice’s grammar-aware sentence segmentation and queued speech strategy. Browser/device voices provide the actual spoken sound. */
const $=id=>document.getElementById(id);
const edition=JSON.parse(document.querySelector('main').dataset.edition);
const STORAGE='ophelia-kitchen-'+edition.slug;
let state={page:0, voice:'', speed:1, size:20, night:false, autoTurn:true, bookmark:-1};
try{Object.assign(state,JSON.parse(localStorage.getItem(STORAGE)||'{}'));}catch{}
// Keep existing English narrator and reading preferences; retire French controls.
delete state.frenchVoice;delete state.frenchTempo;delete state.frenchPitch;
const save=()=>{try{localStorage.setItem(STORAGE,JSON.stringify(state));}catch{}};
let soundOn=true;
let initialRender=true;
let segments=[],pages=[],voiceList=[],speechToken=0, speaking=false,paused=false, speechQueue=[],speechCursor=0,speechResumeAt=0,pageSpeechDone=false,startTimer=null,utterance=null;
const note=text=>{$('message').textContent=text};
function paginate(sections){
 const out=[];
 sections.forEach((part,section)=>{
  let page=[],words=0;
  const flush=()=>{if(page.length){out.push({section,sectionName:part.name,paragraphs:page});page=[];words=0;}};
  for(const par of part.paragraphs){
   const n=(par.match(/\S+/g)||[]).length;
   if(n>480){
    for(const chunk of par.match(/[^.!?]+[.!?]+[”’"']?|[^.!?]+$/g)||[par]){
      const k=(chunk.match(/\S+/g)||[]).length;
      if(words+k>340&&page.length)flush();
      page.push(chunk.trim());words+=k;
    }
   }else{if(words+n>355&&page.length)flush();page.push(par);words+=n;}
  }
  flush();
 });
 return out;
}

function stop(){window.OpheliaNarration?.clearReading?.();
 speechToken++;clearTimeout(startTimer);if('speechSynthesis' in window)window.speechSynthesis.cancel();
 speaking=false;paused=false;speechQueue=[];speechCursor=0;pageSpeechDone=false;utterance=null;updatePlay();
}
function updatePlay(){$('play').textContent=speaking?(paused?'▶ Resume':'Ⅱ Pause'):'▶ Read aloud';}
function getText(){return pages[state.page]?.paragraphs.join(' ')||'';}
function pickVoice(){return voiceList.find(v=>v.voiceURI===state.voice&&/^en(?:-|$)/i.test(v.lang))||window.OpheliaNarration?.preferredEnglishVoices?.(voiceList)?.[0]||voiceList.find(v=>/^en-GB/i.test(v.lang))||voiceList.find(v=>/^en/i.test(v.lang))||null;}
// This function is copied from the original Alice reader to preserve its exact
// sentence-boundary, abbreviation, punctuation, and Victorian-clause rules.
function speechChunks(text){
 if(window.OpheliaNarration&&window.OpheliaNarration.speechChunks)return window.OpheliaNarration.speechChunks(text);
 const spokenText=window.OpheliaNarration ? window.OpheliaNarration.normalizeForSpeech(text) : text;
 const clean=spokenText.replace(/\*\s*/g,'').replace(/\s+/g,' ').trim();
 if(!clean)return [];
 // Mask non-terminal periods for segmentation only; slice the untouched source.
 const protectedText=clean
  .replace(/\b(?:Mr|Mrs|Ms|Dr|Prof|Rev|St|Capt|Lt|Col|Gen|Sr|Jr)\./gi,m=>m.replace(/\./g,'\uE000'))
  .replace(/\b(?:[A-Za-z]\.){2,}/g,m=>m.replace(/\./g,'\uE000'))
  .replace(/\b[A-Z]\.(?=\s+(?:[A-Z]\.|[A-Z][a-z]))/g,m=>m.replace('.','\uE000'))
  .replace(/(\d)\.(?=\d)/g,'$1\uE000');
 let segments;
 if(typeof Intl!=='undefined'&&typeof Intl.Segmenter==='function'){
  segments=Array.from(new Intl.Segmenter('en',{granularity:'sentence'}).segment(protectedText),x=>clean.slice(x.index,x.index+x.segment.length).trim());
 }else{
  // Fallback for older browsers: terminal punctuation plus its closing quotes.
  segments=[];let start=0;const ends=/[.!?]+[”’"')\]]*(?:\s+|$)/g;let m;
  while((m=ends.exec(protectedText))){segments.push(clean.slice(start,ends.lastIndex).trim());start=ends.lastIndex;}
  if(start<clean.length)segments.push(clean.slice(start).trim());
 }
 // A quotation followed by “said Alice” is still one spoken sentence.
 // Likewise keep parenthetical continuations and ellipses with their continuation.
 const sentences=[];
 for(const part of segments.filter(Boolean)){
  const previous=sentences.at(-1)||'';
  if(previous&&(/^[a-z,;:—–)\]]/.test(part)||/(?:\.\.\.|…)\s*[”’"']?$/.test(previous)))sentences[sentences.length-1]+=' '+part;
  else sentences.push(part);
 }
 const chunks=[];
 for(const sentence of sentences){
  if(sentence.length<=360){chunks.push(sentence);continue;}
  // Long Victorian sentences may need breaths. Use a clause boundary only;
  // never cut a word, name, unpunctuated phrase, or parenthetical aside in half.
  const cuts=[];let depth=0;
  for(let i=0;i<sentence.length;i++){
   const c=sentence[i];if(c==='('||c==='[')depth++;
   if(c===')'||c===']')depth=Math.max(0,depth-1);
   if(depth)continue;
   const tail=sentence.slice(i+1);
   if(/[;:—–]/.test(c)||c===','&&/^\s+(?:and|but|or|so|yet|for|while|although|which|who|when|where|because|as|if)\b/i.test(tail)){
    let end=i+1;while(/[”’"']/.test(sentence[end]||'')&&end<sentence.length)end++;
    // Require existing whitespace: joining chunks must reproduce the source.
    if(/\s/.test(sentence[end]||''))cuts.push(end);
   }
  }
  let start=0;
  while(sentence.length-start>360){
   const nearby=cuts.filter(c=>c-start>=100&&c-start<=320);
   const cut=nearby.at(-1)||cuts.find(c=>c-start>320);
   if(!cut||sentence.length-cut<40)break;
   chunks.push(sentence.slice(start,cut).trim());start=cut;
  }
  if(sentence.slice(start).trim())chunks.push(sentence.slice(start).trim());
 }
 return chunks;
}

function finishPage(token){
 if(token!==speechToken)return;
 speaking=false;paused=false;pageSpeechDone=false;speechQueue=[];updatePlay();
 note('Finished page '+(state.page+1)+'.');
 if(state.autoTurn&&state.page<pages.length-1){
  const advance=()=>{if(token!==speechToken)return;state.page++;save();render();startSpeech(0);};
  if(janePageEndPause)startTimer=setTimeout(advance,janePageEndPause);else advance();
 }
 else if(state.page===pages.length-1)note('You have finished this cookbook.');
}
// Keep consecutive same-language phrases together so the browser supplies
// its own natural punctuation rhythm, without restarting at every clause.
// Short batches stay safely below the shared engine's 340-character limit.
function flowingJaneChunks(parts){
 const result=[];
 for(const part of parts){
  const prev=result.at(-1);
  if(prev&&prev.lang===part.lang&&!/[\uE000-\uF8FF]/.test(prev.text+part.text)&&prev.text.length+1+part.text.length<=300){
   prev.text+=' '+part.text;
  }else result.push({...part});
 }
 return result;
}
function janePauseAfter(part,next){
 if(part.pauseMs!=null)return part.pauseMs;
 if(!next)return 0;
 const clean=part.text.trim().replace(/[”’"' )\]]+$/,'');
 if(/[.!?]$/.test(clean))return 25;
 if(/[;:—–,]$/.test(clean))return 15;
 return 0;
}
// Preserve a brief breath where "etc." ends a sentence or paragraph.
function janeNarrationChunks(paragraphs,prepare){
 const boundary=/\b[eE][tT][cC]\.[”’"')\]]*(?=\s*$|\s+(?:[“‘"']\s*)?\p{Lu})/gu;
 const marker='\uE221';
 const source=paragraphs.map(p=>cookSpeech(p).replace(boundary,m=>m+marker)).join(' ');
 const sections=source.split(marker),out=[];
 for(let i=0;i<sections.length;i++){
  const parts=flowingJaneChunks(prepare(sections[i]));
  if(i<sections.length-1&&parts.length)parts.at(-1).pauseMs=350;
  out.push(...parts);
 }
 return out;
}
let janePageEndPause=0;
function startSpeech(startAt=speechResumeAt){
 if(!soundOn){note('Sound is off. Select Sound on before starting narration.');return;}
 if(!pages.length)return;
 if(!('speechSynthesis' in window)){note('This browser has no read-aloud support. Try Chrome or Edge.');return;}
 // Cancel stale events from previous readings, just as in Alice.
 stop();
 const synth=window.speechSynthesis;
 synth.resume();
 // The cookbook owns its opening heading, including when it flows into the first sentence.
 const here=pages[state.page],first=pages[state.page-1]?.section!==here.section;
 const words=s=>s.normalize('NFKC').toLowerCase().match(/[\p{L}\p{N}]+/gu)||[];
 const heading=words(here.sectionName);
 const beginsWithHeading=line=>{
   const opening=words(line);
   return heading.length>0 && heading.every((word,i)=>word===opening[i]);
 };
 let lines=here.paragraphs;
 if(first){
   // A scan may contain both a standalone heading and a sentence beginning with it.
   while(lines.length>1 && words(lines[0]).length===heading.length &&
         beginsWithHeading(lines[0]) && beginsWithHeading(lines[1]))lines=lines.slice(1);
   if(!beginsWithHeading(lines[0]))lines=[here.sectionName,...lines];
 }
 const allChunks=janeNarrationChunks(lines,text=>
  speechChunks(text.replace(/\bMdlle\.(?=\s+\p{L})/giu,'Mademoiselle')).map(text=>({text,lang:'en'})));
 janePageEndPause=allChunks.at(-1)?.pauseMs||0;
 const chunks=allChunks.slice(startAt);
 speechResumeAt=0;speechCursor=startAt;pageSpeechDone=false;
 if(!chunks.length){note('There is no text to narrate on this page.');return;}
 speaking=true;paused=false;const token=speechToken;
 let started=false,completed=0;
 const voice=pickVoice();
 speechQueue=chunks.map((part,i)=>{
   const u=new SpeechSynthesisUtterance(part.text);let ended=false;
   u.__opheliaPauseMs=janePauseAfter(part,chunks[i+1]);
   u.lang=voice?.lang||'en-GB';if(voice)u.voice=voice;
   u.rate=state.speed;u.pitch=1;u.volume=1;
   u.onstart=()=>{if(token!==speechToken||!speaking)return;
     started=true;utterance=u;speechCursor=startAt+i;clearTimeout(startTimer);
     note('Reading page '+(state.page+1)+' of '+pages.length+'…');updatePlay();};
   u.onend=()=>{if(token!==speechToken||!speaking||ended)return;
     ended=true;completed++;
     if(completed===chunks.length){clearTimeout(startTimer);pageSpeechDone=true;if(!paused)finishPage(token);}
   };
   u.onerror=e=>{if(token!==speechToken)return;stop();note('Narration stopped ('+(e.error||'speech error')+'). Press Read aloud to try again.');};
   return u;
 });
 note('Starting narration…');
 try{if(window.OpheliaNarration&&window.OpheliaNarration.speakWithPauses){window.OpheliaNarration.speakWithPauses(synth,speechQueue,()=>token===speechToken,()=>paused,{sectionAnnouncement:false});}else{for(const u of speechQueue){if(token!==speechToken)break;synth.speak(u);}}}
 catch{stop();note('Narration could not start in this browser.');return;}
 if(token===speechToken&&!started)startTimer=setTimeout(()=>{if(token===speechToken&&!started&&!paused){stop();note('No narration started. Check that an English speech voice is available on your device, then try again.');}},10000);
 updatePlay();
}
function togglePlay(){
 if(!speaking){startSpeech(speechResumeAt);return;}
 if(!paused){if(!window.OpheliaNarration?.pauseReading?.())speechSynthesis.pause();paused=true;note('Narration paused.');}
 else{paused=false;if(pageSpeechDone){finishPage(speechToken);return;}
   if(!window.OpheliaNarration?.resumeReading?.())speechSynthesis.resume();note('Narration resumed.');}
 updatePlay();
}
function go(p){if(!pages.length)return;stop();speechResumeAt=0;state.page=Math.max(0,Math.min(p,pages.length-1));save();render();}
function render(){if(!pages.length)return;const page=pages[state.page];
 const isFirstRender=initialRender;initialRender=false;
 const plate=edition.images.find((a,i)=>Math.floor(i*pages.length/edition.images.length)===state.page);
 $('story-figure').hidden=!plate;
 if(plate){
   $('opening-art').src='public/art/kitchen/'+plate[0]+'.webp';
   $('opening-art').alt='Historical illustration from '+plate[1];
   $('credit').textContent='Illustration from '+plate[1];
 }
 $('progresslabel').textContent=Math.round((state.page+1)/pages.length*100)+'% read · '+page.sectionName;$('chaptername').textContent=page.sectionName;
 $('prose').replaceChildren(...page.paragraphs.map(p=>{const el=document.createElement('p');if(edition.slug==='settlement' && p.endsWith('· original table')){
 const scan={'Food classification':23,'Relative value of food':24,'Canning fruit':440}[p.split(' ·')[0]];
 const a=document.createElement('a');a.href='public/art/kitchen/settlement-'+scan+'.webp';
 a.textContent='View '+p;a.target='_blank';a.rel='noopener';a.style.color='inherit';el.append(a);return el;
 }
 if(p.length<82 && (p===p.toUpperCase() || (!/[.!?]$/.test(p) && /^[A-Z]/.test(p) && p.length<52)))el.className='receipt';
 const query=$('findbook').value.trim(),at=query?p.toLowerCase().indexOf(query.toLowerCase()):-1;
 if(at<0)el.textContent=p;
 else{const m=document.createElement('mark');m.textContent=p.slice(at,at+query.length);el.append(p.slice(0,at),m,p.slice(at+query.length))}
 return el}));
 $('pagecount').textContent='Page '+(state.page+1)+' of '+pages.length;$('footcount').textContent=page.sectionName;
 ['prev','prev2'].forEach(id=>$(id).disabled=state.page<=0);['next','next2'].forEach(id=>$(id).disabled=state.page>=pages.length-1);
 $('page').value=String(state.page);$('section').value=String(page.section);$('progressbar').style.width=((state.page+1)/pages.length*100).toFixed(2)+'%';
 document.querySelector('.progress').setAttribute('aria-valuenow',Math.round((state.page+1)/pages.length*100));
 $('bookmark').textContent=state.bookmark===state.page?'♥ Bookmarked':'♡ Bookmark this page';$('bookmarkhint').textContent=state.bookmark>=0?'Saved bookmark: page '+(state.bookmark+1):'No bookmark set';
 if(!isFirstRender)document.querySelector('.book').scrollIntoView({behavior:'instant',block:'start'});
}
function setupBook(raw){
 const parsed=raw,paged=paginate(parsed);
 if(!paged.length)throw Error('Empty cookbook');
 segments=parsed;pages=paged;
 $('section').replaceChildren(...segments.map((part,i)=>new Option(part.name,i)));
 $('page').replaceChildren(...pages.map((_,i)=>new Option('Page '+(i+1),i)));
 $('section').disabled=$('page').disabled=$('play').disabled=false;
 state.page=Math.max(0,Math.min(state.page,pages.length-1));
 $('loadbox').classList.add('hidden');render();save();note('The cookbook is ready. Press Read aloud to begin.');
}
function updateVoices(){
 if(!('speechSynthesis' in window))return;
 voiceList=speechSynthesis.getVoices();
 const selected=state.voice;
 $('voice').replaceChildren(new Option('Automatic English voice · prefers Sonia',''),...voiceList.filter(v=>/^en(?:[-_]|$)/i.test(v.lang)).map(v=>new Option(v.name+' · '+v.lang,v.voiceURI)));
 $('voice').value=selected;
}
$('voice').onchange=()=>{stop();state.voice=$('voice').value;save();};
function applySettings(){$('speed').value=state.speed;$('speedview').value=state.speed+'×';$('size').value=state.size;$('sizeview').value=state.size+' px';$('dark').checked=state.night;$('autoturn').checked=state.autoTurn;document.body.classList.toggle('night',state.night);document.documentElement.style.setProperty('--text-size',state.size+'px');}
['prev','prev2'].forEach(id=>$(id).addEventListener('click',()=>go(state.page-1)));
['next','next2'].forEach(id=>$(id).addEventListener('click',()=>go(state.page+1)));
$('play').onclick=togglePlay;
$('section').onchange=()=>go(pages.findIndex(p=>p.section===Number($('section').value)));
$('page').onchange=()=>go(Number($('page').value));
$('speed').oninput=()=>{const hadSpeech=speaking,wasPlaying=speaking&&!paused,cursor=speechCursor;state.speed=Number($('speed').value);$('speedview').value=state.speed+'×';save();if(hadSpeech){stop();speechResumeAt=cursor;if(wasPlaying)startSpeech(cursor);else note('Speed changed. Press Read aloud to resume this spoken sentence.');}};
$('size').oninput=()=>{state.size=Number($('size').value);applySettings();save();};
$('dark').onchange=()=>{state.night=$('dark').checked;applySettings();save();};
$('autoturn').onchange=()=>{state.autoTurn=$('autoturn').checked;save();};
$('bookmark').onclick=()=>{state.bookmark=state.bookmark===state.page?-1:state.page;save();render();};
$('bookmarkhint').onclick=()=>{if(state.bookmark>=0)go(state.bookmark)};
$('settings-toggle').onclick=()=>{const show=$('reader-options').hidden;$('reader-options').hidden=!show;$('settings-toggle').setAttribute('aria-expanded',String(show));};
$('sound').onclick=()=>{soundOn=!soundOn;if(!soundOn&&speaking){stop();} $('sound').textContent=soundOn?'Sound on':'Sound off';$('sound').setAttribute('aria-pressed',String(!soundOn));note(soundOn?'Sound is on.':'Sound is off.');};
window.addEventListener('pagehide',stop);if('speechSynthesis' in window){updateVoices();speechSynthesis.addEventListener('voiceschanged',updateVoices)}
applySettings();

function cookSpeech(s){
 const fractions={'½':'one half','¼':'one quarter','¾':'three quarters','⅓':'one third','⅔':'two thirds','⅛':'one eighth','⅜':'three eighths','⅝':'five eighths','⅞':'seven eighths'};
 return s.replace(/(\d)?\s*([½¼¾⅓⅔⅛⅜⅝⅞])/g,(_,n,f)=>(n?n+' and ':' ')+fractions[f]+' ')
 .replace(/\b(\d+)\/(\d+)\b/g,(_,a,b)=>({'1/2':'one half','1/4':'one quarter','3/4':'three quarters','1/3':'one third','2/3':'two thirds','1/8':'one eighth'}[a+'/'+b]||a+' over '+b))
 .replace(/(\d)\s*°\s*([FC])\b/g,(_,n,t)=>n+' degrees '+(t==='F'?'Fahrenheit':'Celsius'))
 .replace(/\b(tbsps?|tsps?|lbs?|oz|qts?|pts?)\b\.?/gi,(_,u)=>({tbsp:'tablespoon',tbsps:'tablespoons',tsp:'teaspoon',tsps:'teaspoons',lb:'pound',lbs:'pounds',oz:'ounces',qt:'quart',qts:'quarts',pt:'pint',pts:'pints'})[u.toLowerCase()])
 .replace(/&c\./gi,'etc.').replace(/•/g,' ').trim().replace(/([\p{L}\d])$/u,'$1.');
}
function searchBook(){
 const q=$('findbook').value.trim().toLowerCase(),list=$('found');
 list.replaceChildren();list.hidden=!q;
 if(!q){document.querySelectorAll('#prose mark').forEach(m=>m.replaceWith(m.textContent));return;}
 let count=0;
 for(const [i,p] of pages.entries()){
  const text=p.sectionName+' · '+p.paragraphs.join(' '),at=text.toLowerCase().indexOf(q);
  if(at<0)continue;
  const btn=document.createElement('button');
  btn.textContent='p. '+(i+1)+' · '+text.slice(Math.max(0,at-16),at+45);
  btn.onclick=()=>{list.hidden=true;go(i);const target=document.querySelector('#prose mark')||$('chaptername');target.scrollIntoView({block:'center'})};
  list.append(btn);if(++count===60)break;
 }
 if(!count)list.textContent='No match. Try a shorter word.';
}
$('findbook').oninput=searchBook;
$('findbook').onfocus=searchBook;
$('findbook').disabled=true;
fetch('public/books/kitchen/'+edition.slug+'.json').then(r=>{
 if(!r.ok)throw Error(r.status);return r.json()
}).then(data=>{setupBook(data);$('findbook').disabled=false}).catch(err=>{
 console.error(err);$('loadbox').classList.remove('hidden');note('The cookbook could not be opened.')
});
