/* Player controls stay outside YouTube. No network request until a film is selected. */
(() => {
  'use strict';
  let apiPromise = null;

  function loadPlayerAPI() {
    if (window.YT?.Player) return Promise.resolve(window.YT);
    if (apiPromise) return apiPromise;
    apiPromise = new Promise((resolve, reject) => {
      const script = document.createElement('script');
      const previous = window.onYouTubeIframeAPIReady;
      const ready = () => { cleanup(); resolve(window.YT); if (typeof previous === 'function') previous(); };
      const cleanup = () => {
        clearTimeout(timer);
        script.onerror = null;
        if (window.onYouTubeIframeAPIReady === ready) window.onYouTubeIframeAPIReady = previous;
      };
      const fail = () => { cleanup(); script.remove(); reject(new Error('YouTube API unavailable')); };
      const timer = setTimeout(fail, 15000);
      window.onYouTubeIframeAPIReady = ready;
      script.src = 'https://www.youtube.com/iframe_api';
      script.async = true;
      script.referrerPolicy = 'strict-origin-when-cross-origin';
      script.onerror = fail;
      document.head.append(script);
    }).catch(error => { apiPromise = null; throw error; });
    return apiPromise;
  }

  function levels(player) {
    let volume, muted;
    try {
      volume = player.getVolume?.();
      muted = player.isMuted?.();
    } catch { return null; }
    if (!Number.isFinite(volume) || typeof muted !== 'boolean') return null;
    return {volume: Math.round(Math.min(100, Math.max(0, volume))), quiet: muted || volume <= 0};
  }

  // Only a viewer's request for sound may turn it on. A refresh of the
  // progress counter, an unpause or a seek must never undo a deliberate mute.
  function audible(player, previousVolume, play = false) {
    const state = levels(player);
    if (state?.volume === 0) player.setVolume?.(previousVolume || 50);
    player.unMute?.();
    if (play) player.playVideo?.();
  }

  function mount(screen, manualStart) {
    const panel = document.createElement('div');
    panel.className = 'tonko-sound';
    panel.hidden = true;
    panel.innerHTML = `
      <div class="tonko-sound-row" role="group" aria-label="Звук видео">
        <button class="tonko-sound-switch" type="button" aria-label="Выключить звук">
          <svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">
            <path d="M3 9h4l5-4v14l-5-4H3Z"/><path class="sound-waves" d="M15.5 8a6 6 0 0 1 0 8M18.5 5a10 10 0 0 1 0 14"/><path class="sound-cross" d="m16 9 5 6m0-6-5 6"/>
          </svg><span>Звук</span>
        </button>
        <input type="range" min="0" max="100" step="1" aria-label="Громкость видео">
        <span class="sound-percent" aria-hidden="true"></span>
        <button class="tonko-sound-info" type="button" aria-expanded="false" aria-controls="${screen.id}-sound-help">Нет звука?</button>
      </div>
      <div class="tonko-sound-native" hidden>
        <p></p>
        <button type="button">Ручной запуск с начала</button>
      </div>
      <div class="tonko-sound-help" id="${screen.id}-sound-help" hidden>
        <button type="button" class="sound-recover">Воспроизвести со звуком</button>
        <p>Если в приложении по-прежнему тихо, выберите ручной запуск и нажмите ▶ в кадре. Видео продолжится с того же места.</p>
        <button type="button" class="sound-manual">Ручной запуск</button>
        <p>Во время просмотра проверьте громкость мультимедиа и звук вкладки. Если приложение блокирует звук, откройте эту страницу ТОНКО в обычном браузере.</p>
      </div>`;
    screen.after(panel);
    const row = panel.querySelector('.tonko-sound-row');
    const native = panel.querySelector('.tonko-sound-native');
    const toggle = panel.querySelector('.tonko-sound-switch');
    const label = toggle.querySelector('span');
    const slider = panel.querySelector('input');
    const value = panel.querySelector('.sound-percent');
    const expand = panel.querySelector('.tonko-sound-info');
    const help = panel.querySelector('.tonko-sound-help');
    let player = null, timer = 0, lastPositive = 0, changing = false;

    function details(open) {
      help.hidden = !open;
      expand.setAttribute('aria-expanded', String(open));
    }
    function close() {
      clearInterval(timer);
      player = null;
      changing = false;
      panel.hidden = true;
      details(false);
    }
    // The embed can play even if the host app blocks the control API.
    function fallback() {
      const frame = screen.querySelector('iframe');
      if (!frame) return;
      const manual = frame.src.includes('autoplay=0');
      native.querySelector('p').textContent = manual
        ? 'Нажмите ▶ в кадре. Если звука нет, проверьте громкость мультимедиа и звук вкладки.'
        : 'Громкость регулируется в самом плеере. Если звука нет, запустите ролик заново и нажмите ▶ в кадре.';
      native.querySelector('button').hidden = manual;
      row.hidden = true;
      native.hidden = false;
      details(false);
      panel.hidden = false;
    }
    function render(state) {
      row.hidden = false;
      native.hidden = true;
      const current = state.quiet ? 0 : state.volume;
      if (state.volume > 0) lastPositive = state.volume;
      if (slider.valueAsNumber !== current) slider.value = current;
      if (value.textContent !== current + '%') {
        value.textContent = current + '%';
        slider.setAttribute('aria-valuetext', value.textContent);
      }
      if (panel.hidden || panel.classList.contains('is-quiet') !== state.quiet) {
        panel.classList.toggle('is-quiet', state.quiet);
        label.textContent = state.quiet ? 'Включить звук' : 'Звук';
        toggle.setAttribute('aria-label', state.quiet ? 'Включить звук' : 'Выключить звук');
      }
      panel.hidden = false;
    }
    function sync() {
      if (!player || changing || document.hidden) return;
      if (!screen.querySelector('iframe')) { close(); return; }
      const state = levels(player);
      if (state) render(state);
      else if (native.hidden || panel.hidden) fallback();
    }
    function activate(target, requestSound) {
      close();
      if (!screen.querySelector('iframe')) return;
      player = target;
      sync();
      if (requestSound && levels(player)?.quiet) audible(player, lastPositive);
      // YouTube has native controls as well, but no public volume-change event.
      timer = setInterval(sync, 500);
    }
    toggle.addEventListener('click', () => {
      if (!player) return;
      if (levels(player)?.quiet) audible(player, lastPositive);
      else player.mute?.();
    });
    slider.addEventListener('pointerdown', () => { changing = true; });
    for (const event of ['change', 'pointerup', 'lostpointercapture', 'pointercancel', 'blur']) {
      slider.addEventListener(event, () => { changing = false; });
    }
    slider.addEventListener('input', () => {
      if (!player) return;
      const volume = slider.valueAsNumber;
      if (volume) {
        player.setVolume?.(volume);
        if (player.isMuted?.()) player.unMute?.();
      } else player.mute?.();
      render({volume, quiet: !volume});
    });
    expand.addEventListener('click', () => details(help.hidden));
    native.querySelector('button').addEventListener('click', () => {
      if (!panel.hidden && !native.hidden) manualStart(0);
    });
    help.querySelector('.sound-manual').addEventListener('click', () => {
      if (!player) return;
      const position = player.getCurrentTime?.();
      manualStart(Number.isFinite(position) && position > 0 ? Math.floor(position) : 0);
    });
    help.querySelector('.sound-recover').addEventListener('click', () => {
      if (!player) return;
      audible(player, lastPositive, true);
      details(false);
      toggle.focus({preventScroll:true});
    });
    return {activate, close, sync, fallback};
  }

  window.TonkoVideoSound = {loadPlayerAPI, mount};
})();
