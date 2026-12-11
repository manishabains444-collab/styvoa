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

  const search = header.querySelector('input[name="q"]');
  const params = new URLSearchParams(location.search);
  if (search) {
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
    const nav = document.querySelector('.sty-market-links') || header.querySelector('.market-nav');
    nav?.prepend(trigger);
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
        addRelatedProducts(layout, category);
      }
      visibility.observe(panel);
    }
    new MutationObserver(watchPanel).observe(app, { childList: true, subtree: true });
    watchPanel();
  }
})();
