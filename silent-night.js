(()=>{
const bars="G3A1G2 E6 G3A1G2 E6 d4d2 B6 c4c2 G6 A4A2 c3B1A2 G3A1G2 E6 A4A2 c3B1A2 G3A1G2 E6 d4d2 f3d1B2 c6 e6 c3G1E2 G3F1D2 C6 C6".split(' ');
const chords="C C C C G G C C F F C C F F C C G G C C C G C C".split(' ');
const notes='CDEFGABcdef', pitch=[0,2,4,5,7,9,11,12,14,16,17];
const rate=16000,beat=.78, samples=new Float32Array(Math.ceil(rate*(72*beat+3)));
function tone(n,start,len,vol,bow=false){
 const w=2*Math.PI*261.625565*2**(n/12),offset=Math.round(start*rate);
 for(let i=0;i<(len+(bow?.22:1.2))*rate && i+offset<samples.length;i++){
 const t=i/rate,p=w*t+(bow?.27*Math.sin(32*t)*Math.min(1,t*3):0);
 const env=Math.min(1,t/(bow?.095:.009))*Math.exp(-Math.max(0,t-len)*(bow?19:5));
 samples[offset+i]+=vol*env*(bow?(.82+.16*Math.sin(Math.PI*t/len))*(Math.sin(p)+.38*Math.sin(2*p)+.21*Math.sin(3*p)+.13*Math.sin(4*p)+.065*Math.sin(5*p)):Math.exp(-1.55*t)*(Math.sin(p)+.43*Math.sin(2.001*p)+.19*Math.sin(3.005*p)+.07*Math.sin(4.012*p)));
 }}
let svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 975" fill="#20231c" font-family="Georgia,serif"><rect width="800" height="975" fill="white"/>';
function label(x,y,str,size){svg+='<text x="'+x+'" y="'+y+'" font-size="'+size+'">'+str+'</text>'}
function line(x,y,X,Y,width=1.3){svg+='<path stroke="#20231c" stroke-width="'+width+'" d="M'+x+' '+y+'L'+X+' '+Y+'"/>'}
label(303,46,'Silent Night',36);label(26,86,'Gently  ·  3/4  ·  C major',19);label(494,86,'Franz Xaver Gruber  ·  1818',20);
bars.forEach((bar,b)=>{
 const left=96+b%4*167,top=145+136*Math.floor(b/4),ch=chords[b],time=b*3*beat;
 if(b%4===0){
 for(let k=0;k<5;k++)line(24,top+k*12,764,top+k*12);
 label(26,top+39,'𝄞',63);label(74,top+21,3,24);label(74,top+45,4,24)}
 label(left+14,top-23,ch,21);line(left+167,top,left+167,top+48);
 const arp={C:[-24,-12,-5,-8,-5,0],F:[-19,-12,-3,-7,-3,0],G:[-17,-10,-5,-1,-5,-10]}[ch];
 arp.forEach((n,k)=>{if(b<23||k<3)tone(n,time+k*beat/2,1.7,k?.092:.145)});
 let tick=0;
 for(const [,key,num] of bar.matchAll(/(.)(\d)/g)){
 const d=+num,index=notes.indexOf(key),x=left+24+tick*23,y=top+60-index*6,dir=index>=6?-1:1;
 if(b!==23)tone(pitch[index],time+tick*beat/2,b===22?6*beat:d*beat/2,.21,true);
 if(index===0)line(x-13,y,x+13,y);
 svg+='<ellipse cx="'+x+'" cy="'+y+'" rx="7.4" ry="4.9" transform="rotate(-18 '+x+' '+y+')" stroke="#20231c" stroke-width="2.2" fill="'+(d>=4?'white':'#20231c')+'"/>';
 let sx=x+dir*7,sy=y-dir*35;line(sx,y,sx,sy,1.8);
 if(d===1)svg+='<path d="M'+sx+' '+sy+'q17 '+dir*12+' 10 '+dir*25+'q2 '+(-dir*11)+' -10 '+(-dir*17)+'Z"/>';
 if(d%3===0)svg+='<circle cx="'+(x+14)+'" cy="'+(y-(index%2?0:6))+'" r="2.6"/>';
 if(b===22)svg+='<path d="M'+(x+6)+' '+(y+8)+'q77 23 155 0q-77 31 -155 0"/>';
 tick+=d;
 }});
line(758,825,758,873,3);label(25,947,'Ophelia’s Open Books   ·   Music Room                                       Melody & chords',18);
svg+='</svg>';
const score=document.getElementById('carol-score');
if(score){score.innerHTML=svg;document.getElementById('save-score').href=URL.createObjectURL(new Blob([svg],{type:'image/svg+xml'}))}
const buf=new ArrayBuffer(44+samples.length*2),v=new DataView(buf);
[...[['RIFF',0],['WAVEfmt ',8],['data',36]]].forEach(([s,o])=>Array.from(s).forEach((c,i)=>v.setUint8(o+i,c.charCodeAt(0))));
[buf.byteLength-8,16,rate,rate*2,buf.byteLength-44].forEach((a,i)=>v.setUint32([4,16,24,28,40][i],a,true));
[1,1,2,16].forEach((a,i)=>v.setUint16([20,22,32,34][i],a,true));
for(let i=0;i<samples.length;i++){
 samples[i]+=.19*(samples[i-2221]||0)+.13*(samples[i-3543]||0);
 v.setInt16(44+i*2,Math.tanh(samples[i]*1.6)*31000,true)}
const player=document.getElementById('silent-player');
player.querySelector('source').src=URL.createObjectURL(new Blob([buf],{type:'audio/wav'}));player.load();
})();