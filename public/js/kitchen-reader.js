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
// The middle dot in the historical collection headings is a section delimiter,
 // not multiplication. Keep the source heading on the original edition but speak it naturally.
function spokenCookbookHeading(name){
 return edition.slug==='forme-of-cury'?name.replace(/^(Recipes|Receipts)\s*·\s*(\d+)$/,'$1, Part $2').replace(/^Ancient cookery\s*·\s*(\d+)$/i,'Ancient cookery, $1'):name;
}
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
   if(!beginsWithHeading(lines[0]))lines=[spokenCookbookHeading(here.sectionName),...lines];
   // A repeated opening can also occur within one imported paragraph.
   const prefix=words(lines[0]);
   if(heading.length && heading.every((w,i)=>prefix[i]===w && prefix[i+heading.length]===w)){
     const second=[...lines[0].matchAll(/[\p{L}\p{N}]+/gu)][heading.length];
     if(second)lines=[lines[0].slice(second.index),...lines.slice(1)];
   }
 }
 const cookNote=bloodCookNoteFor(here);
 if(cookNote)lines=[cookNote.title+'. '+cookNote.body+' '+cookNote.warning,...lines];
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
// An edition may attach a small image to a historical recipe heading.
// The same paragraph elements are preserved so search and narration keep their behavior.
// Show a separate editorial safety note only when the recipe uses blood as an
// ingredient. Do not flag genealogical references, color comparisons, or the
// standalone instruction to drain blood rather than use it as an ingredient.
function bloodCookNoteFor(page){
 if(edition.slug!=='forme-of-cury'||!edition.bloodCookNote)return null;
 const callsForBlood=page.paragraphs.some(p=>{
  const text=p.replace(/\brestored in blood\b|\bals red as any blod\b|\btyl the blode be tryed out\b|\blatyn blod atte navel\b/gi,'');
  return /\b(?:blood|blod|blode)\b/i.test(text);
 });
 return callsForBlood?edition.bloodCookNote:null;
}
function showBloodCookNote(page){
 const box=$('modern-cooks-note');
 if(!box)return;
 const cookNote=bloodCookNoteFor(page);
 box.hidden=!cookNote;
 if(cookNote){
  $('modern-cooks-note-title').textContent=cookNote.title;
  $('modern-cooks-note-body').textContent=cookNote.body;
  $('modern-cooks-note-warning').textContent=cookNote.warning;
 }
}
function recipeArtFor(page,i){
 if(!edition.recipeArt || (page.names && i%2!==0))return null;
 const raw=page.names?page.names[i/2]:page.paragraphs[i];
 const key=String(raw||'').trim().toLowerCase().replace(/(?:\.\s+[ivxlcdm]+(?:\.[ivxlcdm]+)*\.?|\s+[ivxlcdm]+(?:\.[ivxlcdm]+)+\.?)$/i,'').replace(/[.!?]+$/,'').trim();
 // The following numbered collection includes an apple fritter title reused for a later recipe.
 if(page.section===14){
  const title=String(page.paragraphs[i]||'').trim().toLowerCase();
  if((page.names && key==='for to make fruturs')||(!page.names && title==='xix. for to make fruturs.'))return edition.recipeArt['ancient14-for to make fruturs']||null;
  if(!page.names){
   const numberedHeading=title.match(/^[ivxlcdm]+\.\s+(.+?)\.?$/i);
   if(numberedHeading && edition.recipeArt[numberedHeading[1].trim()])return edition.recipeArt[numberedHeading[1].trim()];
  }
 }
 // The second collection begins with numbered headings and two recipes with only a number.
 if(page.section===13){
  const title=String(page.paragraphs[i]||'').trim().toLowerCase();
  // Keep this rice recipe distinct from the later sweet Blomanger.
  if((page.names && key==='for to make blomanger')||(!page.names && title==='xiv. for to make blomanger.'))return edition.recipeArt['ancient13-for to make blomanger']||null;
  if(page.names && !key){
   if(title==='roast cranes and herons')return edition.recipeArt['ancient-roast-cranes-and-herons']||null;
   if(title==='peacock and partridge')return edition.recipeArt['ancient-peacock-and-partridge']||null;
  }
  if(!page.names){
   // Numbered standalone headings in the second collection.
   const numberedHeading=title.match(/^[ivxlcdm]+\.\s+(.+?)\.?$/i);
   if(numberedHeading && edition.recipeArt[numberedHeading[1].trim()])return edition.recipeArt[numberedHeading[1].trim()];
   if(/^i\.\s+for to make furmenty\.?$/.test(title.replace(/\s+/g,' ')))return edition.recipeArt['for to make furmenty']||null;
   if(/^ii\.\s+for to make pise of almayne\.?$/.test(title.replace(/\s+/g,' ')))return edition.recipeArt['for to make pise of almayne']||null;
   if(title==='iii.' && String(page.paragraphs[i+1]||'').toLowerCase().startsWith('cranys and herons'))return edition.recipeArt['ancient-roast-cranes-and-herons']||null;
   if(title==='iv.' && String(page.paragraphs[i+1]||'').toLowerCase().startsWith('pecokys and partrigchis'))return edition.recipeArt['ancient-peacock-and-partridge']||null;
   if(title==='v. morterelys.')return edition.recipeArt['morterelys']||null;
   if(title==='vi. caponys inc oneys.')return edition.recipeArt['caponys inc oneys']||null;
  }
 }
 // Two adjacent NOTA headings share the same historical title. Distinguish these recipes by their text.
 if(key==='nota'){
  const detail=String(page.names?page.paragraphs[i]:page.paragraphs[i+1]||'').trim().toLowerCase();
  if(detail==='cranes and herons'||detail.startsWith('cranes and herouns shul be armed'))return edition.recipeArt['nota-cranes-and-herons']||null;
  if(detail==='peacock and partridge'||detail.startsWith('pokok and partruch shul be parboiled'))return edition.recipeArt['nota-peacock-and-partridge']||null;
 }
 // This recipe's heading ends the preceding manuscript page; show the art next to its instructions.
 if(!page.names){
  // These manuscript headings are part of the same paragraphs as their recipe instructions.
  if(key.startsWith('for to make mawmenny. xx.ix. xiiii.'))return edition.recipeArt['for to make maw menny']||null;
  if(key.startsWith('the pety peruaunt. xx.ix. xv.'))return edition.recipeArt['the pety peruaunt']||null;
  if(key.startsWith('payn puff. xx.ix. xvi.'))return edition.recipeArt['payn puff']||null;
  // This heading and the first quantities occur in a single manuscript paragraph.
  if(key.startsWith('pur fait ypocras. xx.ix. xi. treys unces de canett.'))return edition.recipeArt['pur fait ypocras']||null;
  if(key==='chastletes' && i===page.paragraphs.length-1)return null;
  if(i===0 && key.startsWith('take and make a foyle of gode past with a roller of a foot brode'))return edition.recipeArt['chastletes']||null;
  if(key==='for to make pomme dorryle and oþer þnges' && i===page.paragraphs.length-1)return null;
  if(i===0 && key.startsWith('take þe lire of pork rawe. and grynde it smale.'))return edition.recipeArt['for to make pomme dorryle and oþer þnges']||null;
 }
 return edition.recipeArt[key]||null;
}
function groupRecipeArt(page,paragraphs){
 if(!edition.recipeArt)return paragraphs;
 const result=[];
 for(let i=0;i<paragraphs.length;i++){
  const art=recipeArtFor(page,i);
  if(!art){result.push(paragraphs[i]);continue;}
  const group=document.createElement('div');group.className='recipe-with-art';
  const copy=document.createElement('div');copy.className='recipe-copy';
  copy.append(paragraphs[i]);
  if(!page.names && art===edition.recipeArt['chastletes'] && i===0){
   while(i+1<paragraphs.length&&!recipeArtFor(page,i+1)){copy.append(paragraphs[i+1]);i++;}
  }else if(i+1<paragraphs.length&&!recipeArtFor(page,i+1)){copy.append(paragraphs[i+1]);i++;}
  const figure=document.createElement('figure');figure.className='recipe-miniature';
  const img=document.createElement('img');img.src=art.src;img.alt=art.alt;
  img.width=400;img.height=400;img.loading='lazy';img.decoding='async';
  img.addEventListener('error',()=>{figure.remove();group.style.gridTemplateColumns='1fr';});
  figure.append(img);
  if(art.label){const caption=document.createElement('figcaption');caption.textContent=art.label;figure.append(caption);}
  group.append(copy,figure);result.push(group);
 }
 return result;
}
function render(){if(!pages.length)return;const page=pages[state.page];
 const isFirstRender=initialRender;initialRender=false;
 const hasRecipeArt=page.paragraphs.some((_,i)=>recipeArtFor(page,i));
 const plate=hasRecipeArt?null:edition.images.find((a,i)=>Math.floor(i*pages.length/edition.images.length)===state.page);
 $('story-figure').hidden=!plate;
 if(plate){
   $('opening-art').src='public/art/kitchen/'+plate[0]+'.webp';
   $('opening-art').alt='Historical illustration from '+plate[1];
   $('credit').textContent='Illustration from '+plate[1];
 }
 $('progresslabel').textContent=Math.round((state.page+1)/pages.length*100)+'% read · '+page.sectionName;$('chaptername').textContent=page.sectionName;
 const rendered=page.paragraphs.map((p,i)=>{const el=document.createElement('p');if(edition.slug==='settlement' && p.endsWith('· original table')){
 const scan={'Food classification':23,'Relative value of food':24,'Canning fruit':440}[p.split(' ·')[0]];
 const a=document.createElement('a');a.href='public/art/kitchen/settlement-'+scan+'.webp';
 a.textContent='View '+p;a.target='_blank';a.rel='noopener';a.style.color='inherit';el.append(a);return el;
 }
 if(p.length<82 && (p===p.toUpperCase() || (!/[.!?]$/.test(p) && /^[A-Z]/.test(p) && p.length<52)))el.className='receipt';
 const query=$('findbook').value.trim(),at=query?p.toLowerCase().indexOf(query.toLowerCase()):-1;
 if(at<0)el.textContent=p;
 else{const m=document.createElement('mark');m.textContent=p.slice(at,at+query.length);el.append(p.slice(0,at),m,p.slice(at+query.length))}
 if(page.names && i%2===0){
   el.className='receipt';
   if(page.names[i/2])el.dataset.original=page.names[i/2];
 }
 return el});
 showBloodCookNote(page);
 $('prose').replaceChildren(...groupRecipeArt(page,rendered));
 $('pagecount').textContent='Page '+(state.page+1)+' of '+pages.length;$('footcount').textContent=page.sectionName;
 ['prev','prev2'].forEach(id=>$(id).disabled=state.page<=0);['next','next2'].forEach(id=>$(id).disabled=state.page>=pages.length-1);
 $('page').value=String(state.page);$('section').value=String(page.section);$('progressbar').style.width=((state.page+1)/pages.length*100).toFixed(2)+'%';
 document.querySelector('.progress').setAttribute('aria-valuenow',Math.round((state.page+1)/pages.length*100));
 $('bookmark').textContent=state.bookmark===state.page?'♥ Bookmarked':'♡ Bookmark this page';$('bookmarkhint').textContent=state.bookmark>=0?'Saved bookmark: page '+(state.bookmark+1):'No bookmark set';
 if(!isFirstRender)document.querySelector('.book').scrollIntoView({behavior:'instant',block:'start'});
}
// Paginate the historical text once so bookmarks and art stay in place.
const medieval=edition.slug==='forme-of-cury';
let originals,modernPages,originalSections;
function adaptText(data){
 const early=edition.slug==='english-huswife';
 const glasse=edition.slug==='art-of-cookery';
 const dict={...data.common,...(early?data.markham:glasse?data.glasse:{})};
 if(edition.slug==='household-management'){delete dict.receipt;delete dict.receipts}
 const convert=(word,value)=>{
   if(!value)return word;
   if(word===word.toUpperCase())return value.toUpperCase();
   return /^[A-Z]/.test(word)?value[0].toUpperCase()+value.slice(1):value;
 };
 return s=>{
   if(data.paragraphs && Object.prototype.hasOwnProperty.call(data.paragraphs,s))return data.paragraphs[s];
   if(early && s.startsWith('In which practise of hers, what particular rules'))return "As for the particular religious practices she should observe, I leave her to learn from qualified theologians who have written specifically on this subject. I will say only this, which personal experience will prove to be true: the more carefully the master and mistress of the household encourage their servants to practice their religious duties toward God, the more faithful and trustworthy they will find them in their daily responsibilities toward others. In doing so, they will also bring God's favor more abundantly upon the entire household. Therefore, a little time spent each morning and evening in prayer and other religious practices will prove to be time well spent by the end of the week.";
   if(early && s==='Shee must bee temperate.')return 'She Must Practice Moderation';
   if(early && s==='Of her garments.')return 'Her Clothing';
   if(early && s==='Of her diet.')return 'Her Diet';
   if(s.endsWith('· original table'))return s;
   if(early && s.startsWith('HAuing already in a summary'))return 'We have briefly covered the outdoor work of the husbandman, the father and head of the household, whose duties mostly take him out to the fields and yard. Now let us turn to the English housewife, the mother and mistress of the family. Most of her work takes place indoors. Through her example and practical knowledge, the household learns to serve God and provide for one another.'+s.slice(s.indexOf('.')+1);
   if(glasse)s=s.replace(/\bflow fire\b/gi,'slow fire').replace(/\bcrawfifl\)/gi,'crayfish').replace(/\bfoies(?=,)/gi,'soles').replace(/\bfiring (round|around)\b/gi,'string '+ '$1');
   let line=s.replace(/\b(?:tea|table)[ -]spoon(s|fuls?)?\b|\bsauce[ -]pan(s)?\b|\bpan[ -]cake(s)?\b|\bcorn[ -]meal\b/gi,m=>m.replace(/[ -]/,''))
     .replace(/\b(?:indian meal|indian corn meal|indian corn|sweet milk|spring onions|egg plant|egg plants|loaf sugar|powdered loaf sugar|fair water|a slow fire|a quick fire|a gentle fire|a brisk fire|a clear fire|set it by|send it to table|serve it up|send it up|hous-wife|a little while after|by degrees|in like manner|in the same manner|as much as will suffice|as much as is sufficient|as soon as ever|put thereto|add thereto|therewith|thereunto|therein|thereon|till it be|until it be|when it is done|when done)\b/gi,m=>convert(m,{
     'indian meal':'cornmeal','indian corn meal':'cornmeal','indian corn':'corn','sweet milk':'fresh milk','spring onions':'green onions','egg plant':'eggplant','egg plants':'eggplants','loaf sugar':'sugar from a block','powdered loaf sugar':'finely ground block sugar','fair water':'clean water','a slow fire':'low heat','a quick fire':'high heat','a gentle fire':'gentle heat','a brisk fire':'high heat','a clear fire':'a smokeless fire','set it by':'set it aside','send it to table':'serve it','serve it up':'serve it','send it up':'serve it','hous-wife':'housewife','a little while after':'a little later','by degrees':'gradually','in like manner':'in the same way','in the same manner':'in the same way','as much as will suffice':'enough','as much as is sufficient':'enough','as soon as ever':'as soon as','put thereto':'add to it','add thereto':'add to it','therewith':'with it','thereunto':'to it','therein':'in it','thereon':'on it','till it be':'until it is','until it be':'until it is','when it is done':'when it is ready','when done':'when ready'}[m.toLowerCase()]))
     .replace(/&c\./gi,'etc.').replace(/ & /g,' and ').replace(/\b[a-zœæ]+(?:['’]d)?\b/gi,(w,i,t)=>{
       const key=w.toLowerCase().replace("'","’");
       if(!Object.prototype.hasOwnProperty.call(dict,key)||(/^receipts?$/.test(key)&&/(?:on |upon |acknowledge |money |cash |daily |annual |total |from )$/i.test(t.slice(0,i))))return w;
       return convert(w,dict[key]);
     });
   if(early)line=line.replace(/\bfair water\b/gi,'clean water').replace(/\b(?:a|the|your) coffin(s?)\b/gi,m=>m.replace(/coffin/i,'pastry shell')).replace(/\b(?:then you shall|you shall|you must) (take|boil|put|mix|lay|set|add|stir|make|wash|cut|strain|beat|pound|fry|pour|bake|cover|keep|serve|roast|remove)\b/gi,(m,v)=>convert(m,(m.toLowerCase().startsWith('then')?'then ':'')+v.toLowerCase()))
    .replace(/\bwhen it is thus\b/gi,m=>convert(m,'once it is'));
   return line.replace(/\b(?:till|until) (it|they) be\b/gi,(m,n)=>convert(m,n.toLowerCase()==='it'?'until it is':'until they are'))
    .replace(/\b(?:over|on|upon) (high|low|gentle) heat/gi,(m,h)=>convert(m,'over '+h.toLowerCase()+' heat'));
 };
}
function prepareEdition(data){
 if(!data)throw Error('Missing edition');
 if(edition.slug==='book-of-husbandry' && Array.isArray(data.pages)){
   if(data.pages.length!==originals.length||data.pages.some((p,i)=>p.section!==originals[i].section||typeof p.sectionName!=='string'||!Array.isArray(p.paragraphs)||!p.paragraphs.length||p.paragraphs.some(q=>typeof q!=='string'||!q.trim())))throw Error('Unexpected Husbandry edition');
   return data.pages;
 }
 if(!medieval){
   const adapt=adaptText(data);
   const modern=originals.map(p=>({...p,sectionName:data.headings?.[p.sectionName]||adapt(p.sectionName),paragraphs:p.paragraphs.flatMap(s=>edition.slug==='english-huswife' && s.startsWith('First then to speake of the inward vertues of her minde;') ? ["First, concerning the virtues of her character, she should, above all things, possess an honest and sincere religious faith, remaining devoted and steadfast in her beliefs.","Through her example, she should encourage her entire household to follow the same path. By the way she lives, she should demonstrate the virtues of a good and honorable life, pleasing both to God and His creation.","By this, I do not mean that she should display the excessive religious zeal shown by many women who mistakenly consider themselves exceptionally virtuous. Such women disregard the established ministry and believe that nothing is acceptable except their own ideas and interpretations.","They assume the authority to preach and interpret the Holy Scriptures, when they should instead listen, believe, or, at most, offer modest encouragement to others. Such conduct is not considered the proper duty of either a good housewife or a good woman.","Let our English housewife, therefore, be a devout, steadfast, and religious woman. She should learn from the teachings of a worthy preacher and the good example of her husband, carefully ensuring that these principles are practiced throughout her household and among her servants."] : edition.slug==='english-huswife' && s.startsWith('Next vnto this sanctity & holinesse of life,') ? ["Alongside this devotion to a holy and virtuous life, our English housewife should be a woman of great modesty and moderation, both in her personal conduct and in her outward appearance.","In her behavior toward her husband, she should avoid outbursts of anger, uncontrolled emotions, and ill temper. She should prefer to receive guidance rather than give it, remaining pleasant, affectionate, and agreeable toward him.","Although circumstances, misfortunes, or her husband's poor judgment may cause her to disagree with him, she should exercise restraint. Through gentleness and patience, she should seek to guide him away from his errors rather than allow her anger to encourage further wrongdoing.","She should remember that offensive and improper language is unbecoming, even when directed toward servants, but is especially disgraceful when spoken in the presence of her husband.","As for her outward appearance, her clothing and diet should be suited to her husband's financial circumstances and occupation. She should live somewhat below her means rather than spend extravagantly.","It is a general rule that if we spend everything we possess, we leave no opportunity to increase our wealth. If we spend even slightly beyond our means, we begin to diminish what we have. However, if we save a portion of our resources, we build strong defenses against life's misfortunes, provided that our savings are acquired honestly and conscientiously.","For just as extravagant spending is foolish and excessive, so is miserable greed morally destructive.","Let the housewife's clothing, therefore, be attractive and durable, designed both to protect her health and complement her appearance. Her garments should be free from frivolous decorations and excessively bright colors. She should avoid the vanity of new and extravagant fashions, preferring the tasteful example of respectable and modest women.","Her food should be wholesome and clean, prepared at appropriate hours and cooked with care and attention.","Meals should satisfy the natural needs of the body rather than indulge unnecessary desires. They should relieve hunger rather than encourage further cravings.","Her provisions should come more from her own garden and household grounds than from the marketplace. She should value familiar, locally produced foods rather than prize them merely for their novelty or rarity because they come from foreign countries."] : edition.slug==='english-huswife' && s.startsWith('To conclude, our English Hus-wife must bee') ? ["To conclude, our English housewife should be pure in thought, courageous, patient, tireless, attentive, diligent, intelligent, and pleasant in manner.","She should be loyal in friendship, kind and helpful toward her neighbors, and wise in conversation without speaking excessively. She should be quick and perceptive in speech, but neither harsh nor overly talkative.","She should be discreet in her private affairs, reassuring in her advice, and generally knowledgeable in the valuable skills required for her responsibilities. I intend to discuss all, or most, of these qualities in greater detail in the following sections."] : edition.slug==='english-huswife' && s.startsWith('To begin then with one of the most principall vertues') ? ["Let us begin with one of the most important responsibilities of our English housewife. Since the preservation of her family's health and physical well-being depends largely upon her diligence, it is appropriate that she possess some knowledge of medicine.","She should understand how to administer beneficial remedies and medicines intended to maintain the health of her family, both to prevent illness and to relieve its harmful effects when sickness occurs.","Indeed, we must acknowledge that the deeper knowledge and secrets of this excellent art of medicine are beyond the abilities of even the most skilled woman, according to the understanding of our time, and belong to learned medical professionals.","Nevertheless, there is no disrespect to this worthy science if the housewife learns from these professionals some basic principles and remedies that may benefit her family.","Nor do I intend to burden her mind with every symptom, complication, and effect that may occur before or after an illness, as though I expected her to become a medical practitioner.","Rather, I intend to describe certain remedies considered effective in our time, together with traditional medical teachings gathered and passed down through common experience, for treating the ordinary illnesses that frequently affect the health of men and women."] : edition.slug==='english-huswife' && s==='Her generall vertues.' ? ['Her General Virtues'] : edition.slug==='english-huswife' && s==='OF Her vertues in phisicke.' ? ['Her Knowledge of Medicine'] : edition.slug==='english-huswife' && s==='Of feuers in generall.' ? ['Fevers in General'] : edition.slug==='english-huswife' && s.startsWith("First then to speake of Feuers or Agues") ? ["First, concerning fevers and agues, the housewife should be familiar with their most common forms.","These include the quotidian fever, which occurs daily; the tertian fever, which occurs every other day; and the quartan fever, which occurs every third day.","There is also the pestilential fever, which follows no regular pattern in its attacks and is considerably more dangerous and deadly.","Finally, there is the accidental fever, which arises from an injury or some other painful disturbance of the body.","There are several other kinds of fever associated with consumption and other prolonged illnesses. However, these are entirely beyond the medical knowledge expected of our housewife."] : edition.slug==='english-huswife' && s.startsWith("Of the quotidian.") ? ["The Daily Fever"] : edition.slug==='english-huswife' && s.startsWith("First then for the quotidian feuer") ? ["According to the medical beliefs of the period, attacks of quotidian fever generally lasted about twelve hours.","The traditional remedy described by Markham consisted of a freshly laid egg, from which the white was removed through an opening at the top of the shell. The remaining yolk was mixed with aqua vitae, a strong distilled alcoholic spirit.","The mixture was administered when the patient began experiencing chills. The patient was then encouraged to perspire through physical exertion or by lying in bed beneath several layers of blankets.","This practice was repeated while the attacks continued, and cool posset ale was given as the patient's only beverage."] : edition.slug==='english-huswife' && s.startsWith("Of the single Tertian.") ? ["The Single Tertian Fever"] : edition.slug==='english-huswife' && s.startsWith("For a single Tertian feuer") ? ["For a tertian fever, which occurred every other day, Markham described a traditional preparation consisting of a quart of posset ale, with the curds thoroughly strained out, and a generous handful of dandelion.","The mixture was boiled until its volume had been reduced by one-quarter.","According to the medical practices of the time, the patient drank a generous portion of this preparation when the chills began. Perspiration was then encouraged through physical exertion or by remaining beneath blankets in bed.","Physical exertion was considered preferable, provided that the patient did not become chilled afterward.","This practice continued throughout the recurring attacks, and the dandelion preparation was used as the patient's beverage during the illness."] : edition.slug==='english-huswife' && s.startsWith("Of the accidentall Feuer.") ? ["The Accidental Fever"] : [adapt(s)])}));
   if(edition.slug==='english-huswife' && modern[3] && modern[4]){
     const paragraphs=modern[3].paragraphs;
     const last=paragraphs[paragraphs.length-1];
     if(/^of\s+fe[uv]ers\s+in\s+general[l]?\.?$|^fevers in general\.?$/i.test(last||'')){
       paragraphs.pop();
       modern[4].paragraphs.unshift('Fevers in General');
     }
   }
   if(edition.slug==='english-huswife' && modern[4] && modern[5] && modern[4].paragraphs[modern[4].paragraphs.length-1]==='The Accidental Fever'){
     modern[4].paragraphs.pop();
     modern[5].paragraphs.unshift('The Accidental Fever');
   }
   return modern;
 }
 let index=0,total=0;
 const result=originals.map(p=>{
   const recipes=[];
   for(const text of p.paragraphs){
     const item=data[index++];
     if(item){recipes.push(item);total++}
   }
   return {...p,sectionName:p.sectionName.replace('Receipts from the roll','Recipes from the scroll').replace(/^Receipts\s*·\s*(\d+)$/,'Recipes, Part $1').replace(/^Ancient cookery\s*·\s*(\d+)$/i,'Ancient cookery, $1').replace('Receipts','Recipes'),recipes};
 });
 if(total!==291||index!==591)throw Error('Unexpected scroll edition');
 return result.map((p,i)=>{
   // Two final pages contain only the continuation of a recipe.
   if(!p.recipes.length)p.recipes.push(result[i-1].recipes.pop());
   return p;
 }).map(p=>({...p,paragraphs:p.recipes.flatMap(([name,body])=>[name,body]),names:p.recipes.map(r=>r[2])}));
}
function chooseEdition(){
 pages=state.original||!modernPages?originals:modernPages;
 segments=originalSections.map((s,i)=>({name:pages.find(p=>p.section===i).sectionName}));
 $('editionChoice').value=pages===originals?'original':'modern';
 $('editionNote').textContent=pages===originals?'Original transcription and measures. ':medieval?'Modern English interpretation. Historical names appear below the titles. Unclear passages are omitted; the original text remains available. ':edition.spellingFile?'Modern English editorial draft of the full Tudor text. Some historical terms and phrasing remain; proofreading is in progress. ':'Selected spellings and kitchen terms updated. Historical measures retained. ';
 $('section').replaceChildren(...segments.map((part,i)=>new Option(part.name,i)));
}
$('editionChoice').onchange=()=>{
 stop();speechResumeAt=speechCursor=0;
 state.original=$('editionChoice').value==='original';
 $('findbook').value='';searchBook();chooseEdition();render();save();
 note('Edition changed. Press Read aloud to begin this page.');
};
function setupBook(raw,data){
 const parsed=raw,paged=paginate(parsed);
 if(!paged.length)throw Error('Empty cookbook');
 originals=paged;originalSections=parsed;
 try{modernPages=prepareEdition(data);$('editionChoice').disabled=false}catch(e){console.error(e)}
 chooseEdition();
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
  const text=p.sectionName+' · '+p.paragraphs.join(' ')+' '+(p.names||[]).join(' '),at=text.toLowerCase().indexOf(q);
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
async function getCookbook(name){
 const r=await fetch('public/books/kitchen/'+name+'.json');
 if(!r.ok)throw Error(r.status);
 return r.json();
}
Promise.all([getCookbook(edition.slug),getCookbook(edition.spellingFile||(medieval?'forme-of-cury-modern':'spelling')).catch(()=>null)])
.then(([raw,data])=>{
 setupBook(raw,data);$('findbook').disabled=false;
 if(!modernPages)note('Only the original text is available. Reload to try the modern edition again.');
}).catch(err=>{
 console.error(err);$('loadbox').classList.remove('hidden');note('The cookbook could not be opened.')
});
