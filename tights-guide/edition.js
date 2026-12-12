/* Three editorial covers. All links work independently of the carousel. */
(() => {
  'use strict';
  const cover = document.querySelector('.issue-cover');
  if (!cover) return;
  // Keep the feed timestamp with its own filter, apart from the article list's timestamp.
  const feedTitle = document.querySelector('#fashion-news .live-ready-title');
  const feedTime = document.getElementById('news-status');
  if (feedTitle && feedTime) feedTitle.after(feedTime);

  const spreads = [...cover.querySelectorAll('.issue-spread')];
  const controls = cover.querySelector('.issue-turn');
  const count = controls.querySelector('.issue-count span');
  const status = controls.querySelector('[role="status"]');
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
  const two = value => String(value).padStart(2, '0');
  let current = 0;
  const turn = delta => {
    const next = (current + delta + spreads.length) % spreads.length;
    const previous = spreads[current];
    const incoming = spreads[next];
    cover.classList.add('has-turned');
    const restoreFocus = previous.contains(document.activeElement);
    previous.hidden = true;
    incoming.hidden = false;
    if (restoreFocus) controls.querySelector('[data-dir="1"]').focus({preventScroll:true});
    current = next;
    cover.dataset.page = String(current);
    cover.style.setProperty('--direction', String(delta));
    count.textContent = two(current + 1);
    status.textContent = 'Обложка ' + (current + 1) + ' из ' + spreads.length + '. ' +
      incoming.querySelector('h1,h2').innerText.replace(/\n/g,' ');
  };
  controls.hidden = false;
  controls.addEventListener('click', event => {
    const button = event.target.closest('[data-dir]');
    if (button) turn(Number(button.dataset.dir));
  });
  cover.addEventListener('keydown', event => {
    if (event.altKey || event.ctrlKey || event.metaKey) return;
    if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
      event.preventDefault();
      turn(event.key === 'ArrowLeft' ? -1 : 1);
    }
  });
  let touch;
  cover.addEventListener('touchstart', event => {
    touch = event.touches.length === 1 ? event.touches[0] : null;
  }, {passive:true});
  cover.addEventListener('touchcancel', () => { touch = null; });
  cover.addEventListener('touchend', event => {
    if (!touch) return;
    const end = event.changedTouches[0];
    const dx = end.clientX - touch.clientX, dy = end.clientY - touch.clientY;
    if (Math.abs(dx) > Math.max(48, Math.abs(dy) * 1.7)) turn(dx < 0 ? 1 : -1);
    touch = null;
  }, {passive:true});

  const shelf = document.querySelector('.issue-switch');
  const tabs = [...shelf.querySelectorAll('button')];
  shelf.hidden = false;
  tabs.forEach((tab, index) => tab.addEventListener('click', () => {
    if (tab.getAttribute('aria-pressed') === 'true') return;
    shelf.style.setProperty('--slot', index);
    tabs.forEach(button => {
      const selected = button === tab;
      button.setAttribute('aria-pressed', String(selected));
      document.getElementById(button.getAttribute('aria-controls')).hidden = !selected;
    });
  }));
  // A short nudge of the arrow identifies the destination without delaying the tiles.
  document.querySelectorAll('.issue-tiles a').forEach(tile => {
    tile.addEventListener('pointermove', event => {
      if (reduced.matches || event.pointerType !== 'mouse') return;
      const box = tile.getBoundingClientRect();
      tile.style.setProperty('--dx', ((event.clientX - box.left) / box.width - .5) * 16 + 'px');
      tile.style.setProperty('--dy', ((event.clientY - box.top) / box.height - .5) * 16 + 'px');
    });
    tile.addEventListener('pointerleave', () => {
      tile.style.removeProperty('--dx');
      tile.style.removeProperty('--dy');
    });
  });
})();
