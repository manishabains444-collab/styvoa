(() => {
  'use strict';

  const page = document.body.dataset.styStorefront;
  const header = document.getElementById('sty-market-header');
  if (!header) return;

  function create(tag, text, className) {
    const node = document.createElement(tag);
    if (text) node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  function anchor(label, href, cls) {
    const a = create('a', label, cls);
    a.href = href;
    return a;
  }
  const topBar = header.querySelector('.market-top');
  const navBar = header.querySelector('.market-nav');
  const cart = topBar.querySelector('a[href="/cart.html"]');
  if (cart) {
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('viewBox','0 0 32 28');
    svg.setAttribute('aria-hidden','true');
    const path = document.createElementNS(svg.namespaceURI, 'path');
    path.setAttribute('d','M1 3h5l4 16h16l4-12H8M13 24a1 1 0 1 1-2 0 1 1 0 1 1 2 0M26 24a1 1 0 1 1-2 0 1 1 0 1 1 2 0');
    path.setAttribute('stroke','currentColor');
    path.setAttribute('stroke-width','2.5');
    path.setAttribute('fill','none');
    svg.append(path);
    cart.prepend(svg);
    cart.classList.add('sty-basket');
  }
  if (['checkout','payment'].includes(page)) {
    topBar.querySelector('form').before(create('strong',page === 'checkout' ? 'Secure checkout' : 'Payment','sty-check-title'));
  } else {
    const orders = anchor('', '/account.html#orders', 'sty-orders');
    orders.append(create('small','Track your'),create('strong','Orders'));
    topBar.append(orders);
    if (cart) topBar.append(cart);
    const all = create('button','☰  All','sty-menu-open');
    all.type = 'button';
    all.setAttribute('aria-haspopup','dialog');
    const menu = create('dialog','','sty-menu');
    menu.setAttribute('aria-label','All departments');
    const close = create('button','×');
    close.type = 'button';
    close.setAttribute('aria-label','Close menu');
    close.onclick = () => menu.close();
    const heading = create('div','Shop by department');
    heading.append(close);
    menu.append(heading);
    const categories = document.querySelectorAll('.sty-market-links a');
    if (categories.length) {
      for (const a of categories) menu.append(anchor(a.textContent, a.href));
    } else {
      menu.append(anchor('All products','/shop.html'),anchor('Wishlist','/shop.html?saved=1'));
    }
    menu.append(create('h3','Design services'),anchor('Single room · ₹499','/#design'),
      anchor('Whole home · ₹1,999','/#whole-home'),anchor('Request a product','/#product-request'),
      create('h3','Your account'),anchor('Your orders','/account.html#orders'),
      anchor('Your addresses','/account.html#addresses'),anchor('Customer service','/help.html'));
    menu.addEventListener('click', event => {
      if (event.target.closest('a') || event.clientX > menu.getBoundingClientRect().right) menu.close();
    });
    document.body.append(menu);
    all.onclick = () => menu.showModal();
    navBar.prepend(all);
    navBar.append(anchor('Whole Home','/#whole-home'),anchor('Under ₹2,000','/shop.html?budget=under2000'),
      anchor('Request a Product','/#product-request'),anchor('Customer Service','/help.html'));
  }
  if (page === 'index') {
    const hero = document.querySelector('#styvoa-classy-hero');
    const departments = document.querySelector('#sty-departments');
    if (hero && departments) hero.after(departments);
  }
  function addScrollControls(rail, heading) {
    const controls = create('div','','sty-scroll-controls');
    for (const [dir, label, icon] of [[-1,'Previous','‹'],[1,'Next','›']]) {
      const b = create('button', icon);
      b.type = 'button';
      b.setAttribute('aria-label', label + ' ' + heading.textContent);
      b.onclick = () => rail.scrollBy({left:dir * rail.clientWidth * .85,behavior:'smooth'});
      controls.append(b);
    }
    heading.after(controls);
    const sync = () => {
      controls.hidden = rail.scrollWidth <= rail.clientWidth + 1;
      controls.firstChild.disabled = rail.scrollLeft < 1;
      controls.lastChild.disabled = rail.scrollLeft + rail.clientWidth >= rail.scrollWidth - 1;
    };
    rail.addEventListener('scroll',sync,{passive:true});
    if (window.ResizeObserver) new ResizeObserver(sync).observe(rail);
    sync();
  }
  const grid = document.querySelector('#sty-departments .dept-grid');
  if (grid) addScrollControls(grid, grid.parentElement.querySelector('h2'));

  const search = header.querySelector('input[name="q"]');
  const params = new URLSearchParams(location.search);
  if (search) {
    const department = params.get('department');
    const scope = search.form?.elements.scope;
    if (scope) {
      for (const link of document.querySelectorAll('.sty-market-links a')) {
        const value = new URL(link.href).searchParams.get('department');
        if (value) scope.add(new Option(link.textContent, value, false, value === department));
      }
    }
    search.value = params.get('q') || search.value;
    search.form?.addEventListener('submit', event => {
      event.preventDefault();
      event.stopImmediatePropagation();
      const query = search.value.trim();
      const scope = search.form.elements.scope?.value;
      if (scope === 'design' || (scope !== 'shop' && /^(room design|design a room|interior design|whole home design)$/i.test(query))) {
        location.assign(/whole/i.test(query) ? '/#whole-home' : '/#design');
        return;
      }
      const destination = new URL('/shop.html', location.origin);
      if (scope && !['all','shop','design'].includes(scope)) destination.searchParams.set('department',scope);
      if (query) destination.searchParams.set('q', query);
      location.assign(destination);
    }, { capture: true });
    search.addEventListener('focus', async () => {
      try {
        const response = await fetch('/sty-marketplace-search-v2.json');
        if (!response.ok) return;
        const names = await response.json();
        const list = create('datalist');
        list.id = 'sty-shopping-suggestions';
        list.append(...names.map(name => {
          const option = create('option');
          option.value = name;
          return option;
        }));
        search.after(list);
        search.setAttribute('list', list.id);
      } catch {
        // The normal search form is available with or without suggestions.
      }
    }, { once: true });
  }

  if (['index', 'shop', 'product', 'cart'].includes(page)) {
    const key = 'styvoa.cart.delivery-pin';
    const dial = create('dialog', '', 'sty-market-delivery');
    dial.setAttribute('aria-labelledby', 'sty-market-delivery-title');
    const title = create('h2', 'Delivery PIN code');
    title.id = 'sty-market-delivery-title';
    const note = create('p', 'Save a PIN for this visit. Delivery availability and charges are verified before payment.');
    const form = create('form');
    const label = create('label', 'Indian PIN code');
    const field = create('input');
    field.type = 'text';
    field.inputMode = 'numeric';
    field.pattern = '[1-9][0-9]{5}';
    field.maxLength = 6;
    field.required = true;
    label.append(field);
    const save = create('button', 'Save PIN');
    save.type = 'submit';
    const cancel = create('button', 'Cancel');
    cancel.type = 'button';
    cancel.addEventListener('click', () => dial.close());
    form.append(label, save, cancel);
    dial.append(title, note, form);

    const trigger = create('button', 'Set delivery PIN', 'sty-market-pin');
    trigger.type = 'button';
    topBar.querySelector('form').before(trigger);
    document.body.append(dial);

    function savedPin() {
      try { return sessionStorage.getItem(key) || ''; } catch { return ''; }
    }

    function updatePin() {
      const pin = savedPin();
      trigger.textContent = pin ? `Delivery PIN ${pin}` : 'Set delivery PIN';
    }

    trigger.addEventListener('click', () => {
      field.value = savedPin();
      dial.showModal();
    });
    form.addEventListener('submit', event => {
      event.preventDefault();
      try {
        sessionStorage.setItem(key, field.value);
      } catch {
        note.textContent = 'This browser could not save the PIN. Enter it in your cart or at checkout.';
        return;
      }
      updatePin();
      dial.close();
      const cartPin = page === 'cart' && document.querySelector('#app input[aria-label="Delivery PIN code"]');
      if (cartPin) {
        cartPin.value = field.value;
        cartPin.dispatchEvent(new Event('input', { bubbles: true }));
      }
      if (page === 'product') location.reload();
    });
    window.addEventListener('pageshow', updatePin);
    updatePin();
  }

  if (page === 'product') {
    const app = document.getElementById('app');
    if (!app) return;
    const shortcut = create('button', 'View purchase options', 'sty-market-purchase');
    shortcut.type = 'button';
    shortcut.hidden = true;
    const target = () => app.querySelector('.purchase-panel');
    shortcut.addEventListener('click', () => {
      const panel = target();
      if (!panel) return;
      panel.scrollIntoView({ block: 'center' });
      panel.querySelector('button:not(:disabled), a[href]')?.focus({ preventScroll: true });
    });
    document.body.append(shortcut);
    let currentPanel;
    const visibility = new IntersectionObserver(([entry]) => {
      if (entry.target === currentPanel) shortcut.hidden = entry.isIntersecting;
    }, { threshold: 0.15 });
    function addRelatedProducts(layout, category) {
      const snapshot = document.getElementById('sty-final-catalog') || document.getElementById('sty-v3-data');
      const currentId = params.get('id');
      let catalog;
      try { catalog = JSON.parse(snapshot?.textContent || '[]'); } catch { return; }
      if (!Array.isArray(catalog) || !category) return;
      const matches = catalog.filter(row => {
        if (!row || row.id === currentId || typeof row.name !== 'string' ||
            typeof row.id !== 'string' || !/^[a-zA-Z0-9_-]{1,150}$/.test(row.id)) return false;
        const terms = String(row.search || '').toLowerCase();
        const name = row.name.toLowerCase();
        const department = terms.startsWith(name) ? terms.slice(name.length).trim() : '';
        return department === category || department.startsWith(category + ' ');
      }).slice(0, 8);
      if (!matches.length) return;

      const related = create('section', '', 'sty-related-products');
      const title = create('h2', 'Related products');
      title.id = 'sty-related-heading';
      related.setAttribute('aria-labelledby', title.id);
      const rail = create('ul', '', 'sty-related-rail');
      for (const product of matches) {
        const item = create('li');
        const link = create('a');
        link.href = '/product.html?' + new URLSearchParams({ id: product.id });
        if (/^\/catalog-thumbs\/[a-zA-Z0-9_.-]+$/.test(product.image || '')) {
          const photo = create('img');
          photo.src = product.image;
          photo.alt = '';
          photo.loading = 'lazy';
          photo.decoding = 'async';
          link.append(photo);
        }
        link.append(create('span', product.name));
        item.append(link);
        rail.append(item);
      }
      related.append(title, rail);
      layout.after(related);
      addScrollControls(rail,title);
    }

    function watchPanel() {
      const panel = target();
      if (panel === currentPanel) return;
      visibility.disconnect();
      currentPanel = panel;
      shortcut.hidden = true;
      if (!panel) return;
      const layout = panel.closest('.detail');
      const info = panel.parentElement;
      const gallery = layout?.querySelector(':scope > section:first-child');
      if (gallery && gallery !== info && info.parentElement === layout) {
        const buying = create('aside', '', 'sty-product-buying');
        buying.setAttribute('aria-label', 'Purchase and delivery');
        const price = info.querySelector(':scope > .price');
        if (price?.textContent.trim()) {
          buying.append(create('p', price.textContent.trim(), 'sty-product-buying-price'));
        }
        const pin = document.querySelector('.sty-market-pin');
        if (pin) {
          const button = create('button', 'Check delivery PIN', 'sty-product-pin');
          button.type = 'button';
          button.addEventListener('click', () => pin.click());
          buying.append(button);
        }
        const specifications = create('section', '', 'sty-product-specifications');
        specifications.setAttribute('aria-label', 'Additional product details');
        while (panel.nextElementSibling) specifications.append(panel.nextElementSibling);
        const category = info.querySelector(':scope > p.muted')?.textContent.trim().toLowerCase();
        buying.append(panel);
        const summary = create('div', '', 'sty-product-summary');
        while (info.firstChild) summary.append(info.firstChild);
        info.append(summary);
        if (specifications.childElementCount) info.append(specifications);
        gallery.classList.add('sty-product-gallery');
        info.classList.add('sty-product-details');
        layout.classList.add('sty-product-layout');
        layout.append(buying);
        const crumbs = create('nav','','sty-crumbs');
        crumbs.setAttribute('aria-label','Breadcrumb');
        crumbs.append(anchor('Home','/'), ' › ', anchor('Shop','/shop.html'));
        const dept = [...document.querySelectorAll('.sty-market-links a')].find(a =>
          new URL(a.href).searchParams.get('department') === category);
        if (dept) crumbs.append(' › ',anchor(dept.textContent,dept.href));
        layout.before(crumbs);
        addRelatedProducts(layout, category);
      }
      visibility.observe(panel);
    }
    new MutationObserver(watchPanel).observe(app, { childList: true, subtree: true });
    watchPanel();
  }
})();
