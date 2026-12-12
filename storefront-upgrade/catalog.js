(() => {
  'use strict';

  const app = document.getElementById('app');
  if (!app || document.body.dataset.styStorefront !== 'shop') return;

  const pageSize = 24;
  let limit = pageSize;
  let framePending = false;
  let resultsGrid;
  let searchInput;
  const originalOrder = new WeakMap();
  let nextPosition = 0;
  const state = new URLSearchParams(location.search);

  function element(tag, content) {
    const node = document.createElement(tag);
    if (content) node.textContent = content;
    return node;
  }

  const filters = element('div');
  filters.className = 'sty-catalog-tools';
  filters.setAttribute('role', 'group');
  filters.setAttribute('aria-label', 'Filter and sort products');

  function filter(labelText, name, options) {
    const label = element('label', labelText);
    const control = element('select');
    for (const [value, text] of options) {
      const option = element('option', text);
      option.value = value;
      control.append(option);
    }
    const selected = state.get(name);
    if (options.some(([value]) => value === selected)) control.value = selected;
    label.append(control);
    filters.append(label);
    control.addEventListener('change', () => {
      const url = new URL(location.href);
      if (control.selectedIndex) url.searchParams.set(name, control.value);
      else url.searchParams.delete(name);
      history.replaceState(history.state, '', url);
      limit = pageSize;
      schedule();
    });
    return control;
  }

  filters.append(element('strong', 'Filters'));
  const sort = filter('Sort by', 'sort', [
    ['featured', 'Featured'], ['low', 'Price: low to high'], ['high', 'Price: high to low'],
  ]);
  const budget = filter('Price range', 'budget', [
    ['all', 'All prices'], ['under2000', 'Under ₹2,000'],
    ['mid', '₹2,000 to ₹5,000'], ['over5000', 'Above ₹5,000'],
  ]);
  const availability = filter('Availability', 'availability', [
    ['all', 'All products'], ['ready', 'In stock'],
  ]);

  const reset = element('a', 'Clear filters');
  const resetUrl = new URL(location.href);
  for (const key of ['budget', 'sort', 'availability']) resetUrl.searchParams.delete(key);
  reset.href = resetUrl.href;
  filters.append(reset);

  const status = element('p');
  status.setAttribute('role', 'status');
  const more = element('button', 'Show more products');
  more.type = 'button';
  more.className = 'sty-market-more';
  more.addEventListener('click', () => {
    const next = resultsGrid?.querySelector('.sty-market-beyond-page');
    limit += pageSize;
    update();
    if (next?.isConnected && !next.classList.contains('sty-market-beyond-page')) next.focus();
  });

  function priceOf(card) {
    const match = card.querySelector('.price')?.textContent.match(/₹\s*([\d,]+(?:\.\d+)?)/);
    return match ? Number(match[1].replaceAll(',', '')) : null;
  }

  function update() {
    framePending = false;
    const grid = app.querySelector('#instant-catalog > .grid, :scope > .grid');
    resultsGrid = grid;
    if (!grid) return;
    if (filters.parentElement !== grid.parentElement) grid.before(filters, status);
    if (more.previousElementSibling !== grid) grid.after(more);

    if (!searchInput?.isConnected) {
      searchInput = grid.parentElement.querySelector('input[type="search"]');
      if (searchInput && state.has('q')) searchInput.value = state.get('q');
    }
    const words = text => text.normalize('NFD').replace(/\p{M}/gu,'').toLowerCase().match(/[\p{L}\p{N}]+/gu) || [];
    const terms = words(searchInput?.value || '');
    const cards = [...grid.children].filter(card => card.matches('a.card'));
    const ordered = cards.map(card => {
      if (!originalOrder.has(card)) originalOrder.set(card, nextPosition++);
      return { card, price: priceOf(card), position: originalOrder.get(card) };
    });
    ordered.sort((a, b) => {
      const position = a.position - b.position;
      if (sort.value === 'featured') return position;
      if (a.price === null || b.price === null) {
        return Number(a.price === null) - Number(b.price === null) || position;
      }
      return (sort.value === 'low' ? a.price - b.price : b.price - a.price) || position;
    });
    if (ordered.some(({ card }, index) => card !== cards[index])) {
      grid.append(...ordered.map(({ card }) => card));
    }

    let matches = 0;
    let stockPending = false;
    for (const { card, price } of ordered) {
      const priceMatches = budget.value === 'all'
        || (price !== null && {
          under2000: price < 2000,
          mid: price >= 2000 && price <= 5000,
          over5000: price > 5000,
        }[budget.value]);
      const stock = card.querySelector('.sty-stock, .stock-label, .stock-status')?.textContent.trim() || '';
      const inStock = /\bin stock\b|^\d+\s+(?:left|available)\b/i.test(stock) && !/out of stock/i.test(stock);
      const searchText = (card.dataset.search || card.querySelector('h2,h3')?.textContent || '').toLowerCase();
      const tokens = words(searchText);
      const queryMatches = terms.every(term => tokens.some(word => word.startsWith(term)));
      const accepted = queryMatches && priceMatches && (availability.value === 'all' || inStock);
      const externallyHidden = card.hidden || card.style.display === 'none'
        || card.classList.contains('sty-shop-price-hidden');
      if (!externallyHidden && queryMatches && priceMatches && !inStock && !/out of stock/i.test(stock)) {
        stockPending = true;
      }
      const visible = accepted && !externallyHidden;
      if (visible) matches++;
      card.classList.toggle('sty-market-excluded', !accepted);
      card.classList.toggle('sty-market-beyond-page', visible && matches > limit);
    }

    const message = matches ? `Showing ${Math.min(matches, limit)} of ${matches} products on this page`
      : availability.value === 'ready' && stockPending
        ? 'Stock is pending verification. Choose All products to browse the catalog.'
        : cards.length ? 'No products match these filters.' : '';
    if (status.textContent !== message) status.textContent = message;
    more.hidden = matches <= limit;
  }

  function schedule() {
    if (framePending) return;
    framePending = true;
    requestAnimationFrame(update);
  }

  const categories = document.querySelector('.sty-market-links');
  for (const link of categories?.querySelectorAll('a') || []) {
    const target = new URL(link.href);
    if (target.searchParams.get('department') === state.get('department')
      && target.searchParams.get('saved') === state.get('saved')) {
      link.setAttribute('aria-current', 'page');
    }
  }

  app.addEventListener('input', event => {
    if (event.target.matches('input[type="search"]')) {
      limit = pageSize;
      schedule();
    }
  });
  new MutationObserver(schedule).observe(app, {
    childList: true, subtree: true, characterData: true,
    attributes: true, attributeFilter: ['hidden', 'style'],
  });
  update();
})();
