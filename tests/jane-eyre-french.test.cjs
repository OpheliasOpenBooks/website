/* Jane Eyre's approved December 2026 English-only narration policy. */
'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const root=path.resolve(__dirname,'..');
const html=fs.readFileSync(path.join(root,'jane-eyre.html'),'utf8');
for(const id of ['french-voice','french-tempo','french-pitch'])assert.ok(!html.includes('id="'+id+'"'),'Retired French control: '+id);
assert.ok(!html.includes('ophelia-jane-french.js'),'No separate language-switching module in reader');
assert.ok(html.includes('id="voice"'),'Optional English narrator selector');
assert.ok(html.includes('preferredEnglishVoices'),'Sonia-first automatic English voice');
assert.ok(html.includes("map(text=>({text,lang:'en'}))"),'French dialogue stays with the English narration');
assert.ok(html.includes('OpheliaNarration.speakWithPauses(synth,speechQueue'),'Shared scheduler');
assert.ok(html.includes("const STORAGE='ophelia-jane-eyre-1847-alice-voice-v1'"),'Existing reading positions retained');
for(let i=1;i<=4;i++)assert.ok(fs.readFileSync(path.join(root,'public/books/jane-eyre-standard-0'+i+'.txt'),'utf8').length>10000,'Original local volume retained');
console.log('Jane Eyre English-only voice policy passed.');
