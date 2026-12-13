(() => {
  'use strict';
  const app = document.getElementById('app');
  const id = new URLSearchParams(location.search).get('id');
  const el = (tag, cls, text) => {
    const node = document.createElement(tag);
    node.className = cls;
    if (text) node.textContent = text;
    return node;
  };
  function wishlist() {
    const key = 'styvoa.saved-products.v3';
    const button = el('button','sty-save40');
    button.type = 'button';
    function load() {
      const list = JSON.parse(localStorage.getItem(key) || '[]');
      if (!Array.isArray(list)) throw Error('Wishlist unavailable');
      return new Set(list);
    }
    function draw(saved) {
      button.textContent = saved ? 'Remove from wishlist' : 'Save to wishlist';
      button.setAttribute('aria-pressed',String(saved));
    }
    try { draw(load().has(id)); } catch { draw(false); }
    button.onclick = () => {
      try {
        const list = load();
        if (list.has(id)) list.delete(id); else list.add(id);
        localStorage.setItem(key, JSON.stringify([...list]));
        draw(list.has(id));
      } catch { button.textContent = 'Could not save on this device'; }
    };
    return button;
  }
  const pending = app.querySelector('.sty-skel');
  let timer;
  function settle() {
    if (pending && app.contains(pending)) return;
    clearTimeout(timer);
    observer.disconnect();
    const panel = app.querySelector('.purchase-panel');
    if (panel && id) panel.append(wishlist());
  }
  const observer = new MutationObserver(settle);
  observer.observe(app,{childList:true});
  if (!pending) return settle();
  const retry = el('button','sty-retry40','Retry');
  retry.type = 'button';
  retry.onclick = () => location.reload();
  const status = el('p','sty-status40','Checking price and stock…');
  status.setAttribute('role','status');
  timer = setTimeout(() => {
    if (!app.contains(pending)) return;
    status.textContent = 'This is taking longer than usual. Check your connection or retry.';
    status.after(retry);
  }, 8000);
  let item;
  try { item = JSON.parse(document.getElementById('sty-v3-data').textContent).find(p=>p.id===id); } catch {}
  if (!item) {
    pending.replaceChildren(status);
    return;
  }
  const back = el('a','','← Back to shop');
  back.href='/shop.html';
  const layout = el('div','detail sty-product-layout');
  const gallery = el('section','sty-product-gallery');
  const info = el('section','sty-product-details');
  const summary = el('div','sty-product-summary');
  const buying = el('aside','sty-product-buying');
  if (/^\/catalog-thumbs\/[\w.-]+$/.test(item.image)) {
    const image = el('img','main-photo');
    image.alt=item.name;
    image.fetchPriority='high';
    image.src=item.image;
    gallery.append(image);
  }
  summary.append(el('h1','',item.name));
  if (item.price) summary.append(el('p','sty-price40',item.price),el('small','','Last listed price'));
  info.append(summary);
  buying.append(status,wishlist());
  layout.append(gallery,info,buying);
  pending.className='sty-pending40';
  pending.removeAttribute('role');
  pending.replaceChildren(back,layout);
})();
