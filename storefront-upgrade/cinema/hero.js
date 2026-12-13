(() => {
  const byId = id => document.getElementById(id);
  const film = byId('room-film');
  const toggle = byId('film-toggle');
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  const mobile = matchMedia('(max-width: 700px)');
  const variant = mobile.matches ? 'mobile' : 'wide';
  film.poster = '/room-' + variant + '-v44.webp';
  const compare = byId('compare44');
  const views = byId('styvoa-classy-hero');
  const inner = views.querySelector('.studio-toggle');
  compare.onclick = () => {
    const open = views.hidden;
    views.hidden = !open;
    compare.setAttribute('aria-expanded', String(open));
    compare.textContent = open ? 'Close room views' : 'Compare room views';
    if (open && inner.getAttribute('aria-expanded') !== 'true') inner.click();
  };
  byId('room-chat').onclick = () => byId('sty-source-whatsapp').click();
  const sync = () => toggle.setAttribute('aria-label', film.paused ? 'Play video' : 'Pause video');
  film.onplay = sync;
  film.onpause = sync;
  film.onplaying = () => film.classList.add('started');
  film.onerror = () => {
    film.classList.remove('started');
    toggle.hidden = true;
  };
  function start() {
    if (!film.hasAttribute('src')) film.src = '/room-' + variant + '-v44.mp4';
    film.play().catch(sync);
  }
  toggle.hidden = false;
  let allowed = !motion.matches && !navigator.connection?.saveData;
  toggle.onclick = () => {
    allowed = film.paused;
    if (allowed) start();
    else film.pause();
  };
  motion.addEventListener?.('change', e => {
    if (e.matches) { allowed = false; film.pause(); }
  });
  function update() {
    if (!allowed || !inView || document.hidden) film.pause();
    else start();
  }
  let inView = true;
  document.addEventListener('visibilitychange', update);
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(([entry]) => {
      inView = entry.isIntersecting;
      update();
    }).observe(film);
  } else update();
})();
