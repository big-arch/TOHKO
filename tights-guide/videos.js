/* One on-demand player; all catalogue entries and external links also work without JS. */
(() => {
  'use strict';
  const library = document.getElementById('video-library');
  if (!library) return;
  const videos = window.TONKO_VIDEOS || [];
  if (!videos.length) return;
  const $ = id => document.getElementById(id);
  const sound = window.TonkoVideoSound?.mount($('video-screen'), start => {
    selectVideo(current, true, true, {manual:true, requestSound:true, start});
  });
  const key = 'tonko-video-shelf-v1';
  const memory=window.TonkoVideoMemory;
  let progressTimer=0;
  // A play click is the complete setup. Platform help appears only on failure.
  const youtubeHelp=document.createElement('p');
  youtubeHelp.id='video-youtube-help';youtubeHelp.className='video-error-help';youtubeHelp.hidden=true;
  youtubeHelp.textContent='Если YouTube запрашивает вход или проверку, попробуйте другой ролик. Решение о доступе принимает YouTube.';
  $('video-playback-status').after(youtubeHelp);
  const ids = new Set(videos.map(v => v.id));
  const languages = { ru: 'На русском', en: 'На английском', none: 'Без речи', original: 'Язык оригинала' };
  const buttons = [...document.querySelectorAll('[data-video-topic]')];
  const rails = [...document.querySelectorAll('[data-video-section]')];
  const notes = new Map([...document.querySelectorAll('[data-film-note]')].map(el => [el.dataset.filmNote, el]));
  const featured = [...document.querySelectorAll('[data-featured-channel]')];
  const onShelf = (v, name) => name === 'all' || (name === 'notes' ? notes.has(v.id) : v.shelves?.includes(name));
  const byId = new Map(videos.map(v=>[v.id,v]));
  const companion = new Map();
  for (const [review, article] of notes) {
    const talk = article.dataset.filmTalk;
    if (talk && byId.has(talk)) {
      companion.set(review, talk);
      companion.set(talk, review);
    }
  }
  const searchText = v => [v.title, v.originalTitle, v.description, v.author, v.authorUrl.split('/').pop(),
    channels.get(channelByVideo.get(v.id))?.dataset.channelName, notes.get(v.id)?.querySelector('.film-nameplate')?.textContent];
  const cards = [...document.querySelectorAll('[data-video-card]')];
  const channelByVideo = new Map(cards.map(card => [card.dataset.videoCard, card.dataset.videoChannel]));
  const cardByVideo = new Map(cards.map(card => [card.dataset.videoCard, card]));
  const channels = new Map([...$('video-channel').options].filter(option => option.value !== 'all').map(option => [option.value, option]));
  const newWindow = 7 * 24 * 60 * 60 * 1000;
  let newBadgeTimer = 0;

  function publicationTime(value) {
    // An undated or zone-less timestamp must never acquire the visitor's timezone.
    if (typeof value !== 'string' || !/^\d{4}-\d{2}-\d{2}(?:T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:\d{2}))?$/.test(value)) return null;
    const [year, month, day] = value.slice(0, 10).split('-').map(Number);
    const calendar = new Date(`${value.slice(0, 10)}T00:00:00Z`);
    if (year < 1 || calendar.getUTCFullYear() !== year || calendar.getUTCMonth() + 1 !== month || calendar.getUTCDate() !== day) return null;
    if (value.length > 10 && (Number(value.slice(11, 13)) > 23 || Number(value.slice(14, 16)) > 59 || Number(value.slice(17, 19)) > 59)) return null;
    const instant = Date.parse(value);
    return Number.isFinite(instant) ? instant : null;
  }
  const publications = new Map(videos.map(video => [video.id, publicationTime(video.publishedAt)]));
  const isNew = (v, now) => {
    const t = publications.get(v.id);
    return t != null && t <= now && now - t < newWindow;
  };
  const originalPosition = new Map(videos.map((video, index) => [video.id, index]));
  function orderedVideos(items = videos) {
    if ($('video-sort').value === 'selection')
      return [...items].sort((a, b) => a.menNylons.order - b.menNylons.order);
    const direction = $('video-sort').value === 'oldest' ? 1 : -1;
    return [...items].sort((a, b) => {
      const left = publications.get(a.id), right = publications.get(b.id);
      if (left === null || right === null) return left === right ? originalPosition.get(a.id) - originalPosition.get(b.id) : left === null ? 1 : -1;
      return direction * (left - right) || originalPosition.get(a.id) - originalPosition.get(b.id);
    });
  }

  function refreshNewBadges() {
    clearTimeout(newBadgeTimer);
    const now = Date.now();
    let nextChange = now + 24 * 60 * 60 * 1000;
    for (const badge of document.querySelectorAll('[data-video-new]')) {
      const instant = publications.get(badge.dataset.videoNew);
      badge.hidden = instant == null || now < instant || now - instant >= newWindow;
      if (instant != null) {
        if (instant > now) nextChange = Math.min(nextChange, instant);
        if (instant + newWindow > now) nextChange = Math.min(nextChange, instant + newWindow);
      }
    }
    if (!document.hidden) newBadgeTimer = setTimeout(() => { refreshNewBadges(); filter(false); }, Math.max(1, nextChange - now));
  }

  function showPublication(video) {
    const wrapper = $('video-current-publication');
    const confirmed = publications.get(video.id) !== null;
    const date = document.createElement(confirmed ? 'time' : 'span');
    date.className = 'video-published';
    const archive = video.archive ? 'Архив · ' : '';
    if (confirmed) {
      date.dateTime = video.publishedAt;
      date.textContent = `${archive}${archive ? 'опубликовано' : 'Опубликовано'} ${video.publishedAt.slice(0, 10).split('-').reverse().join('.')}`;
    } else date.textContent = `${archive}${archive ? 'дата' : 'Дата'} публикации не подтверждена`;
    const badge = document.createElement('span');
    badge.className = 'video-new'; badge.dataset.videoNew = video.id; badge.textContent = 'Новое';
    badge.title = 'Опубликовано за последние 7 дней'; badge.hidden = true;
    wrapper.replaceChildren(date, badge);
    refreshNewBadges();
  }
  const readSaved = () => {
    try {
      const raw = JSON.parse(localStorage.getItem(key) || '[]');
      return new Set(Array.isArray(raw) ? raw.filter(id => ids.has(id)) : []);
    } catch { return new Set(); }
  };
  const normal = text => text.toLocaleLowerCase('ru').replaceAll('ё', 'е');
  let saved = readSaved();
  let topic = 'all', savedOnly = false, current = orderedVideos()[0], shown = [...videos];
  let playing = false, player = null, playerSession = 0, playerTimer = 0;
  const params = new URLSearchParams(location.search);
  const collectionPanel = $('nylons-filters');
  const collection = params.get('section') === 'nylons' && !!collectionPanel;
  const collectionVideos = collection ? videos.filter(v => v.menNylons) : [];
  const languageChoices = [...document.querySelectorAll('[data-nylons-language]')];
  const chapterChoices = [...document.querySelectorAll('[data-nylons-chapter]')];
  let chapter = collection && chapterChoices.some(b => b.dataset.nylonsChapter === params.get('chapter'))
    ? params.get('chapter') : 'all';
  if (collection) {
    const intro = collectionPanel.closest('.video-intro');
    intro.classList.add('is-collection');
    intro.querySelector('.nylons-nav').hidden = false;
    intro.querySelector('.nylons-teaser').hidden = true;
    $('library-kicker').hidden = true;
    collectionPanel.hidden = false;
    document.title = collectionPanel.dataset.title + ' — ТОНКО';
    $('video-guide').href = 'men.html';
    $('video-guide').textContent = 'Мужской гардероб →';
    // Only offer languages, topics and authors represented in this edition.
    const authors = new Set(collectionVideos.map(v => channelByVideo.get(v.id)));
    for (const [id, option] of channels) {
      option.hidden = option.disabled = !authors.has(id);
      option.textContent = option.dataset.channelName;
    }
    $('video-channel').options[0].textContent = 'Все каналы · ' + authors.size;
    for (const option of $('video-language').options)
      option.disabled = option.hidden = !languageChoices.some(b => b.dataset.nylonsLanguage === option.value);
    for (const button of buttons)
      button.hidden = button.dataset.videoTopic !== 'all' && !collectionVideos.some(v => v.topics.includes(button.dataset.videoTopic));
    $('video-sort').prepend(new Option('Выбор редакции', 'selection'));
    $('video-sort').value = 'selection';
    $('video-search').placeholder = 'Например, Сони Панда или Threads';
  }
  let shelf = rails.some(b => b.dataset.videoSection === params.get('section')) ? params.get('section') : 'all';
  let freshOnly = !collection && params.get('fresh') === '1';
  if (buttons.some(b => !b.hidden && b.dataset.videoTopic === params.get('topic'))) topic = params.get('topic');
  savedOnly = params.get('saved') === '1';
  $('video-search').value = params.get('q') || '';
  for (const param of ['language', 'channel', 'sort']) {
    const select = $('video-' + param);
    if ([...select.options].some(o => !o.disabled && o.value === params.get(param))) select.value = params.get(param);
  }
  current = videos.find(v => v.id === params.get('video')) || orderedVideos(collection ? collectionVideos : videos)[0];

  function collectionResults(candidates, language) {
    const byChapter = v => chapter === 'all' || v.menNylons.chapter === chapter;
    const byLanguage = v => language === 'all' || v.language === language;
    const inChapter = candidates.filter(byChapter);
    const inLanguage = candidates.filter(byLanguage);
    const reflect = (button, active, count) => {
      button.setAttribute('aria-pressed', String(active));
      button.querySelector('span').textContent = count;
    };
    for (const button of languageChoices) {
      const value = button.dataset.nylonsLanguage;
      reflect(button, value === language, inChapter.filter(v => value === 'all' || v.language === value).length);
    }
    for (const button of chapterChoices) {
      const value = button.dataset.nylonsChapter;
      reflect(button, value === chapter, inLanguage.filter(v => value === 'all' || v.menNylons.chapter === value).length);
    }
    return inLanguage.filter(byChapter);
  }

  function updateURL() {
    const url = new URL(location.href);
    if (!playing && url.searchParams.get('video') !== current.id) url.searchParams.delete('video');
    const values = { section: shelf === 'all' ? '' : shelf, fresh: freshOnly ? '1' : '', topic: topic === 'all' ? '' : topic, saved: savedOnly ? '1' : '', q: $('video-search').value.trim(), language: $('video-language').value === 'all' ? '' : $('video-language').value };
    url.searchParams.delete('provider');
    values.channel = $('video-channel').value === 'all' ? '' : $('video-channel').value;
    const sort = $('video-sort').value;
    values.sort = sort === (collection ? 'selection' : 'newest') ? '' : sort;
    if (collection) {
      values.section = 'nylons';
      values.chapter = chapter === 'all' ? '' : chapter;
    }
    for (const [name, value] of Object.entries(values)) value ? url.searchParams.set(name, value) : url.searchParams.delete(name);
    history.replaceState(null, '', url);
  }

  function filter(update = true, startList = false) {
    const query = normal($('video-search').value.trim());
    const language = $('video-language').value;
    const channel = $('video-channel').value;
    const ordered = orderedVideos(collection ? collectionVideos : videos);
    // Move existing cards: their details, saved state and listeners stay intact.
    for (const [index, video] of ordered.entries()) {
      const card = cardByVideo.get(video.id);
      if (!card) continue;
      const position = $('video-grid').children[index];
      if (position !== card) $('video-grid').insertBefore(card, position || null);
      card.querySelector('.video-number').textContent = String(index + 1).padStart(2, '0');
    }
    const now = Date.now();
    const candidates = ordered.filter(v => (topic === 'all' || v.topics.includes(topic)) &&
      (!savedOnly || saved.has(v.id)) && (collection || language === 'all' || v.language === language) &&
      (channel === 'all' || channelByVideo.get(v.id) === channel) &&
      normal([...searchText(v), v.shelves?.includes('leggings') ? 'легинсы леггинсы лосины тайтсы' : '', v.shelves?.includes('tights') ? 'колготки' : '', v.shelves?.includes('cycling') ? 'велосипедки' : '', v.shelves?.includes('men') ? 'мужские' : ''].join(' ')).includes(query));
    const matches = collection ? collectionResults(candidates, language) : candidates;
    for (const button of rails) {
      const name = button.dataset.videoSection;
      button.setAttribute('aria-pressed', String(name === shelf));
      const count = matches.filter(v => onShelf(v, name) && (!freshOnly || isNew(v, now))).length;
      button.querySelector('span').textContent = count;
      button.hidden = !count && channel !== 'all' && name !== 'all' && name !== shelf;
    }
    const selected = matches.filter(v => onShelf(v, shelf));
    const latest = selected.filter(v => isNew(v, now));
    $('video-fresh').querySelector('span').textContent = latest.length;
    $('video-fresh').setAttribute('aria-pressed', String(freshOnly));
    shown = freshOnly ? latest : selected;
    if (collection && playing && !shown.includes(current)) poster();
    $('video-browse').textContent = shown.length ? 'К списку видео · ' + shown.length + ' ↓' : 'Нет совпадений · Изменить фильтры ↓';
    $('video-player').hidden = !playing && !shown.length;
    $('video-breakdown').hidden = $('video-player').hidden || !notes.has(current.id);
    for(const link of featured){
      if (link.dataset.featuredChannel === channel) link.setAttribute('aria-current','page');
      else link.removeAttribute('aria-current');
    }
    if (!playing && shown.length && (startList || !shown.includes(current))) selectVideo(shown[0]);
    const visible = new Set(shown.map(v => v.id));
    for (const card of cards) card.hidden = !visible.has(card.dataset.videoCard);
    shown.forEach((v, i) => { cardByVideo.get(v.id).querySelector('.video-number').textContent = String(i + 1).padStart(2, '0'); });
    for (const button of buttons) button.setAttribute('aria-pressed', String(button.dataset.videoTopic === topic));
    $('video-saved').setAttribute('aria-pressed', String(savedOnly));
    $('video-saved-count').textContent = saved.size;
    $('video-count').textContent = `Показано ${shown.length} из ${collection ? collectionVideos.length : videos.length} видео${savedOnly ? ' · Смотреть позже' : ''}`;
    const context = rails.find(b => b.dataset.videoSection === shelf)?.firstChild?.textContent.trim();
    const heading = [shelf === 'all' ? '' : context, freshOnly ? 'За 7 дней' : ''].filter(Boolean);
    const extra = ['video-channel','video-language','video-sort']
      .map($).filter(select => select.value !== 'all' && select.value !== (collection ? 'selection' : 'newest'))
      .map(select => select.selectedOptions[0]?.textContent);
    $('video-applied').textContent = extra.length ? ' · ' + extra.join(' / ') : '';
    $('video-clear').hidden = !(heading.length || extra.length || topic !== 'all' || chapter !== 'all' || savedOnly || query);
    $('video-empty').hidden = shown.length !== 0;
    $('video-empty-text').textContent = savedOnly && saved.size === 0 ? 'Нажмите «Смотреть позже» у интересного ролика. Он появится в вашей подборке.' : 'Попробуйте другую тему, язык или сократите запрос.';
    const selectedChannel = channels.get(channel);
    const authorTitle = selectedChannel?.dataset.channelName;
    $('video-heading').textContent = collection ? collectionPanel.dataset.title : authorTitle ? (channel==='sirusly-nylons-youtube'?'Emma S':authorTitle) :
        shelf==='notes'?'Разборы ТОНКО':'В движении';
    $('video-all-authors').hidden = !authorTitle;
    if (collection) heading.push(chapter === 'all' ? 'Все выпуски' :
      chapterChoices.find(b => b.dataset.nylonsChapter === chapter).firstChild.textContent.trim());
    $('video-library-title').textContent = [...heading, authorTitle].filter(Boolean).join(' · ') || 'Что посмотрим?';
    $('video-channel-source').hidden = !selectedChannel;
    if (selectedChannel) {
      const { channelName, channelUrl, channelCount } = selectedChannel.dataset;
      $('video-channel-source').href = channelUrl;
      $('video-channel-source').textContent = `Канал ${channelName} ↗`;
      $('video-channel-description').textContent = `${channelName} · ${channelCount} видео в каталоге.`;
      $('video-count').textContent += ` · ${channelName}`;
      if (Number(channelCount) === 0) $('video-empty-text').textContent = `В каталоге пока нет видео канала «${channelName}». Можно открыть канал автора или выбрать другой источник.`;
      else if (!shown.length && !(savedOnly && saved.size === 0)) $('video-empty-text').textContent = 'У этого канала есть видео, но они не подходят под выбранные фильтры. Измените тему, язык или поисковый запрос.';
    } else $('video-channel-description').textContent = 'Все каналы и авторы подборки, в том числе пока без видео. Число рядом с названием — ролики в каталоге.';
    if (collection) $('video-channel-description').textContent = 'В списке только авторы этой подборки.';
    $('video-next').disabled = shown.length === 0 || (shown.length === 1 && shown[0].id === current.id);
    for (const button of document.querySelectorAll('[data-video-save]')) {
      const active = saved.has(button.dataset.videoSave);
      const video = byId.get(button.dataset.videoSave);
      button.setAttribute('aria-pressed', String(active));
      button.textContent = active ? 'Сохранено ✓' : 'Смотреть позже';
      button.setAttribute('aria-label', `${active ? 'Убрать из подборки' : 'Смотреть позже'}: ${video.title}`);
    }
    if (update) updateURL();
  }

  function playbackStatus(message = '', retry = false, alternative = false) {
    $('video-playback-status').textContent = message;
    $('video-playback-status').hidden = !message;
    $('video-retry').hidden = !retry;
    $('video-alternative').hidden = !alternative;
    youtubeHelp.hidden = !alternative;
  }

  function observePlayer(frame, session, {start, requestSound, manual}) {
    const active = () => playing && session === playerSession;
    let hasProblem = false;
    playerTimer = setTimeout(() => {
      if (!active()) return;
      $('video-screen').setAttribute('aria-busy', 'false');
      sound?.fallback();
      playbackStatus('Плеер долго загружается. Если видео не появилось, повторите запуск или выберите другое.', true, true);
    }, 18000);
    if (!sound) {
      clearTimeout(playerTimer);
      $('video-screen').setAttribute('aria-busy', 'false');
      playbackStatus('Для управления звуком нажмите на динамик внутри плеера.');
      return;
    }
    window.TonkoVideoSound.loadPlayerAPI().then(YT => {
      if (!active()) return;
      player = new YT.Player(frame, { events: {
        onReady(event) {
          if (!active()) return;
          clearTimeout(playerTimer);
          const videoId=current.id;
          sound.activate(event.target, requestSound);
          // A chapter chosen by the viewer takes precedence over saved progress.
          const resume = start || memory.get(videoId);
          // Manual mode uses the embed's start parameter. Seeking here
          // would start some players before a tap inside the iframe.
          if (resume > 0 && !manual) event.target.seekTo(resume, true);
          progressTimer=setInterval(()=>{if(active()){try{memory.save(videoId,event.target.getCurrentTime(),event.target.getDuration());}catch{}}},2000);
          $('video-screen').setAttribute('aria-busy', 'false');
          if (!hasProblem) playbackStatus(manual ? 'Нажмите ▶ на самом видео, чтобы продолжить со звуком.' : '');
        },
        onStateChange(event) {
          if (!active()) return;
          sound.sync();
          if ([0, 1, 2, 5].includes(event.data)) {
            clearTimeout(playerTimer);
            $('video-screen').setAttribute('aria-busy', 'false');
          }
          if ([0, 1, 2].includes(event.data) && (!hasProblem || event.data === 1)) {
            hasProblem = false;
            playbackStatus(event.data === 0 ? 'Видео закончилось. Можно выбрать следующее из подборки.' : '');
          }
        },
        onAutoplayBlocked() {
          if (!active()) return;
          clearTimeout(playerTimer);
          hasProblem = true;
          $('video-screen').setAttribute('aria-busy', 'false');
          playbackStatus('Нажмите ▶ внутри плеера, чтобы смотреть со звуком.');
        },
        onError(event) {
          if (!active()) return;
          clearTimeout(playerTimer);
          hasProblem = true;
          $('video-screen').setAttribute('aria-busy', 'false');
          sound.close();
          const errors = {
            2: 'Не удалось открыть этот ролик. Выберите другое видео из подборки.',
            5: 'Браузер не смог воспроизвести видео. Попробуйте повторить запуск.',
            100: 'Ролик удалён или стал закрытым. Выберите другое видео из подборки.',
            101: 'YouTube не разрешил запуск видео. Причина указана внутри плеера. Можно повторить запуск или выбрать другое видео.',
            150: 'YouTube не разрешил запуск видео. Причина указана внутри плеера. Можно повторить запуск или выбрать другое видео.',
            153: 'YouTube не смог подтвердить адрес этой страницы. Попробуйте обновить её или выберите другое видео.'
          };
          playbackStatus(errors[event.data] || 'Не удалось запустить видео. Посмотрите сообщение YouTube в плеере или повторите запуск.', ![2, 100].includes(event.data), true);
        }
      } });
    }).catch(() => {
      if (!active()) return;
      clearTimeout(playerTimer);
      $('video-screen').setAttribute('aria-busy', 'false');
      sound.fallback();
      playbackStatus('Если плеер не загрузился, повторите запуск.', true, true);
    });
  }

  function poster() {
    sound?.close();
    clearInterval(progressTimer);
    ++playerSession; // Ignore late API callbacks after another selection or closing.
    clearTimeout(playerTimer);
    if (player) { try { Promise.resolve(player.destroy()).catch(() => {}); } catch { /* The iframe may already be detached. */ } }
    player = null;
    const screen = $('video-screen');
    screen.replaceChildren(); // Removing the iframe stops audio, playback and its network session.
    screen.setAttribute('aria-busy', 'false');
    playing = false;
    playbackStatus();
    const image = document.createElement('img');
    image.src = current.thumbnail; image.alt = current.originalTitle;
    image.width = current.thumbnailWidth || 480; image.height = current.thumbnailHeight || 360;
    const button = document.createElement('button');
    button.type = 'button'; button.className = 'video-start'; button.dataset.videoPlay = current.id;
    button.innerHTML = '<span aria-hidden="true">▶</span><span>Смотреть со звуком</span>';
    const resume=memory.get(current.id);
    if(resume>0)button.lastElementChild.textContent=`Продолжить со звуком · ${Math.floor(resume/60)}:${String(resume%60).padStart(2,'0')}`;
    button.setAttribute('aria-label', `${button.lastElementChild.textContent} · ${current.title}`);
    screen.append(image, button);
    $('video-stop').hidden = true;
  }

  function focusPlayer() {
    $('video-player').scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth', block: 'start' });
    $('video-player').focus({ preventScroll: true });
  }

  function selectVideo(video, play = false, scroll = false, options = {}) {
    current = video;
    const channelId = channelByVideo.get(video.id);
    const authorLink = $('video-by-author');
    authorLink.href = 'videos.html?channel=' + encodeURIComponent(channelId);
    const author = channels.get(channelId)?.dataset.channelName || video.author;
    authorLink.textContent = author + ' →';
    const other = byId.get(companion.get(video.id));
    const pair = $('video-companion');
    pair.hidden = !other;
    if (other) {
      const action = notes.has(other.id) ? 'Примерка этой пары' : 'Беседа об образе';
      pair.href = 'videos.html?channel=' + encodeURIComponent(channelId) + '&video=' + other.id + '#video-player';
      pair.textContent = action + ' →';
      pair.setAttribute('aria-label', action + ' · ' + other.title);
      pair.title = other.title;
    } else {
      pair.removeAttribute('href');
      pair.removeAttribute('aria-label');
      pair.textContent = pair.title = '';
    }
    authorLink.setAttribute('aria-label', 'Все выпуски автора · ' + author);
    for (const [id, article] of notes) article.hidden = id !== video.id;
    $('video-note-link').hidden = !notes.has(video.id);
    $('video-breakdown').hidden = $('video-player').hidden || !notes.has(video.id);
    $('video-current-title').textContent = video.title.replace(/(\d+) DEN/g, '$1\u00A0DEN');
    $('video-current-description').textContent = video.description;
    showPublication(video);
    $('video-current-kind').textContent = [video.kind, languages[video.language],video.duration].filter(Boolean).join(' · ');
    $('video-current-author').textContent = video.author + ' ↗';
    $('video-current-author').href = video.authorUrl;
    $('video-original').href = video.url;
    $('video-original-title').textContent = video.originalTitle || '';
    $('video-original-title').hidden = !video.originalTitle || video.originalTitle === video.title;
    $('video-screen').classList.toggle('is-portrait', (video.thumbnailHeight||360)>(video.thumbnailWidth||480));
    $('video-share-link').hidden = true;
    $('video-status').textContent = '';
    poster();
    if (play) {
      const frame = document.createElement('iframe');
      const embed = new URL(`https://www.youtube.com/embed/${video.id}`);
      embed.searchParams.set('autoplay', options.manual ? '0' : '1');
      if (options.start) embed.searchParams.set('start', String(options.start));
      embed.searchParams.set('playsinline', '1');
      embed.searchParams.set('rel', '0');
      embed.searchParams.set('enablejsapi', '1');
      embed.searchParams.set('origin', location.origin);
      frame.id = 'tonko-video-player';
      frame.src = embed.href;
      frame.title = `${video.originalTitle} · ${video.author}`;
      frame.allow = 'accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share';
      frame.allowFullscreen = true;
      frame.referrerPolicy = 'strict-origin-when-cross-origin';
      $('video-screen').replaceChildren(frame);
      $('video-stop').hidden = false;
      playing = true;
      $('video-screen').setAttribute('aria-busy', 'true');
      playbackStatus('Загружаем плеер…');
      observePlayer(frame, playerSession, options);
      if (!scroll) frame.focus({ preventScroll: true });
      const url = new URL(location.href); url.searchParams.set('video', video.id); url.hash='video-player';
      history.replaceState(null, '', url);
    }
    $('video-next').disabled = shown.length === 0 || (shown.length === 1 && shown[0].id === current.id);
    if (scroll) focusPlayer();
  }

  document.addEventListener('click', event => {
    const partnerLink = event.target.closest('#video-companion');
    if (partnerLink && !event.altKey && !event.metaKey && !event.ctrlKey && !event.shiftKey) {
      const next = byId.get(companion.get(current.id));
      if (next) {
        event.preventDefault();
        // Switching between two versions of the same look should not reload
        // the library. Leave compatible searches, sorting and filters intact.
        if (!shown.includes(next)) {
          shelf = 'all'; topic = 'all'; savedOnly = false; freshOnly = false;
          $('video-search').value = '';
          $('video-language').value = 'all';
          $('video-channel').value = channelByVideo.get(next.id);
          filter();
        }
        selectVideo(next, false, true);
        const url = new URL(location.href);
        url.searchParams.set('video', next.id);
        url.hash = 'video-player';
        history.replaceState(history.state, '', url);
      }
      return;
    }
    const jump = event.target.closest('[data-film-seek], [data-film-back]');
    if (jump && jump.closest('[data-film-note]') === notes.get(current.id)) {
      event.preventDefault();
      const seconds = Number(jump.dataset.filmSeek);
      if (Number.isSafeInteger(seconds) && seconds > 0) {
        if (playing && player?.seekTo && player?.playVideo && !$('video-screen').matches('[aria-busy=true]')) {
          player.seekTo(seconds, true);
          player.playVideo();
          focusPlayer();
        } else selectVideo(current, true, true, {start:seconds});
      } else focusPlayer();
      return;
    }
    const readLink = event.target.closest('[data-read-film]');
    if (readLink && !event.altKey && !event.metaKey && !event.ctrlKey && !event.shiftKey) {
      event.preventDefault();
      const selected = byId.get(readLink.dataset.readFilm);
      if (selected && notes.has(selected.id)) {
        if (current.id !== selected.id) selectVideo(selected);
        const url = new URL(location.href);
        url.searchParams.set('video', selected.id);
        url.hash = 'video-player';
        history.replaceState(history.state, '', url);
        $('video-breakdown').scrollIntoView({block:'start',behavior:'instant'});
        $('video-breakdown').focus({preventScroll:true});
      }
      return;
    }
    const play = event.target.closest('[data-video-play]');
    if (play) {
      const video = videos.find(v => v.id === play.dataset.videoPlay);
      if (video) selectVideo(video, true, !play.closest('#video-screen'), {requestSound:true});
    }
    const save = event.target.closest('[data-video-save]');
    if (save) {
      const id = save.dataset.videoSave;
      if (!ids.has(id)) return;
      const next = new Set(saved);
      next.has(id) ? next.delete(id) : next.add(id);
      try {
        localStorage.setItem(key, JSON.stringify([...next]));
        saved = next;
        $('video-save-status').textContent = saved.has(id) ? 'Видео сохранено в этом браузере.' : 'Видео удалено из вашей подборки.';
        filter();
        // Do not leave focus inside a card just hidden by the saved filter.
        if (savedOnly && !saved.has(id)) $('video-saved').focus();
      } catch {
        $('video-save-status').textContent = 'Браузер не разрешил сохранение. Вы можете скопировать ссылку на видео.';
      }
    }
  });
  function preferred() {
    return shown[0];
  }
  for (const button of rails) button.addEventListener('click', () => {
    shelf = button.dataset.videoSection;
    filter();
    if (!playing && shown.length) { selectVideo(preferred()); updateURL(); }
  });
  $('video-fresh').addEventListener('click', () => {
    freshOnly = !freshOnly;
    filter();
    if (!playing && shown.length) { selectVideo(preferred()); updateURL(); }
  });
  document.querySelector('.video-rails').hidden = collection;
  if (collection) {
    for (const button of languageChoices) button.addEventListener('click', () => {
      $('video-language').value = button.dataset.nylonsLanguage;
      filter(true, true);
    });
    for (const button of chapterChoices) button.addEventListener('click', () => {
      chapter = button.dataset.nylonsChapter;
      filter(true, true);
    });
  }
  for (const button of buttons) button.addEventListener('click', () => { topic = button.dataset.videoTopic; filter(); });
  $('video-saved').addEventListener('click', () => { savedOnly = !savedOnly; filter(); });
  $('video-search').addEventListener('input', () => filter());
  $('video-language').addEventListener('change', () => filter(true, collection));
  $('video-channel').addEventListener('change', () => filter());
  $('video-all-authors').addEventListener('click', () => {
    $('video-channel').value='all';
    filter();
    if (!playing && shown.length) {selectVideo(preferred());updateURL();}
    $('video-heading').focus({preventScroll:true});
  });
  $('video-sort').addEventListener('change', () => filter(true, collection));
  $('video-clear').addEventListener('click', () => $('video-reset').click());
  $('video-reset').addEventListener('click', () => {
    $('video-advanced').open = false;
    shelf = 'all'; freshOnly = false; topic = 'all'; savedOnly = false; chapter = 'all';
    $('video-search').value = ''; $('video-language').value = 'all'; $('video-channel').value = 'all';
    $('video-sort').value = collection ? 'selection' : 'newest';
    filter(true, collection); $('video-search').focus();
  });
  $('video-stop').addEventListener('click', () => {
    poster();
    filter();
    (shown.length ? $('video-screen').querySelector('button') : $('video-search')).focus();
  });
  $('video-retry').addEventListener('click', () => selectVideo(current, true));
  $('video-alternative').addEventListener('click', () => {
    poster();
    filter();
    $('video-library').scrollIntoView({block:'start', behavior:'instant'});
    $('video-search').focus({preventScroll: true});
  });
  $('video-next').addEventListener('click', () => {
    if (!shown.length) return;
    const index = shown.findIndex(v => v.id === current.id);
    selectVideo(shown[(index + 1) % shown.length], true);
  });
  $('video-copy').addEventListener('click', async () => {
    const url = collection ? new URL(location.href) : new URL('videos.html', location.href);
    if (collection) {
      url.search = '?section=nylons';
      if (chapter !== 'all') url.searchParams.set('chapter', chapter);
      if ($('video-language').value !== 'all') url.searchParams.set('language', current.language);
      url.hash = 'video-player';
    }
    url.searchParams.set('video', current.id);
    try {
      await navigator.clipboard.writeText(url.href);
      $('video-status').textContent = 'Ссылка скопирована.';
    } catch {
      const input = $('video-share-link'); input.value = url.href; input.hidden = false; input.focus(); input.select();
      $('video-status').textContent = 'Скопируйте выделенную ссылку.';
    }
  });
  addEventListener('storage', event => { if (event.key === key || event.key === null) { saved = readSaved(); filter(false); } });
  addEventListener('pagehide', () => { if (playing) poster(); });
  addEventListener('pageshow', refreshNewBadges);
  document.addEventListener('visibilitychange', () => { refreshNewBadges(); if (!document.hidden) filter(false); });
  for (const element of document.querySelectorAll('.video-tools, .video-player-actions, [data-video-play], [data-video-save]')) element.hidden = false;
  selectVideo(current);
  filter(false);
  if (shown.length && !shown.includes(current)) selectVideo(preferred());
})();
