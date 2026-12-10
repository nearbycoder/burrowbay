const $ = id => document.getElementById(id), still = matchMedia('(prefers-reduced-motion: reduce)').matches, rnd = (a, b) => a + Math.random() * (b - a);

// The public TestFlight link, once there is one. Until then the iPhone button says it's coming soon.
const TESTFLIGHT = '';

// ------------------------------------------------------------------ how deep you are
// Each section says how deep it starts. Between two sections the depth slides from one to the next, and the
// bottom of the page is 1,000 m.
const STRATA = [[0, 'Sugar Sand'], [40, 'Driftclay'], [100, 'Smuggler’s Loam'], [180, 'Fossil Reef'], [270, 'Basalt Vents'],
  [370, 'Glowmoss Caverns'], [480, 'Sunken Fleet'], [600, 'Crystal Hollow'], [720, 'Old Machine'], [850, 'The Heartstone']];
const marks = [...document.querySelectorAll('[data-depth]')];
let stops = [];
function measure() {
  stops = marks.map(el => ({ y: el.getBoundingClientRect().top + scrollY, d: +el.dataset.depth }));
  const end = document.documentElement.scrollHeight - innerHeight * .6;
  stops.push({ y: Math.max(end, stops[stops.length - 1].y + 1), d: 1000 });
}
function depthNow() {
  const probe = scrollY + innerHeight * .4;
  if (probe <= stops[0].y) return 0;
  for (let i = 0; i < stops.length - 1; i++) {
    const a = stops[i], b = stops[i + 1];
    if (probe < b.y) return a.d + (b.d - a.d) * (probe - a.y) / (b.y - a.y);
  }
  return 1000;
}
let ticking = false;
function meter() {
  ticking = false;
  const d = Math.max(0, Math.min(1000, depthNow()));
  $('metres').textContent = Math.round(d).toLocaleString('en-US') + ' m';
  $('layer').textContent = scrollY < innerHeight * .3 ? 'The beach' : STRATA.filter(s => s[0] <= d).pop()[1];
  $('bit').style.setProperty('--at', d / 10 + '%');
}
addEventListener('scroll', () => { if (!ticking) { ticking = true; requestAnimationFrame(meter); } }, { passive: true });
addEventListener('resize', () => { measure(); meter(); });
addEventListener('load', () => { measure(); meter(); });
measure();
meter();

// ------------------------------------------------------------------ dig the beach
// Every tap digs a quarter of a metre, the size of one bit of ground in the game, and sometimes turns something up.
const beach = $('beach'), FINDS = ['ore_sea_glass', 'ore_gold', 'ore_doubloon', 'ore_amethyst', 'ore_obsidian', 'ore_glowcap_emerald', 'relic_duck_admiral', 'relic_ammonite'];
let taps = 0;
try { taps = +localStorage.taps || 0; } catch {}
function tally() {
  const m = taps * .25;
  $('dug').textContent = m.toFixed(2) + ' m';
  $('say').textContent = !taps ? 'dug so far. Tap the sand up there to start.'
    : m < 1000 ? `dug so far. Only ${(1000 - m).toLocaleString('en-US', { minimumFractionDigits: 2 })} m to go.${taps > 12 ? ' Old Bess digs faster than a finger.' : ''}`
    : 'dug. You reached the bottom with a finger. Nana would be proud, and a bit worried.';
}
tally();
beach.addEventListener('pointerdown', e => {
  const r = beach.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
  beach.classList.add('used');
  const h = document.createElement('i');
  h.className = 'hole';
  h.style.left = x + 'px';
  h.style.top = y + 'px';
  beach.append(h);
  setTimeout(() => h.remove(), 7000);
  taps++;
  try { localStorage.taps = taps; } catch {}
  tally();
  if (still) return;
  for (let i = 0; i < 9; i++) {
    const g = document.createElement('i'), a = rnd(-Math.PI * .95, -Math.PI * .05), v = rnd(50, 130);
    g.className = 'grain';
    document.body.append(g);
    const at = t => `translate(${e.clientX + Math.cos(a) * v * t}px, ${e.clientY + Math.sin(a) * v * t + 260 * t * t}px)`;
    g.animate([0, .5, 1].map(t => ({ transform: at(t), opacity: 1 - t })), { duration: rnd(450, 700) }).finished.then(() => g.remove());
  }
  if (Math.random() < .45) {
    const f = Object.assign(document.createElement('img'), { className: 'find', src: `img/icons/${FINDS[Math.floor(Math.random() * FINDS.length)]}.webp`, alt: '' });
    document.body.append(f);
    const dx = rnd(-90, 90), spin = rnd(-200, 200);
    const at = t => `translate(${e.clientX - 27 + dx * t}px, ${e.clientY - 27 - 190 * t + 160 * t * t}px) rotate(${spin * t}deg) scale(${.4 + .8 * Math.min(1, t * 3)})`;
    f.animate(Array.from({ length: 11 }, (_, i) => ({ transform: at(i / 10 * 1.2), opacity: i < 8 ? 1 : 0 })), { duration: 1100, easing: 'linear' }).finished.then(() => f.remove());
  }
});

