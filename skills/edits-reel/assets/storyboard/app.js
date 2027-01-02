(function () {
  'use strict';

  var DATA = window.STORYBOARD, BEATS = DATA.beats, KEY = 'reel-storyboard:' + DATA.id;
  var wide = window.matchMedia('(min-width: 980px)');
  var KINDS = { footage: 'Our footage', face: 'Face', label: 'Label on face', quote: 'Quote card', chart: 'Chart', list: 'List', broll: 'Stock clip',
    headline: 'Face with headline', punch: 'Punch-in zoom', number: 'Big number', post: 'Post card', notes: 'Sticky notes', phone: 'Phone screen',
    screenshot: 'Screenshot', text: 'Text only', split: 'Split screen' };
  var FIRST = ['footage', 'face', 'label', 'quote', 'chart', 'list', 'broll'];
  var CARDS = ['quote', 'chart', 'list', 'number', 'post', 'notes', 'phone', 'screenshot', 'text'];
  var SOUNDS = { none: 'None', movement: 'Whoosh', arrival: 'Hit', 'build-up': 'Riser', text: 'Pop', tick: 'Tick', emphasis: 'Accent', ambience: 'Background sound' };
  var CUTS = { none: 'Straight cut', dissolve: 'Dissolve', fade: 'Fade', blur: 'Blur', zoom_in: 'Zoom in', zoom_out: 'Zoom out', zoom_in_out: 'In and out', quick_pan: 'Quick pan',
    slide_left: 'Slide left', slide_up: 'Slide up', wipe_left: 'Wipe left', wipe_timeline: 'Reveal', light_wipe: 'Light wipe', fade_flicker: 'Flicker', shake: 'Shake' };
  // Review: the edited draft is playing, so its real text, captions and sounds are on the picture and are listed as layers.
  var REVIEW = DATA.mode === 'review';
  var MOTIONS = { rise: 'Rise', pop: 'Pop', slide: 'Slide in', drop: 'Drop in', fade: 'Fade', type: 'Type on', none: 'No movement' };
  var PLACES = { top: 'Top', middle: 'Middle', bottom: 'Lower' };
  var SIZES = { smaller: 'Smaller', same: 'As it is', bigger: 'Bigger' };
  var LABEL = { k: 'Show as', onscreen: 'Text on screen', anchor: 'Text appears on', sound: 'Sound effect', transition: 'Transition in', query: 'Stock clip to find' };

  var state, rows = {}, segs = {}, shown = null, moreOpen = false, toastTimer;
  var redraw = false, stopAt = null;      // end of the scene being played on its own; null while the whole reel plays
  var playingAll = false;

  function $(id) { return document.getElementById(id); }
  function esc(t) { return String(t).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function accent(t) { return esc(t).replace(/\*([^*]+)\*/g, '<em>$1</em>'); }
  function plain(t) { return t.replace(/\*/g, ''); }
  // The accent colour is stored as *word*. People never see the stars; the accent stays on words they keep.
  function reaccent(t, was) { (was.match(/\*[^*]+\*/g) || []).forEach(function (a) { var w = plain(a), i = t.indexOf(w); if (i >= 0) t = t.slice(0, i) + a + t.slice(i + w.length); }); return t; }
  function clock(t) { t = Math.floor(t + .05); return Math.floor(t / 60) + ':' + ('0' + t % 60).slice(-2); }
  function typed(v) { return typeof v === 'string' && v.indexOf('other:') === 0; }   // the person's own words are stored as "other:..."
  function name(map, v) { return typed(v) ? (v.slice(6).trim() || 'your own, not described yet') : map[v] || v; }
  function trim(v) { return (v || '').trim(); }

  /* ---------- state ---------- */
  function beat(n) { return BEATS.filter(function (b) { return b.n === n; })[0]; }
  function cur() { return beat(state.selected); }
  function base(b, key) { return key === 'note' || key === 'answer' ? '' : b[key]; }
  function val(b, key) { var o = state.beats[b.n]; return o && o[key] !== undefined ? o[key] : base(b, key); }
  function set(key, value) {
    var b = cur(), o = state.beats[b.n] || {};
    if (value === base(b, key) || value === undefined) delete o[key]; else o[key] = value;
    if (Object.keys(o).length) state.beats[b.n] = o; else delete state.beats[b.n];
    render();
  }
  function isOpen(b) { return Boolean(b.question) && !val(b, 'answer') && !trim(val(b, 'note')); }
  function changed(b) { return lines(b).length > 0; }

  /* ---------- the message for Claude ---------- */
  function word(b, i) { var w = b.words.filter(function (x) { return x.i === i; })[0]; return w ? w.t.replace(/[.,!?:;]+$/, '') : ''; }
  function show(b, key, v) {
    if (key === 'k') return name(KINDS, v);
    if (key === 'sound') return name(SOUNDS, v);
    if (key === 'transition') return name(CUTS, v);
    if (key === 'anchor') return '"' + word(b, v) + '"';
    return v ? '"' + plain(v).replace(/\n/g, ' / ') + '"' : 'none';
  }
  function lines(b) {
    var o = state.beats[b.n] || {}, out = [];
    if (o.answer) out.push(b.question.ask + ' ' + o.answer);
    if (trim(o.note)) out.push(trim(o.note));
    pins(b).forEach(function (p) { out.push('at ' + tenth(p.t) + ': ' + trim(p.text)); });
    (b.layers || []).forEach(function (l) { layerLines(b, l).forEach(function (x) { out.push(x); }); });
    Object.keys(LABEL).forEach(function (key) { if (o[key] !== undefined) out.push(LABEL[key] + ': ' + show(b, key, b[key]) + ' → ' + show(b, key, o[key])); });
    return out;
  }
  function tenth(t) { return Math.floor(t / 60) + ':' + ('0' + (t % 60).toFixed(1)).slice(-4); }
  function pins(b) { return val(b, 'pins') || []; }
  function layerVal(b, l, key) { var o = (val(b, 'layers2') || {})[l.id]; return o && o[key] !== undefined ? o[key] : l[key]; }
  function setLayer(id, key, value) {
    var b = cur(), l = b.layers.filter(function (x) { return x.id === id; })[0], all = JSON.parse(JSON.stringify(val(b, 'layers2') || {})), o = all[id] || {};
    if (value === l[key]) delete o[key]; else o[key] = value;
    if (Object.keys(o).length) all[id] = o; else delete all[id];
    set('layers2', Object.keys(all).length ? all : undefined);
  }
  function layerLines(b, l) {
    var o = (val(b, 'layers2') || {})[l.id]; if (!o) return [];
    var who = { graphic: 'Graphic', caption: 'Caption', sound: 'Sound' }[l.type] + ' "' + l.name.replace(/\n/g, ' / ') + '" (' + l.id + ')';
    if (o.gone) return [who + ': remove'];
    var maps = { motion: MOTIONS, place: PLACES, size: SIZES, sound: SOUNDS };
    return Object.keys(o).map(function (k) {
      if (k === 'at') return who + ': start at ' + tenth(o.at) + ' (was ' + tenth(l.at) + ')';
      if (k === 'text') return who + ': text to "' + o.text.replace(/\n/g, ' / ') + '"';
      return who + ': ' + ({ motion: 'movement', place: 'position' }[k] || k) + ' to ' + name(maps[k], o[k]) + ' (was ' + name(maps[k], l[k]) + ')';
    });
  }
  function notes() { return BEATS.filter(changed).length + (trim(state.reel) ? 1 : 0); }
  function message(approve) {
    addPin();     // a note still in the box counts too
    var what = REVIEW ? DATA.version : 'Storyboard', out = [what + (approve ? ' approved: ' : ' notes: ') + DATA.title];
    if (approve && notes()) out[0] += ', with these changes';
    BEATS.forEach(function (b) { if (changed(b)) out.push('', 'Scene ' + b.n + ' (' + clock(b.s) + ')', lines(b).map(function (l) { return '- ' + l.replace(/\n/g, '\n  '); }).join('\n')); });
    if (trim(state.reel)) out.push('', 'Whole reel', trim(state.reel));
    var left = BEATS.filter(isOpen).map(function (b) { return b.n; });
    if (left.length) out.push('', 'Not answered: scene ' + left.join(', '));
    return out.join('\n');
  }
  function send(approve) {
    var text = message(approve);
    var ok = function () { $('toast').textContent = (approve ? 'Approved. ' : '') + 'Copied, now paste it in the chat.'; $('toast').hidden = false; clearTimeout(toastTimer); toastTimer = setTimeout(function () { $('toast').hidden = true; }, 5000); };
    var fail = function () { $('fb-text').value = text; $('fallback').showModal(); $('fb-text').select(); };
    try { navigator.clipboard.writeText(text).then(ok, fail); } catch (e) { fail(); }
  }

  /* ---------- review: notes at a moment, and the layers in the edit ---------- */
  function addPin() {
    var text = REVIEW ? trim($('f-pin').value) : ''; if (!text) return;
    var t = Math.round(video.currentTime * 10) / 10; $('f-pin').value = '';
    set('pins', pins(cur()).concat([{ t: t, text: text }]).sort(function (a, b) { return a.t - b.t; }));
  }
  function select(key, map, v, id) {
    var o = Object.keys(map).map(function (k) { return '<option value="' + k + '"' + (k === v ? ' selected' : '') + '>' + map[k] + '</option>'; }).join('');
    return '<label>' + { motion: 'Movement', place: 'Position', size: 'Size', sound: '' }[key] + '<select data-key="' + key + '" aria-label="' + key + ' of ' + esc(id) + '">' + o + '<option value="__own"' + (typed(v) ? ' selected' : '') + '>Type your own…</option></select>' +
      (typed(v) ? '<input type="text" data-own="' + key + '" value="' + esc(v.slice(6)) + '" aria-label="Describe it" placeholder="Describe it">' : '') + '</label>';
  }
  // A layer's changes as a person would say them: "PURE VEG: bigger, position lower". The full line for the editor stays in layerLines().
  function layerWords(b, l) {
    var o = (val(b, 'layers2') || {})[l.id]; if (!o) return '';
    var nm = l.type === 'sound' ? 'Sound' : plain(l.name).replace(/\n/g, ' / '); if (o.gone) return nm + ': remove';
    return nm + ': ' + Object.keys(o).map(function (k) {
      if (k === 'at') return 'start at ' + tenth(o.at);
      if (k === 'text') return 'say "' + plain(o.text).replace(/\n/g, ' / ') + '"';
      var v = name({ motion: MOTIONS, place: PLACES, size: SIZES, sound: SOUNDS }[k], o[k]).toLowerCase();
      return k === 'motion' ? 'movement ' + v : k === 'place' ? 'position ' + v : v;
    }).join(', ');
  }
  // The scene panel in review: what you asked for, then what is in the scene. One line each; the controls open only for the one being changed.
  var openLayer = null;
  function drawLayers(b) {
    var act = document.activeElement, keep = $('layers').contains(act) && /^(INPUT|TEXTAREA)$/.test(act.tagName);
    var asks = []; (b.layers || []).forEach(function (l) { var w = layerWords(b, l); if (w) asks.push({ id: l.id, t: layerVal(b, l, 'at'), text: w }); });
    $('pins').innerHTML = pins(b).map(function (p, i) { return '<li><button type="button" class="link" data-go="' + p.t + '">' + tenth(p.t) + '</button><span>' + esc(p.text) + '</span><button type="button" class="x" data-del="' + i + '" aria-label="Delete note">×</button></li>'; }).join('') +
      asks.map(function (a) { return '<li><button type="button" class="link" data-go="' + a.t + '">' + tenth(a.t) + '</button><span>' + esc(a.text) + '</span><button type="button" class="x" data-undo="' + esc(a.id) + '" aria-label="Undo this change">×</button></li>'; }).join('');
    $('l-pins').hidden = !$('pins').firstChild;
    if (keep && !redraw) return;     // never redraw a box while someone is typing in it
    redraw = false;
    var kinds = { graphic: 'Text', caption: 'Caption', sound: 'Sound' };
    var ls = (b.layers || []).slice().sort(function (x, y) { return x.at - y.at; });
    $('layers').innerHTML = (ls.length ? '<h3>In this scene</h3>' : '') + ls.map(function (l) {
      var g = function (k) { return layerVal(b, l, k); }, gone = g('gone'), type = l.type, open = openLayer === l.id, touched = Boolean((val(b, 'layers2') || {})[l.id]);
      var what = type === 'sound' ? name(SOUNDS, g('sound')) : plain(g('text')).replace(/\n/g, ' / ');
      var top = '<div class="layer-top"><button type="button" class="link" data-go="' + l.at + '">' + tenth(g('at')) + '</button><span class="kind">' + kinds[type] + '</span><span class="what">' + esc(what) + '</span>' +
        (touched ? '<i class="dot" title="Changed"></i>' : '') + '<button type="button" class="link end" data-open="1" aria-expanded="' + open + '">' + (open ? 'Done' : 'Change') + '</button></div>';
      if (!open) return '<div class="layer' + (gone ? ' gone' : '') + '" data-id="' + esc(l.id) + '">' + top + '</div>';
      var body = gone ? '' : type === 'sound' ? select('sound', SOUNDS, g('sound'), l.name) :
        '<textarea data-key="text" rows="' + g('text').split('\n').length + '" aria-label="Text">' + esc(g('text')) + '</textarea>' +
        (type === 'graphic' && !l.card ? '<div class="trio">' + select('motion', MOTIONS, g('motion'), l.name) + select('place', PLACES, g('place'), l.name) + select('size', SIZES, g('size'), l.name) + '</div>' : '');
      var acts = '<div class="layer-acts">' + (gone || type === 'caption' ? '' : '<button type="button" class="link" data-here="1">Start at ' + tenth(video.currentTime) + '</button>') +
        '<button type="button" class="link" data-gone="1">' + (gone ? 'Put back' : 'Remove from the reel') + '</button></div>';
      return '<div class="layer open' + (gone ? ' gone' : '') + '" data-id="' + esc(l.id) + '">' + top + body + acts + '</div>';
    }).join('');
  }
  function bindReview() {
    $('pin-form').addEventListener('submit', function (e) { e.preventDefault(); addPin(); });
    ['focus', 'pointerdown', 'input'].forEach(function (e) { $('f-pin').addEventListener(e, function () { if (!video.paused) video.pause(); }); });
    $('f-pin').addEventListener('keydown', function (e) { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); addPin(); } });
    $('detail').addEventListener('click', function (e) {
      var x = e.target.closest('button'), box = e.target.closest('.layer'); if (!x) return;
      if (box) redraw = true;
      if (x.dataset.go) { playingAll = false; stopAt = cur().e; video.currentTime = Math.max(cur().s, Number(x.dataset.go) - .3); start(); }
      else if (x.dataset.del) { var left = pins(cur()).filter(function (p, i) { return i !== Number(x.dataset.del); }); set('pins', left.length ? left : undefined); }
      else if (x.dataset.here) setLayer(box.dataset.id, 'at', Math.round(video.currentTime * 10) / 10);
      else if (x.dataset.open) { openLayer = openLayer === box.dataset.id ? null : box.dataset.id; render(); }
      else if (x.dataset.undo) { var all = JSON.parse(JSON.stringify(val(cur(), 'layers2') || {})); delete all[x.dataset.undo]; redraw = true; set('layers2', Object.keys(all).length ? all : undefined); }
      else if (x.dataset.gone) { var l = cur().layers.filter(function (y) { return y.id === box.dataset.id; })[0]; setLayer(l.id, 'gone', layerVal(cur(), l, 'gone') ? undefined : true); }
    });
    $('layers').addEventListener('change', function (e) {
      var k = e.target.dataset.key; if (e.target.tagName !== 'SELECT') return;
      var id = e.target.closest('.layer').dataset.id, own = e.target.value === '__own'; redraw = true; setLayer(id, k, own ? 'other:' : e.target.value);
      var f = $('layers').querySelector('[data-id="' + id + '"] [data-' + (own ? 'own' : 'key') + '="' + k + '"]'); if (f) f.focus({ preventScroll: true });
    });
    $('layers').addEventListener('input', function (e) {
      var id = e.target.closest('.layer').dataset.id;
      if (e.target.dataset.own) setLayer(id, e.target.dataset.own, 'other:' + e.target.value); else if (e.target.dataset.key === 'text') setLayer(id, 'text', e.target.value);
    });
  }

  /* ---------- player ---------- */
  var video = DATA.video ? $('video') : clockPlayer();
  // No cut yet: the same controls run on a clock, over a picture or a description of each scene.
  function clockPlayer() {
    var t = 0, from = 0, on = {}, say = function (e) { (on[e] || []).forEach(function (f) { f(); }); };
    var p = { paused: true, addEventListener: function (e, f) { (on[e] = on[e] || []).push(f); },
      play: function () { if (p.paused) { p.paused = false; from = performance.now() - t * 1000; say('play'); tick(); } },
      pause: function () { if (!p.paused) { t = p.currentTime; p.paused = true; say('pause'); } } };
    function tick() { if (p.paused) return; if (p.currentTime >= DATA.duration) { p.pause(); say('ended'); } else requestAnimationFrame(tick); }
    Object.defineProperty(p, 'currentTime', { get: function () { return p.paused ? t : Math.min(DATA.duration, (performance.now() - from) / 1000); },
      set: function (v) { t = Math.max(0, Math.min(DATA.duration, v)); from = performance.now() - t * 1000; setTimeout(function () { say('seeked'); }, 0); } });
    return p;
  }
  function at(t) { for (var i = 0; i < BEATS.length; i++) if (t < BEATS[i].e - .001) return BEATS[i]; return BEATS[BEATS.length - 1]; }
  function start() { var p = video.play(); if (p && p.catch) p.catch(function () { /* the play button stays */ }); }
  function playScene(b) { playingAll = false; stopAt = b.e; video.currentTime = b.s + .02; start(); }
  function playAll() {
    if (!video.paused && playingAll) return video.pause();
    playingAll = true; stopAt = null;
    if (video.currentTime >= DATA.duration - .15) video.currentTime = 0;
    start();
  }
  function sync() {
    var t = video.currentTime;
    if (!video.paused && stopAt !== null && t >= stopAt - .04) { video.pause(); video.currentTime = t = Math.max(cur().s, stopAt - .05); stopAt = null; }
    if (playingAll && !video.paused && at(t).n !== state.selected) choose(at(t).n);
    $('head').style.left = Math.min(100, t / DATA.duration * 100) + '%';
    if (REVIEW) { $('btn-pin').textContent = 'Add note at ' + tenth(t); var here = $('layers').querySelector('[data-here]'); if (here) here.textContent = 'Start at ' + tenth(t); }
    $('clock').textContent = clock(t) + ' / ' + clock(DATA.duration);
    caption(t);
  }
  function loop() { sync(); if (!video.paused) requestAnimationFrame(loop); }
  function buttons() {
    var on = !video.paused;
    $('pv').classList.toggle('playing', on);
    document.body.classList.toggle('playing-all', on && playingAll);
    $('btn-scene').setAttribute('aria-label', on ? 'Pause' : 'Play this scene');
    $('btn-all').textContent = on && playingAll ? 'Pause' : 'Play all';
  }
  // Four words at a time, following her voice.
  function caption(t) {
    var b = cur(), ws = b.words, i = 0;
    if (REVIEW || !ws.length || CARDS.indexOf(val(b, 'k')) >= 0 && val(b, 'k') !== 'list') { $('pv-cap').textContent = ''; return; }
    ws.forEach(function (w, n) { if (w.s <= t + .05) i = n; });
    var from = Math.floor(i / 4) * 4, html = ws.slice(from, from + 4).map(function (w, n) { return from + n === i ? '<mark>' + esc(w.t) + '</mark>' : esc(w.t); }).join(' ');
    if ($('pv-cap').innerHTML !== html) $('pv-cap').innerHTML = html;
  }

  /* ---------- build once ---------- */
  function options(id, map) { $(id).innerHTML = Object.keys(map).map(function (k) { return '<option value="' + k + '">' + map[k] + '</option>'; }).join('') + '<option value="__own">Type your own…</option>'; }
  function build() {
    $('title').textContent = DATA.title; document.body.classList.add(REVIEW ? 'review' : 'plan');
    if (REVIEW) { $('version').hidden = false; $('version').textContent = DATA.version; }
    options('f-sound', SOUNDS); options('f-transition', CUTS);
    BEATS.forEach(function (b) {
      var li = document.createElement('li'); li.className = 'beat';
      var say = b.words.map(function (w) { return w.t; }).join(' ');
      li.innerHTML = '<button type="button" class="row"><img class="thumb" src="' + esc(b.still) + '" alt=""><span class="row-body"><span class="meta"><span class="mono">' + clock(b.s) + '</span><span class="chip"></span></span>' +
        '<span class="script' + (say ? '' : ' plain') + '">' + esc(say || b.desc) + '</span></span><span class="marks"><span class="m-note">Edited</span><span class="dot" role="img" aria-label="Has a question"></span></span></button>';
      li.firstChild.addEventListener('click', function () { choose(b.n, true); playScene(b); });
      $('beats').appendChild(li); rows[b.n] = li;
      var s = document.createElement('div'); s.className = 'seg'; s.style.flexGrow = b.e - b.s; s.innerHTML = '<i></i>';
      $('segments').appendChild(s); segs[b.n] = s;
    });
    var kinds = Object.keys(KINDS).map(function (k) { return '<button type="button" data-k="' + k + '"' + (FIRST.indexOf(k) < 0 ? ' class="extra"' : '') + '>' + KINDS[k] + '</button>'; }).join('');
    $('treatments').innerHTML = kinds + '<button type="button" id="t-own">Describe your own…</button><button type="button" class="more" id="btn-more"></button>';
  }

  /* ---------- draw ---------- */
  function fill(el, v, fresh) { if ((fresh || el !== document.activeElement) && el.value !== v) el.value = v; }
  function card(k, text) {
    if (!text) return '<p class="pv-none">Nothing on screen yet</p>';
    var parts = text.split(/\s*·\s*|\n/).filter(Boolean), nums = text.match(/\d+%/g);
    if (k === 'list') return parts.map(function (p) { return '<div class="pv-item"><span>' + accent(p) + '</span></div>'; }).join('');
    if (k === 'chart' && nums) {
      var max = Math.max.apply(null, nums.map(parseFloat)) || 1;
      return '<div class="pv-bars">' + nums.map(function (f, i) { return '<div class="pv-bar' + (parseFloat(f) === max ? ' tall' : '') + '"><span>' + f + '</span><i style="height:' + Math.round(parseFloat(f) / max * 80) + 'px"></i><small>' + (parts.length === nums.length ? accent(parts[i].replace(f, '').trim()) : '') + '</small></div>'; }).join('') + '</div>';
    }
    if (k === 'quote' || k === 'chart') return '<p class="pv-quote">' + accent(text) + '</p>';
    var big = k === 'number' ? (text.match(/\d+(\.\d+)?%?/) || [''])[0] : '';
    return (big ? '<p class="pv-big">' + big + '</p>' : '') + '<p class="pv-plain">' + accent(text) + '</p>';
  }
  function custom(field, map, v, fresh) {
    $(field).value = typed(v) ? '__own' : map[v] ? v : 'none';
    $(field + '-custom').hidden = !typed(v); fill($(field + '-custom'), typed(v) ? v.slice(6) : '', fresh);
  }
  function render() {
    var b = cur(), fresh = shown !== b.n, k = val(b, 'k'), text = REVIEW ? '' : trim(val(b, 'onscreen')), own = typed(k), isCard = !REVIEW && (own || CARDS.indexOf(k) >= 0), n = notes(), open = BEATS.filter(isOpen).length;
    shown = b.n;
    $('btn-open').hidden = !open; $('btn-open').textContent = open + (open === 1 ? ' question' : ' questions');
    $('btn-copy').hidden = !n; $('btn-approve').textContent = REVIEW ? 'Approve final' : 'Approve'; $('btn-reel').textContent = trim(state.reel) ? 'Whole-reel note ✓' : 'Whole-reel note';
    BEATS.forEach(function (x) {
      var li = rows[x.n], kx = val(x, 'k'), on = x.n === b.n;
      li.setAttribute('data-k', kx); li.querySelector('.chip').textContent = typed(kx) ? 'Your own' : KINDS[kx];
      li.querySelector('.dot').hidden = !isOpen(x); li.querySelector('.m-note').hidden = !changed(x);
      segs[x.n].setAttribute('data-k', kx); segs[x.n].classList.toggle('flagged', isOpen(x));
      [li.firstChild, segs[x.n]].forEach(function (e) { if (on) e.setAttribute('aria-current', 'true'); else e.removeAttribute('aria-current'); });
    });

    $('pv').setAttribute('data-k', k); $('pv').classList.toggle('has-card', isCard);
    $('pv-head').innerHTML = !isCard && k !== 'label' ? accent(text) : ''; $('pv-head').classList.toggle('low', Boolean(b.textLow));
    $('pv-label').innerHTML = k === 'label' ? accent(text) : ''; $('pv-card').innerHTML = isCard ? card(k, own ? k.slice(6).trim() : text) : '';
    caption(video.currentTime);
    if (!DATA.video) { $('pv-still').hidden = Boolean(b.blank); $('pv-still').src = b.still; $('pv-blank').hidden = !b.blank || isCard || k === 'broll'; $('pv-blank').firstChild.textContent = b.desc; }

    $('d-title').textContent = 'Scene ' + b.n; $('d-desc').textContent = b.desc;
    $('btn-prev').disabled = b === BEATS[0]; $('btn-next').disabled = b === BEATS[BEATS.length - 1];
    $('flag').hidden = !b.question;
    if (b.question) {
      $('d-flag').textContent = b.question.ask;
      $('answers').innerHTML = (b.question.options || []).map(function (o) { return '<button type="button" aria-pressed="' + (val(b, 'answer') === o) + '">' + esc(o) + '</button>'; }).join('');
    }
    fill($('f-note'), val(b, 'note'), fresh);
    $('treatments').querySelectorAll('[data-k]').forEach(function (x) { x.setAttribute('aria-pressed', String(x.getAttribute('data-k') === k)); });
    $('t-own').setAttribute('aria-pressed', String(own)); $('f-k-custom').hidden = !own; fill($('f-k-custom'), own ? k.slice(6) : '', fresh);
    var more = moreOpen || KINDS[k] && FIRST.indexOf(k) < 0;
    $('treatments').classList.toggle('open', Boolean(more)); $('btn-more').textContent = more ? 'Fewer' : 'More';
    fill($('f-onscreen'), plain(val(b, 'onscreen')), fresh); $('f-onscreen').rows = Math.max(1, plain(val(b, 'onscreen')).split('\n').length);
    $('words-block').hidden = !b.words.length || !text;
    $('words').innerHTML = b.words.map(function (w) { return '<button type="button" data-i="' + w.i + '" aria-pressed="' + (w.i === val(b, 'anchor')) + '">' + esc(w.t) + '</button>'; }).join('');
    custom('f-sound', SOUNDS, val(b, 'sound'), fresh); custom('f-transition', CUTS, val(b, 'transition'), fresh);
    $('query-field').hidden = k !== 'broll' && k !== 'split'; fill($('f-query'), val(b, 'query'), fresh);
    if (REVIEW) { if (fresh && document.activeElement && $('layers').contains(document.activeElement)) document.activeElement.blur(); drawLayers(b); }
    place(); buttons();
    try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) { /* optional */ }
    BOARD.onRender.forEach(function (f) { f(); });
  }

  // Wide: player and fields in the right column. Narrow: player pinned on top, fields under the selected scene.
  function place() {
    var put = function (el, to, first) { if (el.parentNode === to) return; var f = el.contains(document.activeElement) ? document.activeElement : null; to.insertBefore(el, first ? to.firstChild : null); if (f) f.focus({ preventScroll: true }); };
    put($('stage'), wide.matches ? $('detail-col') : document.querySelector('.main'), true);
    put($('detail'), wide.matches ? $('detail-col') : rows[state.selected]);
  }
  function choose(n, byHand) {
    var moved = n !== state.selected; if (moved) { openLayer = null; redraw = true; } state.selected = n; render();
    if (!moved) return;
    if (wide.matches || !byHand) rows[n].firstChild.scrollIntoView({ block: 'nearest' }); else rows[n].scrollIntoView({ block: 'start' });
    if (byHand) $('detail').scrollTop = 0;
  }
  // The time under the pointer, shown above the timeline.
  function tip(e) {
    var r = $('track').getBoundingClientRect(), x = Math.max(0, Math.min(r.width, e.clientX - r.left)), t = Math.min(.999, x / r.width) * DATA.duration;
    $('tip').hidden = false; $('tip').textContent = tenth(t); $('tip').style.left = Math.max(22, Math.min(r.width - 22, x)) + 'px';
  }
  function nudge(by) { video.pause(); playingAll = true; stopAt = null; var t = Math.max(0, Math.min(DATA.duration - .05, video.currentTime + by)); video.currentTime = t; if (at(t).n !== state.selected) choose(at(t).n); sync(); }
  function step(d) { var i = BEATS.indexOf(cur()) + d; if (BEATS[i]) { choose(BEATS[i].n, true); playScene(BEATS[i]); } }

  function bind() {
    ['play', 'pause', 'ended'].forEach(function (e) { video.addEventListener(e, function () { buttons(); if (e === 'play') loop(); else if (e === 'ended') playingAll = false; }); });
    video.addEventListener('seeked', sync);
    $('btn-scene').addEventListener('click', function () { if (!video.paused) video.pause(); else if (stopAt !== null || playingAll) start(); else playScene(cur()); });
    $('btn-all').addEventListener('click', playAll);
    var drag = function (e) {
      var r = $('track').getBoundingClientRect(), t = Math.max(0, Math.min(.999, (e.clientX - r.left) / r.width)) * DATA.duration;
      if (!playingAll) stopAt = null;
      video.currentTime = t; choose(at(t).n);
    };
    $('track').addEventListener('pointerdown', function (e) { $('track').setPointerCapture(e.pointerId); video.pause(); playingAll = true; drag(e); });
    $('track').addEventListener('pointermove', function (e) { if ($('track').hasPointerCapture(e.pointerId)) drag(e); tip(e); });
    $('track').addEventListener('pointerdown', tip); $('track').addEventListener('pointerleave', function () { $('tip').hidden = true; });
    // Two fingers on a trackpad, or a mouse wheel, move through the reel.
    $('track').addEventListener('wheel', function (e) {
      var d = Math.abs(e.deltaX) > Math.abs(e.deltaY) ? e.deltaX : e.deltaY; if (!d) return;
      e.preventDefault(); nudge(d / $('track').getBoundingClientRect().width * DATA.duration * .35); tip(e);      // gentle: a full swipe moves a few seconds
    }, { passive: false });
    $('btn-prev').addEventListener('click', function () { step(-1); }); $('btn-next').addEventListener('click', function () { step(1); });

    // Typing or choosing anything holds the picture, so the fields never change under the person's hands.
    $('detail').addEventListener('focusin', function (e) { if (playingAll && !video.paused && /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) video.pause(); });
    $('treatments').addEventListener('click', function (e) {
      var x = e.target.closest('button'); if (!x) return;
      if (x.id === 'btn-more') { moreOpen = !$('treatments').classList.contains('open'); return render(); }
      if (x.id === 't-own') { if (!typed(val(cur(), 'k'))) set('k', 'other:'); return $('f-k-custom').focus(); }
      set('k', x.getAttribute('data-k'));
    });
    $('answers').addEventListener('click', function (e) { var x = e.target.closest('button'); if (x) set('answer', val(cur(), 'answer') === x.textContent ? '' : x.textContent); });
    $('words').addEventListener('click', function (e) { var x = e.target.closest('button'); if (x) set('anchor', Number(x.getAttribute('data-i'))); });
    $('f-k-custom').addEventListener('input', function (e) { set('k', 'other:' + e.target.value); });
    $('f-note').addEventListener('input', function (e) { set('note', e.target.value); });
    $('f-query').addEventListener('input', function (e) { set('query', e.target.value); });
    $('f-onscreen').addEventListener('input', function (e) { set('onscreen', reaccent(e.target.value, cur().onscreen)); });
    [['f-sound', 'sound'], ['f-transition', 'transition']].forEach(function (p) {
      $(p[0]).addEventListener('change', function (e) { var own = e.target.value === '__own'; set(p[1], own ? 'other:' : e.target.value); if (own) $(p[0] + '-custom').focus(); });
      $(p[0] + '-custom').addEventListener('input', function (e) { set(p[1], 'other:' + e.target.value); });
    });
    $('btn-open').addEventListener('click', function () { var b = BEATS.filter(isOpen)[0]; if (b) { video.pause(); playingAll = false; stopAt = null; video.currentTime = b.s + .02; choose(b.n, true); } });
    $('btn-reel').addEventListener('click', function () { video.pause(); $('f-reel').value = state.reel; $('reel-dialog').showModal(); });
    $('f-reel').addEventListener('input', function (e) { state.reel = e.target.value; render(); });
    $('btn-reel-close').addEventListener('click', function () { $('reel-dialog').close(); });
    $('btn-fb-close').addEventListener('click', function () { $('fallback').close(); });
    $('btn-copy').addEventListener('click', function () { send(false); }); $('btn-approve').addEventListener('click', function () { if (!(BOARD.onApprove && BOARD.onApprove())) send(true); });
    document.addEventListener('keydown', function (e) {
      if (e.ctrlKey || e.metaKey || e.altKey || document.querySelector('dialog[open]') || /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) return;
      if (e.key === 'ArrowDown') step(1); else if (e.key === 'ArrowUp') step(-1); else if (e.key === 'ArrowRight') nudge(e.shiftKey ? 1 : .2); else if (e.key === 'ArrowLeft') nudge(e.shiftKey ? -1 : -.2); else if (e.key === ' ' && e.target.tagName !== 'BUTTON') playAll(); else return;
      e.preventDefault();
    });
    wide.addEventListener('change', function () { render(); rows[state.selected].scrollIntoView({ block: wide.matches ? 'nearest' : 'start' }); });
  }

  // A note from outside the fields (the chat): it lands where a typed note would.
  function addNote(text, whole) {
    if (whole) { state.reel = trim(state.reel) ? state.reel + '\n' + text : text; render(); }
    else if (REVIEW) set('pins', pins(cur()).concat([{ t: Math.round(video.currentTime * 10) / 10, text: text }]).sort(function (a, b) { return a.t - b.t; }));
    else set('note', trim(val(cur(), 'note')) ? val(cur(), 'note') + '\n' + text : text);
  }
  // The door for round.js, which adds saved notes, the mic, chat and the round. Without it the page is as it always was.
  var BOARD = window.BOARD = { data: DATA, review: REVIEW, beats: BEATS, onRender: [], cur: function () { return cur(); }, lines: lines, changed: changed,
    reel: function () { return trim(state.reel); }, addNote: addNote, onApprove: null, clock: clock, pause: function () { if (!video.paused) video.pause(); }, send: send };

  function boot(saved) {
    var old = {}; try { old = JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { /* optional */ }
    if (saved && saved.id !== DATA.id) saved = null;      // an open page reloaded onto a newer build: its notes belong to the round before
    state = Object.assign({ selected: BEATS[0].n, beats: {}, reel: '' }, old, saved || {}); state.id = DATA.id;
    if (!beat(state.selected)) state.selected = BEATS[0].n;
    // The cut travels inside the page. As a blob it can be scrubbed.
    if (DATA.video) { var raw = atob(DATA.video), bytes = new Uint8Array(raw.length); for (var i = 0; i < raw.length; i++) bytes[i] = raw.charCodeAt(i);
    video.src = URL.createObjectURL(new Blob([bytes], { type: 'video/mp4' })); video.poster = cur().still; } else $('video').hidden = true;
    build(); bind(); if (REVIEW) bindReview(); render();
    var ready = function () { video.currentTime = cur().s + .02; sync(); };
    if (DATA.video) video.addEventListener('loadedmetadata', ready, { once: true }); else ready();
    rows[state.selected].firstChild.scrollIntoView({ block: 'nearest' });
  }
  window.claude?.hot?.snapshot?.(() => state);
  window.claude?.hot?.ready ? window.claude.hot.ready(boot) : boot(window.claude?.hot?.data ?? {});
})();
