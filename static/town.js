/* 山下町 — the foothill town: four shops, a paved square, a canal with a mill, and the small life in between. */
(() => {
  const K = window.ZK;
  const { W, H, TAU, noise, fill, stroke, ell, poly, path, rect, rr, quad, lg, glow, shadow, text, spline, along } = K;

  const CANAL = spline([[910, 288], [820, 316], [754, 360], [716, 420], [684, 478], [646, 566]]);
  const ROADS = [
    [[440, 350], [318, 292], [224, 236], [190, 200]],
    [[440, 350], [452, 258], [436, 196], [440, 156]],
    [[440, 350], [562, 296], [646, 242], [690, 205]],
    [[440, 350], [344, 392], [268, 430], [230, 436]],
    [[440, 350], [568, 392], [716, 420], [920, 474]],
  ].map(p => spline(p));
  const SHOPS = [ // zone, doorstep x / y, roof, noren, sign
    ['tea_shop', 190, 190, '#3f655c', '#2f5f86', '茶'],
    ['fish_shop', 440, 145, '#4a5266', '#256a7a', '魚'],
    ['print_shop', 690, 195, '#5a4a47', '#4b3b72', '書'],
    ['workshop', 230, 420, '#6a4f38', '#8c5530', '木'],
  ];
  const BACK_HOUSES = [[34, 112, 54], [92, 106, 42], [292, 108, 50], [346, 114, 40], [552, 110, 46], [604, 104, 38], [786, 112, 48], [842, 106, 56]];
  const STRINGS = [[[252, 112], [378, 82]], [[504, 80], [628, 118]]];
  const POSTS = [[332, 356], [618, 300], [96, 318], [556, 440]];

  // ---------------------------------------------------------------- cached layers
  function sky(g, env) {
    rect(g, 0, 0, W, 150, lg(g, 0, 0, 0, 130, [env.top, env.low]));
    const a = env.dark > .5 ? .07 : .5;
    K.cloud(g, 130, 34, .8, a); K.cloud(g, 560, 22, .6, a * .8); K.cloud(g, 790, 46, .9, a * .7);
  }

  function pagoda(g, x, y, env) {
    for (let i = 0; i < 4; i++) {
      const w = 30 - i * 5, yy = y - i * 12;
      rect(g, x - w * .32, yy - 9, w * .64, 10, '#58545c');
      poly(g, [[x - w * .72, yy - 7], [x - w * .32, yy - 13], [x + w * .32, yy - 13], [x + w * .72, yy - 7]], env.winter ? '#dfe6ea' : '#333d48');
    }
    path(g, [[x, y - 49], [x, y - 62]], '#333d48', 1.6);
    for (let i = 0; i < 3; i++) ell(g, x, y - 52 - i * 3, 2.6 - i * .5, 1, '#c9a24e');
  }

  function backHouse(g, x, y, w, env, i) {
    const h = 20 + (i % 3) * 4;
    rect(g, x - w / 2, y - h, w, h + 8, ['#8f7a62', '#a08a6c', '#7d6a58'][i % 3]);
    rect(g, x - w / 2, y - h, w, 4, 'rgba(0,0,0,.25)');
    for (const d of [-.25, .22]) rect(g, x + w * d - 4, y - h + 7, 8, 9, '#3e3a3c');
    K.roof(g, x, y - h + 1, w + 8, 14 + (i % 2) * 3, ['#4d5560', '#5b4c48', '#47565a'][i % 3], env.winter);
  }

  function cobbleRoad(g, line, winter) {
    g.lineCap = g.lineJoin = 'round';
    path(g, line, 'rgba(60,45,28,.35)', 38);
    path(g, line, winter ? '#bfc0bb' : '#b7a686', 31);
    for (let i = 0; i < line.length; i++) {
      const [x, y] = line[i], n = line[Math.min(line.length - 1, i + 1)], p = line[Math.max(0, i - 1)];
      const a = Math.atan2(n[1] - p[1], n[0] - p[0]), nx = -Math.sin(a), ny = Math.cos(a);
      for (let k = -1; k <= 1; k++) {
        const off = k * 8.5 + noise(i * 3 + k) * 3 - 1.5;
        ell(g, x + nx * off, y + ny * off, 3.6 + noise(i + k * 9) * 1.4, 2.7, ['#a8987a', '#c4b494', '#9d8e72', '#cdbfa1'][(noise(i * 7 + k * 13) * 4) | 0], a);
      }
      if (i % 2) for (const s of [-1, 1]) ell(g, x + nx * s * 17, y + ny * s * 17, 3.6, 2.6, '#8a8272', a);
    }
    g.lineCap = 'butt'; g.lineJoin = 'miter';
  }

  function plaza(g, winter) {
    const cx = 440, cy = 348, rx = 162, ry = 86;
    shadow(g, cx, cy + 5, rx * 1.02, ry * 1.04, .35);
    ell(g, cx, cy, rx + 7, ry + 6, '#837b6b');
    ell(g, cx, cy, rx, ry, winter ? '#b9bbb8' : '#b5a68a');
    g.save(); g.beginPath(); g.ellipse(cx, cy, rx, ry, 0, 0, TAU); g.clip();
    // flagstones laid in rings around the well
    for (let ring = 0; ring < 9; ring++) {
      const k = 1 - ring * .11, n = Math.max(8, Math.round(38 * k));
      for (let i = 0; i < n; i++) {
        const a0 = (i + (ring % 2) * .5) / n * TAU, a1 = a0 + TAU / n - .03, k1 = k - .098;
        const tone = noise(ring * 40 + i);
        poly(g, [[cx + Math.cos(a0) * rx * k, cy + Math.sin(a0) * ry * k], [cx + Math.cos(a1) * rx * k, cy + Math.sin(a1) * ry * k],
          [cx + Math.cos(a1) * rx * k1, cy + Math.sin(a1) * ry * k1], [cx + Math.cos(a0) * rx * k1, cy + Math.sin(a0) * ry * k1]],
          tone > .66 ? '#c6b89b' : tone > .33 ? '#b9aa8d' : '#aa9c82');
      }
    }
    g.restore();
    for (let i = 0; i < 46; i++) { const a = i / 46 * TAU; ell(g, cx + Math.cos(a) * (rx + 4), cy + Math.sin(a) * (ry + 3), 7, 4.5, i % 2 ? '#948c7c' : '#a59d8b', a + 1.57); }
  }

  function canalBed(g, env) {
    g.lineCap = g.lineJoin = 'round';
    path(g, CANAL, 'rgba(30,22,12,.35)', 54);
    path(g, CANAL, '#77756b', 46);
    path(g, CANAL.map(([x, y]) => [x, y + 2]), '#27454e', 34);
    path(g, CANAL.map(([x, y]) => [x + 1, y + 3]), env.dark > .5 ? '#28525f' : '#3f7880', 27);
    path(g, CANAL.map(([x, y]) => [x + 3, y + 4]), 'rgba(120,200,205,.25)', 11);
    g.lineCap = 'butt'; g.lineJoin = 'miter';
    for (let i = 0; i < CANAL.length; i += 2) {
      const [x, y, a] = along(CANAL, i / CANAL.length), nx = -Math.sin(a), ny = Math.cos(a);
      for (const s of [-1, 1]) {
        const px = x + nx * s * 21, py = y + ny * s * 21;
        ell(g, px, py + 2, 7.5, 5, '#5d5c54', a); ell(g, px, py, 7, 4.2, ['#a5a294', '#93907f', '#b3b0a1'][(i + s + 3) % 3], a);
        if (noise(i * 5 + s) > .72) ell(g, px - 1, py - 2, 4, 1.8, env.season === 3 ? '#eef3f5' : '#6f8f48', a);
      }
    }
  }

  function vegetablePlot(g, env) {
    shadow(g, 446, 502, 100, 36, .22);
    rr(g, 362, 466, 168, 68, 6, '#6e5438');
    for (let r = 0; r < 4; r++) {
      const y = 476 + r * 16;
      rr(g, 368, y - 4, 156, 10, 5, '#5a422c');
      for (let i = 0; i < 12; i++) {
        const x = 376 + i * 13 + (r % 2) * 3;
        if (env.season === 3) { ell(g, x, y - 1, 5, 3, '#eef3f5'); continue; }
        if (r % 2) { for (const d of [-1, 0, 1]) ell(g, x + d * 2.6, y - 3 - (d ? 0 : 2), 2, 5, '#5f9a4c', d * .6); if (env.season === 2) ell(g, x, y, 2.6, 2, '#e3762e'); }
        else { ell(g, x, y - 1, 5.5, 4, '#6fa552'); ell(g, x, y - 2, 3, 2.4, env.season === 0 ? '#b8db7c' : '#98c468'); }
      }
    }
    for (let x = 358; x <= 534; x += 16) { rect(g, x, 457, 3.5, 14, '#8b6844'); rect(g, x, 457, 3.5, 2, '#b28d62'); }
    rect(g, 358, 461, 179, 2.5, '#8b6844');
  }

  function nobori(g, x, y) { // banner pole; the cloth is animated
    shadow(g, x, y, 10, 3); path(g, [[x, y], [x, y - 66]], '#5b3f2c', 2.6); path(g, [[x - 1, y - 64], [x + 17, y - 64]], '#5b3f2c', 2);
  }

  function background(g, env) {
    const s = env.season, winter = env.winter;
    K.ridge(g, 100, 46, 1.9, 140, env.dark > .5 ? '#2c3a55' : '#8297a4', winter ? '#eef3f6' : null);
    K.ridge(g, 108, 30, 4.4, 140, env.dark > .5 ? '#23303f' : '#617a78');
    g.save(); g.translate(0, 96); g.scale(1, .16); glow(g, 250, 0, 320, '235,240,238', env.dark > .5 ? .12 : .6); glow(g, 690, 40, 280, '235,240,238', env.dark > .5 ? .1 : .5); g.restore();
    ell(g, 312, 118, 66, 34, winter ? '#8c9b98' : '#4c6a50');
    pagoda(g, 312, 90, env);
    for (let i = 0; i < 90; i++) { // wooded foot of the hills
      const x = i * 10 + noise(i) * 8, r = 7 + noise(i + 9) * 8;
      ell(g, x, 112 - noise(i + 3) * 7, r, r * .8, winter ? ['#8a9a98', '#a8b5b4'][i % 2] : K.LEAF[s].green[i % 2]);
    }
    rect(g, 0, 112, W, H - 112, lg(g, 0, 112, 0, H, winter ? ['#b3bab8', '#a5aaa8', '#979b97'] : ['#8b8a62', '#94835f', '#7d7150']));
    BACK_HOUSES.forEach(([x, y, w], i) => backHouse(g, x, y + 8, w, env, i));
    rect(g, 0, 118, W, 10, 'rgba(50,38,24,.16)');
    for (let i = 0; i < 60; i++) { // grass and bare earth patches
      const x = noise(i + 33) * W, y = 140 + noise(i + 77) * 400, r = 24 + noise(i) * 40;
      g.save(); g.translate(x, y); g.scale(1, .5);
      glow(g, 0, 0, r, winter ? '242,247,250' : i % 3 ? (s === 2 ? '150,120,50' : '78,118,52') : '190,165,118', winter ? .7 : .55);
      g.restore();
    }
    for (let i = 0; i < 1100; i++) ell(g, noise(i) * W, 122 + noise(i + 999) * 420, .6 + noise(i + 7) * 1.5, .6 + noise(i + 3) * .7, noise(i + 5) > .5 ? 'rgba(255,245,220,.16)' : 'rgba(30,20,10,.17)');
    K.meadow(g, s, 40, 330, 130, H);
    ROADS.forEach(r => cobbleRoad(g, r, winter));
    plaza(g, winter);
    canalBed(g, env);
    vegetablePlot(g, env);
    // arched red bridge carrying the east road over the canal
    g.save(); g.translate(717, 420); g.rotate(.25);
    shadow(g, 0, 14, 48, 14, .45);
    poly(g, [[-44, -15], [0, -23], [44, -15], [44, 15], [0, 8], [-44, 15]], '#8a6844');
    for (let k = -38; k <= 40; k += 8) path(g, [[k, -15 - (1 - Math.abs(k) / 44) * 7], [k, 15 - (1 - Math.abs(k) / 44) * 7]], 'rgba(50,30,18,.45)', 1.2);
    for (const y of [-17, 13]) {
      quad(g, [-46, y], [0, y - 17], [46, y], '#b84734', 5); quad(g, [-46, y - 9], [0, y - 26], [46, y - 9], '#cf5a42', 3);
      for (const k of [-44, -15, 15, 44]) { const by = y - (1 - (k / 46) ** 2) * 8.5; rect(g, k - 2, by - 13, 4, 15, '#a63c2c'); ell(g, k, by - 13, 3, 2.4, '#d6a84c'); }
    }
    g.restore();
    // painted-on clutter: trees at the back, flower beds, stones
    for (const [x, y, r, kind] of [[36, 170, 27, 'blossom'], [326, 160, 19, 'maple'], [566, 150, 20, 'blossom'], [858, 176, 30, 'maple'], [306, 222, 17, 'green'], [590, 208, 15, 'green']]) K.tree(g, x, y, r, s, kind, x);
    for (const [x, y, r, f] of [[112, 208, 13, '#f2a0b5'], [280, 196, 12, '#ffd86b'], [610, 196, 11, '#f2a0b5'], [776, 210, 12, '#ffffff'], [128, 436, 14, '#c9a2ff'], [338, 434, 10, '#ffd86b'], [578, 470, 13, '#f2a0b5'], [640, 332, 12, '#ffffff'], [866, 364, 14, '#ffd86b'], [200, 520, 16, '#f2a0b5'], [300, 530, 12, '#ffffff']]) K.bush(g, x, y, r, s, f);
    for (const [x, y, rx] of [[292, 512, 16], [312, 522, 9], [600, 536, 13], [812, 366, 11], [20, 410, 14]]) K.rock(g, x, y, rx, rx * .65, s);
    for (const [x, y] of [[92, 232], [348, 182], [790, 244]]) nobori(g, x, y);
    for (let i = 0; i < 3; i++) { // jizo by the roadside
      const x = 34 + i * 19, y = 264 + (i % 2) * 3;
      shadow(g, x, y, 10, 3.5); rr(g, x - 7, y - 17, 14, 17, 6, '#99998e'); ell(g, x, y - 21, 6.5, 6.5, '#aaaa9e');
      poly(g, [[x - 6, y - 15], [x + 6, y - 15], [x, y - 7]], '#c24a3a');
      path(g, [[x - 3, y - 21], [x - 1, y - 21]], '#4a4a44', 1); path(g, [[x + 1, y - 21], [x + 3, y - 21]], '#4a4a44', 1);
      if (winter) ell(g, x, y - 27, 6, 2.6, '#eef3f5');
    }
  }

  // ---------------------------------------------------------------- water (under everyone)
  function animate(env) {
    const g = env.ctx, t = env.t;
    for (let i = 0; i < 46; i++) { // light sliding downstream
      const k = (noise(i) + t * .035) % 1, [x, y, a] = along(CANAL, k), off = (noise(i + 40) - .5) * 18;
      const px = x - Math.sin(a) * off, py = y + Math.cos(a) * off + 3, len = 4 + noise(i + 3) * 7;
      if (Math.hypot(px - 717, py - 420) < 34) continue;
      path(g, [[px, py], [px + Math.cos(a) * len, py + Math.sin(a) * len]], `rgba(220,248,250,${.18 + .25 * Math.abs(Math.sin(t * 2 + i))})`, 1.3);
    }
    for (const [i, base] of [[0, .09], [1, .14], [2, .58]]) { // ducks
      const k = base + Math.sin(t * .13 + i * 2.1) * .045, [x, y] = along(CANAL, k), dir = Math.cos(t * .13 + i * 2.1) > 0 ? -1 : 1;
      const bob = Math.sin(t * 3 + i) * .9, yy = y + bob + (i === 1 ? 7 : -1), small = i === 1 ? .7 : 1;
      K.ripples(g, x, yy + 4, t + i, 14, .45);
      g.save(); g.translate(x, yy); g.scale(dir * small, small);
      ell(g, 0, 0, 8.5, 5, i === 2 ? '#8a6b46' : '#f3eee2'); poly(g, [[-7, -2], [-12, -6], [-6, 2]], i === 2 ? '#8a6b46' : '#f3eee2');
      ell(g, 6, -6, 3.8, 3.6, i === 2 ? '#2f6b52' : '#f3eee2'); poly(g, [[9, -7], [14, -5], [9, -4]], '#eea13a'); ell(g, 7, -7, .9, .9, '#20201c');
      g.restore();
    }
    const [bx, by] = along(CANAL, .2), rock = Math.sin(t * 1.3) * .03; // a moored boat
    g.save(); g.translate(bx, by + 3 + Math.sin(t * 1.3) * 1.1); g.rotate(-.55 + rock);
    ell(g, 0, 5, 27, 8, 'rgba(10,30,35,.35)');
    poly(g, [[-30, -5], [30, -5], [20, 8], [-20, 8]], '#7d5a39'); poly(g, [[-24, -3], [24, -3], [17, 3], [-17, 3]], '#57402a');
    rect(g, -8, -4, 3, 9, '#9a764e'); rect(g, 8, -4, 3, 9, '#9a764e'); path(g, [[-30, -5], [30, -5]], '#b08a5e', 1.6);
    g.restore();
    if (env.wet) for (const [x, y, r] of [[360, 366, 26], [506, 396, 32], [296, 290, 18], [610, 392, 22], [254, 446, 20], [800, 446, 18]]) {
      ell(g, x, y, r, r * .32, 'rgba(120,150,175,.42)'); ell(g, x - r * .2, y - 1, r * .45, r * .1, 'rgba(235,245,255,.4)');
      K.ripples(g, x + Math.sin(x) * r * .4, y, env.t * 2 + x, r * .5, .8);
    }
  }

  // ---------------------------------------------------------------- the four shops
  function facade(g, env, zone, x, y, roofCol) { // static part, cached as a sprite; (x, y) = middle of the doorstep
    const winter = env.winter, two = zone === 'print_shop';
    shadow(g, x + 6, y + 1, 92, 17, .42);
    rect(g, x - 66, y - 6, 132, 9, '#79756a');
    for (let k = -66; k < 66; k += 22) rect(g, x + k, y - 6, 1.5, 9, 'rgba(0,0,0,.25)');
    const wall = { tea_shop: '#8d6c4a', fish_shop: '#7c6a58', print_shop: '#d8cdb2', workshop: '#8a6239' }[zone];
    K.planks(g, x - 62, y - 68, 124, 62, wall, two ? 31 : 9);
    rect(g, x - 62, y - 68, 124, 12, 'rgba(0,0,0,.28)');
    for (const k of [-62, -37, 34, 58]) rect(g, x + k, y - 68, 4.5, 62, '#4d3624');
    rect(g, x - 35, y - 52, 70, 46, '#2b1f18'); // doorway and the room behind it
    rect(g, x - 33, y - 30, 66, 2, '#4d3624'); rect(g, x - 33, y - 16, 66, 10, '#3d2c1f');
    if (zone === 'tea_shop') {
      for (let i = 0; i < 5; i++) { rr(g, x - 30 + i * 13, y - 40, 9, 10, 3, ['#6f8a6a', '#a4653f', '#d6c9a5'][i % 3]); rect(g, x - 28 + i * 13, y - 42, 5, 2, '#2b2320'); }
      for (const d of [-1, 1]) K.lattice(g, x + d * 48 - 7, y - 48, 14, 22);
    } else if (zone === 'fish_shop') {
      for (let i = 0; i < 4; i++) { const fx = x - 24 + i * 16; path(g, [[fx, y - 46], [fx, y - 41]], '#c9b990', 1); ell(g, fx, y - 34, 3.2, 8, '#8fa6b4'); poly(g, [[fx, y - 28], [fx - 3, y - 22], [fx + 3, y - 22]], '#8fa6b4'); ell(g, fx + 1, y - 38, .9, .9, '#1b1b1b'); }
      for (const d of [-1, 1]) K.lattice(g, x + d * 48 - 7, y - 46, 14, 18, '#cfd8d4');
    } else if (zone === 'print_shop') {
      for (let r = 0; r < 2; r++) for (let i = 0; i < 12; i++) rect(g, x - 30 + i * 5, y - 44 + r * 16 - (i % 3), 4, 11 + (i % 3), ['#8d4b43', '#4b6a7a', '#b39a62', '#56704c', '#d8cdb2'][(i + r * 2) % 5]);
      for (const d of [-1, 1]) K.lattice(g, x + d * 48 - 8, y - 52, 16, 30);
    } else {
      for (const [dx, len] of [[-24, 16], [-12, 20], [14, 18], [26, 14]]) { path(g, [[x + dx, y - 46], [x + dx, y - 46 + len]], '#a57a4c', 2.4); rect(g, x + dx - 4, y - 46 + len - 3, 8, 6, '#9aa0a4'); }
      poly(g, [[x - 8, y - 42], [x + 8, y - 36], [x + 7, y - 31], [x - 9, y - 37]], '#b6bcc0');
      for (const d of [-1, 1]) K.lattice(g, x + d * 48 - 7, y - 44, 14, 20, '#d9c49a');
    }
    // counter or workbench across the front
    if (zone === 'fish_shop') {
      poly(g, [[x - 58, y - 14], [x - 36, y - 14], [x - 34, y + 2], [x - 62, y + 2]], '#8a6a48');
      poly(g, [[x + 36, y - 14], [x + 58, y - 14], [x + 62, y + 2], [x + 34, y + 2]], '#8a6a48');
      for (const d of [-48, 48]) { ell(g, x + d, y - 14, 13, 4.5, '#dceef3'); for (let i = 0; i < 3; i++) { ell(g, x + d - 6 + i * 6, y - 15 - (i % 2), 6, 2.1, i % 2 ? '#e07a5a' : '#6f8fa6', .35); } }
    } else if (zone === 'workshop') {
      rr(g, x + 34, y - 20, 34, 6, 1, '#b88a57'); for (const d of [37, 63]) rect(g, x + d, y - 14, 3, 15, '#6a4a30');
      rect(g, x + 42, y - 27, 12, 7, '#c49a68'); path(g, [[x + 57, y - 21], [x + 65, y - 28]], '#8d939a', 2);
      path(g, [[x - 56, y], [x - 56, y - 24], [x - 44, y - 24]], '#8b6844', 3); path(g, [[x - 56, y - 12], [x - 40, y - 12], [x - 40, y]], '#8b6844', 3);
    } else {
      rr(g, x + 36, y - 16, 28, 7, 1, '#a57a4c'); rect(g, x + 38, y - 9, 3, 10, '#6a4a30'); rect(g, x + 59, y - 9, 3, 10, '#6a4a30');
      if (zone === 'tea_shop') { ell(g, x + 45, y - 20, 6, 5, '#33383b'); path(g, [[x + 50, y - 20], [x + 55, y - 24]], '#33383b', 2); for (const d of [56, 61]) ell(g, x + d, y - 17, 2.6, 2, '#e6d9b8'); }
      else { for (let i = 0; i < 4; i++) rect(g, x + 39 + i, y - 20 - i * 3, 22 - i * 2, 3, i % 2 ? '#efe6cf' : '#d6c9a5'); }
      for (const d of [-54, -42]) { rr(g, x + d - 5, y - 10, 11, 11, 3, '#a4653f'); ell(g, x + d, y - 13, 7, 5, K.LEAF[env.season].green[1]); }
    }
    if (two) { // a loft above, so the print shop stands taller
      K.roof(g, x, y - 62, 158, 18, roofCol, winter);
      rect(g, x - 40, y - 96, 80, 20, '#d8cdb2'); for (const k of [-40, -14, 12, 37]) rect(g, x + k, y - 96, 3, 20, '#4d3624');
      K.lattice(g, x - 32, y - 91, 15, 11); K.lattice(g, x + 18, y - 91, 15, 11);
      K.roof(g, x, y - 94, 116, 22, roofCol, winter);
    } else {
      K.roof(g, x, y - 64, 160, 38, roofCol, winter);
      if (zone !== 'fish_shop') { rect(g, x + 36, y - 108, 11, 18, '#6b645c'); rect(g, x + 34, y - 110, 15, 4, '#3c3833'); }
    }
    // hanging wooden signboard
    const name = { tea_shop: '松月茶', fish_shop: '鮮魚', print_shop: '墨香堂', workshop: '匠' }[zone], sw = name.length * 13 + 12;
    rr(g, x - sw / 2, y - 66, sw, 15, 2, '#3a271a'); g.strokeStyle = '#b8914c'; g.lineWidth = 1; g.strokeRect(x - sw / 2 + 2, y - 64, sw - 4, 11);
    text(g, name, x, y - 55, 11, '#f0d99c');
  }

  function shop(env, [zone, x, y, roofCol, curtain, sign]) {
    const g = env.ctx, t = env.t, backlog = env.zoneState(zone).backlog || 0, busy = env.count(zone);
    K.sprite(g, env, zone, x - 96, y - 135, 196, 154, s => facade(s, env, zone, x, y, roofCol));
    for (let i = 0; i < 4; i++) { // noren curtain, stirring
      const nx = x - 34 + i * 17.2, sway = Math.sin(t * 1.6 + i * .8 + x) * (env.weather === 'breeze' ? 3 : 1.3);
      poly(g, [[nx, y - 50], [nx + 15.8, y - 50], [nx + 15.8 + sway, y - 31], [nx + sway, y - 30]], curtain);
      path(g, [[nx + 1, y - 46], [nx + 15, y - 46]], 'rgba(255,255,255,.22)', 1);
    }
    path(g, [[x - 36, y - 50], [x + 36, y - 50]], '#c9a878', 2);
    ell(g, x, y - 40, 8, 8, 'rgba(255,250,235,.92)'); text(g, sign, x, y - 36, 11, curtain);
    if (zone !== 'fish_shop' && zone !== 'print_shop') K.smoke(g, x + 42, y - 112, t + x, busy ? 1 : .4);
    else if (busy) K.smoke(g, x + 50, y - 72, t + x, .5);
    K.crates(g, x + 70, y - 14, backlog);
  }

  // ---------------------------------------------------------------- street furniture
  function well(env) {
    const g = env.ctx;
    K.sprite(g, env, 'well', 390, 215, 100, 105, s => {
      shadow(s, 443, 308, 40, 11, .4);
      rect(s, 414, 282, 52, 22, '#85877d'); ell(s, 440, 304, 26, 8, '#75776d');
      for (let r = 0; r < 3; r++) for (let i = 0; i < 5; i++) rr(s, 415 + i * 10.4 - (r % 2) * 4, 283 + r * 8, 9.4, 7, 2, ['#96988d', '#a6a89c', '#8a8c82'][(i + r) % 3]);
      ell(s, 440, 282, 27, 9, '#b3b4a7'); ell(s, 440, 282, 20, 6, '#14323b'); ell(s, 434, 281, 8, 1.8, 'rgba(160,220,230,.45)');
      path(s, [[416, 284], [416, 244]], '#5b3f2c', 4.5); path(s, [[464, 284], [464, 244]], '#5b3f2c', 4.5); path(s, [[416, 252], [464, 252]], '#5b3f2c', 3);
      K.roof(s, 440, 248, 66, 17, '#76503a', env.winter);
    });
    const drop = 265 + Math.sin(env.t * .8) * 4;
    path(g, [[440, 253], [440, drop]], '#d8cbb0', 1); rr(g, 434, drop, 12, 10, 2, '#8a6445'); rect(g, 434, drop + 3, 12, 1.5, '#4a3628');
  }

  function candyStall(env) {
    const g = env.ctx, open = env.zoneState('town_square').stall !== 'closed';
    K.sprite(g, env, `stall${open}`, 500, 270, 100, 92, s => {
      shadow(s, 551, 352, 44, 11, .4);
      for (const x of [522, 576]) path(s, [[x, 350], [x, 298]], '#5b3f2c', 3.4);
      K.planks(s, 519, 328, 60, 22, '#8a6445', 12);
      rect(s, 516, 325, 66, 5, '#b88a57');
      if (open) for (let i = 0; i < 6; i++) { // sweets on sticks and in trays
        const x = 524 + i * 10;
        ell(s, x, 322, 4.8, 3.6, i % 2 ? '#f3d9a0' : '#e48f7a'); ell(s, x - 1, 321, 1.8, 1.2, 'rgba(255,255,255,.6)');
        if (i % 2 === 0) { path(s, [[x + 3, 324], [x + 3, 312]], '#d8c49a', 1); for (let k = 0; k < 3; k++) ell(s, x + 3, 312 + k * 3.6, 2.2, 2, ['#f4a8c0', '#fff3e0', '#a8cf86'][k]); }
      }
      text(s, '糖', 549, 344, 12, '#f6eed9');
      for (let i = 0; i < 6; i++) {
        const x = 514 + i * 11.6, c = i % 2 ? '#f4ead0' : '#c24a38';
        poly(s, [[x + 3, 288], [x + 14.6, 288], [x + 12.6, 302], [x, 302]], c); ell(s, x + 6.3, 302, 6.3, 4, c);
      }
      rect(s, 515, 286, 71, 3, '#5b3f2c');
    });
  }

  function lanternPost(env, x, y) {
    const g = env.ctx;
    shadow(g, x, y, 11, 4); path(g, [[x, y], [x, y - 46], [x + 10, y - 50]], '#4f3826', 3.6);
    K.paperLantern(g, x + 11 + Math.sin(env.t * 1.5 + x) * 1.2, y - 39, false);
  }

  function willow(env) {
    const g = env.ctx, t = env.t, x = 830, y = 318;
    shadow(g, x, y, 34, 9);
    poly(g, [[x - 6, y + 2], [x - 3, y - 40], [x - 10, y - 66], [x, y - 58], [x + 9, y - 70], [x + 4, y - 36], [x + 8, y + 2]], '#564030');
    const cols = [['#7fae55', '#98c468'], ['#5d9450', '#77ab62'], ['#c2a040', '#d9bb58'], ['#9fb0b2', '#d5dfe2']][env.season];
    ell(g, x, y - 74, 30, 17, cols[0]);
    for (let i = 0; i < 26; i++) {
      const sx = x - 32 + i * 2.5, sy = y - 78 - Math.sin(i / 25 * Math.PI) * 9, len = 32 + noise(i + 2) * 30;
      const sway = Math.sin(t * 1.1 + i * .4) * (env.weather === 'breeze' ? 8 : 3.5);
      quad(g, [sx, sy], [sx + (i - 13) * .8, sy + len * .3], [sx + (i - 13) * .9 + sway, sy + len], cols[i % 2], 1.2);
      for (let k = .4; k < 1; k += .2) ell(g, sx + (i - 13) * .85 * k + sway * k * k, sy + len * k, 1.2, 3, cols[(i + 1) % 2], .4);
    }
  }

  function chicken(env, x, y, i) {
    const g = env.ctx, t = env.t + i * 1.7, peck = Math.max(0, Math.sin(t * 3.1)) * (Math.sin(t * .7) > 0 ? 1 : 0);
    const dir = Math.sin(t * .23 + i) > 0 ? 1 : -1, col = ['#f2ede0', '#b9753c', '#e8c98a'][i % 3];
    shadow(g, x, y + 3, 8, 3);
    g.save(); g.translate(x + Math.sin(t * .31) * 8, y); g.scale(dir, 1);
    path(g, [[-1, -1], [-2, 3]], '#d59a3a', 1.2); path(g, [[2, -1], [3, 3]], '#d59a3a', 1.2);
    ell(g, 0, -5, 6.5, 5, col); poly(g, [[-5, -7], [-11, -12], [-4, -3]], col);
    const hx = 6 + peck * 2, hy = -10 + peck * 9;
    ell(g, hx, hy, 3.2, 3.2, col); ell(g, hx, hy - 3, 1.8, 1.6, '#d0412f'); poly(g, [[hx + 2.5, hy - 1], [hx + 6, hy + .5], [hx + 2.5, hy + 1.5]], '#e0a23c'); ell(g, hx + 1, hy - .6, .7, .7, '#1e1a16');
    g.restore();
  }

  function dog(env) { // asleep outside the workshop
    const g = env.ctx, x = 352, y = 462, breathe = Math.sin(env.t * 1.8) * .5;
    shadow(g, x, y + 5, 18, 5);
    quad(g, [x + 12, y], [x + 22, y - 2], [x + 17, y - 9 + Math.sin(env.t * 2.6) * 1.5], '#b98a55', 3.6);
    ell(g, x + 2, y - 2, 13, 7.5 + breathe, '#c99a62'); ell(g, x - 10, y - 1, 7, 6, '#d5aa72');
    poly(g, [[x - 15, y - 5], [x - 14, y - 12], [x - 9, y - 6]], '#8a6038'); poly(g, [[x - 8, y - 6], [x - 3, y - 10], [x - 4, y - 3]], '#8a6038');
    path(g, [[x - 14, y - 1], [x - 11, y - 1]], '#3a2c20', 1); ell(g, x - 16, y + 1, 1.5, 1.2, '#2b2018');
  }

  function fishRack(env) {
    const g = env.ctx;
    for (const x of [532, 594]) { shadow(g, x, 156, 8, 3); path(g, [[x, 156], [x, 112]], '#76553c', 3); }
    path(g, [[528, 116], [598, 116]], '#76553c', 2.4);
    for (let i = 0; i < 6; i++) {
      const x = 538 + i * 10.4, a = Math.sin(env.t * 1.4 + i) * .1;
      g.save(); g.translate(x, 116); g.rotate(a);
      path(g, [[0, 0], [0, 5]], '#d8cbb0', .8); ell(g, 0, 13, 3, 8, i % 2 ? '#c99a62' : '#a9845a'); poly(g, [[0, 19], [-3, 25], [3, 25]], '#a9845a'); ell(g, 0, 8, .8, .8, '#2b2018');
      g.restore();
    }
  }

  function paperLines(env) { // fresh prints drying beside the print shop
    const g = env.ctx;
    for (const x of [786, 868]) { shadow(g, x, 236, 8, 3); path(g, [[x, 236], [x, 180]], '#76553c', 3); }
    for (const [row, y] of [[0, 184], [1, 209]]) {
      quad(g, [786, y], [827, y + 8], [868, y], '#d8cbb0', 1);
      for (let i = 0; i < 4; i++) {
        const x = 793 + i * 18, yy = y + Math.sin((i + .6) / 4.4 * Math.PI) * 4, flap = Math.sin(env.t * 2.2 + i * 1.3 + row) * 2;
        poly(g, [[x, yy], [x + 13, yy], [x + 13 + flap, yy + 18], [x + flap, yy + 19]], '#f3ead2');
        for (let k = 0; k < 3; k++) path(g, [[x + 3.5 + k * 3.4 + flap * .5, yy + 4], [x + 3.5 + k * 3.4 + flap * .7, yy + 14 - (k + i) % 3 * 2]], 'rgba(40,30,60,.65)', 1);
        rect(g, x + 5, yy - 2, 3, 4, '#8a6445');
      }
    }
  }

  function teaBench(env) { // red felt bench under a paper parasol
    const g = env.ctx, x = 52, y = 214;
    shadow(g, x + 3, y + 2, 34, 8);
    path(g, [[x - 18, y - 4], [x - 18, y + 2]], '#5b3f2c', 3); path(g, [[x + 18, y - 4], [x + 18, y + 2]], '#5b3f2c', 3);
    rr(g, x - 24, y - 11, 48, 8, 2, '#c24436'); rect(g, x - 22, y - 4, 6, 8, '#a8372c');
    ell(g, x - 7, y - 14, 5, 4, '#33383b'); ell(g, x + 8, y - 12, 3, 2.2, '#e6d9b8');
    path(g, [[x + 26, y + 2], [x + 16, y - 52]], '#76553c', 2.4);
    g.save(); g.translate(x + 15, y - 54); g.rotate(-.18);
    for (let i = 0; i < 10; i++) { const a0 = Math.PI + i / 10 * Math.PI; poly(g, [[0, -14], [Math.cos(a0) * 36, Math.sin(a0) * 6 + 2], [Math.cos(a0 + Math.PI / 10) * 36, Math.sin(a0 + Math.PI / 10) * 6 + 2]], i % 2 ? '#c9493a' : '#dd6450'); }
    ell(g, 0, -14, 2.5, 2.5, '#3a271a'); if (env.winter) ell(g, 0, -9, 22, 5, '#eef3f5'); g.restore();
  }

  function yard(env) { // timber, sawhorse and shavings by the workshop
    const g = env.ctx;
    for (let r = 0; r < 3; r++) for (let i = 0; i < 4 - r; i++) {
      const x = 92 + i * 13 + r * 6.5, y = 430 - r * 11;
      if (!r) shadow(g, x, y + 7, 9, 3);
      ell(g, x, y, 6.6, 6.2, '#6e4c30'); ell(g, x, y, 4.6, 4.3, '#d2a96f'); ell(g, x, y, 2, 1.8, '#a8824f');
    }
    shadow(g, 330, 420, 34, 7);
    for (const x of [308, 348]) { path(g, [[x - 6, 420], [x, 404], [x + 6, 420]], '#6a4a30', 2.6); }
    rr(g, 298, 399, 62, 6, 1, '#c49a68'); path(g, [[322, 398], [344, 384]], '#aab0b4', 4); rr(g, 342, 379, 9, 8, 3, '#76553c');
    for (let i = 0; i < 18; i++) ell(g, 300 + noise(i) * 62, 420 + noise(i + 30) * 10, 2.4, 1.1, '#e3c590', noise(i + 9) * 3);
  }

  function laundry(env) {
    const g = env.ctx;
    for (const x of [22, 132]) { shadow(g, x, 492, 8, 3); path(g, [[x, 492], [x, 446]], '#76553c', 3); }
    quad(g, [22, 450], [77, 460], [132, 450], '#d8cbb0', 1.2);
    [['#4b6a9a', 36, 20], ['#f1e6c8', 64, 26], ['#b9493a', 96, 18]].forEach(([c, x, w], i) => {
      const f = Math.sin(env.t * 1.9 + i * 2) * 3, y = 454 + (i === 1 ? 2 : 0);
      poly(g, [[x, y], [x + w, y], [x + w + f, y + 24], [x + f, y + 23]], c);
      path(g, [[x + w / 2, y + 1], [x + w / 2 + f, y + 23]], 'rgba(0,0,0,.18)', 1);
    });
  }

  function mill(env) {
    const g = env.ctx, t = env.t, cx = 697, cy = 488, R = 31;
    K.sprite(g, env, 'mill', 700, 410, 130, 130, s => {
      shadow(s, 766, 526, 60, 12, .42);
      K.planks(s, 728, 474, 76, 52, '#86664a', 10);
      rect(s, 728, 474, 76, 9, 'rgba(0,0,0,.28)');
      for (const x of [728, 800]) rect(s, x, 474, 4, 52, '#4d3624');
      rect(s, 744, 496, 20, 30, '#3a291c'); K.lattice(s, 776, 490, 16, 16);
      K.roof(s, 766, 478, 100, 34, '#8a7248', env.winter);
      for (const [x, y] of [[816, 516], [828, 522]]) { shadow(s, x, y + 8, 11, 4); rr(s, x - 8, y - 10, 16, 19, 7, '#d8c49a'); path(s, [[x - 4, y - 9], [x + 4, y - 9]], '#8a6a48', 2); }
    });
    g.save(); g.translate(cx, cy);
    shadow(g, 3, R * .9, R, 9, .35);
    const a0 = t * .7;
    for (let i = 0; i < 12; i++) {
      const a = a0 + i / 12 * TAU;
      path(g, [[0, 0], [Math.cos(a) * R * .8, Math.sin(a) * R * .8]], '#5b3f2c', 2.2);
      g.save(); g.rotate(a); rect(g, R - 8, -4.5, 10, 9, '#8a6844'); rect(g, R - 8, -4.5, 10, 2, '#b08a5e'); g.restore();
    }
    ell(g, 0, 0, R - 3, R - 3); stroke(g, '#76553c', 4.5); ell(g, 0, 0, R * .55, R * .55); stroke(g, '#6a4a30', 2.5);
    ell(g, 0, 0, 5, 5, '#3a291c'); path(g, [[0, 0], [34, 0]], '#4a3628', 4);
    g.restore();
    for (let i = 0; i < 14; i++) { const k = (t * 1.1 + i / 14) % 1; ell(g, cx - 26 + noise(i) * 36 - k * 6, cy + R - 4 - Math.sin(k * Math.PI) * 11, 1.4, 1.4, `rgba(225,248,252,${.85 * (1 - k)})`); }
    K.ripples(g, cx - 10, cy + R - 2, t * 1.6, 24, .7);
  }

  function persimmon(env) {
    const g = env.ctx;
    K.sprite(g, env, 'persimmon', 806, 330, 74, 96, s => {
      K.tree(s, 846, 416, 25, env.season, 'green', 5);
      if (env.season >= 2) for (let i = 0; i < 16; i++) { const x = 846 + (noise(i + 1) - .5) * 46, y = 381 + (noise(i + 50) - .5) * 30; ell(s, x, y, 3.2, 3, '#ee7a22'); ell(s, x - .8, y - 1, 1, .8, '#ffc070'); path(s, [[x, y - 3], [x + 1, y - 5]], '#4a3628', 1); }
      else if (env.season === 0) for (let i = 0; i < 18; i++) ell(s, 846 + (noise(i + 1) - .5) * 46, 381 + (noise(i + 50) - .5) * 32, 2.4, 2.2, '#fff6e0');
    });
  }

  function extras(env) { // flags, lantern strings, sparrows, butterflies, a kite
    const g = env.ctx, t = env.t;
    for (const [x, y, s, c] of [[92, 232, '茶', '#2f5f86'], [348, 182, '魚', '#b9493a'], [790, 244, '書', '#4b3b72']]) {
      const f = Math.sin(t * 2.4 + x) * 2.6;
      poly(g, [[x + 2, y - 63], [x + 16, y - 63], [x + 16 + f, y - 22], [x + 2 + f * .5, y - 24]], c);
      text(g, s, x + 9 + f * .4, y - 42, 11, '#f6eed9');
    }
    STRINGS.forEach(([[x0, y0], [x1, y1]], j) => {
      const mx = (x0 + x1) / 2, my = Math.max(y0, y1) + 16;
      quad(g, [x0, y0], [mx, my], [x1, y1], '#3a2c22', 1.1);
      for (let i = 1; i < 6; i++) {
        const k = i / 6, x = (1 - k) ** 2 * x0 + 2 * k * (1 - k) * mx + k * k * x1, y = (1 - k) ** 2 * y0 + 2 * k * (1 - k) * my + k * k * y1;
        K.paperLantern(g, x + Math.sin(t * 1.6 + i + j * 3) * 1.3, y + 7, false, .62, i % 2 ? '#c2503c' : '#e8dcc0');
      }
    });
    if (env.dark < .5 && !env.wet) {
      for (let i = 0; i < 5; i++) { // sparrows hopping on the square, now and then taking off
        const cycle = (t * .085 + i * .19) % 1, baseX = 336 + noise(i + 3) * 60 + (i % 2) * 150, baseY = 398 + noise(i + 8) * 26;
        if (cycle > .82) { const k = (cycle - .82) / .18; K.bird(g, baseX + k * 190 * (i % 2 ? 1 : -1), baseY - k * k * 300, 5.5, Math.sin(t * 22 + i), '#5a4632'); continue; }
        const hop = Math.abs(Math.sin(t * 5 + i * 2)) * (Math.sin(t * .9 + i) > .3 ? 4 : 0);
        shadow(g, baseX, baseY + 2, 4, 1.6); ell(g, baseX, baseY - 2 - hop, 4, 3, '#8a6a48'); ell(g, baseX + 3, baseY - 4.5 - hop, 2.4, 2.3, '#6e5036'); ell(g, baseX - 1, baseY - 1 - hop, 2.4, 1.6, '#cdb58e'); poly(g, [[baseX - 3, baseY - 3 - hop], [baseX - 8, baseY - 5 - hop], [baseX - 3, baseY - 1 - hop]], '#6e5036');
      }
      if (env.season < 2) for (let i = 0; i < 6; i++) K.butterfly(g, [150, 300, 590, 660, 250, 840][i] + Math.sin(t * .6 + i * 2) * 34, [216, 226, 476, 340, 514, 372][i] + Math.cos(t * .83 + i) * 18, t + i, ['#ffe36b', '#ffffff', '#ffab6b'][i % 3]);
      const kx = 596 + Math.sin(t * .5) * 24, ky = 38 + Math.cos(t * .7) * 9; // a child's kite above the roofs
      quad(g, [kx, ky + 10], [kx - 4, 90], [640, 128], 'rgba(60,50,40,.45)', .8);
      poly(g, [[kx, ky - 12], [kx + 10, ky], [kx, ky + 11], [kx - 10, ky]], '#d8503c'); path(g, [[kx, ky - 12], [kx, ky + 11]], '#f6eed9', 1); path(g, [[kx - 10, ky], [kx + 10, ky]], '#f6eed9', 1);
      for (let i = 1; i < 5; i++) ell(g, kx + i * 5 + Math.sin(t * 4 + i) * 2.5, ky + 11 + i * 4, 2.4, 1.3, i % 2 ? '#f6eed9' : '#d8503c', .7);
    }
    for (let i = 0; i < 4; i++) K.bird(g, ((t * 14 + i * 26 + (i % 2) * 9) % 1100) - 110, 30 + (i % 2) * 9 + i * 3, 6, Math.sin(t * 6 + i), env.dark > .5 ? '#c5cbe0' : '#3c4350');
    if (env.winter) { // somebody built a snowman
      shadow(g, 168, 512, 20, 6); ell(g, 168, 500, 15, 13, '#eef4f7'); ell(g, 168, 481, 10, 9.5, '#f8fbfc');
      ell(g, 165, 479, 1.3, 1.3, '#222'); ell(g, 171, 479, 1.3, 1.3, '#222'); poly(g, [[168, 482], [178, 484], [168, 485]], '#e3762e');
      rect(g, 159, 489, 18, 3.5, '#c24436'); rect(g, 172, 491, 4, 10, '#c24436'); ell(g, 168, 471, 9, 3, '#a8824f');
    }
  }

  function scarecrow(env) {
    const g = env.ctx, x = 546, y = 508, sway = Math.sin(env.t * 1.2) * 1.2;
    shadow(g, x, y, 12, 4); path(g, [[x, y], [x + sway, y - 34]], '#76553c', 3); path(g, [[x - 14 + sway, y - 24], [x + 14 + sway, y - 26]], '#76553c', 3);
    poly(g, [[x - 8 + sway, y - 28], [x + 8 + sway, y - 28], [x + 10, y - 10], [x - 10, y - 10]], '#4b6a9a');
    ell(g, x + sway, y - 34, 6, 6, '#e6d3a8'); poly(g, [[x - 12 + sway, y - 36], [x + sway, y - 47], [x + 12 + sway, y - 36]], '#c9a558');
    path(g, [[x - 3 + sway, y - 34], [x - 1 + sway, y - 34]], '#3a2c20', 1.4); path(g, [[x + 1 + sway, y - 34], [x + 3 + sway, y - 34]], '#3a2c20', 1.4);
  }

  function scene(env) {
    const g = env.ctx;
    return [
      ...SHOPS.map(s => [s[2], () => shop(env, s)]),
      [305, () => well(env)], [350, () => candyStall(env)],
      [156, () => fishRack(env)], [214, () => teaBench(env)], [232, () => extras(env)], [236, () => paperLines(env)],
      [218, () => { for (const [x, c] of [[364, '#6a8fa0'], [520, '#8a6445']]) {
        shadow(g, x, 238, 18, 6); ell(g, x, 234, 14, 7, c); rect(g, x - 14, 214, 28, 20, c); ell(g, x, 214, 14, 7, c);
        for (const d of [218, 231]) path(g, [[x - 14, d], [x, d + 5], [x + 14, d]], '#3a2c22', 1.6);
        ell(g, x, 214, 11, 5, '#2c5866'); ell(g, x + Math.sin(env.t + x) * 4, 214, 4.5, 1.6, '#e58a4a');
      } }],
      [318, () => willow(env)],
      ...POSTS.map(([x, y]) => [y, () => lanternPost(env, x, y)]),
      [416, () => persimmon(env)], [421, () => yard(env)], [466, () => dog(env)],
      [492, () => laundry(env)], [508, () => scarecrow(env)],
      [472, () => chicken(env, 586, 468, 0)], [494, () => chicken(env, 614, 490, 1)], [520, () => chicken(env, 576, 518, 2)],
      [525, () => mill(env)],
      [540, () => { K.tree(g, 24, 556, 34, env.season, 'maple', 3); }],
      [356, () => K.sprite(g, env, 'oldtree', 0, 250, 116, 115, s => K.tree(s, 56, 356, 33, env.season, 'blossom', 9))],
    ];
  }

  // ---------------------------------------------------------------- after dusk
  function glowing(env) {
    const g = env.ctx, t = env.t, a = env.dark;
    if (a < .25) return;
    g.save(); g.globalCompositeOperation = 'lighter';
    for (const [, x, y] of SHOPS) { // lamps inside the shops
      glow(g, x, y - 26, 44, '255,170,70', .34 * a);
      for (const d of [-48, 48]) { rect(g, x + d - 6, y - 46, 12, 17, `rgba(255,190,90,${.42 * a})`); glow(g, x + d, y - 38, 20, '255,170,70', .3 * a); }
      glow(g, x, y + 8, 56, '255,160,70', .16 * a);
    }
    BACK_HOUSES.forEach(([x, y, w], i) => {
      const h = 20 + (i % 3) * 4;
      for (const d of i % 3 ? [-.25, .22] : [.22]) { rect(g, x + w * d - 3.5, y + 8 - h + 7.5, 7, 8, `rgba(255,196,100,${.75 * a})`); glow(g, x + w * d, y + 19 - h, 11, '255,170,70', .4 * a); }
    });
    rect(g, 777, 491, 14, 14, `rgba(255,190,90,${.45 * a})`); glow(g, 784, 498, 30, '255,170,70', .4 * a);
    const lamp = (x, y, r, s) => { const f = .92 + Math.sin(t * 6 + x) * .08; glow(g, x, y, r, '255,150,60', .5 * a * f); ell(g, x, y, 3.6 * s, 5 * s, `rgba(255,205,120,${.7 * a})`); };
    for (const [x, y] of POSTS) lamp(x + 11 + Math.sin(t * 1.5 + x) * 1.2, y - 39, 24, 1.1);
    STRINGS.forEach(([[x0, y0], [x1, y1]], j) => {
      const mx = (x0 + x1) / 2, my = Math.max(y0, y1) + 16;
      for (let i = 1; i < 6; i++) { const k = i / 6; lamp((1 - k) ** 2 * x0 + 2 * k * (1 - k) * mx + k * k * x1 + Math.sin(t * 1.6 + i + j * 3) * 1.3, (1 - k) ** 2 * y0 + 2 * k * (1 - k) * my + k * k * y1 + 7, 13, .65); }
    });
    for (let i = 0; i < 14; i++) { // lamplight shivering on the canal
      const [x, y] = along(CANAL, (i + .5) / 15), w = 5 + Math.sin(t * 2.4 + i * 1.7) * 3;
      path(g, [[x - w, y + 4 + Math.sin(t + i) * 3], [x + w, y + 4 + Math.sin(t + i) * 3]], `rgba(255,190,100,${.32 * a})`, 1.4);
    }
    glow(g, 312, 60, 16, '255,200,110', .5 * a);
    g.restore();
  }

  window.ZEN_MAPS.town = {
    hub: { x: 440, y: 350 },
    at: { town_square: [440, 320], tea_shop: [190, 190], fish_shop: [440, 145], print_shop: [690, 195], workshop: [230, 420] },
    labels: { town_square: [440, 410], tea_shop: [190, 272], fish_shop: [440, 228], print_shop: [690, 277], workshop: [230, 504] },
    lights: [[190, 190, 62], [440, 145, 62], [690, 195, 62], [230, 420, 62], [552, 330, 48]],
    footprints: [],
    sky, background, animate, scene, glow: glowing,
  };
})();
