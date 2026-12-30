// Study a video that is open in the browser, without downloading it. Paste the whole file into the browser's JavaScript tool, then take a screenshot.
// It lays 24 moments out as one sheet over the page, and measures the pace where the site allows it. Ran on YouTube Shorts and the Meta Ad Library.
// Several videos on the page: put a few words that are written beside the one you want in FIND, such as the advertiser's name. Or set PICK to 1, 2, 3... Reload the page, or run document.getElementById('study-sheet').remove(), to see it again.
const FIND = '', PICK = 0;
const vs = [...document.querySelectorAll('video')].filter(v => v.clientHeight > 80).sort((a, b) => a.getBoundingClientRect().top - b.getBoundingClientRect().top);
// the words beside a video: the largest block around it that holds no other video
const beside = v => { let e = v; while (e.parentElement && e.parentElement.querySelectorAll('video').length === 1) e = e.parentElement; return (e.innerText || '').replace(/\s+/g, ' ').trim(); };
const v = FIND ? vs.find(x => beside(x).toLowerCase().includes(FIND.toLowerCase())) : vs[PICK];
let study;
if (!v) study = FIND && vs.length ? {notFound: FIND, videosHere: vs.map((x, i) => i + ': ' + beside(x).slice(0, 70))} : 'no video on screen: open one, or scroll to it';
else {
  document.getElementById('study-sheet')?.remove(); v.muted = true;
  if (!(v.duration > 0)) { v.preload = 'auto'; v.play().catch(() => {}); await new Promise(r => setTimeout(r, 2500)); }
  v.pause(); const was = v.currentTime, D = v.duration, wide = v.videoWidth > v.videoHeight, C = wide ? 6 : 8, N = 24, W = Math.min(1100, innerWidth - 4), w = Math.floor(W / C), h = Math.round(w * v.videoHeight / v.videoWidth);
  const go = t => new Promise(r => { const k = setTimeout(r, 1500); v.addEventListener('seeked', () => { clearTimeout(k); setTimeout(r, 50); }, {once: true}); v.currentTime = t; });
  const c = Object.assign(document.createElement('canvas'), {id: 'study-sheet', width: C * w, height: Math.ceil(N / C) * (h + 4)}), x = c.getContext('2d'); c.style.cssText = 'position:fixed;left:0;top:0;z-index:2147483647;background:#fff';
  for (let i = 0; i < N; i++) { const t = (i + .5) * D / N, X = (i % C) * w, Y = Math.floor(i / C) * (h + 4); await go(t); x.drawImage(v, X, Y, w - 3, h); x.fillStyle = '#000a'; x.fillRect(X, Y, 44, 18); x.fillStyle = '#fff'; x.font = '13px sans-serif'; x.fillText(t.toFixed(1), X + 5, Y + 13); }
  study = {title: document.title, beside: beside(v).slice(0, 160), seconds: +D.toFixed(1), size: v.videoWidth + 'x' + v.videoHeight, videosOnPage: vs.length};
  try {      // pace: a cut changes the mix of colours at once and by much more than its neighbours do; a moving camera changes it slowly. Some sites block this; the sheet still works.
    const s = Object.assign(document.createElement('canvas'), {width: 36, height: 64}).getContext('2d', {willReadFrequently: true}), end = Math.min(D, 45), diff = []; let last = null;
    for (let t = 0; t < end; t += .25) { await go(t); s.drawImage(v, 0, 0, 36, 64); const p = s.getImageData(0, 0, 36, 64).data, g = new Array(96).fill(0); for (let i = 0; i < p.length; i += 4) { const half = i < p.length / 2 ? 0 : 48; for (let k = 0; k < 3; k++) g[half + k * 16 + (p[i + k] >> 4)]++; } if (last) diff.push([t, g.reduce((n, q, i) => n + Math.abs(q - last[i]), 0) / (36 * 64 * 6)]); last = g; }
    const cuts = diff.filter(([t, d], i) => { const near = diff.slice(Math.max(0, i - 4), i + 5).filter(q => q[0] !== t).map(q => q[1]).sort((m, n) => m - n), mid = near[Math.floor(near.length / 2)] || 0; return d > .22 && d > 2 * mid && d >= Math.max(diff[i - 1]?.[1] || 0, diff[i + 1]?.[1] || 0); }).map(q => q[0]);
    study.cutsAbout = cuts; study.averageShot = +(end / (cuts.length + 1)).toFixed(1); study.cutsInFirst3s = cuts.filter(t => t <= 3).length; study.note = 'estimate: misses dissolves and similar-looking shots; trust the sheet';
  } catch (e) { study.pace = 'this site hides the picture data: count cuts from the sheet'; }
  v.currentTime = was; document.body.appendChild(c);
}
study
