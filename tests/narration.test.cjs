/* Regression tests for Ophelia's Open Book shared narration.
 * Run locally with: node tests/narration.test.cjs
 * These tests verify text preparation and scheduling, not a device voice's acoustic output.
 */
'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');

const timers=[];
const sandbox={
  window:{},
  document:{readyState:'complete',querySelectorAll:()=>[],addEventListener:()=>{}},
  setTimeout(fn,ms){timers.push({fn,ms});return timers.length;},
};
const source=fs.readFileSync(path.join(__dirname,'..','public','js','ophelia-narration.js'),'utf8');
vm.runInNewContext(source,sandbox,{filename:'ophelia-narration.js'});
const n=sandbox.window.OpheliaNarration;
assert.ok(n&&n.speechChunks&&n.speakWithPauses,'shared narrator is available');

// Jane Eyre: pronounce archaic eld as one syllable, rhyming with held.
const eldLine='It was no more the withered limb of eld than my own';
sandbox.window.location={pathname:'/website/jane-eyre.html'};
assert.equal(n.normalizeForSpeech(eldLine),'It was no more the withered limb of elled than my own');
assert.ok(n.speechChunks(eldLine).join(' ').includes('limb of elled than'));
delete sandbox.window.location;
assert.equal(n.normalizeForSpeech(eldLine),eldLine);
const syllabicJane='“Ex-act-ly—pre-cise-ly: with your usual acuteness.”';
sandbox.window.location={pathname:'/website/jane-eyre.html'};
assert.equal(n.normalizeForSpeech(syllabicJane),'“Exactly—precisely: with your usual acuteness.”');
assert.ok(n.speechChunks(syllabicJane).join(' ').includes('Exactly'));
assert.ok(n.speechChunks(syllabicJane).join(' ').includes('precisely:'));
assert.equal(n.normalizeForSpeech('the woman to whom I was married lives!'),'the woman to whom I was married livz!');
assert.ok(n.speechChunks('the woman to whom I was married lives!').join(' ').includes('married livz!'));
assert.equal(n.normalizeForSpeech('They lived their lives.'),'They lived their lives.');
assert.equal(n.normalizeForSpeech('These could already read, write, and sew;'),'These could already reed, write, and sew;');
assert.ok(n.speechChunks('These could already read, write, and sew;').join(' ').includes('already reed'));
for(const line of ['What then, Di?','No, Di, not one whit.','And I am so plain, you see, Di.','Would it not be strange, Di, to be chained for life']) {
  assert.equal(n.normalizeForSpeech(line),line.replace(/\bDi\b/g,'die'));
  assert.ok(n.speechChunks(line).join(' ').includes(line.replace(/\bDi\b/g,'die')));
}
assert.equal(n.normalizeForSpeech('I shall die.'),'I shall die.');
assert.equal(n.normalizeForSpeech('this shaggy black mane.'),'this shaggy black main.');
assert.equal(n.normalizeForSpeech('wild as a mane, hid its head'),'wild as a main, hid its head');
assert.ok(n.speechChunks('this shaggy black mane.').join(' ').includes('black main.'));
assert.equal(n.normalizeForSpeech('and wind round you, because your strength offers them so safe a prop.'),'and wined round you, because your strength offers them so safe a prop.');
assert.ok(n.speechChunks('and wind round you').join(' ').includes('wined round you'));
assert.equal(n.normalizeForSpeech('Famine for food, expectation for content.'),'Famine for food, expectation for kuhntent.');
assert.equal(n.normalizeForSpeech('I am content.'),'I am kuhntent.');
assert.ok(n.speechChunks('expectation for content.').join(' ').includes('expectation for kuhntent.'));
const jane617="“She’ll happen do better for him nor ony o’t’ grand ladies.” And again, “If she ben’t one o’ th’ handsomest, she’s noan faâl and varry good-natured; and i’ his een she’s fair beautiful, onybody may see that.”";
assert.equal(n.normalizeForSpeech(jane617),"“Perhaps she’ll do better for him than any of the grand ladies.” And again, “If she isn’t one of the handsomest, she’s not ugly and very good-natured; and in his eyes she’s truly beautiful, anybody may see that.”");
assert.ok(n.speechChunks(jane617).join(' ').includes('in his eyes she’s truly beautiful'));
assert.equal(n.normalizeForSpeech('the contents of the book'),'the contents of the book');
assert.equal(n.normalizeForSpeech('The wind sighed low in the firs:'),'The wind sighed low in the firs:');
assert.equal(n.normalizeForSpeech('She had read the book.'),'She had red the book.');

