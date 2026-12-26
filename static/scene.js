/* Layered painterly renderer for the garden (zero assets, zero build).
   Replaces window.drawGarden / window.updateTargets; reads the globals state, events, resPos, selectedResId.
   Layers: sky + ground (cached) -> structures (y-sorted with residents) -> particles -> light -> labels/bubbles. */
(() => {
  const W = 880, H = 540, TAU = Math.PI * 2, HUB = { x: 396, y: 372 };
  const SERIF = '"Songti SC","Noto Serif SC","STSong","Noto Serif CJK SC",serif';
  const SANS = '-apple-system,"PingFang SC","Noto Sans CJK SC",sans-serif';
  const AT = { sand_court: [220, 162], koi_pond: [546, 154], tea_pavilion: [396, 302], bamboo_path: [724, 316],
    book_hut: [142, 388], rain_veranda: [578, 436], noticeboard: [388, 106], gallery_easel: [752, 112] };
  // standing spots, relative to the zone anchor (in front of the structure, never on top of each other)
  const SLOTS = {
    sand_court: [[-62, 40], [62, 42], [0, 52], [-96, 4], [98, 6], [28, -34]],
    koi_pond: [[-70, 62], [68, 60], [0, 74], [-124, 24], [122, 22], [2, -4]],
    tea_pavilion: [[-28, 22], [28, 22], [0, 40], [-66, 36], [66, 36], [0, 8]],
    bamboo_path: [[-34, 44], [22, 50], [-72, 22], [66, 36], [-6, 22], [96, 58]],
    book_hut: [[-22, 40], [30, 42], [70, 28], [-66, 36], [4, 66], [88, 58]],
    rain_veranda: [[-40, 10], [8, 16], [52, 10], [-82, 30], [92, 30], [6, 46]],
    noticeboard: [[-44, 30], [42, 32], [0, 46], [-86, 18], [80, 16], [4, 76]],
    gallery_easel: [[-52, 30], [52, 32], [-4, 56], [-96, 16], [90, 6], [52, 68]],
  };
  const LIGHTS = [[332, 342, 52], [462, 342, 52], [120, 398, 46], [392, 262, 40], [686, 470, 50], [70, 214, 44], [610, 408, 38]];
  const PHASE = { // sky top, sky bottom, ground, moss, ambient tint (multiply), darkness
    dawn: ['#3d4466', '#d99a86', '#596552', '#4d6647', [236, 205, 205], 0.35],
    morning: ['#7ea3b5', '#dbe3d3', '#6e7a5c', '#587a4a', [255, 252, 242], 0],
    afternoon: ['#739bb8', '#efd9ab', '#777a58', '#657a44', [255, 242, 218], 0],
    dusk: ['#2f2c55', '#e0825c', '#5d5348', '#4d5a3c', [232, 178, 158], 0.6],
    night: ['#070b18', '#1c2a44', '#3a4746', '#2f4a3c', [112, 134, 190], 1],
  };
  const SEASON = [ // leaf colours, particle colour, count
    { zh: '春', leaf: ['#e9a8bd', '#f6c6d3', '#d98ca6'], p: '#f7c5d5', n: 34, vy: 22 },
    { zh: '夏', leaf: ['#4f8a55', '#69a25f', '#3f7249'], p: '#b7e4a8', n: 8, vy: 12 },
    { zh: '秋', leaf: ['#c4512c', '#e07b2f', '#a93a2a'], p: '#e8702a', n: 30, vy: 30 },
    { zh: '冬', leaf: ['#d5dde2', '#eef2f4', '#b7c4cc'], p: '#f4f8fb', n: 90, vy: 26 },
  ];

  const canvas = document.getElementById('gardenCanvas');
  // other maps live in town.js / mountain.js (brushes: mapkit.js); the garden is drawn here
  const others = window.ZEN_MAPS || {};
  window.curMap = window.curMap || 'garden';
  const mapOfZone = id => state?.zones.find(z => z.id === id)?.map || 'garden';
  const here = id => mapOfZone(id) === window.curMap;
  window.onThisMap = here;
  for (const m of Object.values(others)) Object.assign(AT, m.at);
  const slotsFor = id => SLOTS[id] || [[-30, 34], [30, 36], [0, 52], [-66, 24], [64, 26], [4, 16]];
  const hubFor = id => others[mapOfZone(id)]?.hub || HUB;
  const BADGE = { work: '⚒️', slack_off: '🐟', nap_on_job: '💤', commute: '🏃', skip_work: '🙅', play_hooky: '🎈', shift_report: '📋' };
  const JOB_POSE = { chamian: 'pour', shizhou: 'tinker', fengling: 'tinker', moqian: 'write', shuyu: 'write', xingchi: 'write' };
  const rand = (seed => () => (seed = (seed * 16807) % 2147483647) / 2147483647)(1234);
  const R = (a, b) => a + rand() * (b - a);
  const specks = Array.from({ length: 1500 }, () => [R(0, W), R(70, H), R(0.5, 1.8), rand()]);
  const tufts = Array.from({ length: 150 }, () => [R(0, W), R(84, H), R(3, 7), R(-1, 1)]);
  const leaves = Array.from({ length: 90 }, () => [R(-1, 1), R(-1, 1), R(2.5, 5), rand()]);
  const stars = Array.from({ length: 70 }, () => [R(0, W), R(2, 62), R(0.4, 1.3), R(0, TAU)]);
  const flakes = Array.from({ length: 90 }, () => ({ x: R(0, W), y: R(0, H), ph: R(0, TAU), z: R(0.6, 1.4) }));
  const drops = Array.from({ length: 150 }, () => ({ x: R(0, W + 80), y: R(0, H), v: R(420, 640), l: R(9, 18) }));
  const flies = Array.from({ length: 26 }, () => ({ x: R(40, 840), y: R(120, 500), ph: R(0, TAU), r: R(12, 40) }));
  const koi = Array.from({ length: 7 }, (_, i) => ({ a: i * 0.9, rx: R(38, 98), ry: R(16, 44), s: R(0.22, 0.5) * (i % 3 ? 1 : -1),
    col: ['#f27a2a', '#f7efe0', '#e4492f', '#f2b13a'][i % 4] }));

  let ctx2 = canvas.getContext('2d'), dpr = 1, last = 0, t = 0, dt = 0;
  let cache = null, skyCache = null, cacheKey = '', hover = null, rake = null, lastRake = null;
  let amb = null; // smoothed ambient [r,g,b,darkness]
  let shownMap = window.curMap, fadeFrom = -1; // map switch fade
  const walk = {}; // id -> {zone, path, face, moving}

  const rgba = (c, a) => `rgba(${c[0]},${c[1]},${c[2]},${a})`;
  function fill(g, col) { g.fillStyle = col; g.fill(); }
  function line(g, col, w) { g.strokeStyle = col; g.lineWidth = w; g.stroke(); }
  function ell(g, x, y, rx, ry, col, rot = 0) { g.beginPath(); g.ellipse(x, y, rx, ry, rot, 0, TAU); if (col) fill(g, col); }
  function poly(g, pts, col) { g.beginPath(); pts.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.closePath(); if (col) fill(g, col); }
  function box(g, x, y, w, h, r, col) {
    g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r);
    g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath(); if (col) fill(g, col);
  }
  function path(g, pts, col, w) { g.beginPath(); pts.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); line(g, col, w); }
  const zoneState = id => state?.zones.find(z => z.id === id)?.state || {};
  const seasonNow = () => SEASON[Math.floor(((state?.sim_day || 1) - 1) / 7) % 4];
  const wet = () => state?.weather === 'rain' || state?.weather === 'sunshower';

  // ---------------------------------------------------------------- static background (cached)
  function rock(g, x, y, rx, ry) {
    ell(g, x + 3, y + ry * 0.6, rx * 1.1, ry * 0.55, 'rgba(0,0,0,.28)');
    poly(g, [[x - rx, y + ry * .5], [x - rx * .7, y - ry * .6], [x - rx * .1, y - ry], [x + rx * .6, y - ry * .7], [x + rx, y + ry * .4], [x + rx * .3, y + ry * .75], [x - rx * .5, y + ry * .75]], '#5b625f');
    poly(g, [[x - rx * .7, y - ry * .6], [x - rx * .1, y - ry], [x + rx * .6, y - ry * .7], [x + rx * .1, y - ry * .35]], '#7a817b');
    ell(g, x - rx * .25, y - ry * .65, rx * .42, ry * .2, '#6d8a4a', -0.2);
  }

  function canopy(g, x, y, r, season, trunk = true) {
    if (trunk) {
      ell(g, x + 8, y + r * 1.25, r * .9, r * .25, 'rgba(0,0,0,.25)');
      path(g, [[x + 2, y + r * 1.25], [x - 3, y + r * .5], [x + 4, y]], '#4a3628', Math.max(4, r / 6));
      path(g, [[x - 2, y + r * .55], [x - r * .5, y]], '#4a3628', 3);
    }
    for (const [lx, ly, s, c] of leaves) ell(g, x + lx * r, y + ly * r * .62, s * r / 26, s * r / 34, season.leaf[Math.floor(c * 3)]);
  }

  function ridge(g, base, amp, col, seed) {
    g.beginPath(); g.moveTo(0, 90);
    for (let x = 0; x <= W; x += 22) g.lineTo(x, base - Math.abs(Math.sin(x * 0.011 + seed) + Math.sin(x * 0.027 + seed * 3) * .45) * amp);
    g.lineTo(W, 90); g.closePath(); fill(g, col);
  }

  function paintBackground(g, phase) {
    const [top, low, ground, moss] = PHASE[phase], season = seasonNow(), winter = season.zh === '冬';
    let gr = g.createLinearGradient(0, 0, 0, 72);
    gr.addColorStop(0, top); gr.addColorStop(1, low); g.fillStyle = gr; g.fillRect(0, 0, W, 72);
    ridge(g, 62, 26, 'rgba(62,76,96,.45)', 1.3);
    ridge(g, 68, 17, 'rgba(36,50,60,.7)', 4.1);
    g.fillStyle = winter ? '#8d979b' : ground; g.fillRect(0, 70, W, H - 70);
    for (let i = 0; i < 38; i++) { // ink-wash moss patches
      const [x, y] = specks[i * 7], rr = 30 + specks[i * 11][2] * 34;
      gr = g.createRadialGradient(x, y, 4, x, y, rr);
      gr.addColorStop(0, winter ? 'rgba(235,240,244,.55)' : moss + 'cc'); gr.addColorStop(1, winter ? 'rgba(235,240,244,0)' : moss + '00');
      g.fillStyle = gr; ell(g, x, y, rr * 1.4, rr * .8); g.fill();
    }
    for (const [x, y, r, v] of specks) ell(g, x, y, r, r * .7, v > .5 ? 'rgba(255,250,225,.10)' : 'rgba(10,15,10,.16)');
    for (const [x, y, h, k] of tufts) {
      g.strokeStyle = winter ? 'rgba(120,128,120,.7)' : 'rgba(150,178,100,.55)'; g.lineWidth = 1;
      g.beginPath(); g.moveTo(x - 3, y - h * .7); g.lineTo(x, y); g.lineTo(x + k, y - h); g.moveTo(x, y); g.lineTo(x + 4, y - h * .6); g.stroke();
    }
    // garden wall with tiled cap
    g.fillStyle = '#b9ab90'; g.fillRect(0, 66, W, 14);
    g.fillStyle = 'rgba(0,0,0,.22)'; g.fillRect(0, 80, W, 4);
    g.fillStyle = winter ? '#e9eef1' : '#343c42'; g.fillRect(0, 60, W, 7);
    for (let x = 0; x < W; x += 11) ell(g, x + 5, 67, 4.5, 3, '#2a3136');
    // stepping stones from the central hub
    for (const [ax, ay] of Object.values(AT)) {
      const d = Math.hypot(ax - HUB.x, ay + 36 - HUB.y), n = Math.floor(d / 24);
      for (let i = 1; i < n; i++) {
        const k = i / n, x = HUB.x + (ax - HUB.x) * k + Math.sin(i * 2.1) * 5, y = HUB.y + (ay + 36 - HUB.y) * k + Math.cos(i * 1.7) * 3;
        ell(g, x + 1, y + 2, 9, 5.5, 'rgba(0,0,0,.25)', Math.sin(i) * .4);
        ell(g, x, y, 9, 5.5, '#a3a190', Math.sin(i) * .4);
      }
    }
    // trees and rocks framing the courtyard
    canopy(g, 44, 118, 46, season); canopy(g, 842, 224, 40, season); canopy(g, 286, 462, 44, season);
    canopy(g, 36, 492, 36, season, false); canopy(g, 846, 512, 44, season, false); canopy(g, 562, 80, 24, SEASON[1]);
    rock(g, 326, 500, 22, 14); rock(g, 352, 510, 11, 8); rock(g, 812, 420, 18, 13); rock(g, 36, 300, 16, 11);
    // small stream and lotus basin
    ell(g, 794, 472, 30, 15, '#5b625f'); ell(g, 794, 470, 23, 10, '#2c5866');
    for (const [x, y] of LIGHTS.slice(0, 2).concat([LIGHTS[4], LIGHTS[5]])) stoneLantern(g, x, y);
    paintSand(g);
    paintPondBed(g);
  }

  function stoneLantern(g, x, y) {
    ell(g, x + 3, y + 22, 13, 4, 'rgba(0,0,0,.3)');
    box(g, x - 8, y + 16, 16, 6, 2, '#8b8d83'); box(g, x - 3, y + 6, 6, 12, 1, '#a3a498');
    box(g, x - 8, y - 6, 16, 13, 2, '#989a8f'); box(g, x - 4, y - 3, 8, 7, 1, '#5a4a2a');
    poly(g, [[x - 13, y - 5], [x, y - 15], [x + 13, y - 5]], '#6c6f68'); ell(g, x, y - 15, 3, 3, '#8b8d83');
  }

  function paintSand(g) {
    const s = zoneState('sand_court').sand, rain = s === 'rain_washed';
    box(g, 108, 96, 226, 140, 10, 'rgba(0,0,0,.28)');
    box(g, 104, 90, 228, 142, 8, '#6a5138');
    box(g, 110, 96, 216, 130, 4, rain ? '#a8a595' : '#ded6bd');
    g.save(); box(g, 110, 96, 216, 130, 4); g.clip();
    if (rain) {
      for (let i = 0; i < 40; i++) { const [x, y, r] = specks[i * 3 + 5]; ell(g, 114 + x % 208, 100 + y % 122, r * 5, r * 2.2, 'rgba(90,100,100,.22)'); }
    } else {
      const groove = draw => { g.beginPath(); draw(); line(g, 'rgba(120,105,75,.42)', 1.3); g.save(); g.translate(0, 1.7); g.beginPath(); draw(); line(g, 'rgba(255,252,238,.75)', 1); g.restore(); };
      for (let y = 101; y < 226; y += 8) groove(() => { g.moveTo(110, y); for (let x = 110; x <= 326; x += 12) g.lineTo(x, y + Math.sin(x * .045) * 2.4); });
      ell(g, 190, 150, 46, 32, '#ded6bd'); ell(g, 278, 184, 34, 24, '#ded6bd');
      if (s === 'raked_spiral') groove(() => { for (let a = 0; a < 26; a += .15) { const r = 8 + a * 1.5; g.lineTo(190 + Math.cos(a) * r * 1.15, 150 + Math.sin(a) * r * .75); } });
      else for (let i = 0; i < 4; i++) groove(() => g.ellipse(190, 150, 24 + i * 7.5, 15 + i * 5.5, 0, 0, TAU));
      for (let i = 0; i < 3; i++) groove(() => g.ellipse(278, 184, 15 + i * 7, 10 + i * 5, 0, 0, TAU));
    }
    if (s === 'footprinted') for (let i = 0; i < 9; i++) ell(g, 130 + i * 21, 204 - i * 9 + (i % 2) * 9, 5.5, 3.2, 'rgba(95,75,50,.6)', -.4);
    g.restore();
    rock(g, 186, 148, 20, 16); rock(g, 208, 156, 10, 8); rock(g, 278, 182, 14, 12);
  }

  function pondShape(g, grow) {
    g.beginPath();
    for (let i = 0; i <= 40; i++) {
      const a = i / 40 * TAU, k = 1 + Math.sin(a * 3 + 1) * .06 + Math.sin(a * 5) * .035;
      const x = 548 + Math.cos(a) * (116 + grow) * k, y = 156 + Math.sin(a) * (62 + grow) * k;
      i ? g.lineTo(x, y) : g.moveTo(x, y);
    }
    g.closePath();
  }
  function paintPondBed(g) {
    pondShape(g, 9); fill(g, '#55594f');
    for (let i = 0; i < 30; i++) {
      const a = i / 30 * TAU, k = 1 + Math.sin(a * 3 + 1) * .06 + Math.sin(a * 5) * .035;
      ell(g, 548 + Math.cos(a) * 121 * k, 156 + Math.sin(a) * 67 * k, 8 + (i % 3) * 3, 5 + (i % 2) * 2, i % 2 ? '#8a8d80' : '#73776c', Math.atan2(Math.cos(a) * 67, -Math.sin(a) * 121));
    }
  }

  // ---------------------------------------------------------------- animated scenery
  function pond(night) {
    const g = ctx;
    pondShape(g, 0);
    const gr = g.createRadialGradient(530, 140, 10, 548, 156, 125);
    gr.addColorStop(0, night ? '#1b3a5c' : '#3f8a8c'); gr.addColorStop(1, night ? '#081625' : '#17454f');
    fill(g, gr);
    g.save(); pondShape(g, 0); g.clip();
    if (night) for (let i = 0; i < 16; i++) { const s = stars[i]; ell(g, 440 + (s[0] % 220), 100 + s[1] * 1.8, s[2] * .8, s[2] * .8, `rgba(220,232,255,${.25 + .35 * Math.abs(Math.sin(t + s[3]))})`); }
    for (let i = 0; i < 6; i++) {
      const y = 112 + i * 17, x = 470 + ((t * 9 + i * 57) % 170);
      path(g, [[x - 22, y], [x, y - 1.5], [x + 24, y]], 'rgba(200,240,245,.16)', 1.4);
    }
    const count = zoneState('koi_pond').koi_count || 7, fed = zoneState('koi_pond').koi_fed;
    koi.slice(0, Math.min(count, 7)).forEach(k => {
      const a = k.a + t * k.s, pull = fed ? .35 : 1;
      const pos = q => [548 + (fed ? -34 : 0) + Math.cos(q) * k.rx * pull, 160 + (fed ? 16 : 0) + Math.sin(q * 1.3) * k.ry * pull];
      const [x, y] = pos(a), [nx, ny] = pos(a + .03 * Math.sign(k.s)), ang = Math.atan2(ny - y, nx - x);
      g.save(); g.translate(x, y); g.rotate(ang);
      ell(g, 2, 5, 9, 3, 'rgba(0,0,0,.25)');
      const wag = Math.sin(t * 7 + k.a) * 3;
      poly(g, [[-7, 0], [-14, -4 + wag], [-12, wag], [-14, 4 + wag]], k.col);
      ell(g, 0, 0, 9.5, 3.6, k.col); ell(g, 1, -.5, 3.5, 2, k.col === '#f7efe0' ? '#e4492f' : '#fff3df');
      g.restore();
    });
    for (let i = 0; i < 3; i++) {
      const k = (t * .35 + i / 3) % 1, x = 500 + i * 46, y = 148 + (i % 2) * 30;
      ell(g, x, y, 4 + k * 22, 2 + k * 10); line(g, `rgba(205,238,245,${.4 * (1 - k)})`, 1.2);
    }
    for (const [x, y, r, flower] of [[470, 182, 11, 1], [488, 192, 7, 0], [628, 132, 9, 0], [642, 148, 12, 1]]) {
      const yy = y + Math.sin(t + x) * .8;
      g.beginPath(); g.moveTo(x, yy); g.ellipse(x, yy, r, r * .55, 0, .45, TAU - .1); g.closePath(); fill(g, '#4c8250');
      if (flower) { for (let i = -2; i <= 2; i++) ell(g, x + i * 2.4, yy - 4 + Math.abs(i), 2, 5, '#f4b7c6', i * .35); ell(g, x, yy - 2, 2, 1.6, '#f9d56a'); }
    }
    g.restore();
    // arched vermilion bridge
    g.lineCap = 'round';
    const arch = (dy, col, w) => { g.beginPath(); g.moveTo(474, 160 + dy); g.quadraticCurveTo(548, 106 + dy, 622, 160 + dy); line(g, col, w); };
    arch(22, 'rgba(0,0,0,.25)', 14); arch(3, '#7c2d22', 17); arch(0, '#b9493a', 12);
    for (let i = 0; i <= 6; i++) {
      const u = i / 6, x = 474 + u * 148, y = 160 - 108 * u * (1 - u);
      path(g, [[x, y - 3], [x, y - 17]], '#8e3327', 3); ell(g, x, y - 18, 2.6, 2.6, '#d7a84a');
    }
    arch(-14, '#c95744', 3.5); g.lineCap = 'butt';
  }

  function roof(g, cx, y, w, h, col, season) {
    g.beginPath(); g.moveTo(cx - w / 2 - 10, y + h - 4);
    g.quadraticCurveTo(cx - w / 2 + 14, y + h - 9, cx - w * .24, y); g.lineTo(cx + w * .24, y);
    g.quadraticCurveTo(cx + w / 2 - 14, y + h - 9, cx + w / 2 + 10, y + h - 4);
    g.quadraticCurveTo(cx, y + h + 7, cx - w / 2 - 10, y + h - 4); g.closePath(); fill(g, col);
    g.save(); g.clip();
    for (let x = -w / 2; x <= w / 2; x += 9) path(g, [[cx + x * .45, y], [cx + x * 1.12, y + h + 6]], 'rgba(0,0,0,.25)', 2);
    if (season.zh === '冬') { g.fillStyle = 'rgba(240,245,248,.82)'; g.fillRect(cx - w, y, w * 2, h * .45); }
    g.restore();
    box(g, cx - w * .27, y - 4, w * .54, 6, 3, '#232a2e');
  }

  function teaPavilion() {
    const g = ctx, st = zoneState('tea_pavilion'), s = seasonNow();
    ell(g, 398, 338, 74, 15, 'rgba(0,0,0,.3)');
    box(g, 332, 296, 128, 34, 4, '#8a6445'); box(g, 332, 326, 128, 8, 2, '#57402d');
    for (let x = 342; x < 456; x += 13) path(g, [[x, 298], [x, 326]], 'rgba(40,25,15,.35)', 1);
    for (const x of [340, 452]) box(g, x - 3, 244, 6, 80, 1, '#5b3f2c');
    box(g, 370, 290, 52, 16, 3, '#4a3224'); // low table
    ell(g, 388, 291, 10, 8, '#262a2c'); box(g, 384, 280, 8, 4, 2, '#3b4144'); path(g, [[396, 289], [405, 284]], '#262a2c', 3);
    for (let i = 0; i < Math.min(st.cups || 3, 4); i++) ell(g, 403 + i * 6, 296 + (i % 2) * 3, 2.8, 2.4, '#d9c7a3');
    if (st.tea_pot && !['cold', 'empty'].includes(st.tea_pot)) for (let i = 0; i < 3; i++) {
      const k = (t * .45 + i / 3) % 1, y = 278 - k * 30, x = 388 + Math.sin(k * 6 + i * 2) * 5 + i * 3;
      ell(g, x, y, 2 + k * 4, 3 + k * 4, `rgba(255,250,240,${.34 * (1 - k)})`);
    }
    roof(g, 396, 222, 140, 34, '#3f5b55', s);
  }

  function bamboo(back) {
    const g = ctx, st = zoneState('bamboo_path'), windy = state?.weather === 'breeze' || wet() ? 2.4 : 1;
    const xs = back ? [668, 692, 716, 742, 766, 788, 806] : [648, 800, 818];
    xs.forEach((x, i) => {
      const base = back ? 318 + (i % 3) * 7 : 350 + i * 5, top = base - (back ? 118 : 138) - (i * 23) % 26;
      const sway = Math.sin(t * 1.3 + x) * 3 * windy;
      let px = x, py = base;
      for (let j = 1; j <= 5; j++) {
        const k = j / 5, nx = x + sway * k * k, ny = base + (top - base) * k;
        path(g, [[px, py], [nx, ny + 2]], back ? '#47785a' : '#5f9a68', back ? 4 : 5.5);
        path(g, [[nx - 3.5, ny + 1], [nx + 3.5, ny + 1]], '#a8c98a', 1.6);
        if (j > 2) for (const d of [-1, 1]) ell(g, nx + d * (9 + (j + i) % 3 * 2), ny + 3 + d * 2, 9, 2.3, back ? '#4f8760' : '#76ad6c', d * .45 + Math.sin(t * 2 * windy + i + j) * .09);
        px = nx; py = ny;
      }
    });
    if (back) { // wind chime on a crooked branch
      path(g, [[690, 240], [722, 228], [750, 238]], '#4a3628', 3.5);
      const swing = st.chime === 'tangled' ? .5 : Math.sin(t * (st.chime === 'chiming' ? 5 : 1.4)) * (st.chime === 'chiming' ? .28 : .08);
      g.save(); g.translate(728, 230); g.rotate(swing);
      path(g, [[0, 0], [0, 10]], '#ccc', 1); ell(g, 0, 14, 7, 6, '#c89b3c');
      for (const d of [-5, 0, 5]) path(g, [[d, 18], [d, 30 + (d ? 0 : 6)]], '#e0bd6a', 2);
      box(g, -3, 39, 6, 13, 1, '#f1e6c8'); g.restore();
      if (st.chime === 'chiming') for (let i = 0; i < 3; i++) {
        const k = (t * .8 + i / 3) % 1;
        g.font = '12px serif'; g.fillStyle = `rgba(255,226,150,${1 - k})`; g.fillText('♪', 740 + i * 9, 248 - k * 34);
      }
    }
  }

  function bookHut(dark) {
    const g = ctx, lit = zoneState('book_hut').lantern === 'lit' || dark > .4;
    ell(g, 142, 428, 68, 12, 'rgba(0,0,0,.32)');
    box(g, 90, 362, 104, 62, 3, '#76553c');
    for (let y = 372; y < 422; y += 10) path(g, [[90, y], [194, y]], 'rgba(40,22,12,.35)', 1);
    const win = lit ? '#ffd27a' : '#3b4a52';
    for (const x of [100, 164]) { box(g, x, 376, 22, 24, 2, win); path(g, [[x + 11, 376], [x + 11, 400]], '#3d2b1e', 1.5); path(g, [[x, 388], [x + 22, 388]], '#3d2b1e', 1.5); }
    box(g, 130, 380, 26, 44, 2, '#3d2b1e'); ell(g, 151, 402, 2, 2, '#d7a84a');
    roof(g, 142, 326, 126, 42, '#4b4a52', seasonNow());
    for (let i = 0; i < 4; i++) box(g, 198, 418 - i * 5, 17 - (i % 2) * 3, 4, 1, ['#8d4b43', '#4b6a7a', '#b39a62', '#56704c'][i]);
  }

  function veranda() {
    const g = ctx, n = zoneState('rain_veranda').umbrellas ?? 2;
    ell(g, 580, 470, 90, 12, 'rgba(0,0,0,.3)');
    poly(g, [[506, 428], [648, 428], [662, 462], [494, 462]], '#90694a');
    for (let i = 0; i <= 8; i++) path(g, [[506 + i * 17.7, 428], [494 + i * 21, 462]], 'rgba(45,28,16,.35)', 1);
    box(g, 494, 461, 168, 8, 2, '#5b3f2c');
    for (const [x, c] of [[534, '#8d4b43'], [580, '#4b6a7a'], [624, '#8a7a45']]) { ell(g, x, 449, 16, 7.5, c); ell(g, x, 447, 11, 4.5, 'rgba(255,255,255,.1)'); }
    for (const x of [510, 646]) box(g, x - 3, 388, 6, 44, 1, '#5b3f2c');
    roof(g, 578, 366, 150, 30, '#554b44', seasonNow());
    for (let i = 0; i < n; i++) {
      const x = 668 + i * 11;
      path(g, [[x, 458], [x + 5, 408]], '#6a4a30', 2.2); poly(g, [[x + 6, 412], [x - 2, 440], [x + 9, 441]], i ? '#4b6a7a' : '#b9493a');
    }
    if (wet()) for (let i = 0; i < 9; i++) { const k = (t * 1.4 + i * .31) % 1; ell(g, 506 + i * 18, 398 + k * 70, 1.1, 2.6, `rgba(190,225,250,${.8 - k * .6})`); }
  }

  function noticeboard() {
    const g = ctx;
    ell(g, 390, 132, 46, 7, 'rgba(0,0,0,.3)');
    for (const x of [354, 420]) box(g, x, 84, 6, 48, 1, '#4f3826');
    box(g, 350, 88, 80, 34, 3, '#8a6445');
    const n = Math.min(state?.notices?.length || 1, 5);
    for (let i = 0; i < n; i++) {
      g.save(); g.translate(361 + i * 14.5, 104 + (i % 2) * 2); g.rotate(Math.sin(i * 4) * .12 + Math.sin(t * 2 + i) * .02);
      box(g, -6, -10, 12, 19, 1, i === 0 ? '#fff3c4' : '#e9dfc6');
      for (let j = -5; j < 6; j += 3.5) path(g, [[-4, j], [3, j]], 'rgba(60,50,40,.5)', .8);
      ell(g, 0, -9, 1.6, 1.6, '#b9493a'); g.restore();
    }
    roof(g, 390, 72, 92, 15, '#3b4347', seasonNow());
  }

  function easel() {
    const g = ctx, has = state?.items.some(i => i.zone_id === 'gallery_easel' && i.image_path);
    ell(g, 752, 146, 30, 6, 'rgba(0,0,0,.3)');
    path(g, [[726, 146], [752, 76], [778, 146]], '#76553c', 4); path(g, [[752, 80], [756, 140]], '#5b3f2c', 3);
    box(g, 728, 88, 48, 36, 2, '#4f3826'); box(g, 731, 91, 42, 30, 1, '#efe6cf');
    if (has) { ell(g, 763, 99, 5, 5, '#e07b2f'); poly(g, [[731, 121], [746, 100], [756, 112], [763, 106], [773, 121]], '#47785a'); }
    else path(g, [[737, 112], [748, 104], [757, 109], [767, 101]], 'rgba(60,60,60,.35)', 1.5);
    path(g, [[726, 126], [778, 126]], '#76553c', 4);
  }

  // ---------------------------------------------------------------- shadows, poses, action animations
  // the light comes from where celestial() draws the sun / moon, so shadows swing across the day
  function lightDir() {
    const [h, m] = (state?.sim_time || '12:00').split(':').map(Number), hour = h + m / 60;
    const day = hour >= 6 && hour < 18, k = ((hour - (day ? 6 : 18) + 24) % 24) / 12;
    const lean = (0.5 - k) * 2; // sun on the left (morning) throws shadows to the right
    const soft = wet() || state?.weather === 'mist' ? .5 : 1;
    return { lean, len: .25 + Math.abs(lean) * .75, alpha: (day ? .34 : .2) * soft };
  }
  function castShadow(g, x, footY, width, height) {
    const { lean, len, alpha } = lightDir(), reach = lean * len * height * .6;
    const rx = width / 2 + Math.abs(reach) / 2, ry = Math.max(3, width * .13);
    g.save(); g.translate(x + reach / 2, footY + ry * .3); g.scale(rx / ry, 1);
    const gr = g.createRadialGradient(0, 0, ry * .2, 0, 0, ry);
    gr.addColorStop(0, `rgba(10,12,18,${alpha})`); gr.addColorStop(1, 'rgba(10,12,18,0)');
    g.fillStyle = gr; ell(g, 0, 0, ry, ry); g.fill(); g.restore();
  }
  const STRUCTURES = [[396, 334, 140, 100], [142, 426, 124, 88], [578, 466, 164, 80], [390, 132, 88, 56], [752, 146, 56, 60],
    [44, 172, 70, 90], [842, 270, 64, 78], [286, 508, 66, 84], [728, 350, 90, 90]];

  const NOT_TURNS = ['reply', 'whisper', 'look_around', 'find_clue', 'solve_mystery', 'shift_report'];
  function activity(r) {
    const ev = events.find(e => e.resident_id === r.id && !NOT_TURNS.includes(e.action_type));
    if (!ev) return '';
    if (ev.action_type === 'work') return JOB_POSE[r.id] || 'tinker';
    if (ev.action_type === 'nap_on_job') return 'nap';
    if (ev.action_type === 'slack_off') return 'sip';
    const by = { rake_sand: 'rake', sweep_leaves: 'rake', brew_tea: 'pour', craft_tea: 'pour', drink_tea: 'sip',
      count_koi: 'fish', feed_koi: 'fish', repair_chime: 'tinker', craft_chime: 'tinker', pin_note: 'write', bind_book: 'write' }[ev.action_type];
    if (by || ev.action_type !== 'observe') return by || '';
    const d = ev.action_detail || '';
    if (/\bnap|打盹/i.test(d)) return 'nap';
    if (/\bread|write|journal|sketch|看旧书|写/i.test(d)) return 'write';
    return /\bsit|daydream|watch|chat|发呆|观|闲聊/i.test(d) ? 'sit' : '';
  }
  const seated = (r, act) => !['rake', 'tinker', 'pour'].includes(act) &&
    (['sit', 'nap', 'sip'].includes(act) || ['tea_pavilion', 'rain_veranda', 'book_hut'].includes(r.zone_id));

  function actionFx(act, x, y, face, phase) {
    const g = ctx, hx = x + face * 10, hy = y + 2;
    if (act === 'rake') {
      const tip = x + face * (20 + Math.sin(t * 2.6 + phase) * 9);
      path(g, [[hx - face * 3, hy - 6], [tip, y + 14]], '#76553c', 2.4);
      path(g, [[tip - 6, y + 14], [tip + 6, y + 14]], '#4a3426', 3);
      for (const d of [-5, -1.5, 2, 5.5]) path(g, [[tip + d, y + 14], [tip + d, y + 18]], '#4a3426', 1.2);
      for (let i = 0; i < 4; i++) { const k = (t * 1.8 + i / 4) % 1; ell(g, tip - face * k * 12 + i * 2, y + 16 - Math.sin(k * Math.PI) * 6, 1.1, 1.1, `rgba(240,230,200,${1 - k})`); }
    } else if (act === 'pour') {
      const px = x + face * 15, py = y - 3 + Math.sin(t * 2 + phase);
      g.save(); g.translate(px, py); g.rotate(face * .45);
      ell(g, 0, 0, 7, 5.5, '#2b3033'); box(g, -3, -8, 6, 3, 1, '#444b4f'); path(g, [[face * 5, -1], [face * 11, -4]], '#2b3033', 2.2);
      g.restore();
      const cx = px + face * 13, cy = y + 13;
      path(g, [[px + face * 10, py + 1], [cx + Math.sin(t * 20) * .5, cy - 3]], 'rgba(190,150,80,.9)', 1.5);
      ell(g, cx, cy, 4.5, 3, '#d9c7a3');
      for (let i = 0; i < 2; i++) { const k = (t * .7 + i / 2) % 1; ell(g, cx + Math.sin(k * 6) * 3, cy - 4 - k * 16, 1.5 + k * 3, 2 + k * 3, `rgba(255,250,240,${.45 * (1 - k)})`); }
    } else if (act === 'sip') {
      const k = Math.max(0, Math.sin(t * 1.4 + phase));
      ell(g, x + face * (11 - 7 * k), y + 3 - 11 * k, 3.8, 3, '#d9c7a3'); line(g, '#6a5138', .8);
      if (k < .2) ell(g, x + face * 11, y - 4 - (t * 8) % 8, 2, 3, 'rgba(255,250,240,.3)');
    } else if (act === 'fish') {
      const dx = 548 - x, dy = 160 - y, d = Math.hypot(dx, dy) || 1, reach = Math.min(40, d * .7);
      const ex = x + dx / d * reach, ey = y + dy / d * reach + 8;
      g.beginPath(); g.moveTo(hx, hy - 4); g.quadraticCurveTo((hx + ex) / 2, Math.min(y, ey) - 24, ex, ey + Math.sin(t * 3 + phase) * 1.5);
      line(g, 'rgba(245,240,225,.85)', 1);
      for (let i = 0; i < 3; i++) { const k = (t * .6 + i / 3) % 1; ell(g, ex, ey, 3 + k * 16, 1.5 + k * 7); line(g, `rgba(215,245,250,${.7 * (1 - k)})`, 1.1); }
      ell(g, ex, ey, 1.8, 1.8, '#e4492f');
    } else if (act === 'tinker') {
      const a = -.4 - Math.abs(Math.sin(t * 5 + phase)) * .9;
      g.save(); g.translate(hx, hy - 2); g.scale(face, 1); g.rotate(a);
      path(g, [[0, 0], [12, 0]], '#76553c', 2.2); box(g, 10, -5, 5, 10, 1, '#8d939a'); g.restore();
      if (Math.abs(Math.sin(t * 5 + phase)) < .3) for (let i = 0; i < 4; i++) path(g, [[x + face * 20, y + 1], [x + face * (20 + Math.cos(i * 1.7) * 7), y + 1 + Math.sin(i * 1.7) * 7]], '#ffe69a', 1);
    } else if (act === 'write') {
      poly(g, [[x - 9, y + 2], [x, y + 5], [x + 9, y + 2], [x + 9, y + 9], [x, y + 12], [x - 9, y + 9]], '#efe6cf');
      path(g, [[x, y + 5], [x, y + 12]], '#8a6445', 1);
      const bx = x + face * (3 + Math.sin(t * 4 + phase) * 3);
      path(g, [[bx, y + 7], [bx + face * 4, y - 3]], '#2b2320', 1.4);
    } else if (act === 'nap') {
      g.font = `10px ${SANS}`;
      for (let i = 0; i < 2; i++) { const k = (t * .4 + i / 2) % 1; g.fillStyle = `rgba(232,236,255,${1 - k})`; g.fillText('z', x + 10 + k * 9, y - 18 - k * 16); }
    }
  }

  // ---------------------------------------------------------------- living ecology, clues, cluster sky
  function ecology() {
    const g = ctx, e = state?.ecology || {};
    if (e.moss) for (const [x, y, r] of [[182, 138, 17], [208, 151, 9], [276, 174, 13], [324, 492, 18], [810, 410, 15]]) {
      for (let i = 0; i < e.moss * 5; i++) { const [lx, ly] = leaves[(i * 7 + x) % 90]; ell(g, x + lx * r, y + ly * r * .45, 3 + e.moss, 2 + e.moss * .5, i % 2 ? '#6d9a45' : '#86ad52'); }
    }
    const blooms = [[520, 190], [566, 112], [604, 188], [496, 128], [586, 200], [452, 164], [642, 176], [538, 204], [610, 114]];
    for (let i = 0; i < (e.lotus || 0) * 3; i++) {
      const [x, y] = blooms[i], yy = y + Math.sin(t + i) * .8;
      ell(g, x, yy, 9, 4.5, '#4c8250');
      if (e.lotus === 1) ell(g, x, yy - 5, 2.6, 5, '#e99ab2');
      else for (let p = -2; p <= 2; p++) ell(g, x + p * (e.lotus - 1) * 1.6, yy - 5 + Math.abs(p), 2.2, 5.5, p ? '#f4b7c6' : '#f9d0da', p * .4);
    }
    if (e.leaves) for (const [x, y] of [[668, 384], [772, 366], [724, 410]].slice(0, e.leaves === 1 ? 2 : 3)) {
      for (let i = 0; i < e.leaves * 12; i++) { const [lx, ly, s, c] = leaves[(i * 11 + x) % 90]; ell(g, x + lx * (8 + e.leaves * 6), y + ly * (3 + e.leaves * 2) - (i % 3), s, s * .55, ['#c4512c', '#e07b2f', '#b98a2f'][Math.floor(c * 3)], lx * 3); }
    }
  }

  function sparkle(x, y, col, phase) {
    const k = .5 + .5 * Math.sin(t * 3 + phase), r = 3 + k * 5;
    for (const [dx, dy] of [[1, 0], [0, 1]]) path(ctx, [[x - dx * r, y - dy * r], [x + dx * r, y + dy * r]], `rgba(${col},${.35 + .6 * k})`, 1.3);
  }

  function clusterSky() {
    const g = ctx, mood = state?.cluster?.enabled ? state.cluster.mood : '';
    if (mood === 'thunder') {
      const k = t % 9;
      if (k < .35) { g.fillStyle = `rgba(225,232,255,${.38 * Math.abs(Math.sin(k * 30)) * (1 - k / .35)})`; g.fillRect(0, 0, W, H); }
    } else if (mood === 'quiet') for (let i = 0; i < 60; i++) {
      const [x, y] = specks[i * 19 + 3], a = Math.max(0, Math.sin(t * 1.4 + i * 2.3));
      const fx = x + Math.sin(t * .4 + i) * 20, fy = Math.max(100, y) + Math.cos(t * .5 + i) * 12;
      ell(g, fx, fy, 5, 5, `rgba(190,255,90,${a * .16})`); ell(g, fx, fy, 1.5, 1.5, `rgba(240,255,150,${a})`);
    } else if (mood === 'humid') { g.fillStyle = 'rgba(255,190,120,.07)'; g.fillRect(0, 60, W, H - 60); }
  }

  // ---------------------------------------------------------------- residents and Mochi
  function figure(r, p, i) {
    const g = ctx, w = walk[r.id] || {}, moving = w.moving, face = w.face || 1;
    const step = moving ? Math.sin(t * 11 + i) : 0, breathe = moving ? Math.abs(step) * 1.8 : Math.sin(t * 2 + i * 1.7) * .7;
    const act = moving ? '' : activity(r), sit = !moving && seated(r, act) ? 5 : 0;
    const x = p.x, y = p.y - breathe + sit, sel = selectedResId === r.id || hover === r.id;
    castShadow(g, x, p.y + 14, 22, sit ? 26 : 40);
    ell(g, x, p.y + 14, sit ? 15 : 10, sit ? 5 : 3.2, sit ? 'rgba(120,60,50,.85)' : 'rgba(0,0,0,.24)'); // cushion or contact shadow
    if (sel) { ell(g, x, p.y + 14, 18 + Math.sin(t * 3), 7); line(g, '#ffe69a', 2); }
    if (!sit) for (const d of [-1, 1]) ell(g, x + d * 4 + d * step * 3, p.y + 13 - Math.max(0, d * step) * 2, 3.4, 2.2, '#2a221d');
    const hem = sit ? 7 : 12, flare = sit ? 5 : 0; // folded legs: a shorter, wider robe
    g.beginPath(); g.moveTo(x - 6, y - 6); g.quadraticCurveTo(x - 13 - flare, y + 2, x - 11 - flare, y + hem); g.quadraticCurveTo(x, y + hem + 3, x + 11 + flare, y + hem);
    g.quadraticCurveTo(x + 13 + flare, y + 2, x + 6, y - 6); g.closePath(); fill(g, r.color); line(g, 'rgba(25,18,12,.75)', 1.3);
    path(g, [[x - 5, y - 5], [x + 1, y + 2], [x + 5, y - 5]], 'rgba(255,248,230,.85)', 1.8);
    box(g, x - 9, y + 3, 18, 3.2, 1, 'rgba(30,20,15,.42)');
    for (const d of [-1, 1]) ell(g, x + d * 9.5, y + 2 - d * step * 2, 3, 5, r.color, d * -.35);
    ell(g, x, y - 12, 8.6, 8.2, '#f2d3b0'); line(g, 'rgba(60,35,20,.55)', 1);
    const eyes = act === 'nap' || (r.id === 'chamian' && !moving);
    for (const d of [-1, 1]) {
      const ex = x + d * 3 + face * 1.3, ey = y - 11;
      if (eyes || (t + i * 1.3) % 4.5 < .13) path(g, [[ex - 1.6, ey], [ex + 1.6, ey]], '#2a1c14', 1.1); else ell(g, ex, ey, 1.15, 1.45, '#2a1c14');
      ell(g, x + d * 5.2 + face, y - 8.6, 1.7, 1.1, 'rgba(230,110,100,.45)');
    }
    const hair = (col = '#2b2320') => { g.beginPath(); g.arc(x, y - 13, 9, Math.PI * .98, TAU + .02); g.quadraticCurveTo(x, y - 17, x - 9, y - 13); fill(g, col); };
    if (r.id === 'shizhou') { poly(g, [[x - 14, y - 15], [x, y - 28], [x + 14, y - 15]], '#d6b46a'); path(g, [[x - 14, y - 15], [x + 14, y - 15]], '#8d6c33', 1.6); }
    else if (r.id === 'chamian') { hair('#4a2f22'); ell(g, x, y - 23, 5, 4.5, '#4a2f22'); path(g, [[x - 7, y - 24], [x + 7, y - 21]], '#d7a84a', 1.5); }
    else if (r.id === 'shuyu') { hair(); box(g, x - 8, y - 25, 16, 7, 4, '#2d6f8f'); ell(g, x, y - 26, 2.4, 2.4, '#f27a2a'); }
    else if (r.id === 'moqian') { hair(); box(g, x - 6, y - 27, 12, 8, 2, '#33284f'); for (const d of [-1, 1]) { ell(g, x + d * 3.3 + face * 1.3, y - 11, 2.8, 2.8); line(g, '#3a2e22', .9); } }
    else if (r.id === 'fengling') { hair('#6b3a2a'); for (const d of [-1, 1]) { ell(g, x + d * 9, y - 18, 3.6, 3.6, '#6b3a2a'); ell(g, x + d * 9, y - 18, 1.6, 1.6, '#f9a8d4'); } }
    else if (r.id === 'xingchi') { hair('#1c2340'); poly(g, [[x - 9, y - 18], [x + face * 2, y - 32], [x + 9, y - 18]], '#26345e'); ell(g, x + face, y - 23, 1.6, 1.6, '#ffe69a'); }
    else { hair(); box(g, x - 8, y - 21, 16, 4, 2, r.color); }
    const held = state.items.find(it => it.holder_id === r.id);
    if (held) {
      const hx = x + face * 13, hy = y + 3;
      if (/ladle|勺/i.test(held.name)) { path(g, [[hx - 2, hy + 6], [hx + face * 7, hy - 9]], '#d6b46a', 2.2); ell(g, hx + face * 8, hy - 11, 3.6, 2.8, '#b8914c'); }
      else if (held.image_path) { box(g, hx - 5, hy - 6, 11, 9, 1, '#efe6cf'); ell(g, hx + 2, hy - 3, 2, 2, '#e07b2f'); }
      else { box(g, hx - 4, hy - 3, 9, 9, 4, '#a0522d'); path(g, [[hx - 3, hy - 3], [hx, hy - 7], [hx + 4, hy - 3]], '#e8d5a8', 1); }
    }
    if (act) actionFx(act, x, y, face, i);
    if (wet() && !['tea_pavilion', 'book_hut', 'rain_veranda'].includes(r.zone_id)) {
      path(g, [[x + face * 9, y + 3], [x, y - 33]], '#6a4a30', 1.6);
      g.beginPath(); g.moveTo(x - 20, y - 27); g.quadraticCurveTo(x, y - 49, x + 20, y - 27); g.quadraticCurveTo(x, y - 32, x - 20, y - 27); fill(g, 'rgba(185,73,58,.92)');
      for (const d of [-12, 0, 12]) path(g, [[x, y - 38], [x + d, y - 29]], 'rgba(60,20,15,.45)', 1);
    }
  }

  function mochiPos() {
    const at = AT[state.cat_zone] || AT.rain_veranda, chasing = state.cat_zone === 'koi_pond';
    return { x: at[0] + (chasing ? 96 + Math.sin(t * 1.3) * 18 : -30), y: at[1] + (chasing ? 52 : 68), chasing };
  }
  function mochi() {
    const g = ctx, { x, y, chasing } = mochiPos(), asleep = !chasing && !['dusk', 'night'].includes(state.phase);
    ell(g, x, y + 7, 14, 3.5, 'rgba(0,0,0,.3)');
    g.lineCap = 'round';
    g.beginPath(); g.moveTo(x - 9, y + 1); g.quadraticCurveTo(x - 21, y + 1, x - 17, y - 10 + Math.sin(t * (asleep ? 1 : 3.4)) * 4); line(g, '#d9822b', 4); g.lineCap = 'butt';
    ell(g, x, y, 12, asleep ? 7.5 + Math.sin(t * 1.5) * .6 : 7, '#f7f0e2'); ell(g, x - 3, y - 3, 6, 3.5, '#d9822b'); ell(g, x + 3, y - 1, 3.5, 2.6, '#3c342e');
    const hx = x + 10, hy = y - (asleep ? 1 : 8);
    for (const d of [-1, 1]) poly(g, [[hx + d * 6, hy - 1], [hx + d * 4.6, hy - 10], [hx + d * .8, hy - 5]], d < 0 ? '#d9822b' : '#3c342e');
    ell(g, hx, hy, 6.4, 5.8, '#f7f0e2');
    for (const d of [-1, 1]) asleep ? path(g, [[hx + d * 2.6 - 1.4, hy], [hx + d * 2.6 + 1.4, hy]], '#2a1c14', 1) : ell(g, hx + d * 2.5, hy - .5, 1, 1.4, '#2a1c14');
    ell(g, hx, hy + 2.2, 1, .8, '#e27d7d');
    if (asleep) { g.font = `10px ${SANS}`; g.fillStyle = '#eef'; g.fillText('z', hx + 10, hy - 6 - (t * 6) % 9); }
  }

  // ---------------------------------------------------------------- movement
  window.updateTargets = function () {
    if (!state) return;
    const count = {};
    for (const r of state.residents) {
      const at = AT[r.zone_id];
      if (!at) continue;
      const n = count[r.zone_id] = (count[r.zone_id] || 0) + 1, slot = slotsFor(r.zone_id)[(n - 1) % 6], lap = Math.floor((n - 1) / 6);
      const tx = at[0] + slot[0] + lap * 16, ty = at[1] + slot[1] + lap * 10;
      if (!resPos[r.id]) resPos[r.id] = { x: tx, y: ty, tx, ty };
      const p = resPos[r.id], w = walk[r.id] || (walk[r.id] = { zone: r.zone_id, path: [], face: 1 });
      if (w.zone !== r.zone_id) {
        const crossed = mapOfZone(w.zone) !== mapOfZone(r.zone_id);
        w.zone = r.zone_id; w.path = [hubFor(r.zone_id)];
        if (crossed) { p.x = hubFor(r.zone_id).x; p.y = H + 30; } // walk in from the road
      }
      p.tx = tx; p.ty = ty;
    }
  };
  function stepWalkers() {
    for (const r of state.residents) {
      const p = resPos[r.id], w = walk[r.id];
      if (!p || !w) continue;
      const goal = w.path[0] || { x: p.tx, y: p.ty };
      const dx = goal.x - p.x, dy = goal.y - p.y, d = Math.hypot(dx, dy);
      const speed = Math.max(62, d * .9) * dt * (state.speed === 'timelapse' ? 3 : 1);
      w.moving = d > 1.5;
      if (d <= speed || d < 1.5) { p.x = goal.x; p.y = goal.y; w.path.shift(); }
      else { p.x += dx / d * speed; p.y += dy / d * speed; if (Math.abs(dx) > 2) w.face = Math.sign(dx); }
    }
  }

  // ---------------------------------------------------------------- sky, weather, light
  function celestial(dark) {
    const g = ctx, [h, m] = (state?.sim_time || '12:00').split(':').map(Number), hour = h + m / 60;
    const day = hour >= 6 && hour < 18, k = ((hour - (day ? 6 : 18) + 24) % 24) / 12;
    const x = 40 + k * 800, y = 52 - Math.sin(k * Math.PI) * 34;
    if (dark > .5) for (const [sx, sy, r, ph] of stars) ell(g, sx, sy, r, r, `rgba(235,242,255,${(.35 + .6 * Math.abs(Math.sin(t * .9 + ph))) * dark})`);
    const halo = g.createRadialGradient(x, y, 3, x, y, 44);
    halo.addColorStop(0, day ? 'rgba(255,232,160,.75)' : 'rgba(205,220,255,.55)'); halo.addColorStop(1, 'rgba(255,232,160,0)');
    g.fillStyle = halo; ell(g, x, y, 44, 44); g.fill();
    ell(g, x, y, 11, 11, day ? '#fff0b8' : '#eef2fb');
    if (!day) for (const [dx, dy, r] of [[-3, -2, 2.6], [4, 3, 1.8], [2, -4, 1.2]]) ell(g, x + dx, y + dy, r, r, '#cbd3e6');
  }

  function light(dark, phase) {
    const g = ctx, target = [...PHASE[phase][4], dark];
    if (state?.weather === 'rain') { target[0] *= .8; target[1] *= .85; target[2] *= .93; }
    amb = amb || target.slice();
    amb = amb.map((v, i) => v + (target[i] - v) * Math.min(1, dt * 1.2));
    g.globalCompositeOperation = 'multiply';
    const tint = `rgb(${amb[0] | 0},${amb[1] | 0},${amb[2] | 0})`;
    if (others[window.curMap]) { // those maps have tall skies: fade the tint in instead of a hard edge at the garden wall
      const sk = g.createLinearGradient(0, 0, 0, 150);
      sk.addColorStop(0, `rgb(${(amb[0] + 255) / 2 | 0},${(amb[1] + 255) / 2 | 0},${(amb[2] + 255) / 2 | 0})`); sk.addColorStop(1, tint);
      g.fillStyle = sk; g.fillRect(0, 0, W, H);
    } else { g.fillStyle = tint; g.fillRect(0, 60, W, H - 60); }
    g.globalCompositeOperation = 'lighter';
    if (amb[3] > .05) {
      (others[window.curMap]?.lights || LIGHTS).forEach(([x, y, rad], i) => {
        const flick = 1 + Math.sin(t * 7 + i * 2) * .03 + Math.sin(t * 13 + i) * .02, rr = rad * 1.45 * flick;
        const gr = g.createRadialGradient(x, y, 1, x, y, rr);
        gr.addColorStop(0, `rgba(255,170,70,${.52 * amb[3]})`); gr.addColorStop(.5, `rgba(255,130,50,${.16 * amb[3]})`); gr.addColorStop(1, 'rgba(255,120,40,0)');
        g.fillStyle = gr; ell(g, x, y, rr, rr); g.fill();
      });
      for (const [x, y] of others[window.curMap] ? [] : [[111, 388], [175, 388]]) { g.fillStyle = `rgba(255,190,90,${.3 * amb[3]})`; g.fillRect(x - 11, y - 12, 22, 24); }
      for (const f of flies) {
        const x = f.x + Math.sin(t * .37 + f.ph) * f.r, y = f.y + Math.cos(t * .53 + f.ph * 2) * f.r * .6;
        const a = Math.max(0, Math.sin(t * 1.7 + f.ph)) * amb[3];
        ell(g, x, y, 7, 7, `rgba(190,255,90,${a * .14})`); ell(g, x, y, 1.8, 1.8, `rgba(240,255,150,${a})`);
      }
    }
    if (state?.weather === 'sunshower' || (phase === 'dawn' && state?.weather === 'clear')) for (let i = 0; i < 4; i++)
      poly(g, [[120 + i * 190, 0], [165 + i * 190, 0], [40 + i * 190 + Math.sin(t * .4 + i) * 22, H], [-60 + i * 190, H]], 'rgba(255,220,140,.045)');
    g.globalCompositeOperation = 'source-over';
  }

  function weather() {
    const g = ctx, w = state?.weather, s = seasonNow();
    if (wet()) {
      g.strokeStyle = 'rgba(200,225,255,.42)'; g.lineWidth = 1;
      g.beginPath();
      for (const d of drops.slice(0, w === 'rain' ? 150 : 60)) {
        d.y += d.v * dt; d.x -= d.v * .17 * dt;
        if (d.y > H) { d.y = -20; d.x = Math.random() * (W + 80); }
        g.moveTo(d.x, d.y); g.lineTo(d.x - d.l * .17, d.y + d.l);
      }
      g.stroke();
      for (let i = 0; i < 22; i++) {
        const q = t * 1.7 + i * .37, k = q % 1, c = Math.floor(q);
        ell(g, (i * 131 + c * 71) % W, 90 + (i * 67 + c * 97) % (H - 100), 1 + k * 8, .5 + k * 3.5); line(g, `rgba(215,238,255,${.45 * (1 - k)})`, 1);
      }
    }
    if (w === 'mist') for (let i = 0; i < 7; i++) {
      const x = ((t * (7 + i) + i * 190) % 1300) - 210, y = 90 + i * 68;
      g.save(); g.translate(x, y); g.scale(3.4, 1);
      const gr = g.createRadialGradient(0, 0, 4, 0, 0, 62);
      gr.addColorStop(0, 'rgba(225,235,232,.30)'); gr.addColorStop(1, 'rgba(225,235,232,0)');
      g.fillStyle = gr; ell(g, 0, 0, 62, 62); g.fill(); g.restore();
    }
    const windy = w === 'breeze' ? 34 : 9;
    for (const f of flakes.slice(0, s.n)) {
      f.y = (f.y + s.vy * f.z * dt) % H; f.x = (f.x + (windy + Math.sin(t + f.ph) * 18) * f.z * dt) % W;
      ell(g, f.x, f.y, (s.zh === '冬' ? 2 : 3.6) * f.z, (s.zh === '冬' ? 2 : 2) * f.z, s.p, f.ph + t * (s.zh === '冬' ? 0 : 1.4));
    }
  }

  function rakeTrail() {
    const ev = events.find(e => e.action_type === 'rake_sand');
    if (ev && ev.id !== lastRake) {
      if (lastRake !== null) rake = { start: t, spiral: zoneState('sand_court').sand === 'raked_spiral' };
      lastRake = ev.id;
    }
    if (!rake) return;
    const k = (t - rake.start) / 5;
    if (k > 1) { rake = null; return; }
    const at = u => rake.spiral ? [190 + Math.cos(u * 25) * (8 + u * 40), 150 + Math.sin(u * 25) * (6 + u * 27)] : [120 + u * 195, 205 + Math.sin(u * 24) * 9];
    const pts = [];
    for (let u = Math.max(0, k - .4); u <= k; u += .006) pts.push(at(u));
    if (pts.length > 1) path(ctx, pts, 'rgba(255,244,200,.95)', 3);
    const [x, y] = at(k);
    path(ctx, [[x, y], [x + 12, y - 24]], '#76553c', 3); path(ctx, [[x - 8, y], [x + 8, y]], '#5b3f2c', 4);
    for (const d of [-6, -2, 2, 6]) path(ctx, [[x + d, y], [x + d, y + 5]], '#5b3f2c', 1.4);
  }

  // ---------------------------------------------------------------- labels and bubbles
  function labels() {
    const g = ctx, names = { sand_court: [218, 248], koi_pond: [548, 248], tea_pavilion: [396, 356], bamboo_path: [724, 388], book_hut: [142, 476], rain_veranda: [578, 510], noticeboard: [388, 154], gallery_easel: [752, 184] };
    const k = canvas.clientWidth < 560 ? 1.6 : 1;
    g.font = `${11 * k}px ${SERIF}`;
    for (const z of state.zones) {
      const at = others[window.curMap] ? others[window.curMap].labels[z.id] : names[z.id];
      if (!at || !here(z.id)) continue;
      const s = z.name_zh, w = g.measureText(s).width + 20 * k, y = Math.min(at[1], H - 9 * k);
      box(g, at[0] - w / 2, y - 9 * k, w, 17 * k, 3, 'rgba(24,20,16,.62)');
      box(g, at[0] - w / 2 + 3 * k, y - 4 * k, 6 * k, 6 * k, 1, '#b9493a');
      g.fillStyle = '#f1e8d2'; g.fillText(s, at[0] + 4 * k, y + 3.5 * k);
    }
  }

  function wrap(text, max, lines) {
    const out = [''], parts = String(text).match(/[\u3000-\u9fff\uff00-\uffef]|[^\s\u3000-\u9fff\uff00-\uffef]+\s*|\s+/g) || [];
    for (const part of parts) {
      const cur = out[out.length - 1];
      if (!cur || ctx.measureText(cur + part).width <= max) out[out.length - 1] = cur + part;
      else if (out.length < lines) out.push(part);
      else { out[lines - 1] = cur.trimEnd().slice(0, -1) + '…'; break; }
    }
    return out;
  }

  function bubbles() {
    const g = ctx, placed = [];
    const local = state.residents.filter(r => here(r.zone_id));
    for (const r of local) { const p = resPos[r.id]; if (p) placed.push([p.x - 12, p.y - 28, 24, 52]); }
    for (const r of local) { // name tags
      const p = resPos[r.id];
      if (!p) continue;
      const k = canvas.clientWidth < 560 ? 1.5 : 1;
      g.font = `600 ${10.5 * k}px ${SANS}`;
      const s = r.name_zh, w = g.measureText(s).width + 10 * k;
      box(g, p.x - w / 2, p.y + 18, w, 14 * k, 7 * k, 'rgba(18,16,14,.72)');
      g.fillStyle = '#fbf6e8'; g.fillText(s, p.x, p.y + 18 + 10.5 * k);
      placed.push([p.x - w / 2, p.y + 18, w, 14 * k]);
      const kind = events.find(e => e.resident_id === r.id && e.action_type !== 'reply')?.action_type;
      if (BADGE[kind]) {
        box(g, p.x + 9, p.y - 36, 18, 17, 8, 'rgba(253,248,234,.94)');
        g.font = `11px ${SANS}`; g.fillStyle = '#222'; g.fillText(BADGE[kind], p.x + 18, p.y - 23.5);
      }
    }
    const focus = hover || selectedResId;
    const small = canvas.clientWidth < 560; // phones: only the tapped resident gets a (bigger) bubble
    const list = local.filter(r => resPos[r.id] && !walk[r.id]?.moving && (r.id === focus || (!small && r.last_say)))
      .sort((a, b) => (b.id === focus) - (a.id === focus) || resPos[a.id].y - resPos[b.id].y);
    for (const r of list) {
      const p = resPos[r.id], say = r.last_say, text = say || r.last_thought;
      if (!text) continue;
      const fs = small ? 22 : 11, lh = fs + 3;
      g.font = `${say ? '' : 'italic '}${fs}px ${SANS}`;
      const lines = wrap(text, small ? 420 : r.id === focus ? 210 : 140, r.id === focus ? 4 : 2);
      const w = Math.max(...lines.map(l => g.measureText(l).width)) + 16, h = lines.length * lh + 8;
      // try above, then beside, keeping clear of other bubbles and figures
      let best = null, bestCost = Infinity;
      for (const [dx, dy] of [[0, -32 - h], [-w / 2 - 12, -24 - h], [w / 2 + 12, -24 - h], [0, -54 - h], [-w / 2 - 22, -h / 2], [w / 2 + 22, -h / 2], [0, -84 - h], [0, 38]]) {
        const x = Math.max(6, Math.min(W - w - 6, p.x + dx - w / 2)), y = Math.max(6, Math.min(H - h - 6, p.y + dy));
        const cost = placed.reduce((c, [a, b, cw, ch]) => c + Math.max(0, Math.min(x + w, a + cw) - Math.max(x, a)) * Math.max(0, Math.min(y + h, b + ch) - Math.max(y, b)), 0);
        if (cost < bestCost) { best = [x, y]; bestCost = cost; }
        if (!cost) break;
      }
      const [x, y] = best;
      placed.push([x, y, w, h]);
      const ax = Math.max(x + 8, Math.min(x + w - 8, p.x)), ay = y + h / 2 < p.y - 12 ? y + h : y;
      path(g, [[ax, ay], [p.x, p.y + (ay > y ? -26 : 34)]], say ? 'rgba(255,250,236,.75)' : 'rgba(30,30,40,.5)', 1.2);
      box(g, x + 1.5, y + 2.5, w, h, 8, 'rgba(0,0,0,.28)');
      box(g, x, y, w, h, 8, say ? 'rgba(253,248,234,.96)' : 'rgba(34,36,48,.90)');
      line(g, r.color, r.id === focus ? 2.2 : 1.2);
      g.fillStyle = say ? '#2b231b' : '#d8dced';
      lines.forEach((l, i) => g.fillText(l, x + w / 2, y + fs + 4 + i * lh));
    }
  }

  // ---------------------------------------------------------------- frame
  function resize() {
    const want = Math.min(3, Math.max(1, (canvas.clientWidth || W) / W * (window.devicePixelRatio || 1)));
    if (Math.abs(want - dpr) < .05 && canvas.width === Math.round(W * dpr)) return;
    dpr = want; canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr); cacheKey = '';
  }

  function frame(ts) {
    dt = Math.min(.05, Math.max(0, (ts - last) / 1000 || 0)); last = ts; t = ts / 1000;
    resize();
    const phase = PHASE[state?.phase] ? state.phase : 'morning';
    const key = [phase, seasonNow().zh, zoneState('sand_court').sand, dpr, !!state, window.curMap, wet()].join();
    if (window.curMap !== shownMap) { shownMap = window.curMap; fadeFrom = t; amb = null; }
    const other = others[window.curMap];
    const env = () => ({ t, dt, dpr, ctx: ctx2, phase, zoneState, dark: PHASE[phase][5], top: PHASE[phase][0], low: PHASE[phase][1],
      season: SEASON.indexOf(seasonNow()), winter: seasonNow().zh === '冬', wet: wet(), weather: state?.weather,
      count: id => state?.residents.filter(r => r.zone_id === id && !walk[r.id]?.moving).length || 0 });
    if (key !== cacheKey) {
      const layer = (c, paint) => {
        c = c || document.createElement('canvas');
        c.width = canvas.width; c.height = canvas.height;
        const g = c.getContext('2d');
        g.setTransform(dpr, 0, 0, dpr, 0, 0); paint(g); return c;
      };
      cache = layer(cache, g => (other ? other.background(g, env()) : paintBackground(g, phase)));
      if (other) skyCache = layer(skyCache, g => other.sky(g, env()));
      cacheKey = key;
    }
    ctx2.setTransform(1, 0, 0, 1, 0, 0);
    if (other) { // the sun and moon set behind the mountains: sky, then them, then the land
      ctx2.drawImage(skyCache, 0, 0);
      ctx2.setTransform(dpr, 0, 0, dpr, 0, 0); celestial(PHASE[phase][5]);
      ctx2.setTransform(1, 0, 0, 1, 0, 0);
    }
    ctx2.drawImage(cache, 0, 0);
    ctx2.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx2.textAlign = 'center';
    const dark = PHASE[phase][5];
    if (other) other.animate?.(env()); else pond(dark > .5);
    if (state) { if (!other) rakeTrail(); stepWalkers(); if (!other) ecology(); }
    for (const [x, y, w, h] of other ? other.footprints : STRUCTURES) castShadow(ctx2, x, y, w, h);
    // painter's order: whatever is lower on screen is drawn later
    const scene = other ? other.scene(env()) : [[124, noticeboard], [140, easel], [300, () => bamboo(true)], [320, teaPavilion], [352, () => bamboo(false)], [420, () => bookHut(dark)], [432, veranda]];
    if (state) {
      scene.push(...window.ZenProps.entries(env()));
      state.residents.forEach((r, i) => { const p = resPos[r.id]; if (p && here(r.zone_id)) scene.push([p.y + 14, () => figure(r, p, i)]); });
      if (here(state.cat_zone)) scene.push([mochiPos().y + 7, mochi]);
      for (const it of state.items) {
        const at = AT[it.zone_id];
        if (it.holder_id || !at || !here(it.zone_id)) continue;
        const x = at[0] - 30 + (it.id * 23) % 60, y = at[1] + 62;
        scene.push([y, () => {
          ell(ctx, x, y + 4, 8, 2.5, 'rgba(0,0,0,.3)');
          if (it.image_path) { box(ctx, x - 8, y - 9, 16, 12, 1, '#efe6cf'); ell(ctx, x + 3, y - 5, 2.4, 2.4, '#e07b2f'); poly(ctx, [[x - 6, y + 1], [x - 1, y - 5], [x + 4, y + 1]], '#47785a'); }
          else box(ctx, x - 5, y - 4, 10, 8, 3, '#c89b3c');
          const k = Math.max(0, Math.sin(t * 2.2 + it.id)); // glint
          path(ctx, [[x + 7 - 4 * k, y - 9], [x + 7 + 4 * k, y - 9]], '#fff6c8', 1.2); path(ctx, [[x + 7, y - 9 - 4 * k], [x + 7, y - 9 + 4 * k]], '#fff6c8', 1.2);
        }]);
      }
    }
    scene.sort((a, b) => a[0] - b[0]).forEach(s => s[1]());
    weather();
    light(dark, phase);
    other?.glow?.(env());
    if (state) window.ZenProps.glows(env());
    if (state) {
      clusterSky();
      for (const it of state.items) { // unfound clues and hand-made things catch the eye
        const at = AT[it.zone_id];
        if (at && here(it.zone_id) && !it.holder_id && (it.origin === 'clue' || it.origin === 'crafted'))
          sparkle(at[0] - 30 + (it.id * 23) % 60, at[1] + 54, it.origin === 'clue' ? '150,220,255' : '255,214,110', it.id);
      }
    }
    if (!other) celestial(dark);
    const v = ctx2.createRadialGradient(W / 2, H / 2, 260, W / 2, H / 2, 560);
    v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(0,0,0,.38)');
    ctx2.fillStyle = v; ctx2.fillRect(0, 0, W, H);
    if (t - fadeFrom < .45 && fadeFrom >= 0) { ctx2.fillStyle = `rgba(14,18,16,${1 - (t - fadeFrom) / .45})`; ctx2.fillRect(0, 0, W, H); }
    if (state) {
      labels(); window.ZenProps.overlay(env(), canvas.clientWidth < 560); bubbles();
      ctx2.textAlign = 'left'; ctx2.font = `12px ${SERIF}`; ctx2.fillStyle = 'rgba(245,238,220,.85)';
      ctx2.fillText(`${seasonNow().zh} · 第 ${state.sim_day} 日 · ${state.sim_time}`, 12, H - 12);
    }
    requestAnimationFrame(window.drawGarden);
  }
  window.drawGarden = frame;

  const pointer = e => {
    const b = canvas.getBoundingClientRect(), x = (e.clientX - b.left) * W / b.width, y = (e.clientY - b.top) * H / b.height;
    const who = state.residents.find(r => here(r.zone_id) && resPos[r.id] && Math.hypot(x - resPos[r.id].x, y - resPos[r.id].y) < 22)?.id || null;
    return { who, prop: who ? null : window.ZenProps.hit(x, y, b.width < 560) }; // people come before things
  };
  canvas.addEventListener('pointermove', e => {
    if (!state) return;
    const { who, prop } = pointer(e);
    hover = who;
    window.ZenProps.hover(e.pointerType === 'touch' ? null : prop?.id);
    canvas.style.cursor = who || prop ? 'pointer' : 'default';
  });
  canvas.addEventListener('click', e => { // residents are handled in index.html
    const prop = state && pointer(e).prop;
    if (prop) window.ZenProps.poke(prop);
  });
  canvas.addEventListener('pointerleave', () => { hover = null; window.ZenProps.hover(null); });
  window.mochiPos = () => (state ? mochiPos() : null);
})();
