/* Ophelia's Open Book: non-destructive sheet-music preview, v1.
 * Keep the source file untouched. No generative processing, cropping,
 * thresholding, denoising, resampling or reconstruction of notation.
 */
(function(root){
  'use strict';
  function enhance(img,canvas){
    const w=img.naturalWidth,h=img.naturalHeight;
    if(!w||!h||w*h>16000000)throw Error('Original scan is too large or not loaded');
    canvas.width=w;canvas.height=h;
    const ctx=canvas.getContext('2d',{willReadFrequently:true});
    if(!ctx)throw Error('Canvas unavailable');
    ctx.drawImage(img,0,0);
    const data=ctx.getImageData(0,0,w,h),d=data.data,hist=new Uint32Array(256);
    const lum=new Uint8Array(w*h);
    for(let i=0,j=0;i<d.length;i+=4,j++){
      const y=Math.round(.2126*d[i]+.7152*d[i+1]+.0722*d[i+2]);
      lum[j]=y;hist[y]++;
    }
    let hi=255,total=0;
    for(let y=0;y<256;y++){total+=hist[y];if(total>=lum.length*.90){hi=y;break;}}
    // Gentle paper brightening and contrast, with no black/white clipping
    // beyond the original endpoints. Preserve tonal variation.
    const paperLift=Math.max(0,Math.min(18,245-hi));
    const lut=new Float32Array(256);
    for(let y=0;y<256;y++){
      const t=y/255;
      lut[y]=y+paperLift*t*(1-t)*2.5+22*t*(1-t)*(2*t-1);
    }
    // Mild local sharpening; keep any adjustment to at most 5 levels.
    for(let j=0;j<lum.length;j++){
      const y=lum[j],x=j%w,row=Math.floor(j/w);let delta=0;
      if(x>0&&x<w-1&&row>0&&row<h-1){
        const avg=(lum[j-1]+lum[j+1]+lum[j-w]+lum[j+w])/4;
        delta=Math.max(-5,Math.min(5,.12*(y-avg)));
      }
      const v=Math.max(0,Math.min(255,Math.round(lut[y]+delta)));
      const i=j*4;d[i]=d[i+1]=d[i+2]=v;
    }
    ctx.putImageData(data,0,0);
    return {width:w,height:h,paperLift};
  }
  root.OpheliaScoreRestoration=Object.freeze({enhance});
})(window);
