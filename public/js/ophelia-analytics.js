/* Ophelia's Open Book — optional readership measurement, consent first. */
(function () {
  'use strict';
  const id = 'G-3W7MMZWP8K';
  const key = 'ophelia.analytics.consent.v1';
  const base = '/website/';
  if (window.OpheliaAnalytics || location.hostname.toLowerCase() !== 'opheliasopenbooks.github.io' || !location.pathname.startsWith(base)) return;
  const page = location.pathname.slice(base.length);
  // Do not measure personal shelves, private/editorial tools, or arbitrary nested assets.
  if ((page && !/^[a-z0-9-]+\.html$/i.test(page)) || /(?:editor|inbox|correspondence|contact|bookshelf|quotation|draft|admin|privacy|support|finished|reading-shelf|bookmark)/i.test(page)) return;
  const q = new URLSearchParams(location.search);
  if (['quote','book','source','email','name','message','token','search','q'].some(k=>q.has(k))) return;
  window.OpheliaAnalytics = true;
  const gpc = navigator.globalPrivacyControl === true;
  function read() { try { return localStorage.getItem(key); } catch (_) { return null; } }
  function save(v) { try { localStorage.setItem(key,v); return true; } catch (_) { return false; } }
  let choice = gpc ? 'no' : read(), started = false;
  window['ga-disable-'+id] = choice !== 'yes';
  function clearCookies() {
    ['_ga','_ga_3W7MMZWP8K'].forEach(n=>{
      document.cookie=n+'=; Max-Age=0; Path=/website/; Secure; SameSite=Lax';
      document.cookie=n+'=; Max-Age=0; Path=/website/; Domain='+location.hostname+'; Secure; SameSite=Lax';
    });
  }
  if(gpc) clearCookies();
  function start() {
    if (started || choice !== 'yes' || gpc) return;
    started = true;
    window['ga-disable-'+id] = false;
    window.dataLayer = window.dataLayer || [];
    window.gtag = window.gtag || function(){window.dataLayer.push(arguments);};
    window.gtag('consent','default',{analytics_storage:'denied',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'});
    window.gtag('consent','update',{analytics_storage:'granted',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'});
    window.gtag('js',new Date());
    const clean = new URL(location.origin+location.pathname);
    // Keep only conventional, short campaign codes; never pass reader text or arbitrary query strings.
    ['utm_source','utm_medium','utm_campaign','utm_content','utm_term'].forEach(k=>{
      const v=q.get(k); if(v && /^[a-z0-9_.-]{1,80}$/i.test(v)) clean.searchParams.set(k,v);
    });
    let ref=''; try {const u=new URL(document.referrer);ref=u.origin+u.pathname;}catch(_){}
    window.gtag('config',id,{allow_google_signals:false,allow_ad_personalization_signals:false,cookie_path:base,cookie_domain:location.hostname,cookie_flags:'SameSite=Lax;Secure',page_location:clean.href,page_referrer:ref});
    const script=document.createElement('script');
    script.async=true;script.src='https://www.googletagmanager.com/gtag/js?id='+id;
    script.dataset.opheliaAnalytics='yes';
    document.head.appendChild(script);
  }
  function mount(){
    if(document.getElementById('ophelia-analytics-preferences')) return;
    const style=document.createElement('style');
    style.textContent=`
      #ophelia-analytics-preferences{box-sizing:border-box;background:#f8f5ed;color:#263e35;border-bottom:1px solid #d4c8ae;padding:8px 16px;font:15px/1.5 Arial,sans-serif;position:relative;z-index:1;text-align:center}
      #ophelia-analytics-preferences details{max-width:850px;margin:auto;text-align:left}
      #ophelia-analytics-preferences summary{cursor:pointer;text-align:center;text-decoration:underline;font:15px/1.5 Arial,sans-serif;color:#263e35}
      #ophelia-analytics-preferences p{margin:9px 0;color:#263e35;font:15px/1.5 Arial,sans-serif}
      #ophelia-analytics-preferences .oa-buttons{display:flex;gap:12px;flex-wrap:wrap;justify-content:center;margin:12px 0}
      #ophelia-analytics-preferences button{appearance:none;border:1px solid #496657;border-radius:6px;background:#fffdf7;color:#263e35;padding:10px 16px;min-height:44px;font:600 15px Arial,sans-serif;cursor:pointer}
      #ophelia-analytics-preferences button:focus-visible,#ophelia-analytics-preferences summary:focus-visible{outline:3px solid #967039;outline-offset:3px}
      #ophelia-analytics-preferences a{color:#263e35;text-decoration:underline}
    `;
    document.head.appendChild(style);
    const box=document.createElement('section');box.id='ophelia-analytics-preferences';box.setAttribute('aria-label','Analytics privacy preferences');
    const details=document.createElement('details');details.open=!choice;
    const summary=document.createElement('summary');summary.textContent='Privacy & optional analytics';details.appendChild(summary);
    const desc=document.createElement('p');desc.textContent='Our free library works whether or not you allow analytics. With your permission, Google Analytics measures visits, pages viewed, approximate region, device/browser information, referral sources and engagement. Google processes this data and uses analytics cookies to distinguish visits. We use these reports to improve the library, not for personalized advertising. Reading bookmarks and personal shelves are not intentionally sent to Analytics.';details.appendChild(desc);
    const more=document.createElement('p');more.append('Your preference is stored on this browser. You may change it here at any time; declining stops future Analytics collection on this browser. Learn more: ');
    const link=document.createElement('a');link.href='https://policies.google.com/technologies/partner-sites';link.textContent='How Google uses information from sites';link.target='_blank';link.rel='noopener noreferrer';more.appendChild(link);details.appendChild(more);
    const status=document.createElement('p');status.setAttribute('role','status');details.appendChild(status);
    const buttons=document.createElement('div');buttons.className='oa-buttons';
    function choose(value){
      const was=choice;choice=value;const saved=save(value);
      if(value==='no'){window['ga-disable-'+id]=true;clearCookies();if(was==='yes'&&started&&saved){location.reload();return;}}
      else start();
      status.textContent=(value==='yes'?'Optional analytics allowed.':'Optional analytics declined.')+(saved?'':' This choice could not be saved; it applies to this page only.');
      if(saved)details.open=false;
    }
    [['Allow analytics','yes'],['Decline analytics','no']].forEach(([label,value])=>{
      const b=document.createElement('button');b.type='button';b.textContent=label;b.disabled=gpc&&value==='yes';b.addEventListener('click',()=>choose(value));buttons.appendChild(b);
    });
    details.appendChild(buttons);box.appendChild(details);document.body.prepend(box);
    status.textContent=gpc?'Your browser’s Global Privacy Control is honored. Analytics is disabled.':choice==='yes'?'Optional analytics allowed.':choice==='no'?'Optional analytics declined.':'Analytics is off until you choose to allow it.';
  }
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',mount,{once:true});else mount();
  window.addEventListener('storage',e=>{if(e.key===key&&e.newValue!==choice){window['ga-disable-'+id]=true;location.reload();}});
  start();
})();
