/* 后山 — the back mountain: layered peaks, a waterfall and its stream, the quarry, a star terrace on a crag,
   a steaming pool behind a bamboo fence and the old gate where the path begins. */
(() => {
  const K = window.ZK;
  const { W, H, TAU, noise, fill, stroke, ell, poly, path, rect, rr, quad, lg, glow, shadow, text, spline, along } = K;

  const STREAM = spline([[432, 226], [468, 254], [520, 286], [548, 328], [564, 368], [548, 420], [566, 476], [590, 566]]);
  const PATHS = {
    gate: spline([[420, 566], [426, 500], [420, 440], [420, 384]]),
    yard: spline([[420, 388], [356, 360], [276, 328], [204, 300]]),
    peak: spline([[420, 388], [468, 340], [540, 296], [574, 252], [622, 224]]),
    spring: spline([[420, 388], [492, 396], [560, 400], [620, 420], [668, 430]]),
  };
  const BRIDGES = [[532, 303], [556, 400]]; // where the paths cross the stream

  // ---------------------------------------------------------------- cached layers
  function sky(g, env) {
    rect(g, 0, 0, W, 180, lg(g, 0, 0, 0, 160, [env.top, env.low]));
    const a = env.dark > .5 ? .06 : .45;
    K.cloud(g, 250, 40, .9, a); K.cloud(g, 600, 30, .7, a * .9); K.cloud(g, 40, 58, .6, a * .7);
  }

  function peak(g, x, y, w, h, light, dark, winter, seed) { // one big mountain with a lit and a shaded face
    const left = [], right = [];
    for (let i = 0; i <= 8; i++) {
      const k = i / 8, j = i ? (noise(seed + i) - .5) * 9 : 0;
      left.push([x - w / 2 * k - j, y + h * Math.pow(k, 1.12) + j * .6]);
      right.push([x + w / 2 * k + j, y + h * Math.pow(k, 1.12) - j * .5]);
    }
    poly(g, [...left.slice().reverse(), ...right], light);
    const spine = [[x, y], [x + w * .03, y + h * .22], [x - w * .03, y + h * .48], [x + w * .07, y + h * .74], [x + w * .02, y + h]];
    poly(g, [...spine, ...right.slice().reverse()], dark);
    for (let i = 0; i < 6; i++) { // ink strokes down the flanks
      const sx = x + (noise(seed + i + 20) - .5) * w * .45, sy = y + h * (.35 + noise(seed + i + 30) * .3), d = sx < x ? -1 : 1;
      quad(g, [sx, sy], [sx + d * 8, sy + 18], [sx + d * 24, sy + 34], 'rgba(20,28,45,.18)', 2);
    }
    const cap = winter ? .55 : .3;
    const edge = side => side.filter((_, i) => i / 8 <= cap);
    const l = edge(left), r = edge(right), lo = l[l.length - 1], ro = r[r.length - 1], zig = [];
    for (let i = 1; i < 8; i++) { const k = i / 8; zig.push([lo[0] + (ro[0] - lo[0]) * k, lo[1] + (ro[1] - lo[1]) * k + (i % 2 ? h * .13 : -h * .03)]); }
    poly(g, [...l.slice().reverse(), ...r, ...zig.reverse()], '#eef2f5');
    poly(g, [[x, y], ...r, ...zig.slice(0, 3), [x + w * .02, y + h * cap * .5]], '#c3d0de');
  }

  function temple(g, x, y, env) { // a distant pagoda, small and hazy
    const wall = env.dark > .5 ? '#3a3f58' : '#7d6668', tile = env.winter ? '#e3eaee' : env.dark > .5 ? '#242c44' : '#43525e';
    for (let i = 0; i < 3; i++) {
      const w = 20 - i * 4, yy = y - i * 9;
      rect(g, x - w * .3, yy - 7, w * .6, 8, wall);
      poly(g, [[x - w * .72, yy - 5], [x - w * .28, yy - 10], [x + w * .28, yy - 10], [x + w * .72, yy - 5]], tile);
    }
    path(g, [[x, y - 27], [x, y - 37]], tile, 1.2); ell(g, x, y - 33, 1.8, .9, '#c9a24e');
  }

  function cliff(g, top, bottom, env, tone = 0) { // a rock face between two edge polylines, with strata
    const shape = () => { g.beginPath(); top.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); [...bottom].reverse().forEach(p => g.lineTo(...p)); g.closePath(); };
    const ys = [...top, ...bottom].map(p => p[1]), y0 = Math.min(...ys), y1 = Math.max(...ys);
    const xs = top.map(p => p[0]), x0 = Math.min(...xs), x1 = Math.max(...xs);
    shape(); fill(g, lg(g, 0, y0, 0, y1, tone ? ['#a29b8d', '#6d675d'] : ['#8b938d', '#4d5754']));
    g.save(); shape(); g.clip();
    for (let i = 0; i < (x1 - x0) / 9; i++) { // vertical fractures
      let x = x0 + noise(i + x0) * (x1 - x0), y = y0 + noise(i + 5) * (y1 - y0) * .5;
      const pts = [[x, y]];
      for (let k = 0; k < 4; k++) { x += (noise(i * 7 + k) - .5) * 14; y += 9 + noise(i + k * 3) * 14; pts.push([x, y]); }
      path(g, pts, 'rgba(25,30,30,.32)', 1.4); path(g, pts.map(([a, b]) => [a + 2, b]), 'rgba(255,255,245,.13)', 1);
    }
    for (let y = y0 + 14; y < y1; y += 17) path(g, Array.from({ length: 12 }, (_, i) => [x0 + i * (x1 - x0) / 11, y + noise(y + i) * 8 - 4]), 'rgba(20,25,25,.2)', 2);
    for (let i = 0; i < (x1 - x0) / 5; i++) ell(g, x0 + noise(i + 90) * (x1 - x0), y0 + noise(i + 190) * (y1 - y0), 3 + noise(i) * 7, 2 + noise(i + 1) * 3, env.winter ? 'rgba(235,242,246,.35)' : 'rgba(80,120,60,.4)');
    g.restore();
    path(g, top, env.winter ? '#eef3f5' : ['#76935a', '#6f9a50', '#a88a46'][env.season], 6);
    top.forEach(([x, y], i) => i && K.tuft(g, (x + top[i - 1][0]) / 2, (y + top[i - 1][1]) / 2 - 2, 7, env.winter ? '#cfd8d6' : '#8fae66'));
  }

  function dirtPath(g, line, winter) {
    g.lineCap = g.lineJoin = 'round';
    path(g, line, 'rgba(35,26,15,.35)', 31);
    path(g, line, winter ? '#b7b8b0' : '#96825f', 25);
    path(g, line, winter ? 'rgba(245,248,250,.4)' : 'rgba(205,184,140,.45)', 13);
    g.lineCap = 'butt'; g.lineJoin = 'miter';
    for (let i = 1; i < line.length; i += 2) { const [x, y] = line[i]; ell(g, x + (noise(i + x) - .5) * 20, y + (noise(i + y) - .5) * 12, 2.6, 1.8, noise(i) > .5 ? '#b5a98c' : '#726349'); }
  }

  function steps(g, line, from, to, winter) { // stone stairs where the path climbs
    for (let k = from; k < to; k += .075) {
      const [x, y, a] = along(line, k);
      g.save(); g.translate(x, y); g.rotate(a + Math.PI / 2);
      rr(g, -16, -2, 32, 8, 2, '#6d6c62'); rr(g, -16, -5, 32, 7, 2, winter ? '#d8dee0' : '#a9a796'); rect(g, -13, -4, 12, 1.4, 'rgba(255,255,255,.25)');
      g.restore();
    }
  }

  function streamBed(g, env) {
    g.lineCap = g.lineJoin = 'round';
    path(g, STREAM, 'rgba(25,35,25,.4)', 38);
    path(g, STREAM, '#6c6a58', 31);
    path(g, STREAM, env.dark > .5 ? '#28525f' : '#47848c', 21);
    path(g, STREAM.map(([x, y]) => [x + 2, y + 1]), 'rgba(160,225,225,.3)', 8);
    g.lineCap = 'butt'; g.lineJoin = 'miter';
    for (let i = 2; i < STREAM.length; i += 3) {
      const [x, y, a] = along(STREAM, i / STREAM.length), s = noise(i) > .5 ? 1 : -1;
      for (const d of [s, -s * (noise(i + 4) > .45 ? 1 : 0)]) if (d) K.rock(g, x - Math.sin(a) * d * 15, y + Math.cos(a) * d * 15, 5 + noise(i + d) * 5, 3.5 + noise(i + d + 2) * 2.5, env.season, i % 2);
    }
  }

  function footbridge(g, x, y, angle) {
    g.save(); g.translate(x, y); g.rotate(angle);
    shadow(g, 0, 10, 32, 10, .4);
    for (let k = -26; k < 26; k += 7.4) { rr(g, k, -12, 6.6, 24, 1.5, k % 2 ? '#8b6a47' : '#9c7a52'); rect(g, k, -12, 6.6, 2, '#b9986a'); }
    for (const s of [-13, 12]) { quad(g, [-28, s], [0, s - 10], [28, s], '#5b3f2c', 3); for (const k of [-27, 0, 27]) rect(g, k - 2, s - (k ? 9 : 13), 4, 11, '#4d3624'); }
    g.restore();
  }

  function forest(g, env) {
    const s = env.season, w = env.winter;
    // the dense back row, then the trees that frame the clearing
    for (let i = 0; i < 58; i++) {
      const x = i * 15.6 + noise(i + 3) * 10, y = 150 + noise(i + 41) * 16;
      if (x > 236 && x < 596) continue;
      K.pine(g, x, y, 22 + noise(i + 8) * 18, w, i % 3);
    }
    for (const [x, y, r, kind] of [[78, 186, 20, 'maple'], [330, 248, 22, 'maple'], [505, 190, 19, 'blossom'], [790, 248, 25, 'blossom'], [52, 372, 30, 'blossom'], [492, 484, 22, 'maple'], [842, 320, 28, 'maple']]) K.tree(g, x, y, r, s, kind, x + 1);
    for (const [x, y, sz, t] of [[26, 214, 56, 0], [858, 214, 60, 1], [20, 296, 50, 2], [344, 306, 30, 1], [870, 420, 54, 0], [36, 438, 46, 1], [262, 466, 34, 0], [300, 440, 24, 2], [636, 310, 34, 2], [672, 296, 44, 0], [718, 312, 28, 1], [770, 298, 38, 2]]) K.pine(g, x, y, sz, w, t);
  }

  function undergrowth(g, env) {
    const s = env.season;
    for (const [x, y, r, f] of [[318, 388, 13, '#ffd86b'], [110, 360, 12, '#f2a0b5'], [596, 256, 11, '#ffffff'], [486, 436, 12, '#c9a2ff'], [330, 524, 14, '#ffffff'], [516, 534, 12, '#f2a0b5'], [852, 476, 14, '#ffd86b'], [756, 250, 12, '#c9a2ff'], [116, 216, 12, '#ffffff'], [648, 356, 10, '#ffd86b']]) K.bush(g, x, y, r, s, f);
    for (const [x, y, rx, tn] of [[336, 414, 18, 0], [354, 422, 9, 1], [482, 528, 16, 1], [624, 520, 24, 0], [648, 532, 12, 1], [808, 280, 17, 0], [58, 396, 14, 1], [530, 224, 16, 0], [330, 204, 13, 1]]) K.rock(g, x, y, rx, rx * .65, s, tn);
    for (let i = 0; i < 26; i++) { // ferns
      const x = [90, 300, 500, 640, 830, 340, 180][i % 7] + noise(i + 2) * 56 - 28, y = [344, 500, 462, 500, 372, 232, 520][i % 7] + noise(i + 12) * 30 - 15;
      for (let k = -3; k <= 3; k++) quad(g, [x, y], [x + k * 3, y - 11], [x + k * 5.5, y - 5 + Math.abs(k)], s === 3 ? '#aebbb8' : s === 2 ? '#b08a3e' : '#5d9250', 1.6);
    }
    if (s !== 3) for (const [x, y] of [[282, 500], [292, 506], [804, 508], [72, 334], [604, 548], [818, 500]]) { // mushrooms
      rect(g, x - 1.8, y - 5, 3.6, 7, '#efe3c6'); g.beginPath(); g.arc(x, y - 5, 6, Math.PI, TAU); fill(g, '#c2472f'); ell(g, x - 2, y - 8, 1.2, 1, '#fff'); ell(g, x + 2.4, y - 7, .9, .8, '#fff');
    }
    if (s === 2) for (let i = 0; i < 260; i++) ell(g, noise(i + 61) * W, 230 + noise(i + 161) * 310, 2.6, 1.5, ['#c4512c', '#e07b2f', '#d9a53a'][i % 3], noise(i) * 3);
  }

  function background(g, env) {
    const s = env.season, winter = env.winter, night = env.dark > .5;
    K.ridge(g, 106, 58, 2.6, 180, night ? '#2b3857' : '#93a7bb', '#e8eef4');
    peak(g, 120, 24, 330, 148, night ? '#37456a' : '#6d8097', night ? '#2a3658' : '#546780', winter, 1);
    peak(g, 540, 12, 380, 170, night ? '#3a486c' : '#73859a', night ? '#2c385a' : '#586a84', winter, 2);
    peak(g, 812, 32, 320, 140, night ? '#323f61' : '#657890', night ? '#263150' : '#4e6079', winter, 3);
    K.ridge(g, 146, 38, 5.2, 190, night ? '#223142' : winter ? '#8ea0a3' : '#4f6c66');
    temple(g, 298, 108, env);
    for (let i = 0; i < 110; i++) { // tiny far pines along the ridge
      const x = i * 8.2 + noise(i + 4) * 5, y = 146 - Math.abs(Math.sin(x * .0085 + 5.2)) * 14 + noise(i + 6) * 8;
      poly(g, [[x - 4, y], [x, y - 11 - noise(i) * 7], [x + 4, y]], night ? '#1a2a34' : winter ? '#6c8287' : '#35544c');
    }
    rect(g, 0, 148, W, H - 148, lg(g, 0, 148, 0, H, winter ? ['#a9b5b2', '#98a39e', '#879089'] : [['#55724c', '#5d7a48', '#4f663f'], ['#47704a', '#517a47', '#45663c'], ['#75703f', '#7f6f42', '#685a38']][s]));
    for (let i = 0; i < 90; i++) {
      const x = noise(i + 11) * W, y = 160 + noise(i + 21) * 380, r = 24 + noise(i) * 42;
      g.save(); g.translate(x, y); g.scale(1, .45);
      glow(g, 0, 0, r, winter ? '242,247,250' : i % 2 ? '28,52,34' : s === 2 ? '190,140,60' : '140,170,80', winter ? .75 : .5);
      g.restore();
    }
    for (let i = 0; i < 1200; i++) ell(g, noise(i) * W, 156 + noise(i + 999) * 388, .6 + noise(i + 7) * 1.5, .6 + noise(i + 3) * .7, noise(i + 5) > .5 ? 'rgba(235,245,200,.14)' : 'rgba(8,18,10,.2)');
    K.meadow(g, s, 140, 420, 170, H);
    // the central crag the water falls from
    cliff(g, [[238, 162], [290, 138], [348, 128], [398, 120], [462, 120], [514, 132], [556, 144], [600, 170]],
      [[232, 176], [286, 208], [356, 214], [400, 224], [468, 222], [520, 210], [558, 196], [606, 176]], env);
    rr(g, 408, 114, 46, 112, 14, 'rgba(12,30,36,.55)'); // wet gully behind the falls
    forest(g, env);
    streamBed(g, env);
    // the plunge pool
    shadow(g, 431, 232, 58, 18, .45);
    ell(g, 431, 228, 50, 18, '#6c6a58'); ell(g, 431, 228, 43, 14, night ? '#28525f' : '#3f7d88'); ell(g, 425, 226, 26, 7, 'rgba(170,230,230,.3)');
    // quarry face behind the stone yard, cut into flat ledges
    cliff(g, [[84, 222], [104, 184], [148, 180], [160, 160], [222, 158], [236, 188], [292, 186], [322, 232]],
      [[76, 254], [110, 262], [170, 266], [220, 264], [268, 262], [304, 256], [332, 248]], env, 1);
    for (const [x, y, w] of [[112, 214, 44], [164, 190, 52], [228, 214, 40], [180, 236, 66]]) { rect(g, x, y, w, 17, '#8f897c'); rect(g, x, y, w, 5, winter ? '#eef3f5' : '#c2bbac'); rect(g, x + w - 6, y + 5, 6, 12, 'rgba(0,0,0,.2)'); }
    ell(g, 204, 292, 112, 34, winter ? 'rgba(200,204,204,.8)' : 'rgba(150,143,128,.75)');
    for (let i = 0; i < 90; i++) { const a = noise(i) * TAU, r = Math.sqrt(noise(i + 60)); ell(g, 204 + Math.cos(a) * r * 108, 292 + Math.sin(a) * r * 32, 2 + noise(i + 3) * 2.6, 1.6, noise(i + 9) > .5 ? '#c5beae' : '#726d62'); }
    dirtPath(g, PATHS.gate, winter); dirtPath(g, PATHS.yard, winter); dirtPath(g, PATHS.peak, winter); dirtPath(g, PATHS.spring, winter);
    steps(g, PATHS.peak, .62, .99, winter); steps(g, PATHS.gate, .1, .5, winter);
    footbridge(g, ...BRIDGES[0], -.5); footbridge(g, ...BRIDGES[1], .08);
    // the star terrace on its crag
    shadow(g, 656, 254, 124, 26, .45);
    cliff(g, [[538, 196], [552, 214], [590, 230], [640, 236], [700, 232], [742, 216], [756, 196]],
      [[552, 232], [566, 252], [594, 264], [646, 268], [704, 264], [738, 250], [748, 224]], env);
    steps(g, PATHS.peak, .8, .99, winter);
    ell(g, 647, 196, 112, 40, '#6f746a'); ell(g, 647, 192, 108, 37, winter ? '#cfd6d6' : '#a9a898');
    for (let ring = .78; ring > .2; ring -= .26) { ell(g, 647, 192, 108 * ring, 37 * ring); stroke(g, 'rgba(60,62,54,.35)', 1.2); }
    for (let i = 0; i < 12; i++) { const a = i / 12 * TAU; path(g, [[647 + Math.cos(a) * 22, 192 + Math.sin(a) * 8], [647 + Math.cos(a) * 104, 192 + Math.sin(a) * 36]], 'rgba(60,62,54,.28)', 1); }
    for (let i = 0; i <= 12; i++) { // balustrade along the far edge
      const a = Math.PI * (1.04 + i / 13 * .92), x = 647 + Math.cos(a) * 104, y = 192 + Math.sin(a) * 36;
      rect(g, x - 2.5, y - 13, 5, 14, '#b9b7a6'); ell(g, x, y - 14, 3.4, 2.4, winter ? '#fff' : '#d3d1c0');
    }
    g.beginPath(); g.ellipse(647, 182, 104, 36, 0, Math.PI * 1.04, Math.PI * 1.96); stroke(g, '#96958a', 3.4);
    undergrowth(g, env);
  }

  // ---------------------------------------------------------------- moving water and mist (under everyone)
  function animate(env) {
    const g = env.ctx, t = env.t, frozen = env.winter;
    rect(g, 414, 120, 34, 104, lg(g, 414, 0, 448, 0, frozen ? ['#a9cfdc', '#e8f6fa', '#9cc3d2'] : ['#6fb0bd', '#d6f1f3', '#5f9dad']));
    for (let i = 0; i < 46; i++) { // falling strands
      const k = (noise(i) + t * (.55 + noise(i + 5) * .5) * (frozen ? .35 : 1)) % 1, x = 415 + noise(i + 9) * 31 + Math.sin(k * 3 + i) * 1.6, len = 8 + noise(i + 2) * 16;
      path(g, [[x, 118 + k * 100], [x, Math.min(226, 118 + k * 100 + len)]], `rgba(255,255,255,${.3 + noise(i + 3) * .55})`, 1 + noise(i + 7) * 1.6);
    }
    for (const [x, y, rx, ry] of [[410, 123, 13, 9], [453, 124, 14, 10], [409, 150, 7, 9], [454, 172, 8, 11], [411, 204, 10, 12], [453, 213, 11, 11], [431, 117, 8, 4]]) K.rock(g, x, y, rx, ry, env.season);
    for (let i = 0; i < 12; i++) { const k = (t * .7 + i / 12) % 1; glow(g, 431 + (noise(i) - .5) * 60 * (.4 + k), 224 - Math.sin(k * Math.PI) * 14, 6 + k * 13, '245,252,255', .6 * (1 - k)); }
    K.ripples(g, 431, 231, t * 1.5, 34, .8);
    for (let i = 0; i < 44; i++) { // current
      const k = (noise(i + 2) + t * .06) % 1, [x, y, a] = along(STREAM, k), off = (noise(i + 40) - .5) * 14;
      const px = x - Math.sin(a) * off, py = y + Math.cos(a) * off, len = 3 + noise(i + 3) * 7;
      if (BRIDGES.some(([bx, by]) => Math.hypot(px - bx, py - by) < 22)) continue;
      path(g, [[px, py], [px + Math.cos(a) * len, py + Math.sin(a) * len]], `rgba(225,250,250,${.25 + .3 * Math.abs(Math.sin(t * 2.4 + i))})`, 1.3);
    }
    if (!env.dark && !env.wet) { g.save(); for (let i = 0; i < 4; i++) { g.beginPath(); g.arc(431, 250, 40 - i * 2.4, Math.PI * 1.15, Math.PI * 1.62); stroke(g, ['rgba(255,110,90,.2)', 'rgba(255,220,90,.2)', 'rgba(110,220,130,.18)', 'rgba(110,160,255,.18)'][i], 2.4); } g.restore(); }
    for (const [i, y, v] of [[0, 140, 7], [1, 164, 4.5], [2, 128, 10]]) { // bands of mist across the slopes
      const x = ((t * v + i * 390) % 1300) - 210;
      g.save(); g.translate(x, y); g.scale(1, .12); glow(g, 0, 0, 170, env.dark > .5 ? '150,170,210' : '240,246,246', env.dark > .5 ? .22 : .5); g.restore();
    }
    if (env.wet) for (const [x, y, r] of [[360, 366, 24], [420, 476, 20], [290, 332, 18], [624, 420, 18], [470, 392, 14]]) {
      ell(g, x, y, r, r * .32, 'rgba(110,145,170,.42)'); ell(g, x - r * .2, y - 1, r * .45, r * .1, 'rgba(235,245,255,.4)'); K.ripples(g, x + Math.sin(x) * r * .4, y, t * 2 + x, r * .5, .8);
    }
  }

  // ---------------------------------------------------------------- the four places
  function quarry(env) {
    const g = env.ctx, t = env.t, busy = env.count('stone_yard');
    K.sprite(g, env, 'quarry', 40, 180, 300, 150, s => {
      for (const [x, y, w, h] of [[96, 250, 34, 22], [132, 254, 28, 18], [108, 232, 30, 18], [252, 246, 40, 22]]) {
        shadow(s, x + w / 2 + 3, y + h, w * .7, 7);
        rect(s, x, y, w, h, '#8e938d'); poly(s, [[x, y], [x + 7, y - 7], [x + w + 7, y - 7], [x + w, y]], env.winter ? '#eef3f5' : '#c3c8c0'); poly(s, [[x + w, y], [x + w + 7, y - 7], [x + w + 7, y + h - 7], [x + w, y + h]], '#6b706c');
        path(s, [[x + 5, y + 6], [x + w - 8, y + 9]], 'rgba(255,255,255,.2)', 1);
      }
      // a half-carved buddha waiting for its face
      shadow(s, 66, 270, 24, 7); rr(s, 48, 252, 36, 18, 3, '#7e847e'); poly(s, [[52, 254], [58, 228], [74, 228], [80, 254]], '#9ba099'); ell(s, 66, 220, 10, 11, '#a9aea6'); ell(s, 66, 208, 4, 4, '#9ba099');
      path(s, [[61, 220], [65, 220]], '#555b56', 1); path(s, [[58, 244], [66, 248], [74, 244]], '#6e746e', 1.4);
      // handcart loaded with rubble
      shadow(s, 72, 322, 30, 7); poly(s, [[50, 300], [94, 300], [88, 314], [56, 314]], '#8a6844'); path(s, [[94, 302], [112, 294]], '#76553c', 3);
      for (const [x, y, r] of [[58, 298, 7], [70, 295, 8.5], [82, 298, 6.5]]) ell(s, x, y, r, r * .8, '#8d928c');
      ell(s, 66, 316, 10, 10, '#5b3f2c'); ell(s, 66, 316, 6, 6, '#8a6844'); for (let i = 0; i < 6; i++) path(s, [[66, 316], [66 + Math.cos(i) * 9, 316 + Math.sin(i) * 9]], '#3d2b1e', 1.2); ell(s, 66, 316, 2, 2, '#2b2018');
    });
    // the derrick, with a block swinging from it
    shadow(g, 312, 288, 30, 8);
    path(g, [[296, 288], [308, 200]], '#6a4a30', 5); path(g, [[330, 288], [308, 200]], '#76553c', 5); path(g, [[300, 260], [322, 244]], '#6a4a30', 2.5);
    path(g, [[308, 206], [258, 192]], '#8a6844', 4.5); ell(g, 259, 193, 4, 4, '#4a3628');
    const sway = Math.sin(t * .9) * (busy ? 7 : 2.5), drop = 224 + (busy ? Math.sin(t * .5) * 8 : 0);
    path(g, [[259, 196], [259 + sway, drop]], '#d8cbb0', 1.2); path(g, [[308, 206], [322, 284]], '#d8cbb0', 1);
    poly(g, [[259 + sway, drop], [246 + sway, drop + 8], [272 + sway, drop + 8]]); stroke(g, '#c9b990', 1);
    rect(g, 246 + sway, drop + 8, 26, 16, '#969b95'); rect(g, 246 + sway, drop + 8, 26, 4, '#c3c8c0');
    if (busy) for (let i = 0; i < 5; i++) { const k = (t * 1.3 + i / 5) % 1; ell(g, 136 + i * 7 + Math.sin(i * 4) * k * 14, 246 - Math.sin(k * Math.PI) * 18, 1.6, 1.4, `rgba(220,215,200,${1 - k})`); }
    K.crates(g, 286, 296, env.zoneState('stone_yard').backlog || 0);
  }

  function observatory(env) {
    const g = env.ctx, t = env.t;
    K.sprite(g, env, 'observatory', 540, 90, 270, 130, s => {
      // pavilion at the back
      shadow(s, 756, 188, 34, 9);
      for (const x of [736, 776]) rect(s, x - 2.5, 140, 5, 46, '#8e3a2c');
      rect(s, 732, 172, 48, 4, '#76372a'); for (let x = 740; x < 776; x += 8) rect(s, x, 172, 2, 14, '#8e3a2c');
      K.roof(s, 756, 144, 66, 27, '#3f5b66', env.winter); ell(s, 756, 114, 3.4, 4.4, '#d6a84c');
      // brass telescope base and armillary stand
      shadow(s, 690, 182, 20, 6); path(s, [[678, 182], [690, 156], [702, 182]], '#4f3826', 3.6); path(s, [[690, 156], [690, 184]], '#5b3f2c', 2.6);
      shadow(s, 592, 184, 20, 6); poly(s, [[580, 184], [604, 184], [598, 172], [586, 172]], '#77756b'); rect(s, 589, 156, 6, 17, '#8f8d80');
    });
    g.save(); g.translate(690, 154); g.rotate(-.55 + Math.sin(t * .2) * .14);
    rr(g, -14, -5.5, 30, 11, 3, '#a67c38'); rr(g, 12, -7, 20, 14, 3, '#c9a04e'); rect(g, -8, -6, 3, 12, '#e6c475'); rect(g, 18, -7.5, 3, 15, '#e6c475');
    ell(g, 32, 0, 2.6, 6.4, '#bfe4f0'); rect(g, -20, -2.5, 7, 5, '#6e5126'); g.restore();
    const spin = t * .25;
    for (const [rx, ry, rot, col] of [[18, 18, 0, '#c9a04e'], [18, 6, .4, '#e0bd6a'], [7, 18, -.3, '#a67c38']]) { ell(g, 592, 140, Math.abs(rx === 7 ? 3 + 14 * Math.abs(Math.cos(spin)) : rx), ry, null, rot); stroke(g, col, 2); }
    path(g, [[576, 152], [608, 128]], '#8a6a34', 1.6); ell(g, 592, 140, 3.6, 3.6, '#f0d488');
    for (const [x, y, c, i] of [[552, 200, '#2f3f7a', 0], [742, 204, '#a8392c', 1]]) { // wind flags
      path(g, [[x, y], [x, y - 62]], '#4f3826', 2.8); ell(g, x, y - 63, 2.6, 2.6, '#d6a84c');
      const f = Math.sin(t * 2.6 + i * 2) * 4;
      g.beginPath(); g.moveTo(x + 1, y - 60); g.quadraticCurveTo(x + 18, y - 62 + f, x + 32, y - 52 + f * .6); g.quadraticCurveTo(x + 16, y - 48 - f, x + 1, y - 42); g.closePath(); fill(g, c);
      ell(g, x + 11, y - 52 + f * .2, 2.4, 2.4, '#f0d99c');
    }
    K.crates(g, 540, 190, env.zoneState('observatory').backlog || 0);
  }

  function monkey(g, x, y, t) { // the pool's most loyal regular
    const nod = Math.sin(t * .9) * 1.2;
    ell(g, x, y + 4, 9, 7, '#9a7d62'); ell(g, x, y - 6 + nod, 8, 7.5, '#a98b6e');
    for (const d of [-8, 8]) ell(g, x + d, y - 7 + nod, 2.6, 2.8, '#a98b6e');
    ell(g, x, y - 5 + nod, 5.2, 4.8, '#e6a58a');
    for (const d of [-2.2, 2.2]) path(g, [[x + d - 1.2, y - 6 + nod], [x + d + 1.2, y - 6 + nod]], '#4a2e24', 1);
    ell(g, x, y - 3 + nod, 1.4, .8, '#8a4a3a');
    rr(g, x - 5.5, y - 17 + nod, 11, 4.5, 2, '#f4f4ee'); // towel on the head
    ell(g, x, y + 9, 13, 3.4, 'rgba(190,235,238,.75)');
  }

  function spring(env) {
    const g = env.ctx, t = env.t, busy = env.count('hot_spring');
    K.sprite(g, env, 'spring', 580, 290, 280, 160, s => {
      for (let i = 0; i < 27; i++) { // bamboo fence along the back
        const x = 596 + i * 8, y = 366 - Math.sin(i / 26 * Math.PI) * 14;
        rect(s, x, y - 34 - (i % 2) * 3, 6.6, 40 + (i % 2) * 3, i % 2 ? '#a89a5e' : '#bcae6e'); rect(s, x + 1, y - 34, 1.4, 38, 'rgba(255,250,210,.3)'); rect(s, x, y - 20, 6.6, 1.6, '#6e6238');
        if (env.winter) ell(s, x + 3, y - 35, 4, 2, '#eef3f5');
      }
      for (const off of [-26, -6]) { s.beginPath(); s.moveTo(594, 366 + off); s.quadraticCurveTo(704, 338 + off, 812, 366 + off); stroke(s, '#5b4a2c', 2.4); }
      // bathhouse with its 湯 curtain
      shadow(s, 826, 392, 34, 10);
      K.planks(s, 800, 350, 50, 42, '#86664a'); rect(s, 800, 350, 50, 8, 'rgba(0,0,0,.28)'); rect(s, 810, 360, 26, 32, '#2f2118');
      rect(s, 810, 360, 12.4, 18, '#2f4f7a'); rect(s, 823.6, 360, 12.4, 18, '#2f4f7a'); text(s, '湯', 823, 374, 13, '#f6eed9');
      K.roof(s, 825, 353, 66, 25, '#4f4a52', env.winter);
      // the pool
      shadow(s, 702, 400, 98, 42, .45);
      ell(s, 700, 394, 82, 38, '#5f6459');
      ell(s, 700, 394, 71, 31, lg(s, 0, 362, 0, 426, ['#3d7784', '#66aeb4', '#8fcfcc']));
      ell(s, 684, 384, 40, 12, 'rgba(225,252,250,.3)');
      for (let i = 0; i < 20; i++) { const a = i / 20 * TAU; K.rock(s, 700 + Math.cos(a) * 77, 394 + Math.sin(a) * 35, 11 + noise(i) * 5, 7 + noise(i + 3) * 3, env.season, i % 2); }
    });
    K.ripples(g, 676, 398, t, 22, .55); K.ripples(g, 728, 390, t + .4, 18, .55);
    monkey(g, 718, 378 + Math.sin(t * .9) * .6, t);
    ell(g, 664 + Math.sin(t * .4) * 8, 404, 7, 4.6, '#b88a57'); ell(g, 664 + Math.sin(t * .4) * 8, 402.6, 5, 2.6, '#f4ecd6'); // floating sake tray
    // shishi-odoshi: fills, tips, knocks
    const c = (t % 5) / 5, tip = c < .8 ? -.32 : c < .87 ? -.32 + (c - .8) / .07 * .82 : .5 - (c - .87) / .13 * .82;
    shadow(g, 596, 388, 18, 5);
    path(g, [[574, 334], [574, 386]], '#8fa35c', 4); path(g, [[573, 346], [590, 351]], '#a8ba6e', 3.4);
    if (c < .8) path(g, [[590, 351], [592, 360 + Math.sin(t * 18)]], 'rgba(200,240,245,.85)', 1.6);
    g.save(); g.translate(600, 372); g.rotate(tip);
    rr(g, -20, -4, 38, 8, 3, '#9db064'); rect(g, -20, -3.5, 38, 2, 'rgba(255,255,220,.4)'); ell(g, -20, 0, 2, 4, '#4f5a2c'); rect(g, 2, -4, 2, 8, '#6e7c40');
    g.restore();
    path(g, [[600, 373], [600, 387]], '#6e7c40', 3.4); K.rock(g, 618, 386, 7, 4, env.season, 1);
    if (c > .87 && c < .97) text(g, '笃', 626, 362, 11, `rgba(255,240,200,${1 - (c - .87) / .1})`);
    for (const [x, y] of [[792, 424], [808, 432]]) { shadow(g, x, y + 7, 10, 3); rr(g, x - 7, y - 4, 14, 11, 2, '#b88a57'); ell(g, x, y - 4, 7, 2.6, '#d2a96f'); rect(g, x - 7, y + 1, 14, 1.6, '#6a4a30'); }
    const steam = env.zoneState('hot_spring').steam === 'none' ? .2 : env.winter || env.dark > .5 ? 1.3 : 1;
    for (let i = 0; i < 16; i++) {
      const k = (t * .16 + i / 16) % 1;
      glow(g, 646 + noise(i) * 108 + Math.sin(k * 5 + i) * 8, 398 - k * 70, 8 + k * 16, '240,248,250', .42 * (1 - k) * Math.min(1, k * 5) * steam * (busy ? 1.2 : 1));
    }
  }

  function gate(env) {
    const g = env.ctx, t = env.t;
    K.sprite(g, env, 'gate', 336, 280, 170, 145, s => {
      for (const x of [372, 468]) {
        shadow(s, x + 4, 412, 18, 6); rr(s, x - 9, 404, 18, 9, 2, '#8a8d80');
        rect(s, x - 6.5, 340, 13, 66, '#6e452c'); rect(s, x - 6.5, 340, 4, 66, '#8c5c3a'); for (let y = 350; y < 402; y += 13) path(s, [[x - 4, y], [x + 4, y + 6]], 'rgba(30,15,8,.3)', 1);
      }
      for (const x of [354, 486]) { rect(s, x - 3.5, 358, 7, 52, '#5f3b25'); rect(s, Math.min(x, x < 420 ? x : 468), 370, Math.abs(x - (x < 420 ? 372 : 468)), 5, '#5f3b25'); }
      rect(s, 358, 346, 124, 9, '#7a4a30'); rect(s, 366, 334, 108, 7, '#6e452c'); for (let x = 372; x < 470; x += 16) rect(s, x, 338, 6, 9, '#8c5c3a');
      K.roof(s, 420, 338, 150, 34, '#4c5a52', env.winter);
      rr(s, 399, 336, 42, 19, 2, '#2f2016'); s.strokeStyle = '#c9a04e'; s.lineWidth = 1.2; s.strokeRect(401.5, 338.5, 37, 14); text(s, '山門', 420, 350, 12, '#f0d99c');
      K.stoneLantern(s, 350, 420, env.winter); K.stoneLantern(s, 490, 420, env.winter);
    });
    // sacred rope with paper streamers, moving in the wind
    quad(g, [378, 360], [420, 374], [462, 360], '#d8c49a', 3.6);
    for (let i = 1; i < 4; i++) {
      const x = 378 + i * 21, y = 366 + Math.sin(i / 4 * Math.PI) * 3, a = Math.sin(t * 2 + i) * 2.2;
      poly(g, [[x - 2, y], [x + 3, y], [x + a, y + 7], [x + 4 + a, y + 7], [x + a, y + 16], [x - 3 + a, y + 9], [x + 1 + a, y + 9]], '#fbf8ee');
    }
  }

  // ---------------------------------------------------------------- wildlife and small things
  function deer(env, x, y, i) {
    const g = env.ctx, t = env.t + i * 4, graze = Math.max(0, Math.min(1, Math.sin(t * .5) * 2)), dir = i ? -1 : 1, s = i ? .72 : 1;
    shadow(g, x, y, 24 * s, 7 * s);
    g.save(); g.translate(x, y); g.scale(dir * s, s);
    for (const [lx, c] of [[-11, '#8a5c38'], [9, '#8a5c38'], [-7, '#a9764a'], [13, '#a9764a']]) path(g, [[lx, -14], [lx + 1, 0]], c, 2.8);
    ell(g, 0, -18, 17, 9, '#b98254'); ell(g, -15, -20, 4, 4, '#f1e6d0'); ell(g, 1, -15, 12, 5, '#d3a877');
    for (const [dx, dy] of [[-6, -22], [0, -23], [6, -21], [-2, -18]]) ell(g, dx, dy, 1.3, 1.1, '#f6e7cc');
    const hx = 17 + graze * 8, hy = -34 + graze * 28;
    path(g, [[11, -21], [hx, hy]], '#b98254', 7);
    ell(g, hx + 3, hy, 7, 5, '#c08a5c', graze * .7); ell(g, hx + 9, hy + 2 + graze * 2, 1.8, 1.6, '#3a241a'); ell(g, hx + 3, hy - 2, 1.1, 1.1, '#1e140e');
    poly(g, [[hx - 1, hy - 3], [hx - 6, hy - 10], [hx + 2, hy - 5]], '#a9764a');
    if (!i) { path(g, [[hx + 1, hy - 5], [hx - 2, hy - 16], [hx - 7, hy - 19]], '#6e4c30', 1.6); path(g, [[hx - 2, hy - 13], [hx + 4, hy - 18]], '#6e4c30', 1.4); }
    g.restore();
  }

  function rabbit(env) {
    const g = env.ctx, c = (env.t * .09) % 2, k = c < 1 ? c : 2 - c, x = 70 + k * 110, hop = Math.abs(Math.sin(env.t * 5)) * (Math.sin(env.t * .8) > 0 ? 7 : 0), y = 362;
    shadow(g, x, y + 4, 8, 3);
    g.save(); g.translate(x, y - hop); g.scale(c < 1 ? 1 : -1, 1);
    ell(g, 0, -3, 7.5, 5.5, '#efe8da'); ell(g, 6, -8, 4.4, 4, '#f6f1e6'); ell(g, -7, -4, 2.6, 2.6, '#fff');
    ell(g, 4, -15, 1.7, 5.5, '#f0e6d8', -.3); ell(g, 7.5, -15, 1.7, 5.5, '#f0e6d8', .15); ell(g, 7.6, -9, .9, .9, '#8a2f2f');
    g.restore();
  }

  function bambooGrove(env) {
    const g = env.ctx, t = env.t, windy = env.weather === 'breeze' || env.wet ? 2.2 : 1, winter = env.season === 3;
    // back to front: far canes are darker and thinner; each node carries a spray of narrow leaves
    [[52, 500, 0], [96, 496, 0], [140, 502, 0], [178, 498, 0], [64, 522, 1], [112, 516, 1], [160, 524, 1], [84, 546, 2], [134, 550, 2]].forEach(([x, base, depth], i) => {
      const top = base - 78 - depth * 12 - (i * 29) % 34, sway = Math.sin(t * 1.2 + x) * 3 * windy, lean = (noise(i + 3) - .5) * 16;
      const cane = ['#3c6b4c', '#4f8659', '#69a066'][depth], leaf = winter ? ['#6f9180', '#88a894', '#a5bfae'][depth] : ['#416f48', '#578c52', '#74ab60'][depth];
      let px = x, py = base;
      for (let j = 1; j <= 5; j++) {
        const k = j / 5, nx = x + (sway + lean) * k * k, ny = base + (top - base) * k, w = (3 + depth) * (1 - k * .45);
        path(g, [[px, py], [nx, ny + 2]], cane, w); path(g, [[nx - w * .7, ny + 1], [nx + w * .7, ny + 1]], '#a9c98c', 1.3);
        if (j > 1) {
          const d = (i + j) % 2 ? 1 : -1, wave = Math.sin(t * 2 * windy + i + j) * .1;
          for (let m = 0; m < (j === 5 ? 6 : 3); m++) {
            const ang = (j === 5 ? -Math.PI + m * Math.PI / 5 : (d > 0 ? 0 : Math.PI) + (m - 1) * .5) + wave + .25 * d;
            const len = 8 + noise(i * 9 + j * 3 + m) * 7;
            ell(g, nx + Math.cos(ang) * len * .9, ny + Math.sin(ang) * len * .5 + 3, len * .72, 1.7, leaf, ang * .6);
          }
        }
        px = nx; py = ny;
      }
      if (winter) ell(g, px, py, 5, 2.4, '#eef3f5');
    });
    for (const [x, y, h] of [[58, 538, 14], [150, 540, 18], [186, 522, 11]]) { poly(g, [[x - 4, y], [x, y - h], [x + 4, y]], '#8a6a44'); path(g, [[x, y - h], [x - 2, y - h * .4]], '#b9986a', 1); }
  }

  function jizoRow(env) {
    const g = env.ctx;
    for (let i = 0; i < 4; i++) {
      const x = 768 + i * 19, y = 500 + (i % 2) * 4;
      shadow(g, x, y, 10, 3.5); rr(g, x - 7, y - 16, 14, 16, 6, '#8f938a'); ell(g, x, y - 20, 6.4, 6.4, '#a2a69c');
      poly(g, [[x - 6, y - 14], [x + 6, y - 14], [x, y - 6]], '#c24a3a'); if (i % 2) ell(g, x, y - 25, 5.6, 2.8, '#c24a3a');
      for (const d of [-2, 2]) path(g, [[x + d - 1, y - 20], [x + d + 1, y - 20]], '#41443e', 1);
      if (env.winter) ell(g, x, y - 26, 5.5, 2.4, '#eef3f5');
    }
  }

  function campfire(env) { // the woodcutter's fire, with a kettle
    const g = env.ctx, t = env.t, x = 316, y = 478;
    shadow(g, x, y + 3, 24, 8);
    for (let i = 0; i < 8; i++) { const a = i / 8 * TAU; ell(g, x + Math.cos(a) * 16, y + Math.sin(a) * 6, 5, 3.4, i % 2 ? '#8a8d80' : '#6d7168'); }
    path(g, [[x - 11, y + 2], [x + 9, y - 4]], '#5b3f2c', 4.4); path(g, [[x + 11, y + 2], [x - 9, y - 4]], '#6a4a30', 4.4);
    if (!env.wet) for (const [c, h, w] of [['#e8622a', 19, 7], ['#f7a93a', 13, 5], ['#ffe79a', 7, 3]]) {
      const f = Math.sin(t * 9 + h) * 2.2;
      g.beginPath(); g.moveTo(x - w, y - 2); g.quadraticCurveTo(x - w * .8, y - h * .6, x + f, y - h); g.quadraticCurveTo(x + w * .9, y - h * .5, x + w, y - 2); g.closePath(); fill(g, c);
    }
    K.smoke(g, x, y - 20, t, env.wet ? .9 : .55);
  }

  function extras(env) { // cranes, an eagle, butterflies
    const g = env.ctx, t = env.t;
    for (let i = 0; i < 3; i++) { // cranes crossing the peaks
      const x = 960 - ((t * 17 + i * 30) % 1150), y = 66 + i * 11 + Math.sin(t * .7 + i) * 6, f = Math.sin(t * 4 + i * .8);
      g.save(); g.translate(x, y);
      poly(g, [[-2, 0], [6, -f * 12 - 2], [9, 0]], '#dfe6ee'); ell(g, 2, 1, 9, 2.8, '#fbfcfd'); path(g, [[-6, 0], [-15, -2]], '#fbfcfd', 1.6); ell(g, -16, -2.4, 2.2, 1.8, '#c0392b');
      path(g, [[10, 1], [19, 3]], '#3a3f46', 1.2); poly(g, [[-1, 1], [8, -f * 9], [11, 1]], '#fbfcfd'); g.restore();
    }
    const a = t * .22;
    K.bird(g, 660 + Math.cos(a) * 110, 52 + Math.sin(a) * 18, 10, .35 + Math.sin(t * 1.4) * .2, env.dark > .5 ? '#aab2cc' : '#3b2f28');
    if (!env.winter && !env.wet && env.dark < .5) for (let i = 0; i < 6; i++) K.butterfly(g, [130, 330, 486, 640, 800, 316][i] + Math.sin(t * .6 + i * 2) * 30, [340, 240, 470, 490, 290, 440][i] + Math.cos(t * .83 + i) * 18, t + i, ['#ffe36b', '#ffffff', '#9fd0ff'][i % 3]);
  }

  function scene(env) {
    return [
      [262, () => quarry(env)], [187, () => observatory(env)], [372, () => spring(env)], [412, () => gate(env)],
      [150, () => extras(env)],
      [362, () => rabbit(env)], [478, () => campfire(env)],
      [456, () => deer(env, 236, 456, 0)], [424, () => deer(env, 176, 424, 1)],
      [503, () => jizoRow(env)], [530, () => bambooGrove(env)],
      [545, () => { K.pine(env.ctx, 26, 552, 76, env.winter, 0); K.pine(env.ctx, 868, 556, 82, env.winter, 1); }],
    ];
  }

  // ---------------------------------------------------------------- after dusk
  function glowing(env) {
    const g = env.ctx, t = env.t, a = env.dark;
    if (a < .25) return;
    g.save(); g.globalCompositeOperation = 'lighter';
    for (const x of [350, 490]) { const f = .9 + Math.sin(t * 7 + x) * .1; glow(g, x, 392, 36, '255,160,60', .55 * a * f); rect(g, x - 3, 389, 6, 7, `rgba(255,205,120,${.85 * a})`); }
    rect(g, 811, 379, 24, 13, `rgba(255,180,90,${.5 * a})`); glow(g, 823, 384, 40, '255,170,70', .4 * a);
    if (!env.wet) glow(g, 316, 466, 62, '255,130,50', (.45 + Math.sin(t * 8) * .06) * a);
    glow(g, 756, 158, 34, '255,190,100', .45 * a); K.paperLantern(g, 756, 152, true, .7);
    glow(g, 298, 94, 14, '255,200,110', .6 * a);
    glow(g, 700, 394, 66, '90,200,220', .16 * a);
    const pts = [[92, 34], [124, 22], [160, 40], [196, 30], [214, 56], [250, 46]]; // a dipper over the west peak
    if (a > .7) {
      path(g, pts, `rgba(180,205,255,${.3 * a})`, .8);
      pts.forEach(([x, y], i) => { const k = .7 + Math.sin(t * 2 + i * 2) * .3; glow(g, x, y, 7, '200,220,255', .7 * a * k); ell(g, x, y, 1.5, 1.5, `rgba(245,250,255,${a * k})`); });
      const s = t % 7;
      if (s < .9) { const k = s / .9, x = 760 - k * 190, y = 10 + k * 62; path(g, [[x, y], [x + 46, y - 15]], `rgba(220,235,255,${(1 - k) * a})`, 1.6); ell(g, x, y, 1.8, 1.8, `rgba(255,255,255,${1 - k})`); }
      for (let i = 0; i < 7; i++) { const k = .5 + .5 * Math.sin(t * 1.5 + i * 2.2); ell(g, 560 + i * 27, 134 + Math.sin(i * 2) * 16, 1.6, 1.6, `rgba(255,232,160,${a * k})`); }
    }
    g.restore();
  }

  window.ZEN_MAPS.mountain = {
    hub: { x: 384, y: 284 }, // walkers pass here: clear of the gate roof
    at: { mountain_gate: [420, 410], stone_yard: [200, 270], observatory: [640, 170], hot_spring: [690, 390] },
    labels: { mountain_gate: [420, 506], stone_yard: [200, 352], observatory: [640, 258], hot_spring: [690, 482] },
    lights: [[350, 392, 52], [490, 392, 52], [690, 165, 46], [823, 384, 44], [316, 470, 58]],
    footprints: [],
    sky, background, animate, scene, glow: glowing,
  };
})();
