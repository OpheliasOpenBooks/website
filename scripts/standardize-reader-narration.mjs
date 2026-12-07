import fs from 'node:fs';
import assert from 'node:assert/strict';
const write=process.argv.includes('--write');
const changed=[],legacy=[],errors=[];
for(const file of fs.readdirSync('.').filter(f=>f.endsWith('.html'))){
 const original=fs.readFileSync(file,'utf8');
 if(!/\bSpeechSynthesisUtterance\b|\bOpheliaNarration\.speakWithPauses\s*\(/.test(original))continue;
 if(!/public\/js\/ophelia-narration\.js/.test(original)){errors.push(file+': no shared module');continue;}
 let updated=original.replace(/(src=["']public\/js\/ophelia-narration\.js)(?:\?[^"']*)?(["'])/g,'$1?v=1.4.31$2');
 // The common standalone prose template already preserves per-book text
 // preparation in speechChunks. Change only its final queue construction.
 // Poetry, drama-specific queues and book-specific overrides stay intact.
 const special=/^(?:leaves-of-grass|shakespeares-sonnets|songs-of-innocence-and-of-experience|an-essay-on-man|the-rape-of-the-lock|lyrical-ballads|the-waste-land|ash-wednesday|idylls-of-the-king|the-beggars-opera|etude-.*|englishwomans-.*)\.html$/i.test(file);
 if(!special)updated=updated.replace(/const chunks=speechChunks\((getText\(\)|pageText\(state\.page\))\)\.slice\(startAt\)/g,'const chunks=(window.OpheliaNarration?.flowingTextChunks?.($1,speechChunks)||speechChunks($1)).slice(startAt)');
 if(!/flowingProse|flowingTextChunks|flowingJaneChunks|adamBedeNarrationParts|franklinNarrationChunks/.test(updated))legacy.push(file);
 if(updated===original)continue;
 // Compile inline JavaScript without executing or changing any literary source.
 for(const m of updated.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script>/g)){
  const tag=m[0].slice(0,m[0].indexOf('>'));
  if(!m[1].trim()||/type=["']application\/ld\+json/.test(tag))continue;
  try{new Function(m[1]);}catch(error){errors.push(file+': '+error.message);}
 }
 changed.push(file);
 if(write&&!errors.length)fs.writeFileSync(file,updated,'utf8');
}
console.log('Reader migration: '+changed.length+' reader files '+(write?'updated':'need update')+'.');
console.log('Preserved specialized/shared-batching readers: '+legacy.length+' ('+legacy.join(', ')+').');
assert.deepEqual(errors,[]);
if(!write)assert.equal(changed.length,0,'Narration references or known prose queues need standardization');
