/* Exercise the sound controller without a browser, YouTube, or network access. */
const assert = require('node:assert/strict');
const {test} = require('node:test');
const {readFileSync} = require('node:fs');
const {runInNewContext} = require('node:vm');
const source = readFileSync(require.resolve('../tights-guide/video-sound.js'), 'utf8');

function element() {
  const children = {}, events = {}, classes = new Set();
  return {
    classList: {
      contains: name => classes.has(name),
      toggle: (name, on) => on ? classes.add(name) : classes.delete(name)
    },
    querySelector(selector) {return children[selector] ??= element();},
    addEventListener(name, listener) {events[name] = listener;},
    emit(name) {events[name]();},
    setAttribute(name, value) {this[name] = value;},
    focus() {this.focused = true;},
    get valueAsNumber() {return Number(this.value);}
  };
}

function setup(volume = 38, muted = false) {
  const window = {}, timers = new Set(), positions = [], calls = [];
  const document = {hidden: false, createElement: element};
  runInNewContext(source, {
    window, document,
    setInterval(fn) {timers.add(fn); return fn;},
    clearInterval(fn) {timers.delete(fn);}
  });
  const frame = {src: 'https://www.youtube.com/embed/example?autoplay=1'};
  let panel;
  const screen = {id:'test-screen', after(node) {panel = node;}, querySelector: () => frame};
  const controls = window.TonkoVideoSound.mount(screen, time => positions.push(time));
  const player = {
    getVolume: () => volume, isMuted: () => muted, getCurrentTime: () => 18.9,
    setVolume(v) {volume = v; calls.push(v);},
    mute() {muted = true; calls.push('mute');},
    unMute() {muted = false; calls.push('unmute');},
    playVideo() {calls.push('play');}
  };
  const find = s => panel.querySelector(s);
  return {controls, player, frame, timers, positions, calls, panel, screen,
    toggle: find('.tonko-sound-switch'), slider: find('input'),
    expand: find('.tonko-sound-info'), help: find('.tonko-sound-help'),
    native: find('.tonko-sound-native'), row: find('.tonko-sound-row')};
}

test('a request for sound unmutes once and preserves a nonzero volume', () => {
  const {controls, player, calls, panel, toggle, slider} = setup(38, true);
  assert.equal(panel.hidden, true);
  controls.activate(player, true);
  controls.sync();
  assert.deepEqual(calls, ['unmute']);
  assert.equal(slider.valueAsNumber, 38);
  toggle.emit('click');
  controls.sync();
  controls.sync();
  assert.deepEqual(calls, ['unmute', 'mute']);
  assert.equal(slider.valueAsNumber, 0);
  assert.equal(toggle['aria-label'], 'Включить звук');
});

test('zero volume and mute are independent, a passive start must stay silent', () => {
  const {controls, player, calls, expand, help, toggle} = setup(0);
  controls.activate(player, false);
  assert.deepEqual(calls, []);
  expand.emit('click');
  assert.equal(help.hidden, false);
  help.querySelector('.sound-recover').emit('click');
  assert.deepEqual(calls, [50, 'unmute', 'play']);
  assert.equal(help.hidden, true);
  assert.equal(toggle.focused, true);
  player.setVolume(0);
  controls.activate(player, true);
  assert.equal(player.getVolume(), 50);
});

test('a drag wins over polling and native volume changes are reflected later', () => {
  const {controls, player, slider, toggle} = setup();
  controls.activate(player, true);
  slider.emit('pointerdown');
  slider.value = 24;
  controls.sync();
  assert.equal(slider.valueAsNumber, 24);
  slider.emit('input');
  slider.emit('pointerup');
  assert.equal(player.getVolume(), 24);
  player.setVolume(0);
  controls.sync();
  toggle.emit('click');
  assert.equal(player.getVolume(), 24);
  player.setVolume(66);
  controls.sync();
  assert.equal(slider['aria-valuetext'], '66%');
});

test('manual replay uses the current second and release detaches the old player', () => {
  const {controls, player, positions, help, timers, panel, toggle, calls, screen} = setup();
  controls.activate(player, true);
  help.querySelector('.sound-manual').emit('click');
  assert.deepEqual(positions, [18]);
  assert.equal(timers.size, 1);
  controls.close();
  toggle.emit('click');
  assert.deepEqual(calls, []);
  assert.equal(panel.hidden, true);
  assert.equal(timers.size, 0);
  screen.querySelector = () => null;
  controls.activate(player, true);
  assert.equal(timers.size, 0);
});

test('an unavailable API offers a native start without claiming a volume or position', () => {
  const {controls, frame, native, row, positions, player} = setup();
  controls.fallback();
  assert.equal(row.hidden, true);
  native.querySelector('button').emit('click');
  assert.deepEqual(positions, [0]);
  frame.src = frame.src.replace('autoplay=1', 'autoplay=0');
  controls.fallback();
  assert.equal(native.querySelector('button').hidden, true);
  controls.activate({getVolume(){throw Error('unsupported');}}, true);
  assert.equal(row.hidden, true);
  controls.activate(player, true);
  assert.equal(native.hidden, true);
  assert.equal(row.hidden, false);
});