assert.equal(n.normalizeForSpeech('now or hereafter.—Go.”'),'now or hereafter. Go.”');
assert.equal(n.normalizeForSpeech('now or hereafter.\u2060—Go.”'),'now or hereafter. Go.”');
assert.ok(n.speechChunks('now or hereafter.—Go.”').join(' ').includes('hereafter. Go'));
assert.equal(n.normalizeForSpeech('you would reply.—I guess rightly?”'),'you would reply. I guess rightly?”');
assert.equal(n.normalizeForSpeech('you would reply.\u2060—I guess rightly?”'),'you would reply. I guess rightly?”');
assert.ok(n.speechChunks('you would reply.—I guess rightly?”').join(' ').includes('reply. I guess rightly'));
const janeDialect="Well, for sure case, I knawn’t how they can understand t’ one t’other: and if either o’ ye went there, ye could tell what they said, I guess?”";
assert.equal(n.normalizeForSpeech(janeDialect),"Well, for sure case, I don’t know how they can understand one another: and if either of you went there, you could tell what they said, I guess?”");
assert.ok(n.speechChunks(janeDialect).join(' ').includes('understand one another:'));
const janeDialect2='“Varry like: but give ower studying; ye’ve done enough for tonight.”';
assert.equal(n.normalizeForSpeech(janeDialect2),'“Very likely: but give over studying; you’ve done enough for tonight.”');
assert.ok(n.speechChunks(janeDialect2).join(' ').includes('give over studying;'));
const janeDialect3='“Ah, childer!” said she, “it fair troubles me to go into yond’ room now: it looks so lonesome wi’ the chair empty and set back in a corner.”';
assert.equal(n.normalizeForSpeech(janeDialect3),'“Ah, children!” said she, “it really troubles me to go into that room now: it looks so lonesome with the chair empty and set back in a corner.”');
assert.ok(n.speechChunks(janeDialect3).join(' ').includes('lonesome with the chair'));
const hannahPassage='He hadn’t time, bairn: he was gone in a minute, was your father. He had been a bit ailing like the day before, but naught to signify; and when Mr. St. John asked if he would like either o’ ye to be sent for, he fair laughed at him. He began again with a bit of a heaviness in his head the next day—that is, a fortnight sin’—and he went to sleep and niver wakened: he wor a’most stark when your brother went into t’ chamber and fand him. Ah, childer! that’s t’ last o’ t’ old stock—for ye and Mr. St. John is like of different soart to them ‘at’s gone; for all your mother wor mich i’ your way, and a’most as book-learned. She wor the pictur’ o’ ye, Mary: Diana is more like your father.';
const hannahSpoken=n.normalizeForSpeech(hannahPassage);
for(const phrase of ['time, child:', 'a bit unwell the day before, but nothing to speak of;', 'either of you to be sent for', 'a fortnight ago', 'never woke: he was almost stiff', 'the chamber and found him', 'Ah, children!', 'the last of the old stock', 'of a different sort from those who are gone;', 'although your mother was much like you', 'She was the picture of you, Mary:'])assert.ok(hannahSpoken.includes(phrase),phrase);
assert.ok(n.speechChunks(hannahPassage).join(' ').includes('never woke:'));
const hannahWarning='I’m fear’d you have some ill plans agate, that bring you about folk’s houses at this time o’ night.';
assert.equal(n.normalizeForSpeech(hannahWarning),'I’m afraid you have some ill plans underway, that bring you about people’s houses at this time of night.');
assert.ok(n.speechChunks(hannahWarning).join(' ').includes('ill plans underway'));
const hannahDressmaker='“Ye’ve not been used to sarvant’s wark, I see by your hands,” she remarked. “Happen ye’ve been a dressmaker?”';
assert.equal(n.normalizeForSpeech(hannahDressmaker),'“You’ve not been used to servant’s work, I see by your hands,” she remarked. “Perhaps you’ve been a dressmaker?”');
assert.ok(n.speechChunks(hannahDressmaker).join(' ').includes('servant’s work'));
const hannahApology='“I was quite mista’en in my thoughts of you: but there is so mony cheats goes about, you mun forgie me.”';
assert.equal(n.normalizeForSpeech(hannahApology),'“I was quite mistaken in my thoughts of you: but there are so many cheats going about, you must forgive me.”');
assert.ok(n.speechChunks(hannahApology).join(' ').includes('you must forgive me.'));
const hannahCare='I thought more o’ th’ childer nor of mysel: poor things! They’ve like nobody to tak’ care on ’em but me. I’m like to look sharpish.”';
assert.equal(n.normalizeForSpeech(hannahCare),'I thought more of the children than of myself: poor things! They’ve hardly anybody to take care of them but me. I have to be watchful.”');
assert.ok(n.speechChunks(hannahCare).join(' ').includes('take care of them but me.'));
const hannahReconsider='“No more I ought,” said she: “Mr. St. John tells me so too; and I see I wor wrang—but I’ve clear a different notion on you now to what I had. You look a raight down dacent little crater.”';
const hannahReconsiderSpoken=n.normalizeForSpeech(hannahReconsider);
for(const phrase of ['Nor should I,','I see I was wrong','I’ve quite a different opinion of you now from what I had.','You look a downright decent little creature.'])assert.ok(hannahReconsiderSpoken.includes(phrase),phrase);
assert.ok(n.speechChunks(hannahReconsider).join(' ').includes('downright decent little creature.'));
const hannahAncestry='“aboon two hundred year old\u2060—for all it looked but a small, humble place, naught to compare wi’ Mr.\u00a0Oliver’s grand hall down i’ Morton Vale. But she could remember Bill Oliver’s father a journeyman needlemaker; and th’ Rivers wor gentry i’ th’ owd days o’ th’ Henrys, as onybody might see by looking into th’ registers i’ Morton Church vestry.”';
const hannahAncestrySpoken=n.normalizeForSpeech(hannahAncestry);
for(const phrase of ['over two hundred years old','although it looked only a small, humble place','grand hall down in Morton Vale.','father as a journeyman needlemaker;','the Rivers were gentry in the old days of the Henrys','the registers in Morton Church vestry.'])assert.ok(hannahAncestrySpoken.includes(phrase),phrase);
assert.ok(n.speechChunks(hannahAncestry).join(' ').includes('the Rivers were gentry'));
const hannahMaster='Still, she allowed, “the owd maister was like other folk\u2060—naught mich out o’ t’ common way: stark mad o’ shooting, and farming, and sich like.”';
const hannahMasterSpoken=n.normalizeForSpeech(hannahMaster);
assert.ok(hannahMasterSpoken.includes('the old master was like other folk'));
assert.ok(hannahMasterSpoken.includes('nothing much out of the ordinary: quite mad about shooting, and farming, and suchlike.'));
assert.ok(n.speechChunks(hannahMaster).join(' ').includes('the old master was like other folk'));
assert.equal(n.normalizeForSpeech('“of a mak’ of their own.”'),'“of a kind all their own.”');
assert.ok(n.speechChunks('“of a mak’ of their own.”').join(' ').includes('of a kind all their own.'));
assert.equal(n.normalizeForSpeech('never fell out nor “threaped.”'),'never fell out nor “bickered.”');
assert.ok(n.speechChunks('never fell out nor “threaped.”').join(' ').includes('bickered'));
assert.equal(n.normalizeForSpeech('it is what no man besides will ever be.\u2060—But where am I wandering, and what am I saying'),'it is what no man besides will ever be. But where am I wandering, and what am I saying');
// All four source sections: redundant dash after meaningful punctuation.
for(const [original,expected] of [
 ['your place.\u2060—Now, come in','your place. Now, come in'],
 ['“Lowood Institution.\u2060—This portion','“Lowood Institution. This portion'],
 ['“What shall I do?\u2060—what shall I do?”','“What shall I do? what shall I do?”'],
 ['“Unjust!\u2060—unjust!”','“Unjust! unjust!”'],
 ['you must be hungry:\u2060—I have ordered','you must be hungry: I have ordered'],
 ['near our house;\u2060—then','near our house; then'],
 ['heaven.”\u2060—St. Matt. 5:16.','heaven.” St. Matt. 5:16.'],
 ['a new governess, etc.\u2060—Eh?','a new governess, et cetera. Eh?'],
 ['He was fond and proud of me—no one else','He was fond and proud of me—no one else'],
 ['a well-known fact, 3.14','a well-known fact, 3.14']
])assert.equal(n.normalizeForSpeech(original),expected,original);
assert.ok(!/[.!?:;][”’"')\]]*\s*[—–]/u.test(n.speechChunks('“Unjust!\u2060—unjust!”').join(' ')));


delete sandbox.window.location;


// Global note-marker rules protect narration in prose, plays, and poetry.
// Only the spoken string changes; source text and stage directions are intact.
assert.equal(n.normalizeForSpeech('Thy love [12] remains.[1082]'),'Thy love remains.');
assert.equal(n.normalizeForSpeech('O gentle spirit!† [3, 4]'),'O gentle spirit!');
assert.equal(n.normalizeForSpeech('Hamlet. [Enter the Ghost] Speak to me.[4]'),
  'Hamlet. [Enter the Ghost] Speak to me.');
assert.equal(n.normalizeForSpeech('My heart* is free.‡'),'My heart is free.');
assert.equal(n.normalizeForSpeech('The original date [1621] is printed here.'),
  'The original date is printed here.');
assert.equal(n.normalizeForSpeech('Footnotes [Note 156] and [Footnote #122] appear.'),
  'Footnotes and appear.');
assert.equal(n.normalizeForSpeech('The poet used 2 * 3 as an example.'),
  'The poet used 2 * 3 as an example.');
assert.equal(n.normalizeForSpeech('Area is m². [Act II, Scene I]'),
  'Area is m². [Act two, Scene one]');
assert.equal(n.speechChunks('For thee [25] I sing, a song.').join(' ').includes('[25]'),false);

// Change spoken text, NEVER the visible historical manuscript.
assert.equal(n.normalizeForSpeech('The others bow and call her Queen Eleanor.'),
  'The others bough and call her Queen Eleanor.');
assert.equal(n.normalizeForSpeech('Please bow to the Queen.'),
  'Please bough to the Queen.');
assert.equal(n.normalizeForSpeech('He made a low bow.'),
  'He made a low bough.');
assert.equal(n.normalizeForSpeech('Robin took his bow to shoot.'),
  'Robin took his bow to shoot.');
assert.equal(n.normalizeForSpeech('Robin drew his bow and arrow.'),
  'Robin drew his bow and arrow.');
// Dracula examples: a courteous/courtly/grateful gesture uses the vowel in "cow".
assert.equal(n.normalizeForSpeech('With a courteous bow, he opened the door.'),
  'With a courteous bough, he opened the door.');
assert.equal(n.normalizeForSpeech('with a courtly bow, he quickly left me.'),
  'with a courtly bough, he quickly left me.');
assert.equal(n.normalizeForSpeech('He took it with a grateful bow, and said hello.'),
  'He took it with a grateful bough, and said hello.');
assert.equal(n.normalizeForSpeech('What could I do but bow acceptance?'),
  'What could I do but bough acceptance?');
assert.equal(n.normalizeForSpeech('His Last Bow'), 'His Last Bough');
assert.equal(n.normalizeForSpeech('On deck, the sailor stood at the bow.'),
  'On deck, the sailor stood at the bough.');
// Other senses must never be accidentally converted.
assert.equal(n.normalizeForSpeech('The musician played with her violin bow.'),
  'The musician played with her violin bow.');
assert.equal(n.normalizeForSpeech('The bow-window overlooked the street.'),
  'The bow-window overlooked the street.');
assert.equal(n.normalizeForSpeech('The shop stood on Bow Street.'),
  'The shop stood on Bow Street.');
assert.equal(n.normalizeForSpeech('A stone front with a bow on it.'),
  'A stone front with a bow on it.');
assert.equal(n.normalizeForSpeech('He had read the letter.'),
  'He had red the letter.');
assert.equal(n.normalizeForSpeech('CHAPTER VIII'), 'Chapter eight');
assert.equal(n.normalizeForSpeech('I shall read it.'),'I shall read it.');

// The mechanical verb "wind" rhymes with "kind"; weather wind does not.
assert.equal(n.normalizeForSpeech('My watch was still unwound, and I am rigorously accustomed to wind it the last thing before going to bed.'),
  'My watch was still unwound, and I am rigorously accustomed to wined it the last thing before going to bed.');
assert.equal(n.normalizeForSpeech('He winds his watch.'), 'He wineds his watch.');
assert.equal(n.normalizeForSpeech('I wind the clock each night.'), 'I wined the clock each night.');
assert.equal(n.normalizeForSpeech('Wind up the pocket-watch.'), 'Wined up the pocket-watch.');
assert.equal(n.normalizeForSpeech('The wind howled through the castle.'), 'The wind howled through the castle.');
assert.equal(n.normalizeForSpeech('The winter winds blew violently.'), 'The winter winds blew violently.');
assert.equal(n.normalizeForSpeech('The road winds through the mountains.'), 'The road winds through the mountains.');
assert.equal(n.normalizeForSpeech('I heard the wind and saw my watch on the table.'),
  'I heard the wind and saw my watch on the table.');

// Dracula VIII, Mina: the noun "lead" is the heavy metal and rhymes
// with "Ted"; the verb "lead" retains its long-ee pronunciation.
const minaLead='It seemed to me as if my feet were weighted with lead, and as though every joint in my body were rusty.';
const spokenLead='It seemed to me as if my feet were weighted with led, and as though every joint in my body were rusty.';
assert.equal(n.normalizeForSpeech(minaLead),spokenLead);
assert.ok(n.speechChunks(minaLead).join(' ').includes('weighted with led'));
assert.equal(n.normalizeForSpeech('My feet were weighted with\nlead.'),
  'My feet were weighted with\nled.');
assert.equal(n.normalizeForSpeech('She will lead us up the steps.'),'She will lead us up the steps.');
assert.equal(n.normalizeForSpeech('They lead the horses.'),'They lead the horses.');
assert.equal(n.normalizeForSpeech('He had led the horses.'),'He had led the horses.');
assert.equal(n.normalizeForSpeech('A lead pipe was found.'),'A lead pipe was found.');

// Dracula IX and later: wan = pale /wɒn/ or /wɑːn/, not wane.
assert.equal(n.normalizeForSpeech('Lucy is still sadly pale and wan-looking.'),
  'Lucy is still sadly pale and wahn-looking.');
assert.equal(n.normalizeForSpeech('more horribly white and wan-looking than ever.'),
  'more horribly white and wahn-looking than ever.');
assert.equal(n.normalizeForSpeech('her wan-eyed husband asked.'),
  'her wahn-eyed husband asked.');
assert.equal(n.normalizeForSpeech('A Wan-looking stranger arrived.'),
  'A Wahn-looking stranger arrived.');
assert.equal(n.normalizeForSpeech('The moon began to wane.'),
  'The moon began to wane.');
assert.equal(n.normalizeForSpeech('The WAN network is offline.'),
  'The Wan network is offline.'); // existing all-caps normalization is unaffected
assert.equal(n.normalizeForSpeech('He won the competition.'),
  'He won the competition.');
assert.ok(n.speechChunks('Lucy was pale and wan-looking.').join(' ').includes('wahn-looking'));

// Dracula, injury noun: "wound" must rhyme with "swooned", not "round".
// Keep the different past tense of "wind" unchanged.
const gapingWound='The gaping wound of my wrongs, too, was now quite healed;';
assert.equal(n.normalizeForSpeech(gapingWound),'The gaping woond of my wrongs, too, was now quite healed;');
assert.ok(n.speechChunks(gapingWound).join(' ').includes('gaping woond of my wrongs'));
// Audit all distinct wound contexts in the complete Jane Eyre text.
sandbox.window.location={pathname:'/website/jane-eyre.html'};
for(const phrase of ['with a great wound in his throat,','dressing the wound,','This wound was not done with a knife','this other wound in the arm','The gaping wound of my wrongs','its gaping wounds','to wound me cruelly','meant to wound you thus','would it wound you','dressed Mason’s wounds']){
  assert.ok(/\bwoonds?\b/i.test(n.normalizeForSpeech(phrase)),phrase);
}
for(const phrase of ['I wound my way downstairs','which wound between fern-banks','wound round my faculties','wound to their very core','it wound far and farther']){
  assert.equal(n.normalizeForSpeech(phrase),phrase);
}
delete sandbox.window.location;
assert.equal(n.normalizeForSpeech('with a great wound in his throat,'),'with a great woond in his throat,');
const bandagedWound='By-and-by he bound up my wound, and sent me downstairs.';
assert.equal(n.normalizeForSpeech(bandagedWound),
  'By-and-by he bound up my woond, and sent me downstairs.');
assert.equal(n.normalizeForSpeech('I dressed the wound and took his arm.'),
  'I dressed the woond and took his arm.');
assert.equal(n.normalizeForSpeech('The two little wounds were visible.'),
  'The two little woonds were visible.');
assert.equal(n.normalizeForSpeech('The thin open wound in her neck.'),
  'The thin open woond in her neck.');
assert.equal(n.normalizeForSpeech('He had a wound.'),
  'He had a woond.');
assert.equal(n.normalizeForSpeech('I found his old wound.'),
  'I found his old woond.');
assert.equal(n.normalizeForSpeech('As we wound on our serpentine way.'),
  'As we wound on our serpentine way.');
assert.equal(n.normalizeForSpeech('the river wound its way.'),
  'the river wound its way.');
assert.equal(n.normalizeForSpeech('I wound the clock before bed.'),
  'I wound the clock before bed.');
assert.equal(n.normalizeForSpeech('He wound up the watch.'),
  'He wound up the watch.');
assert.equal(n.normalizeForSpeech('I did not like to wound him.'),
  'I did not like to wound him.');
assert.equal(n.normalizeForSpeech('The wound clock still ticked.'),
  'The wound clock still ticked.');
assert.ok(n.speechChunks(bandagedWound).join(' ').includes('my woond,'));

// Dracula name: "Mina" should be spoken with a long "ee" like "Meena".
assert.equal(n.normalizeForSpeech('Mina Murray'), 'Meena Murray');
assert.equal(n.normalizeForSpeech('Dear Mina,'), 'Dear Meena,');
assert.equal(n.normalizeForSpeech('MINA'), 'Meena');
assert.equal(n.normalizeForSpeech("Mina's diary"), 'Meenas diary');
assert.equal(n.normalizeForSpeech('The miners worked in the mine.'),
  'The miners worked in the mine.');
assert.equal(n.speechChunks('Mina was waiting.').join(' '), 'Meena was waiting.');

// Dracula, Chapter V: French-derived "parti" means an eligible marriage prospect.
const lucySentence='He is an excellent parti, being handsome, well off, and of good birth.';
assert.equal(n.normalizeForSpeech(lucySentence),
  'He is an excellent party, being handsome, well off, and of good birth.');
assert.ok(n.speechChunks(lucySentence).join(' ').includes('excellent party'));
assert.equal(n.normalizeForSpeech('An eligible parti.'),'An eligible party.');
assert.equal(n.normalizeForSpeech('Part I'), 'Part one');
assert.equal(n.normalizeForSpeech('I went to a party.'),'I went to a party.');
assert.equal(n.normalizeForSpeech('particular circumstances'),'particular circumstances');

// Dracula, Chapter V: Lucy means to rip up a letter, not cry.
assert.equal(n.normalizeForSpeech("I am afraid to stop, or I should tear up the letter, and I don't want to stop."),
  "I am afraid to stop, or I should tare up the letter, and I don't want to stop.");
assert.equal(n.normalizeForSpeech('Tear up the paper.'),'Tare up the paper.');
assert.equal(n.normalizeForSpeech('She might tear the document.'),'She might tare the document.');
assert.equal(n.normalizeForSpeech('A tear rolled down her cheek.'),'A tear rolled down her cheek.');
assert.equal(n.normalizeForSpeech('I tear up when I read sad stories.'),'I tear up when I read sad stories.');
assert.equal(n.normalizeForSpeech('Tears welled in her eyes.'),'Tears welled in her eyes.');
assert.equal(n.speechChunks('I should tear up the letter.').join(' '),'I should tare up the letter.');

// Dracula V, Lucy: "like" is a desire/preference verb, not comparative.
const lucyPreference='Men like women, certainly their wives, to be quite as fair as they are; and women, I am afraid, are not always quite as fair as they should be.';
const spokenPreference='Men would like women, certainly their wives, to be quite as fair as they are; and women, I am afraid, are not always quite as fair as they should be.';
assert.equal(n.normalizeForSpeech(lucyPreference),spokenPreference);
assert.ok(n.speechChunks(lucyPreference)[0].startsWith('Men would like women,'));
assert.equal(n.normalizeForSpeech('Men like women.'),'Men like women.');
assert.equal(n.normalizeForSpeech('Men and women are alike.'),'Men and women are alike.');
assert.equal(n.normalizeForSpeech('The two men look like women.'),'The two men look like women.');
assert.equal(n.normalizeForSpeech('I like women.'),'I like women.');

// Dracula IX, British commercial correspondence: Messrs. is the plural
// of Mr (from French messieurs), pronounced "messers", not letter by letter.
assert.equal(n.normalizeForSpeech('Letter, Samuel F. Billington & Son, Solicitors, Whitby, to Messrs. Carter, Paterson & Co., London.'),
  'Letter, Samuel F. Billington & Son, Solicitors, Whitby, to Messers Carter, Paterson & Co., London.');
assert.equal(n.normalizeForSpeech('Letter, Messrs. Carter, Paterson & Co., London, to Messrs. Billington & Son, Whitby.'),
  'Letter, Messers Carter, Paterson & Co., London, to Messers Billington & Son, Whitby.');
assert.equal(n.normalizeForSpeech('Messrs. Mackenzie & Steinkoff were more than kind.'),
  'Messers Mackenzie & Steinkoff were more than kind.');
assert.equal(n.normalizeForSpeech('Messrs Smith and Jones agreed.'),'Messers Smith and Jones agreed.');
assert.equal(n.normalizeForSpeech('Mrs. Smith and Mr. Carter met.'),
  'Missus Smith and Mister Carter met.');
assert.equal(n.normalizeForSpeech('The messenger arrived.'),
  'The messenger arrived.');
assert.ok(n.speechChunks('Messrs. Carter, Paterson & Co. replied.').join(' ').startsWith('Messers Carter'));

// Dracula IX: the diagram label 'A' must be spoken as a letter name.
const diagram='and marked \'A\' on rough diagram enclosed.';
assert.equal(n.normalizeForSpeech(diagram),
  'and marked with the letter A on rough diagram enclosed.');
assert.equal(n.normalizeForSpeech("marked 'B' on the diagram."),
  'marked with the letter B on the diagram.');
assert.equal(n.normalizeForSpeech("A book was marked 'A' on rough diagram."),
  'A book was marked with the letter A on rough diagram.');
assert.equal(n.normalizeForSpeech("'A' is the first letter."),"'A' is the first letter.");
assert.equal(n.normalizeForSpeech("He marked a book."),'He marked a book.');
assert.ok(n.speechChunks(diagram).join(' ').includes('letter A'));

// Dracula IX: the novel's old sterling notation is read as money, never
// "L one seventeen ess nine dee". Shillings are /s/ and pence /d/.
assert.equal(n.normalizeForSpeech('L1 17s. 9d'),
  'one pound, seventeen shillings and nine pence');
assert.equal(n.normalizeForSpeech('L10 received'), 'ten pounds received');
assert.equal(n.normalizeForSpeech('ten pounds (L10),'), 'ten pounds (ten pounds),');
assert.equal(n.normalizeForSpeech('We return cheque L1 17s. 9d, amount of overplus.'),
  'We return cheque one pound, seventeen shillings and nine pence, amount of overplus.');
assert.equal(n.normalizeForSpeech('£1 17s. 9d'), 'one pound, seventeen shillings and nine pence');
assert.equal(n.normalizeForSpeech('£1'), 'one pound');
assert.equal(n.normalizeForSpeech('L2 1s. 1d'), 'two pounds, one shilling and one penny');
assert.equal(n.normalizeForSpeech('10s. 6d.'), 'ten shillings and six pence.');
assert.equal(n.normalizeForSpeech('9d.'), 'nine pence.');
assert.equal(n.normalizeForSpeech('1d'), 'one penny');
assert.equal(n.normalizeForSpeech('L100'), 'one hundred pounds');
assert.equal(n.normalizeForSpeech('1st May'), '1st May');
assert.equal(n.normalizeForSpeech('L1a is a label.'), 'L1a is a label.');
assert.equal(n.normalizeForSpeech('£2.50'), '£2.50');
assert.ok(n.speechChunks('Cheque L1 17s. 9d was returned.').join(' ').includes('one pound, seventeen shillings and nine pence'));

// Dracula IX: no false sentence pause in St. Joseph and Ste. Mary.
assert.equal(n.normalizeForSpeech('Hospital of St. Joseph and Ste. Mary, Buda-Pesth.'),
  'Hospital of Saint Joseph and Saint Mary, Buda-Pesth.');
assert.equal(n.normalizeForSpeech('thanks to God and St. Joseph and Ste. Mary.'),
  'thanks to God and Saint Joseph and Saint Mary.');
assert.equal(n.normalizeForSpeech('I pray God and St. Joseph and Ste. Mary, many, many, happy years.'),
  'I pray God and Saint Joseph and Saint Mary, many, many, happy years.');
assert.equal(n.normalizeForSpeech("St. Mary's Church"),"Saint Marys Church");
assert.equal(n.normalizeForSpeech("St. George's Day"),"Saint Georges Day");
assert.equal(n.normalizeForSpeech("St. Peter's Church"),"Saint Peters Church");
assert.equal(n.normalizeForSpeech("St. Louis, Missouri"),"St. Louis, Missouri");
assert.equal(n.normalizeForSpeech("St. Main Street"),"St. Main Street");
assert.equal(n.normalizeForSpeech("Ste. 210, New York"),"Ste. 210, New York");
assert.equal(n.normalizeForSpeech("Mr. Smith and Mrs. Smith spoke."),
  "Mister Smith and Missus Smith spoke.");
const saints=n.speechChunks('Hospital of St. Joseph and Ste. Mary, Buda-Pesth. I write by desire of Mr. Harker.');
assert.deepEqual(Array.from(saints),['Hospital of Saint Joseph and Saint Mary, Buda-Pesth. I write by desire of Mister Harker.']);
assert.deepEqual(Array.from(n.speechChunks('Books, etc. Then she left.')),['Books, et cetera.','Then she left.']);
assert.equal(n.pauseAfter('Books, et cetera.'),350);

// Existing lower-case honorific readings remain valid after the Hon. rule.
assert.equal(n.normalizeForSpeech('mr. Jones met dr. Watson.'),
  'Mister Jones met Doctor Watson.');

// Printed Victorian "Hon." is the honorific Honorable, never "Hon".
assert.equal(n.normalizeForSpeech('The Hon. Arthur Holmwood visited.'),
  'The Honorable Arthur Holmwood visited.');
assert.equal(n.normalizeForSpeech('The Hon. Mr. Smith arrived.'),
  'The Honorable Mister Smith arrived.');
assert.equal(n.normalizeForSpeech('HON. Arthur Holmwood.'),
  'Honorable Arthur Holmwood.');
assert.equal(n.normalizeForSpeech('Her dear hon. friend sent a note.'),
  'Her dear hon. friend sent a note.');
assert.deepEqual(Array.from(n.speechChunks('The Hon. Arthur Holmwood visited. Then he left.')),
  ['The Honorable Arthur Holmwood visited. Then he left.']);

// Sentence boundaries, honorifics and chapter/title pause handling.
assert.equal(n.speechChunks('Mr. Darcy spoke. Then Elizabeth replied.').length,1);
assert.equal(n.speechChunks('Chapter One. The evening fell.').length,2);
// Short punctuation-led rests avoid double-pausing on top of device TTS.
// The historic long pauses here predated the library-wide pacing revision.
assert.equal(n.pauseAfter('The Merry Adventures of Robin Hood.'),25);
assert.equal(n.pauseAfter('And then he left.'),25);
assert.equal(n.pauseAfter('Was he there?'),25);
assert.equal(n.pauseAfter('He said;'),15);
assert.equal(n.pauseAfter('The letter arrived,'),15);
assert.equal(n.pauseAfter('He returned—'),15);

// Speech must be started sequentially, with an observable delay.
const heard=[],ended=[];
const synth={speak(u){heard.push(u.text);u.onend?.({});}};
const utterances=[
  {text:'A Chapter Title.',onend:()=>ended.push('title')},
  {text:'He made a low bow.',onend:()=>ended.push('body')},
];
n.speakWithPauses(synth,utterances,()=>true,()=>false);
assert.deepEqual(heard,['A Chapter Title.']);
assert.equal(ended[0],'title');
assert.ok(timers.length&&timers[0].ms===25);
timers.shift().fn();
assert.deepEqual(heard,['A Chapter Title.','He made a low bow.']);
assert.deepEqual(ended,['title','body']);

// Pause/resume keeps the active word, ignores cancelled utterance events and
// replays only the unfinished portion with the original voice and speed.
const contentEl={children:[],normalize(){for(let i=this.children.length-1;i>0;i--){
  const a=this.children[i-1],b=this.children[i];
  if(a.kind==='text'&&b.kind==='text'){a.textContent+=b.textContent;this.children.splice(i,1);}
}},replaceChild(next,old){const at=this.children.indexOf(old);
  assert.ok(at>=0,'highlight is attached to the visible page');
  this.children.splice(at,1,next);next.parentNode=this;old.parentNode=null;
}};
function textNode(value){
  return {kind:'text',textContent:value,parentNode:null,
    splitText(at){const tail=textNode(this.textContent.slice(at));this.textContent=this.textContent.slice(0,at);
      tail.parentNode=this.parentNode;const items=this.parentNode.children;
      items.splice(items.indexOf(this)+1,0,tail);return tail;}
  };
}
const visibleText=textNode('He spoke to Mina quietly.');
visibleText.parentNode=contentEl;contentEl.children.push(visibleText);
sandbox.NodeFilter={SHOW_TEXT:4};
sandbox.document.getElementById=id=>id==='prose'?contentEl:null;
sandbox.document.createTreeWalker=container=>{
  const nodes=container.children.filter(c=>c.kind==='text');let k=0;
  return {nextNode:()=>nodes[k++]||null};
};
sandbox.document.createElement=tag=>({kind:tag,textContent:'',parentNode:null,
  setAttribute(){}});
sandbox.document.createTextNode=textNode;
sandbox.document.head={appendChild(){}};
let cancels=0;
const spoken=[];
const resumableSynth={
  speak(u){spoken.push(u);},
  cancel(){cancels++;},
  resume(){}
};
let finished=0;
const toRead=[{text:'He spoke to Meena quietly.',lang:'en-GB',rate:1.1,
  onend(){finished++;}}];
n.speakWithPauses(resumableSynth,toRead,()=>true,()=>false);
assert.equal(spoken.length,1);
assert.equal(spoken[0].rate,1.1,'the selected narration speed is honored');
spoken[0].onboundary({name:'word',charIndex:12});
assert.equal(n.pauseReading(),true);
const yellowMark=contentEl.children.find(x=>x.kind==='mark');
assert.ok(yellowMark,'the paused word is marked in the visible page');
assert.equal(yellowMark.textContent,'Mina','printed spelling stays original');
assert.equal(yellowMark.className,'ophelia-paused-word');
assert.equal(cancels,1,'the browser voice is cancelled at its word boundary');
spoken[0].onend({}); // late browser cancellation must not finish the sentence
assert.equal(finished,0);
assert.equal(n.resumeReading(),true);
assert.equal(contentEl.children.find(x=>x.kind==='mark'),undefined);
assert.equal(contentEl.children.map(x=>x.textContent).join(''),'He spoke to Mina quietly.');
assert.equal(spoken[1].text,'Meena quietly.','resume from tracked word, not sentence start');
assert.equal(spoken[1].rate,1.1,'resume retains the chosen reading speed');
assert.equal(spoken[1].lang,'en-GB','the chosen narrator locale is retained');
spoken[1].onend({});
assert.equal(finished,1,'a finished utterance is counted exactly once');
assert.equal(n.pauseReading(),false,'completed speech has no stale pause session');
n.clearReading();

// Keep the question pitch rule, even when playback is restarted mid-sentence.
const questions=[];
n.speakWithPauses({speak:u=>questions.push(u),cancel(){},resume(){}},
  [{text:'Is it safe?',pitch:1}],()=>true,()=>false);
assert.ok(questions[0].pitch>=1.11,'question receives a gentle rising-pitch cue');
n.clearReading();

// The yellow pause marker must still point to the *printed* "parti" even
// though the voice-only text says "party".
const originalPassage='He is an excellent parti, being handsome, well off, and of good birth.';
const originalNode=textNode(originalPassage);
originalNode.parentNode=contentEl;
contentEl.children=[originalNode];
const voicePassage=n.normalizeForSpeech(originalPassage);
const partiSpeech=[];
const activeParti=[{text:voicePassage,lang:'en-GB',onend(){}}];
n.speakWithPauses({speak:u=>partiSpeech.push(u),cancel(){},resume(){}},
  activeParti,()=>true,()=>false);
partiSpeech[0].onboundary({name:'word',charIndex:voicePassage.indexOf('party')});
assert.equal(n.pauseReading(),true);
const pariMark=contentEl.children.find(node=>node.kind==='mark');
assert.ok(pariMark,'the paused marriage-prospect noun has a visible mark');
assert.equal(pariMark.textContent,'parti','the visible original spelling is unchanged');
assert.equal(n.resumeReading(),true);
assert.equal(partiSpeech[1].text.startsWith('party,'),true,'resume with the correct audible word');
assert.equal(contentEl.children.map(node=>node.textContent).join(''),originalPassage);
n.clearReading();

// Pause marker must show Stoker's original "tear", while narration says "tare".
const tearOriginal='I should tear up the letter.';
const tearTextNode=textNode(tearOriginal);
tearTextNode.parentNode=contentEl;
contentEl.children=[tearTextNode];
const tearUtterance=n.normalizeForSpeech(tearOriginal);
const tearVoices=[];
n.speakWithPauses({speak:u=>tearVoices.push(u),cancel(){},resume(){}},
  [{text:tearUtterance,lang:'en-GB',onend(){}}],()=>true,()=>false);
tearVoices[0].onboundary({name:'word',charIndex:tearUtterance.indexOf('tare')});
assert.equal(n.pauseReading(),true);
const tearMarker=contentEl.children.find(node=>node.kind==='mark');
assert.ok(tearMarker,'paused torn-letter word is highlighted');
assert.equal(tearMarker.textContent,'tear','the printed word remains unaltered');
assert.equal(n.resumeReading(),true);
assert.ok(tearVoices[1].text.startsWith('tare up the letter'),'resume from spoken rip verb');
assert.equal(contentEl.children.map(node=>node.textContent).join(''),tearOriginal);
n.clearReading();

// The additional voice-only "would" must not displace the yellow
// highlighting of the original printed "like" and "women".
const preferOriginal='Men like women, certainly their wives, to be quite as fair as they are;';
const preferNode=textNode(preferOriginal);
preferNode.parentNode=contentEl;contentEl.children=[preferNode];
const preferSpoken=n.normalizeForSpeech(preferOriginal),preferUtterances=[];
n.speakWithPauses({speak:u=>preferUtterances.push(u),cancel(){},resume(){}},
  [{text:preferSpoken,lang:'en-GB',onend(){}}],()=>true,()=>false);
preferUtterances[0].onboundary({name:'word',charIndex:preferSpoken.indexOf('like')});
assert.equal(n.pauseReading(),true);
const preferMarked=contentEl.children.find(node=>node.kind==='mark');
assert.ok(preferMarked,'paused word highlighted');
assert.equal(preferMarked.textContent,'like','original printed verb highlighted');
assert.equal(n.resumeReading(),true);
assert.ok(preferUtterances[1].text.startsWith('like women'),'resume at the verb');
assert.equal(contentEl.children.map(node=>node.textContent).join(''),preferOriginal);
n.clearReading();

// Spoken "Honorable" must highlight the *original* printed "Hon.".
const honVisible='The Hon. Arthur Holmwood visited.';
const honText=textNode(honVisible);honText.parentNode=contentEl;contentEl.children=[honText];
const honSpoken=n.normalizeForSpeech(honVisible),honUtterances=[];
n.speakWithPauses({speak:u=>honUtterances.push(u),cancel(){},resume(){}},
  [{text:honSpoken,lang:'en-GB',onend(){}}],()=>true,()=>false);
honUtterances[0].onboundary({name:'word',charIndex:honSpoken.indexOf('Honorable')});
assert.equal(n.pauseReading(),true);
const honMarked=contentEl.children.find(node=>node.kind==='mark');
assert.ok(honMarked,'paused Hon. honorific marked in visible manuscript');
assert.equal(honMarked.textContent,'Hon','abbreviated original visible text is preserved');
assert.equal(n.resumeReading(),true);
assert.ok(honUtterances[1].text.startsWith('Honorable Arthur'),'resume with expanded honorific');
assert.equal(contentEl.children.map(node=>node.textContent).join(''),honVisible);
n.clearReading();

// A pause at spoken "led" must still select the printed heavy-metal "lead".
const leadVisible='My feet were weighted with lead.';
const leadNode=textNode(leadVisible);leadNode.parentNode=contentEl;contentEl.children=[leadNode];
const leadSpoken=n.normalizeForSpeech(leadVisible),leadUtterances=[];
n.speakWithPauses({speak:u=>leadUtterances.push(u),cancel(){},resume(){}},
  [{text:leadSpoken,lang:'en-GB',onend(){}}],()=>true,()=>false);
leadUtterances[0].onboundary({name:'word',charIndex:leadSpoken.lastIndexOf('led')});
assert.equal(n.pauseReading(),true);
const leadMarker=contentEl.children.find(node=>node.kind==='mark');
assert.ok(leadMarker,'the metal noun is highlighted despite speech normalization');
assert.equal(leadMarker.textContent,'lead','the printed spelling is preserved');
assert.equal(n.resumeReading(),true);
assert.ok(leadUtterances[1].text.startsWith('led.'),'the spoken metal has a short e');
assert.equal(contentEl.children.map(node=>node.textContent).join(''),leadVisible);
n.clearReading();

// The yellow pause marker maps spoken "Messers" back to printed "Messrs.".
const messrsVisible='Messrs. Carter wrote to Whitby.';
const messrsNode=textNode(messrsVisible);messrsNode.parentNode=contentEl;
contentEl.children=[messrsNode];
const messrsSpoken=n.normalizeForSpeech(messrsVisible),messrsVoice=[];
n.speakWithPauses({speak:u=>messrsVoice.push(u),cancel(){},resume(){}},
  [{text:messrsSpoken,lang:'en-GB',onend(){}}],()=>true,()=>false);
messrsVoice[0].onboundary({name:'word',charIndex:0});
assert.equal(n.pauseReading(),true);
const messrsMarker=contentEl.children.find(node=>node.kind==='mark');
assert.ok(messrsMarker,'spoken plural title highlights printed abbreviation');
assert.equal(messrsMarker.textContent,'Messrs','the original abbreviation stays visible');
assert.equal(n.resumeReading(),true);
assert.ok(messrsVoice[1].text.startsWith('Messers'),'resumption retains the plural title pronunciation');
assert.equal(contentEl.children.map(node=>node.textContent).join(''),messrsVisible);
n.clearReading();


// Restore pause markers to the visible 1897 notation after spoken expansion.
for(const [visible,search,expectedWord] of [
 ["and marked 'A' on rough diagram enclosed.", 'letter A', 'A'],
 ['We return cheque L1 17s. 9d, amount of overplus.', 'one pound', 'L1'],
 ['We return cheque L1 17s. 9d, amount of overplus.', 'shillings', '17s'],
 ['We return cheque L1 17s. 9d, amount of overplus.', 'pence', '9d'],
 ['We return cheque 10s. 6d. today.', 'shillings', '10s'],
 ['We return cheque 10s. 6d. today.', 'pence', '6d'],
]){
 const node=textNode(visible);node.parentNode=contentEl;contentEl.children=[node];
 const spoken=n.normalizeForSpeech(visible),utterances=[];
 n.speakWithPauses({speak:u=>utterances.push(u),cancel(){},resume(){}},
   [{text:spoken,lang:'en-GB',onend(){}}],()=>true,()=>false);
 assert.ok(spoken.includes(search),'expected spoken expansion exists');
 const index=spoken.indexOf(search)+(search==='letter A'?7:0);
 utterances[0].onboundary({name:'word',charIndex:index});
 assert.equal(n.pauseReading(),true);
 const marker=contentEl.children.find(x=>x.kind==='mark');
 assert.ok(marker,'paused word highlighted in printed text');
 assert.equal(marker.textContent,expectedWord,'highlight is the historical source notation');
 assert.equal(n.resumeReading(),true);
 assert.equal(contentEl.children.map(x=>x.textContent).join(''),visible);
 n.clearReading();
}

// The pause marker keeps the original "wan-looking" despite narration "wahn".
for(const [visible,spokenWord,printed] of [
 ['Lucy is still sadly pale and wan-looking.','wahn-looking','wan-looking'],
 ['her wan-eyed husband asked.','wahn-eyed','wan-eyed']
]){
 const node=textNode(visible);node.parentNode=contentEl;contentEl.children=[node];
 const spoken=n.normalizeForSpeech(visible),record=[];
 n.speakWithPauses({speak:u=>record.push(u),cancel(){},resume(){}},
   [{text:spoken,lang:'en-GB',onend(){}}],()=>true,()=>false);
 record[0].onboundary({name:'word',charIndex:spoken.indexOf(spokenWord)});
 assert.equal(n.pauseReading(),true);
 const marker=contentEl.children.find(x=>x.kind==='mark');
 assert.ok(marker,'pause marker highlights the visual word');
 assert.equal(marker.textContent,printed,'original printed adjective remains visible');
 assert.equal(n.resumeReading(),true);
 assert.equal(contentEl.children.map(x=>x.textContent).join(''),visible);
 n.clearReading();
}

// Pause/resume still highlights Stoker's printed St. and Ste. abbreviations.
for(const [visible,title,expected] of [
 ['Hospital of St. Joseph and Ste. Mary, Buda-Pesth.', 'Saint Joseph', 'St'],
 ['Hospital of St. Joseph and Ste. Mary, Buda-Pesth.', 'Saint Mary', 'Ste'],
 ["At St. Mary's Church, the light appeared.",'Saint Mary','St']
]){
 const node=textNode(visible);node.parentNode=contentEl;contentEl.children=[node];
 const spoken=n.normalizeForSpeech(visible),utterances=[];
 n.speakWithPauses({speak:u=>utterances.push(u),cancel(){},resume(){}},
   [{text:spoken,lang:'en-GB',onend(){}}],()=>true,()=>false);
 const pos=spoken.indexOf(title);
 assert.ok(pos>=0,'saint title is present in spoken text');
 utterances[0].onboundary({name:'word',charIndex:pos});
 assert.equal(n.pauseReading(),true);
 const marker=contentEl.children.find(item=>item.kind==='mark');
 assert.ok(marker,'saint title is highlighted');
 assert.equal(marker.textContent,expected,'the historical abbreviation stays printed');
 assert.equal(n.resumeReading(),true);
 assert.equal(contentEl.children.map(item=>item.textContent).join(''),visible);
 n.clearReading();
}

// Pause marker must point at the ORIGINAL printed "wound"/"wounds".
for(const [visual,spokenWord,originalWord] of [
  ['By-and-by he bound up my wound, and sent me downstairs.', 'woond', 'wound'],
  ['The two little wounds were visible.', 'woonds', 'wounds']
]){
 const node=textNode(visual);node.parentNode=contentEl;contentEl.children=[node];
 const narrated=n.normalizeForSpeech(visual),speeches=[];
 n.speakWithPauses({speak:u=>speeches.push(u),cancel(){},resume(){}},
   [{text:narrated,lang:'en-GB',onend(){}}],()=>true,()=>false);
 const index=narrated.indexOf(spokenWord);
 assert.ok(index>=0,'expected voice-only phonetic spelling');
 speeches[0].onboundary({name:'word',charIndex:index});
 assert.equal(n.pauseReading(),true);
 const marker=contentEl.children.find(x=>x.kind==='mark');
 assert.ok(marker,'original word is highlighted');
 assert.equal(marker.textContent,originalWord,'printed original remains intact');
 assert.equal(n.resumeReading(),true);
 assert.equal(contentEl.children.map(x=>x.textContent).join(''),visual);
 n.clearReading();
}

console.log('Narration checks passed. Actual pronunciation remains device-voice dependent.');
