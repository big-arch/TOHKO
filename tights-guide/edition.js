/* The initial cover and all catalogue links work without an animation or a network call. */
(() => {
  'use strict';
  const two = value => String(value).padStart(2, '0');
  const cover = document.querySelector('.issue-cover');
  const book = document.querySelector('.looks-book');
  if (book) initBook(book);
  const studio = document.querySelector('.shoot');
  if (studio) initStudio(studio);
  if (cover) initCover(cover);

  function swipe(region, move) {
    let start;
    region.addEventListener('touchstart', event => {
      start = event.touches.length === 1 ? event.touches[0] : null;
    }, {passive: true});
    region.addEventListener('touchcancel', () => { start = null; });
    region.addEventListener('touchend', event => {
      if (!start) return;
      const end = event.changedTouches[0];
      const dx = end.clientX - start.clientX, dy = end.clientY - start.clientY;
      if (Math.abs(dx) > Math.max(48, Math.abs(dy) * 1.7)) move(dx < 0 ? 1 : -1);
      start = null;
    }, {passive: true});
  }

  function arrowKeys(event, move) {
    if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return;
    event.preventDefault();
    move(event.key === 'ArrowLeft' ? -1 : 1);
  }

  function switcher(group, activate) {
    const buttons = [...group.querySelectorAll('button')];
    group.hidden = false;
    buttons.forEach((tab, i) => {
      tab.addEventListener('click', () => {
        if (tab.getAttribute('aria-pressed') === 'true') return;
        for (const button of buttons) button.setAttribute('aria-pressed', String(button === tab));
        activate(tab);
      });
      tab.addEventListener('keydown', event => arrowKeys(event, step => {
        const next = buttons[(i + buttons.length + step) % buttons.length];
        next.focus({preventScroll: true});
        next.click();
      }));
    });
  }

  // Pages can run late. Select only pre-rendered, already published stories on entry.
  // Never switch a visitor's active slide in the background.
  function chooseEdition(root) {
    const source = root.querySelector('#cover-editions');
    const shelf = document.getElementById('issue-featured');
    if (!source || !shelf) return;
    let editions;
    try {
      editions = JSON.parse(source.textContent);
    } catch { return; }
    if (!Array.isArray(editions)) return;
    const now = Date.now();
    const next = editions.find(issue => issue.start > now);
    if (next) root.dataset.nextCover = String(next.start);
    const current = editions.filter(issue => issue.start <= now).pop();
    if (!current) return;
    // Both templates come from the local HTML build. The network poll only supplies a version.
    const slides = document.createElement('template');
    const cards = document.createElement('template');
    slides.innerHTML = current.spreads;
    cards.innerHTML = current.tiles;
    if (!slides.content.querySelector('.issue-spread h1') || !cards.content.querySelector('a')) return;
    root.querySelectorAll('.issue-spread[data-cover]').forEach(item => item.remove());
    root.prepend(slides.content);
    shelf.replaceChildren(cards.content);
    root.dataset.shownRevision = current.revision;
  }

  function initCover(root) {
    chooseEdition(root);
    const spreads = [...root.querySelectorAll('.issue-spread')];
    const controls = root.querySelector('.issue-turn');
    const viewer = root.querySelector('.cover-viewer');
    root.style.setProperty('--cover-count', String(spreads.length));
    controls.querySelector('.issue-count').lastChild.textContent = two(spreads.length);
    if (viewer?.showModal) {
      const figure = viewer.querySelector('figure');
      const caption = figure.querySelector('figcaption');
      root.querySelectorAll('.cover-zoom').forEach(button => {
        button.hidden = false;
        button.addEventListener('click', () => {
          const frame = button.closest('figure');
          const source = frame.querySelector('img');
          const photo = new Image();
          photo.alt = source.alt;
          photo.src = source.src;
          figure.querySelector('img')?.remove();
          figure.prepend(photo);
          const credit = frame.querySelector('figcaption a');
          caption.replaceChildren(source.alt);
          if (credit) caption.append(' · ', credit.cloneNode(true));
          viewer.showModal();
        });
      });
      viewer.addEventListener('click', event => {
        if (event.target === viewer) viewer.close();
      });
    }
    let current = 0;
    function turn(step) {
      if (viewer?.open) return;
      const previous = spreads[current];
      current = (current + step + spreads.length) % spreads.length;
      const incoming = spreads[current];
      if (previous.contains(document.activeElement)) controls.querySelector('[data-dir="1"]').focus({preventScroll:true});
      previous.hidden = true;
      incoming.hidden = false;
      root.classList.add('has-turned');
      root.dataset.page = String(current);
      root.toggleAttribute('data-ink', incoming.classList.contains('issue-ink'));
      root.style.setProperty('--page-offset', (current * 100) + '%');
      root.style.setProperty('--direction', String(step));
      controls.querySelector('.issue-count span').textContent = two(current + 1);
      controls.querySelector('[role="status"]').textContent = 'Обложка ' + (current + 1) + ' из ' + spreads.length + '. ' +
        incoming.querySelector('h1,h2').innerText.replace(/\n/g, ' ');
    }
    controls.hidden = spreads.length < 2;
    controls.addEventListener('click', event => {
      const button = event.target.closest('[data-dir]');
      if (button) turn(Number(button.dataset.dir));
    });
    root.addEventListener('keydown', event => arrowKeys(event, turn));
    swipe(root, turn);
    for (const group of document.querySelectorAll('.issue-switch,.issue-den')) {
      switcher(group, tab => {
        for (const button of group.querySelectorAll('button')) {
          for (const id of button.getAttribute('aria-controls').split(' ')) {
            document.getElementById(id).hidden = button !== tab;
          }
        }
      });
    }
  }

  function initStudio(root) {
    const tabs = root.querySelector('.issue-switch');
    const buttons = [...tabs.querySelectorAll('button')];
    const frame = button => document.getElementById(button.getAttribute('aria-controls'));
    const select = selected => {
      for (const button of buttons) frame(button).hidden = button !== selected;
    };
    select(buttons[0]);
    switcher(tabs, select);
    const dialog = root.querySelector('dialog');
    if (dialog?.showModal) {
      for (const link of root.querySelectorAll('[data-zoom-shoot]')) {
        link.addEventListener('click', event => {
          if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
          event.preventDefault();
          const image = dialog.querySelector('img');
          image.alt = link.querySelector('img').alt;
          image.src = link.href;
          dialog.showModal();
        });
      }
      dialog.addEventListener('click', event => {
        if (event.target === dialog) dialog.close();
      });
    }
  }

  function initBook(root) {
    const groups = root.querySelector('.issue-switch');
    const links = [...root.querySelectorAll('[data-look]')];
    const controls = root.querySelector('.look-turn');
    const status = root.querySelector('[role="status"]');
    const panel = link => document.getElementById(link.getAttribute('aria-controls'));
    const storeKey = 'tonko-photo-shelf-v1';
    const saved = () => {
      const raw = JSON.parse(localStorage.getItem(storeKey) || '[]');
      if (!Array.isArray(raw)) throw Error('Invalid photo list');
      return new Set(raw.filter(key => typeof key === 'string'));
    };
    const mark = (button, on) => {
      button.setAttribute('aria-pressed', String(on));
      button.querySelector('span').textContent = on ? 'Фото сохранено' : 'Сохранить фото';
    };
    function syncSaved() {
      let photos;
      try { photos = saved(); } catch { return; }
      for (const button of root.querySelectorAll('[data-save-look-photo]')) mark(button, photos.has(button.dataset.saveLookPhoto));
    }
    for (const button of root.querySelectorAll('[data-save-look-photo]')) {
      button.hidden = false;
      button.addEventListener('click', () => {
        try {
          const key = button.dataset.saveLookPhoto, photos = saved();
          photos.has(key) ? photos.delete(key) : photos.add(key);
          localStorage.setItem(storeKey, JSON.stringify([...photos]));
          mark(button, photos.has(key));
          status.textContent = photos.has(key) ? 'Фото добавлено в подборку в галерее.' : 'Фото удалено из подборки.';
        } catch {
          button.querySelector('span').textContent = 'Сохранение недоступно';
          status.textContent = 'Браузер заблокировал сохранение. Скопируйте адрес страницы, чтобы вернуться к образу.';
        }
      });
    }
    syncSaved();
    window.addEventListener('storage', syncSaved);
    window.addEventListener('pageshow', syncSaved);

    let selected, visible, group;
    function choose(filter, slug, updateUrl = true) {
      visible = links.filter(a => filter === 'all' || a.dataset.group === filter);
      if (!visible.length) { filter = 'all'; visible = links; }
      group = filter;
      selected = visible.find(link => link.dataset.look === slug) || visible[0];
      for (const button of groups.querySelectorAll('button')) {
        button.setAttribute('aria-pressed', String(button.dataset.collection === group));
      }
      for (const link of links) {
        const active = selected === link;
        link.hidden = !visible.includes(link);
        link.href = 'style.html?' + new URLSearchParams({group, look:link.dataset.look});
        active ? link.setAttribute('aria-current','true') : link.removeAttribute('aria-current');
        const item = panel(link);
        item.hidden = !active;
        if (!active) item.querySelector('details').open = false;
      }
      const index = visible.indexOf(selected);
      root.querySelector('.look-others').hidden = controls.hidden = visible.length < 2;
      controls.querySelector('span').textContent = two(index + 1) + ' / ' + two(visible.length);
      status.textContent = (index + 1) + ' из ' + visible.length + '. ' + panel(selected).querySelector('h2').textContent;
      if (updateUrl) history.replaceState(null, '', selected.href);
    }
    function restore() {
      const params = new URLSearchParams(location.search);
      choose(params.get('group') || 'all', params.get('look'), false);
    }
    function move(delta) {
      const target = visible[(visible.indexOf(selected) + visible.length + delta) % visible.length];
      if (panel(selected).contains(document.activeElement)) controls.querySelector('[data-look-step="1"]').focus({preventScroll:true});
      choose(group, target.dataset.look);
    }
    restore();
    window.addEventListener('popstate', restore);
    switcher(groups, button => choose(button.dataset.collection));
    for (const link of links) {
      link.addEventListener('click', event => {
        if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        choose(group, link.dataset.look);
        const heading = panel(link).querySelector('h2');
        heading.tabIndex = -1;
        heading.focus({preventScroll:true});
        root.scrollIntoView({block:'start', behavior:'instant'});
      });
      swipe(panel(link).querySelector('.look-picture'), delta => { if (visible.length > 1) move(delta); });
    }
    controls.addEventListener('click', event => {
      const button = event.target.closest('[data-look-step]');
      if (button) move(Number(button.dataset.lookStep));
    });
    root.querySelector('.looks-stage').addEventListener('keydown', event => {
      if (visible.length > 1) arrowKeys(event, move);
    });
  }
})();