// ------------------------------------------------------------------ the trailer, if there is one yet
const film = $('trailer-video');
film.addEventListener('error', () => $('film').classList.add('none'));
if (film.error) $('film').classList.add('none');

// ------------------------------------------------------------------ Pebble
document.querySelectorAll('.secret .face').forEach(b => b.addEventListener('click', () => {
  const li = b.closest('li'), h = li.querySelector('h3');
  li.classList.toggle('shown');
  h.textContent = li.classList.contains('shown') ? h.dataset.name : '???';
  b.setAttribute('aria-label', li.classList.contains('shown') ? 'Pebble' : 'Reveal who lives down there');
}));

// ------------------------------------------------------------------ screenshots, bigger
const box = $('lightbox'), shots = [...document.querySelectorAll('#gallery img')];
let shown = 0;
function show(i) {
  shown = (i + shots.length) % shots.length;
  $('lightbox-img').src = shots[shown].dataset.full || shots[shown].src;
  $('lightbox-img').alt = shots[shown].alt;
  $('lightbox-cap').textContent = shots[shown].alt;
}
shots.forEach((img, i) => img.closest('button').addEventListener('click', () => { show(i); box.showModal?.(); }));
box.addEventListener('click', e => { if (e.target === box) box.close(); });
box.addEventListener('keydown', e => { if (e.key === 'ArrowRight') show(shown + 1); if (e.key === 'ArrowLeft') show(shown - 1); });

// ------------------------------------------------------------------ the game, in the page
$('start').onclick = () => {
  if (matchMedia('(pointer: coarse)').matches || /Xbox/.test(navigator.userAgent)) return location.assign('play/'); // phones, tablets and consoles need the whole screen
  const f = Object.assign(document.createElement('iframe'), { src: 'play/', title: 'Burrowbay', allow: 'fullscreen; gamepad; autoplay' });
  $('screen').replaceChildren(f);
  const b = Object.assign(document.createElement('button'), { className: 'btn quiet full', type: 'button', textContent: 'Full screen' });
  b.onclick = () => { f.requestFullscreen?.(); f.focus(); };
  if (f.requestFullscreen) $('screen').after(b);
  $('screen').scrollIntoView({ block: 'center' });
  f.onload = () => f.focus();
  measure();
};

// ------------------------------------------------------------------ point at the right download
const ios = $('ios').querySelector('.btn');
if (TESTFLIGHT) ios.href = TESTFLIGHT;
else {
  ios.textContent = 'Coming soon to TestFlight';
  ios.setAttribute('aria-disabled', 'true');
  ios.removeAttribute('href');
}
const u = navigator.userAgent, touchMac = /Macintosh/.test(u) && navigator.maxTouchPoints > 1;
const os = /Android/i.test(u) ? 'android' : /iPhone|iPad|iPod/.test(u) || touchMac ? 'ios' : /Windows/.test(u) ? 'windows' : /Macintosh/.test(u) ? 'mac' : /Linux/.test(u) ? 'linux' : '';
const mine = document.querySelector(`[data-os="${os}"]`);
if (mine) {
  mine.classList.add('mine');
  const a = mine.querySelector('.btn');
  if (a.href) { $('get').href = a.href; $('get').textContent = a.textContent; }
}
if (os === 'android') $('droiddeck').classList.add('mine');

// One tap copies the repo for DroidDeck's Add -> GitHub.
document.querySelectorAll('[data-copy]').forEach(btn => {
  const label = btn.textContent;
  btn.addEventListener('click', () => {
    const text = btn.dataset.copy;
    const done = () => {
      btn.textContent = 'Copied ' + text;
      btn.classList.add('copied');
      clearTimeout(btn._t);
      btn._t = setTimeout(() => { btn.textContent = label; btn.classList.remove('copied'); }, 2400);
    };
    const fallback = () => {
      const ta = Object.assign(document.createElement('textarea'), { value: text, style: 'position:fixed;opacity:0' });
      document.body.append(ta); ta.select(); try { document.execCommand('copy'); } catch {} ta.remove(); done();
    };
    if (navigator.clipboard?.writeText) navigator.clipboard.writeText(text).then(done, fallback);
    else fallback();
  });
});
