/* Ophelia's Open Book — shared navigation for public pages.
   Keep this single list aligned with the homepage and use index.html anchors
   from inner pages. The clickable wordmark is the Home link. */
(function () {
  'use strict';
  const links = [
    ['Browse all books', 'catalog.html'],
    ['Featured books', 'index.html#books'],
    ['Children’s Library', 'childrens-library.html'],
    ['Magazine Library', 'magazines.html'],
    ['Music Room', 'music.html'],
    ['Ophelia’s Kitchen', 'kitchen.html'],
    ['Braille resources', 'index.html#braille'],
    ['Our story', 'index.html#about'],
    ['Support the library ❦', 'support.html'],
    ['Get the App', 'get-the-app.html'],
    ['My Bookshelf', 'my-bookshelf.html'],
    ['Correspondence', 'correspondence.html'],
    ['Write to the Editor', 'editor-desk.html'],
    ['❦ Visit Our Tumblr', 'https://opheliasopenbooks.tumblr.com/']
  ];
  const styleText = `
    header .ophelia-unified-brand {
      display:flex!important;align-items:center!important;gap:12px!important;
      flex:0 0 auto!important;color:inherit!important;text-decoration:none!important;
      font:normal 23px/1.2 Georgia,'Times New Roman',serif!important;
    }
    header .ophelia-unified-brand .ophelia-unified-seal {
      width:49px;height:49px;display:inline-flex;align-items:center;justify-content:center;
      border:1px solid #98a9a2;border-radius:50%;font:normal 22px Georgia,serif;
      flex:0 0 49px;line-height:1;
    }
    header .ophelia-unified-brand small {
      display:block!important;font:10px/1.7 Arial,sans-serif!important;
      letter-spacing:2.4px!important;margin-top:2px;
    }
    header .ophelia-unified-nav {
      display:flex!important;flex-wrap:wrap!important;align-items:center!important;
      gap:11px 19px!important;min-width:0;flex:1 1 540px!important;
      font:14px/1.55 Arial,Helvetica,sans-serif!important;
    }
    header .ophelia-unified-nav a {
      font:inherit!important;color:inherit!important;text-decoration:none!important;
      text-align:left!important;white-space:normal!important;
    }
    header .ophelia-unified-nav a:hover,
    header .ophelia-unified-nav a:focus-visible {
      text-decoration:underline!important;text-underline-offset:4px;
    }
    header .ophelia-unified-nav a[aria-current="page"] {
      text-decoration:underline!important;text-underline-offset:5px;font-weight:700!important;
    }
    header .ophelia-unified-nav .ophelia-support-link {
      color:#8b6637!important;font:italic 15px Georgia,serif!important;
    }
    header .ophelia-unified-brand:focus-visible,
    header .ophelia-unified-nav a:focus-visible {
      outline:2px solid #946e35!important;outline-offset:4px;
    }
    html body > header nav a.ophelia-tumblr-link {
      display:inline-flex!important;align-items:center;justify-content:center;
      flex:0 0 auto;gap:.35em;min-height:46px;max-width:100%;box-sizing:border-box;
      padding:9px 20px;border:2px solid #c8a565;border-radius:26px;background:#762d3c;color:#fffcf3!important;
      box-shadow:inset 0 0 0 2px #762d3c,inset 0 0 0 3px #e2c992;
      font:bold italic 18px/1.3 Georgia,serif!important;text-decoration:none!important;text-align:center!important;white-space:normal!important;
    }
    html body > header nav a.ophelia-tumblr-link:hover {
      background:#5c2030;color:#fffcf3!important;text-decoration:none!important;
      box-shadow:inset 0 0 0 2px #5c2030,inset 0 0 0 3px #e2c992;
    }
    html body > header nav a.ophelia-tumblr-link:focus-visible {
      outline:3px solid #c8a565!important;outline-offset:4px!important;
    }
    @media(max-width:760px){
      header .ophelia-unified-nav{flex:1 1 100%!important;gap:10px 16px!important}
      header .ophelia-unified-nav a{font-size:13px!important}
    }
  `;
  function install() {
    const header = document.querySelector('header');
    if (!header) return; // Book readers use intentionally different reading controls.
    const nav = header.querySelector('nav');
    if (!nav || nav.dataset.opheliaUnified === 'yes') return;
    const current = location.pathname.split('/').pop() || 'index.html';
    const items = document.createDocumentFragment();
    for (const [label, target] of links) {
      const anchor = document.createElement('a');
      anchor.textContent = label;
      anchor.href = current === 'index.html' && target.startsWith('index.html#') ? target.substring(10) : target;
      const targetPage = target.split('#')[0];
      if (targetPage === current && (!target.includes('#') || target.endsWith(location.hash) && location.hash)) anchor.setAttribute('aria-current', 'page');
      if (targetPage === 'support.html') anchor.className = 'ophelia-support-link';
      if (target === 'https://opheliasopenbooks.tumblr.com/') {
        anchor.className = 'ophelia-tumblr-link';
        anchor.target = '_blank';
        anchor.rel = 'noopener noreferrer';
        anchor.setAttribute('aria-label', 'Visit Our Tumblr (opens in a new tab)');
      }
      items.appendChild(anchor);
    }
    nav.replaceChildren(items);
    nav.classList.add('ophelia-unified-nav');
    nav.setAttribute('aria-label','Main navigation');
    nav.dataset.opheliaUnified = 'yes';
    const brand = header.querySelector('a.brand, a.wordmark');
    if (brand) {
      brand.href = 'index.html';
      brand.setAttribute('aria-label', "Ophelia’s Open Book home");
      brand.classList.add('ophelia-unified-brand');
      brand.innerHTML = '<span class="ophelia-unified-seal" aria-hidden="true">O.</span><span>Ophelia’s<small>OPEN BOOK</small></span>';
    }
    if (!document.getElementById('ophelia-unified-nav-style')) {
      const sheet = document.createElement('style');
      sheet.id = 'ophelia-unified-nav-style';
      sheet.textContent = styleText;
      document.head.appendChild(sheet);
    }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', install, { once:true });
  else install();
})();

/* Optional analytics module: no Google requests unless the reader consents. */
(function(){
  if(window.OpheliaAnalytics || document.querySelector('script[data-ophelia-analytics-loader]'))return;
  const s=document.createElement('script');
  s.src='/website/public/js/ophelia-analytics.js?v=20261205-consent1';
  s.defer=true;s.dataset.opheliaAnalyticsLoader='yes';document.head.appendChild(s);
})();

/* Victorian Christmas card — public library chrome only, during December.
   The reader, book artwork, bookshelf data and playback logic are not changed. */
(function () {
  'use strict';
  const page = location.pathname.split('/').pop() || 'index.html';
  const publicPages = new Set(['index.html','catalog.html','childrens-library.html',
    'magazines.html','music.html','my-bookshelf.html','support.html','get-the-app.html',
    'correspondence.html','editor-desk.html','international-literature.html']);
  if (!publicPages.has(page) || new Date().getMonth() !== 11) return;
  if (document.getElementById('ophelia-victorian-christmas-style')) return;
  document.documentElement.classList.add('ophelia-victorian-christmas');
  const style = document.createElement('style');
  style.id = 'ophelia-victorian-christmas-style';
  style.textContent = `
html.ophelia-victorian-christmas body {
  --paper:#fbf5e9; --ink:#234136; --muted:#565d50;
  --gold:#80571e; --line:#cfb786; --sage:#eee5d2; --white:#fffcf3;
  --vc-cranberry:#762d3c; --vc-wine:#5c2030;
  --vc-holly:#23513e; --vc-deep:#173e30;
  --vc-gilt:#c8a565; --vc-ivory:#fffcf3;
  background-color:var(--paper);
  color:var(--ink);
}
html.ophelia-victorian-christmas body > header {
  background:linear-gradient(115deg,#173e30,#23513e 65%,#173e30);
  color:var(--vc-ivory);
  border-top:4px solid var(--vc-cranberry);
  border-bottom:4px double var(--vc-gilt);
}
html.ophelia-victorian-christmas body > header .ophelia-unified-seal,
html.ophelia-victorian-christmas body > header .seal {
  border-color:#e0c58a; color:#ffebbc;
}
html.ophelia-victorian-christmas body > header nav a,
html.ophelia-victorian-christmas body > header .ophelia-unified-nav a {
  color:var(--vc-ivory)!important;
}
html.ophelia-victorian-christmas body > header nav a:hover,
html.ophelia-victorian-christmas body > header .ophelia-unified-nav a[aria-current="page"],
html.ophelia-victorian-christmas body > header .ophelia-unified-nav .ophelia-support-link {
  color:#f5d99e!important;
}
html.ophelia-victorian-christmas body > header a:focus-visible {
  outline:3px solid #f4d99d!important; outline-offset:4px;
}
html.ophelia-victorian-christmas :is(.hero:not(.december-hero),.intro,.catalog-body,.section:not(.music),.letterhead) .eyebrow {
  color:var(--vc-cranberry);
}
html.ophelia-victorian-christmas :is(.hero:not(.december-hero),.intro,.catalog-body,.letterhead) h1,
html.ophelia-victorian-christmas :is(.shelf,.summary,.collection) > h2,
html.ophelia-victorian-christmas .book-info h3,
html.ophelia-victorian-christmas .book h3 {
  color:var(--vc-cranberry);
}
html.ophelia-victorian-christmas .children-illustrated-hero .children-hero-copy h1 {
  color:var(--vc-cranberry);
}
html.ophelia-victorian-christmas .children-illustrated-hero .shelf-links a {
  color:var(--vc-wine); text-decoration-color:var(--vc-gilt);
}
html.ophelia-victorian-christmas .catalog-tools {
  background:#efe5d0; border-color:var(--vc-gilt);
}
html.ophelia-victorian-christmas :is(.field input,.field select,.alphabet button,.reset,.tools select) {
  border-color:#b79b68;
}
html.ophelia-victorian-christmas .alphabet button[aria-pressed="true"] {
  background:var(--vc-cranberry); color:var(--vc-ivory);
}
html.ophelia-victorian-christmas :is(.book-card,.book,.resource,.periodical,.piece,.guide-grid section,.editorial-card) {
  border-color:var(--vc-gilt); background-color:var(--vc-ivory);
}
html.ophelia-victorian-christmas .book-info {
  background:var(--vc-ivory);
}
html.ophelia-victorian-christmas .book-info .genre {
  color:#80571e;
}
html.ophelia-victorian-christmas :is(.cover,.children-cover) {
  background-color:#efe4cd; border-bottom-color:#d2bb8b;
}
html.ophelia-victorian-christmas :is(.read-button,.book .button,.catalog-cta .button,.actions > .button:not(.support-button),.btn) {
  background:var(--vc-cranberry); color:var(--vc-ivory);
  border-color:var(--vc-gilt);
  box-shadow:inset 0 0 0 1px #d8b879,0 2px 5px #5c20301a;
}
html.ophelia-victorian-christmas :is(.read-button,.book .button,.catalog-cta .button,.actions > .button:not(.support-button),.btn):hover {
  background:var(--vc-wine); color:var(--vc-ivory);
}
html.ophelia-victorian-christmas :is(.hero a.support-link,.support-button,.donate-button) {
  background:var(--vc-holly); color:var(--vc-ivory); border-color:var(--vc-gilt);
}
html.ophelia-victorian-christmas :is(.hero a.support-link,.support-button,.donate-button):hover {
  background:var(--vc-deep); color:var(--vc-ivory);
}
html.ophelia-victorian-christmas :is(.card-share,.share-bookshelf,.original-language-link,.back-to-top) {
  background:#fff8e8; color:var(--vc-deep); border-color:#b79b68;
}
html.ophelia-victorian-christmas :is(.card-share,.share-bookshelf,.original-language-link,.back-to-top):hover {
  background:#eadcc1;
}
html.ophelia-victorian-christmas :is(.shelf,.international-shelf,.editorial-shelf) {border-color:var(--vc-gilt)}
html.ophelia-victorian-christmas .wood-case .ribbon:not(.is-finished) {background:var(--vc-cranberry)}
html.ophelia-victorian-christmas .wood-case .ribbon.is-finished {background:var(--vc-holly)}
html.ophelia-victorian-christmas body > footer {
  background:var(--vc-deep); color:var(--vc-ivory);
  border-top:4px double var(--vc-gilt);
}
html.ophelia-victorian-christmas body > footer a {color:var(--vc-ivory)}
html.ophelia-victorian-christmas body > footer a:focus-visible {outline:3px solid #f4d99d}
`;
  document.head.appendChild(style);
  const theme = document.querySelector('meta[name="theme-color"]');
  if (theme) theme.content = '#173e30';
})();
