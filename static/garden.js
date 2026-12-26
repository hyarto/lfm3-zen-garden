/* 禅定花园 — art for the garden map, painted with the same brushes as the town and the mountain (mapkit.js).
   scene.js draws the koi, the residents and the ecology on top. Zone anchors live in scene.js (AT). */
(() => {
  const K = window.ZK;
  const { W, H, TAU, noise, fill, stroke, ell, poly, path, rect, rr, quad, lg, glow, shadow, text, spline, along } = K;

  const PATHS = [
    [[396, 372], [318, 322], [262, 268], [220, 240]],       // sand court
    [[396, 372], [486, 318], [530, 262], [548, 232]],       // koi pond
    [[396, 372], [524, 388], [640, 378], [724, 354]],       // bamboo path
    [[396, 372], [300, 398], [224, 438], [150, 450]],       // book hut
    [[396, 372], [452, 430], [508, 470], [580, 482]],       // rain veranda
    [[220, 240], [300, 192], [388, 160]],                   // noticeboard
    [[548, 232], [640, 224], [716, 196], [752, 170]],       // easel
  ].map(p => spline(p));
  const SAND_ROCKS = [[186, 148, 21, 16], [210, 157, 10, 8], [278, 182, 15, 12]];

  // ---------------------------------------------------------------- sky and the land beyond the wall
  function sky(g, env) {
    rect(g, 0, 0, W, 90, lg(g, 0, 0, 0, 70, [env.top, env.low]));
    const a = env.dark > .5 ? .07 : .55;
    K.cloud(g, 180, 16, .55, a); K.cloud(g, 520, 26, .7, a * .7); K.cloud(g, 760, 12, .5, a * .8);
  }

  function distance(g, env) {
    K.ridge(g, 58, 40, 1.3, 80, env.dark > .5 ? '#29364f' : '#8ba0b0', env.winter ? '#eef3f6' : 'rgba(245,248,250,.75)');
    K.ridge(g, 66, 28, 4.1, 80, env.dark > .5 ? '#202c3c' : '#5f7a7a');
    g.save(); g.translate(0, 56); g.scale(1, .1); glow(g, 190, 0, 260, '232,240,238', env.dark > .5 ? .1 : .7); glow(g, 640, 30, 300, '232,240,238', env.dark > .5 ? .1 : .6); g.restore();
    const c = K.LEAF[env.season];
    for (let i = 0; i < 120; i++) { // tree tops peeping over the wall
      const x = i * 7.5 + noise(i + 4) * 6, r = 5 + noise(i + 2) * 7, kind = i % 11 === 3 ? 'blossom' : i % 13 === 6 ? 'maple' : 'green';
      ell(g, x, 63 - noise(i + 8) * 6, r, r * .85, c[kind][i % 2]);
    }
  }

  function wall(g, env) {
    rect(g, 0, 62, W, 26, lg(g, 0, 62, 0, 88, ['#e6dcc4', '#c4b699']));
    for (let i = 0; i < 260; i++) rect(g, noise(i + 40) * W, 63 + noise(i + 41) * 22, 2, 1, 'rgba(110,90,60,.22)');
    rect(g, 0, 83, W, 7, '#8b8a7e');
    for (let x = 0; x < W; x += 21) rr(g, x + 1, 83.5, 19, 6, 2, noise(x) > .5 ? '#97968a' : '#828175');
    for (const x of [96, 182, 466, 660, 836]) { // lattice windows
      rr(g, x - 13, 67, 26, 14, 3, '#41372c'); rect(g, x - 11, 69, 22, 10, env.dark > .5 ? '#2b3a48' : '#7f9a8e');
      for (let k = -6; k <= 6; k += 6) path(g, [[x + k, 68], [x + k, 80]], '#41372c', 1.6);
      path(g, [[x - 12, 74], [x + 12, 74]], '#41372c', 1.4);
    }
    // moon gate with a glimpse of the bamboo beyond
    g.save(); g.beginPath(); g.arc(272, 79, 19, 0, TAU); g.clip();
    rect(g, 250, 58, 44, 44, env.dark > .5 ? '#1c2c36' : '#93ad8c');
    for (let i = 0; i < 6; i++) { const x = 256 + i * 6.5; path(g, [[x, 92], [x + noise(i) * 3, 58]], '#47785a', 2.2); ell(g, x + 3, 66 + noise(i + 3) * 12, 5, 1.6, '#5f9a68', .5); }
    rect(g, 250, 84, 44, 14, '#b9ab8c'); g.restore();
    ell(g, 272, 79, 19, 19); stroke(g, '#6a5a44', 4); ell(g, 272, 79, 22, 22); stroke(g, '#d8ccae', 1.6);
    // tiled cap
    const cap = env.winter ? '#e9eef1' : '#3a444b';
    poly(g, [[0, 55], [W, 55], [W, 63], [0, 63]], cap);
    for (let x = 0; x < W; x += 9) { path(g, [[x, 56], [x, 63]], env.winter ? '#b9c6cc' : '#232b30', 2.2); ell(g, x + 4.5, 63.5, 3.6, 3, '#283036'); ell(g, x + 4.5, 63.5, 1.3, 1.1, '#56636a'); }
    rect(g, 0, 53, W, 3.5, '#232b30'); rect(g, 0, 53, W, 1, 'rgba(255,255,255,.18)');
    rect(g, 0, 90, W, 7, lg(g, 0, 90, 0, 97, ['rgba(20,25,15,.35)', 'rgba(20,25,15,0)']));
  }

  // ---------------------------------------------------------------- the ground
  function soil(g, env) {
    const moss = env.winter ? ['#c9d1d0', '#b9c2c0', '#aab3b0'] : env.season === 2 ? ['#77804c', '#6d7444', '#5f663e'] : env.season === 0 ? ['#769258', '#68864f', '#5a7646'] : ['#6b8c4e', '#5d7e46', '#50703f'];
    rect(g, 0, 88, W, H - 88, lg(g, 0, 88, 0, H, moss));
    for (let i = 0; i < 90; i++) { // cushions of moss: lit on top, shaded below
      const x = noise(i + 11) * W, y = 100 + noise(i + 57) * 440, r = 18 + noise(i + 3) * 38;
      g.save(); g.translate(x, y); g.scale(1, .5);
      glow(g, 0, r * .4, r, env.winter ? '90,105,115' : '20,45,20', .3);
      glow(g, 0, -r * .2, r * .85, env.winter ? '250,252,255' : i % 4 === 0 ? (env.season === 2 ? '176,140,70' : '160,188,90') : '112,152,78', env.winter ? .8 : .55);
      g.restore();
    }
    for (let i = 0; i < 2600; i++) ell(g, noise(i + 5) * W, 90 + noise(i + 2005) * 450, .5 + noise(i + 7) * 1.4, .5 + noise(i + 3) * .6, noise(i + 9) > .5 ? 'rgba(235,250,190,.17)' : 'rgba(15,30,10,.2)');
    K.meadow(g, env.season, 700, 300, 100, H);
  }

  function gravelPaths(g, env) {
    g.lineCap = g.lineJoin = 'round';
    for (const l of PATHS) path(g, l, 'rgba(30,35,20,.22)', 31);
    for (const l of PATHS) path(g, l, env.winter ? '#cfd3d0' : '#b9ae92', 25);
    for (const l of PATHS) path(g, l, env.winter ? '#dde1df' : '#cabfa2', 18);
    g.lineCap = 'butt';
    PATHS.forEach((l, j) => {
      for (let i = 0; i < l.length * 3; i++) {
        const [x, y] = l[(i / 3) | 0];
        ell(g, x + (noise(i + j * 90) - .5) * 22, y + (noise(i + j * 90 + 7) - .5) * 20, 1.5, 1.1, ['#998d72', '#e4dbc2', '#857a62'][i % 3]);
      }
      let len = 0;
      for (let i = 1; i < l.length; i++) len += Math.hypot(l[i][0] - l[i - 1][0], l[i][1] - l[i - 1][1]);
      for (let d = 18, n = 0; d < len - 8; d += 23, n++) { // stepping stones
        const [x, y, a] = along(l, d / len), off = (n % 2 ? 3.5 : -3.5), px = x - Math.sin(a) * off, py = y + Math.cos(a) * off;
        ell(g, px + 1.5, py + 2.5, 10, 6.4, 'rgba(30,30,20,.35)', a * .3);
        ell(g, px, py, 9.6, 6, ['#8f9286', '#9da094', '#85887d'][(n + j) % 3], a * .3 + noise(n) - .5);
        ell(g, px - 2, py - 1.6, 5.5, 2.6, 'rgba(255,255,240,.22)', a * .3);
        if (env.winter) ell(g, px, py - 2, 6.5, 2.8, 'rgba(245,250,252,.85)', a * .3);
      }
    });
    g.lineJoin = 'miter';
  }

  function sandCourt(g, env) {
    const s = env.zoneState('sand_court').sand, rain = s === 'rain_washed';
    shadow(g, 220, 232, 132, 18, .35);
    rr(g, 101, 87, 234, 150, 7, '#4e3a28'); rr(g, 104, 89, 228, 143, 6, '#80603f');
    for (let i = 0; i < 46; i++) rect(g, 108 + noise(i + 1) * 214, 90 + noise(i + 2) * 3 + (i % 2) * 137, 12, 1, 'rgba(50,30,15,.35)');
    rect(g, 110, 96, 216, 130, rain ? '#a8a595' : '#e4ddc6');
    g.save(); g.beginPath(); g.rect(110, 96, 216, 130); g.clip();
    for (let i = 0; i < 1300; i++) ell(g, 110 + noise(i + 71) * 216, 96 + noise(i + 72) * 130, .8, .8, i % 2 ? 'rgba(130,112,80,.28)' : 'rgba(255,253,244,.7)');
    if (rain) {
      for (let i = 0; i < 40; i++) ell(g, 114 + noise(i) * 208, 100 + noise(i + 3) * 122, 3 + noise(i + 6) * 7, 1.5 + noise(i + 9) * 2.5, 'rgba(90,110,115,.25)');
    } else {
      const groove = draw => { g.beginPath(); draw(); stroke(g, 'rgba(120,102,72,.45)', 1.5); g.save(); g.translate(0, 1.8); g.beginPath(); draw(); stroke(g, 'rgba(255,253,240,.85)', 1.1); g.restore(); };
      for (let y = 101; y < 226; y += 8) groove(() => { g.moveTo(110, y); for (let x = 110; x <= 326; x += 12) g.lineTo(x, y + Math.sin(x * .045) * 2.4); });
      ell(g, 190, 150, 46, 32, '#e4ddc6'); ell(g, 278, 184, 34, 24, '#e4ddc6');
      if (s === 'raked_spiral') groove(() => { for (let a = 0; a < 26; a += .15) { const r = 8 + a * 1.5; g.lineTo(190 + Math.cos(a) * r * 1.15, 150 + Math.sin(a) * r * .75); } });
      else for (let i = 0; i < 4; i++) groove(() => g.ellipse(190, 150, 24 + i * 7.5, 15 + i * 5.5, 0, 0, TAU));
      for (let i = 0; i < 3; i++) groove(() => g.ellipse(278, 184, 15 + i * 7, 10 + i * 5, 0, 0, TAU));
    }
    if (s === 'footprinted') for (let i = 0; i < 9; i++) ell(g, 130 + i * 21, 204 - i * 9 + (i % 2) * 9, 5.5, 3.2, 'rgba(95,75,50,.6)', -.4);
    rect(g, 110, 96, 216, 6, 'rgba(60,40,20,.22)');
    g.restore();
    for (const [x, y, rx, ry] of SAND_ROCKS) K.rock(g, x, y, rx, ry, env.season, 1);
    for (const [x, y] of [[107, 93], [329, 93], [107, 229], [329, 229]]) { rr(g, x - 6, y - 7, 12, 13, 2, '#5b432d'); ell(g, x, y - 6, 4.5, 2.6, '#c9a24e'); }
    if (env.winter) rect(g, 104, 88, 228, 4, '#eef3f5');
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
  const rim = (a, grow) => { const k = 1 + Math.sin(a * 3 + 1) * .06 + Math.sin(a * 5) * .035; return [548 + Math.cos(a) * (116 + grow) * k, 156 + Math.sin(a) * (62 + grow) * k]; };
  function pondBank(g, env) {
    g.save(); g.translate(0, 4); pondShape(g, 15); fill(g, 'rgba(20,30,15,.35)'); g.restore();
    pondShape(g, 11); fill(g, '#5a5d52');
    for (let i = 0; i < 42; i++) {
      const [x, y] = rim(i / 42 * TAU, 6 + noise(i + 2) * 4), rx = 7 + noise(i) * 6;
      ell(g, x + 1, y + 2.5, rx, rx * .62, 'rgba(15,20,12,.35)'); ell(g, x, y, rx, rx * .62, ['#8d9083', '#7a7e72', '#9c9e90'][i % 3], noise(i + 5) - .5);
      ell(g, x - rx * .2, y - rx * .22, rx * .5, rx * .2, env.winter ? '#eef3f5' : i % 4 ? 'rgba(255,255,240,.25)' : '#789a4c');
    }
  }

  function plantings(g, env) {
    const s = env.season;
    for (const [x, y, r, f] of [[94, 108, 13, '#f2a0b5'], [352, 92, 11, '#ffd86b'], [432, 218, 12, '#c9a2ff'], [658, 106, 13, '#f2a0b5'], [852, 140, 15, '#ffffff'], [118, 318, 14, '#ffd86b'], [156, 330, 10, '#c9a2ff'], [700, 438, 13, '#f2a0b5'], [128, 510, 15, '#ffffff'], [158, 524, 11, '#f2a0b5'], [690, 520, 14, '#c9a2ff'], [736, 528, 11, '#ffd86b'], [462, 260, 8, '#ffffff'], [342, 516, 12, '#ffd86b']]) K.bush(g, x, y, r, s, f);
    for (const [x, y, rx] of [[322, 500, 20], [344, 512, 10], [80, 352, 15], [96, 360, 8], [812, 290, 15], [676, 96, 14], [868, 420, 13], [620, 522, 12], [214, 292, 11], [336, 250, 9]]) K.rock(g, x, y, rx, rx * .65, s);
    // ferns
    for (const [x, y] of [[60, 356], [336, 506], [826, 294], [200, 298], [118, 470], [610, 526], [868, 200]]) for (let i = -3; i <= 3; i++) {
      const ex = x + i * 6, ey = y - 15 + Math.abs(i) * 3.4, c = env.winter ? '#9aaea4' : s === 2 ? '#a58c3c' : '#4f8a45';
      quad(g, [x, y], [x + i * 2, ey - 6], [ex, ey], c, 1.6);
      for (let j = 1; j < 4; j++) ell(g, x + i * 6 * j / 4, y + (ey - y) * j / 3.4 - 2, 3, 1.2, c, i * .4);
    }
    // irises and reeds at the water's edge
    for (const [x, y] of [[430, 182], [444, 200], [664, 130], [656, 190], [436, 116]]) {
      for (let i = -3; i <= 3; i++) quad(g, [x + i * 2, y], [x + i * 3, y - 16], [x + i * 5, y - 24 + Math.abs(i) * 3], env.winter ? '#b7a97e' : '#57884a', 1.8);
      if (s < 2) for (const [dx, dy] of [[-5, -25], [6, -21]]) { for (const d of [-1, 1]) ell(g, x + dx + d * 2.4, y + dy + 1, 2.4, 3.6, '#7a6ad0', d * .7); ell(g, x + dx, y + dy - 2, 1.8, 3, '#a596ee'); ell(g, x + dx, y + dy + 1, 1, 1.4, '#ffe27a'); }
    }
    // low bamboo fences
    for (const [x0, x1, y] of [[352, 428, 532], [860, 884, 300], [-4, 92, 372]]) {
      rect(g, x0, y - 13, x1 - x0, 3, '#b39a5e'); rect(g, x0, y - 6, x1 - x0, 3, '#9c844c');
      for (let x = x0; x <= x1; x += 11) { rect(g, x, y - 18, 4, 19, '#c2aa6c'); rect(g, x + 2.6, y - 18, 1.4, 19, '#8a7240'); ell(g, x + 2, y - 18, 2, 1.2, '#e0cc92'); ell(g, x + 2, y - 9.5, 2.2, 1, '#4a3a22'); if (env.winter) ell(g, x + 2, y - 19, 3, 1.8, '#eef3f5'); }
    }
  }

  function background(g, env) {
    distance(g, env); wall(g, env); soil(g, env);
    plantings(g, env); gravelPaths(g, env); sandCourt(g, env); pondBank(g, env);
  }

  // ---------------------------------------------------------------- moving things under everyone
  function animate(env) {
    const g = env.ctx, t = env.t;
    for (let i = 0; i < 5; i++) { // glints on the pond
      const k = (t * .23 + i * .2) % 1, x = 470 + noise(i + 31) * 160, y = 118 + noise(i + 32) * 80, a = Math.sin(k * Math.PI);
      path(g, [[x - 5 * a, y], [x + 5 * a, y]], `rgba(235,252,255,${.6 * a})`, 1.2);
    }
    if (env.winter || env.dark > .5 || env.wet) return;
    for (let i = 0; i < 2; i++) { // dragonflies over the water
      const x = 520 + i * 70 + Math.sin(t * .9 + i * 3) * 66, y = 130 + Math.cos(t * 1.7 + i) * 30, f = Math.abs(Math.sin(t * 40));
      for (const d of [-1, 1]) { ell(g, x + 1, y + d * 4, 2.2, 4 + f, 'rgba(225,245,255,.6)', d * .3); ell(g, x - 3, y + d * 3.4, 1.8, 3.2 + f, 'rgba(225,245,255,.45)', d * .5); }
      path(g, [[x - 8, y], [x + 5, y]], i ? '#3f8fd0' : '#d0503c', 2); ell(g, x + 6, y, 1.8, 1.8, '#27343a');
    }
    for (let i = 0; i < 4; i++) K.butterfly(g, [110, 700, 340, 842][i] + Math.sin(t * .6 + i * 2) * 30, [330, 470, 505, 330][i] + Math.cos(t * .83 + i) * 18, t + i, ['#ffe36b', '#ffffff', '#ffab6b', '#c9b6ff'][i]);
  }

  // ---------------------------------------------------------------- buildings (standing things, y-sorted)
  function plinth(g, x, y, w, h) { // a stone base under a building
    shadow(g, x + w / 2, y + h, w * .62, 14, .42);
    rect(g, x, y, w, h, '#83867b');
    for (let k = 0; k < w; k += 18) rr(g, x + k + 1, y + 1, Math.min(16, w - k - 2), h - 2, 2, noise(k + x) > .5 ? '#9a9d91' : '#8d9085');
    rect(g, x - 2, y - 2, w + 4, 3, '#b2b5a8');
  }

  function teaPavilion(env) {
    const g = env.ctx, t = env.t, st = env.zoneState('tea_pavilion'), lit = env.dark > .3;
    K.sprite(g, env, 'gPavilion', 296, 190, 200, 160, s => {
      plinth(s, 326, 328, 140, 11);
      K.planks(s, 332, 294, 128, 34, '#96704c', 12); rect(s, 332, 326, 128, 3, '#c49a68');
      for (const x of [340, 452]) { rr(s, x - 6, 318, 12, 7, 2, '#8d9085'); rect(s, x - 3.5, 246, 7, 74, '#8a3b2a'); rect(s, x - 3.5, 246, 2.2, 74, '#b4563c'); }
      for (const x of [362, 430]) { rect(s, x - 2.5, 250, 5, 46, '#6e2f22'); }
      rect(s, 340, 252, 112, 6, '#7a3425'); for (let x = 366; x < 428; x += 9) rect(s, x, 258, 2, 9, '#7a3425'); rect(s, 362, 266, 68, 2.4, '#7a3425');
      rr(s, 370, 290, 52, 15, 3, '#4a3224'); rect(s, 372, 291, 48, 2.5, '#7a5638');
      for (const x of [352, 440]) { ell(s, x, 312, 14, 6.5, '#8d4b43'); ell(s, x, 310.5, 10, 4, '#b86b5c'); }
      K.roof(s, 396, 252, 148, 40, '#3f665c', env.winter);
      rr(s, 376, 250, 40, 15, 2, '#2f2016'); text(s, '松風', 396, 261, 10, '#f0d99c');
    });
    ell(g, 388, 291, 10, 8, '#262a2c'); rr(g, 384, 280, 8, 4, 2, '#3b4144'); path(g, [[396, 289], [405, 284]], '#262a2c', 3);
    for (let i = 0; i < Math.min(st.cups || 3, 4); i++) { ell(g, 404 + i * 6, 296 + (i % 2) * 3, 2.8, 2.4, '#e9d9b7'); ell(g, 404 + i * 6, 295 + (i % 2) * 3, 1.8, 1, '#8aa35a'); }
    if (st.tea_pot && !['cold', 'empty'].includes(st.tea_pot)) K.smoke(g, 388, 278, t * 2.4, .6, '255,250,240');
    for (const d of [-1, 1]) K.paperLantern(g, 396 + d * 66 + Math.sin(t * 1.4 + d) * 1.2, 262, lit, .8);
  }

  function bamboo(env, back) {
    const g = env.ctx, t = env.t, st = env.zoneState('bamboo_path'), windy = env.weather === 'breeze' || env.wet ? 2.4 : 1;
    const xs = back ? [668, 692, 716, 742, 766, 788, 806] : [648, 800, 818];
    xs.forEach((x, i) => {
      const base = back ? 318 + (i % 3) * 7 : 350 + i * 5, top = base - (back ? 118 : 138) - (i * 23) % 26;
      const sway = Math.sin(t * 1.3 + x) * 3 * windy;
      shadow(g, x, base, 10, 3.5);
      let px = x, py = base;
      for (let j = 1; j <= 5; j++) {
        const k = j / 5, nx = x + sway * k * k, ny = base + (top - base) * k;
        path(g, [[px, py], [nx, ny + 2]], back ? '#47785a' : '#5f9a68', back ? 5 : 6.5);
        path(g, [[px - 1.4, py], [nx - 1.4, ny + 2]], back ? '#69996f' : '#8cc08a', 1.4);
        path(g, [[nx - 4, ny + 1], [nx + 4, ny + 1]], '#b5d495', 2);
        if (j > 2) for (const d of [-1, 1]) {
          const wave = Math.sin(t * 2 * windy + i + j) * .09;
          ell(g, nx + d * (10 + (j + i) % 3 * 2), ny + 3 + d * 2, 10, 2.4, env.winter ? '#8fb09a' : back ? '#4f8760' : '#76ad6c', d * .45 + wave);
          ell(g, nx + d * (7 + (j + i) % 2 * 3), ny - 4, 8, 1.9, env.winter ? '#a8c4b0' : back ? '#629a6c' : '#8fc17c', -d * .35 + wave);
        }
        px = nx; py = ny;
      }
    });
    if (!back) return;
    path(g, [[690, 240], [722, 228], [750, 238]], '#4a3628', 3.5); // wind chime on a crooked branch
    const swing = st.chime === 'tangled' ? .5 : Math.sin(t * (st.chime === 'chiming' ? 5 : 1.4)) * (st.chime === 'chiming' ? .28 : .08);
    g.save(); g.translate(728, 230); g.rotate(swing);
    path(g, [[0, 0], [0, 10]], '#ccc', 1); ell(g, 0, 14, 7, 6, '#c89b3c'); ell(g, -2, 12, 2.4, 2, '#f0d080');
    for (const d of [-5, 0, 5]) path(g, [[d, 18], [d, 30 + (d ? 0 : 6)]], '#e0bd6a', 2);
    rect(g, -3, 39, 6, 13, '#f1e6c8'); g.restore();
    if (st.chime === 'chiming') for (let i = 0; i < 3; i++) { const k = (t * .8 + i / 3) % 1; text(g, '♪', 744 + i * 9, 248 - k * 34, 12, `rgba(255,226,150,${1 - k})`); }
  }

  function bookHut(env) {
    const g = env.ctx, lit = env.zoneState('book_hut').lantern === 'lit' || env.dark > .4;
    K.sprite(g, env, `gHut${lit}`, 60, 300, 180, 140, s => {
      plinth(s, 86, 420, 112, 9);
      K.planks(s, 90, 362, 104, 58, '#84603f', 11);
      for (const x of [90, 126, 158, 190]) rect(s, x, 362, 4, 58, '#4d3624');
      rect(s, 90, 362, 104, 8, 'rgba(0,0,0,.3)');
      const win = lit ? '#ffd27a' : '#dcd3b8';
      K.lattice(s, 99, 378, 22, 24, win); K.lattice(s, 165, 378, 22, 24, win);
      rect(s, 130, 380, 28, 40, '#33221a');
      for (const x of [131, 145]) poly(s, [[x, 380], [x + 12, 380], [x + 12, 400], [x, 398]], '#33546e');
      text(s, '書', 144, 395, 11, '#f6eed9');
      K.roof(s, 142, 370, 132, 46, '#54525e', env.winter);
      for (let i = 0; i < 5; i++) rr(s, 199 + (i % 2) * 2, 422 - i * 5, 19 - (i % 3) * 3, 4.4, 1, ['#8d4b43', '#4b6a7a', '#b39a62', '#56704c', '#6a4a7a'][i]);
      rr(s, 70, 402, 13, 22, 4, '#7a6a52'); for (let i = 0; i < 3; i++) path(s, [[73 + i * 3.6, 402], [70 + i * 6, 386]], '#d8c49a', 3); // scroll jar
    });
    K.paperLantern(g, 196 + Math.sin(env.t * 1.3) * 1.4, 381, lit, .75, '#d8b070');
  }

  function veranda(env) {
    const g = env.ctx, t = env.t, n = env.zoneState('rain_veranda').umbrellas ?? 2;
    K.sprite(g, env, 'gVeranda', 470, 320, 220, 160, s => {
      shadow(s, 578, 470, 100, 13, .42);
      poly(s, [[506, 428], [648, 428], [662, 462], [494, 462]], '#a17a54');
      for (let i = 0; i <= 10; i++) path(s, [[506 + i * 14.2, 428], [494 + i * 16.8, 462]], 'rgba(45,28,16,.38)', 1.1);
      rect(s, 494, 461, 168, 8, '#5b3f2c'); rect(s, 494, 461, 168, 2, '#c49a68'); for (const x of [498, 540, 612, 654]) rect(s, x, 468, 6, 5, '#3f2b1e');
      for (const [x, c] of [[534, '#8d4b43'], [580, '#4b6a7a'], [624, '#8a7a45']]) { ell(s, x, 449, 16, 7.5, c); ell(s, x, 447, 11, 4.5, 'rgba(255,255,255,.14)'); }
      for (const x of [510, 646]) { rect(s, x - 3.5, 388, 7, 44, '#6e452c'); rect(s, x - 3.5, 388, 2.2, 44, '#8c5c3a'); }
      rect(s, 510, 412, 136, 3, '#6e452c'); for (let x = 522; x < 640; x += 13) rect(s, x, 414, 2.4, 14, '#6e452c');
      K.roof(s, 578, 397, 156, 34, '#6a5648', env.winter);
    });
    for (let i = 0; i < n; i++) {
      const x = 668 + i * 11;
      path(g, [[x, 458], [x + 5, 408]], '#6a4a30', 2.2); poly(g, [[x + 6, 412], [x - 2, 440], [x + 9, 441]], i ? '#4b6a7a' : '#b9493a');
    }
    const sw = Math.sin(t * 2.2) * (env.weather === 'breeze' ? 5 : 1.5); // furin under the eave
    path(g, [[530, 398], [530 + sw * .3, 404]], '#d8cbb0', .8); ell(g, 530 + sw * .4, 408, 4.6, 4.4, 'rgba(160,215,235,.9)'); rect(g, 528 + sw, 413, 4, 9, '#f1e6c8');
    if (env.wet) for (let i = 0; i < 9; i++) { const k = (t * 1.4 + i * .31) % 1; ell(g, 506 + i * 18, 398 + k * 70, 1.1, 2.6, `rgba(190,225,250,${.8 - k * .6})`); }
  }

  function noticeboard(env) {
    const g = env.ctx, t = env.t;
    shadow(g, 390, 132, 52, 8, .4);
    for (const x of [354, 420]) { rect(g, x, 82, 6, 50, '#5b3f2c'); rect(g, x, 82, 2, 50, '#8c5c3a'); rr(g, x - 3, 128, 12, 6, 2, '#8d9085'); }
    rr(g, 348, 87, 84, 37, 3, '#5b3f2c'); K.planks(g, 351, 90, 78, 31, '#a98058', 13);
    const n = Math.min(state?.notices?.length || 1, 5);
    for (let i = 0; i < n; i++) {
      g.save(); g.translate(361 + i * 14.5, 104 + (i % 2) * 2); g.rotate(Math.sin(i * 4) * .12 + Math.sin(t * 2 + i) * .02);
      rect(g, -6, -10, 12, 19, i === 0 ? '#fff3c4' : '#efe6cf');
      for (let j = -5; j < 6; j += 3.5) path(g, [[-4, j], [3, j]], 'rgba(60,50,40,.5)', .8);
      ell(g, 0, -9, 1.6, 1.6, '#b9493a'); g.restore();
    }
    K.roof(g, 390, 89, 96, 19, '#46535a', env.winter);
  }

  function easel(env) {
    const g = env.ctx, has = state?.items.some(i => i.zone_id === 'gallery_easel' && i.image_path);
    shadow(g, 754, 146, 40, 8, .4);
    path(g, [[726, 146], [752, 72], [778, 146]], '#76553c', 4); path(g, [[752, 76], [756, 140]], '#5b3f2c', 3);
    rr(g, 724, 84, 56, 42, 2, '#4f3826'); rect(g, 728, 88, 48, 34, '#f4ecd6');
    if (has) { ell(g, 763, 98, 5, 5, '#e07b2f'); poly(g, [[728, 122], [746, 99], [757, 112], [764, 106], [776, 122]], '#47785a'); }
    else { poly(g, [[728, 118], [742, 101], [750, 111], [758, 103], [776, 120], [776, 122], [728, 122]], 'rgba(90,100,105,.45)'); ell(g, 766, 97, 3.4, 3.4, '#c24436'); }
    rect(g, 724, 126, 56, 4, '#8a6445');
    for (const [x, c] of [[790, '#33465e'], [800, '#b9493a']]) { rr(g, x - 4, 140, 9, 9, 3, c); path(g, [[x, 141], [x + 4, 130]], '#c9b48a', 1.4); }
  }

  function tree(env, key, x, y, r, kind, seed) {
    K.sprite(env.ctx, env, key, x - r * 2, y - r * 2.6, r * 4, r * 3, s => K.tree(s, x, y, r, env.season, kind, seed));
  }

  function scene(env) {
    const g = env.ctx;
    return [
      [124, () => noticeboard(env)], [140, () => easel(env)], [300, () => bamboo(env, true)], [320, () => teaPavilion(env)],
      [352, () => bamboo(env, false)], [420, () => bookHut(env)], [432, () => veranda(env)],
      [184, () => tree(env, 'gTreeNW', 44, 184, 34, 'blossom', 2)],
      [248, () => tree(env, 'gTreeE', 848, 248, 32, 'maple', 6)],
      [99, () => tree(env, 'gTreeN', 560, 99, 17, 'green', 8)],
      [549, () => tree(env, 'gTreeSW', 40, 549, 34, 'maple', 11)],
      [552, () => tree(env, 'gTreeS', 228, 552, 30, 'blossom', 4)],
      [112, () => K.sprite(g, env, 'gPineA', 12, 40, 70, 80, s => K.pine(s, 24, 112, 36, env.winter, 0))],
      [114, () => K.sprite(g, env, 'gPineB', 820, 40, 76, 82, s => { K.pine(s, 842, 108, 34, env.winter, 1); K.pine(s, 866, 116, 40, env.winter, 0); })],
      ...[[336, 384], [462, 384], [690, 508], [70, 244]].map(([x, y]) => [y, () => { K.stoneLantern(g, x, y, env.winter); if (env.dark > .4) rect(g, x - 3, y - 31, 6, 7, '#ffd27a'); }]),
    ];
  }

  window.ZEN_GARDEN = { sky, background, animate, scene };
})();
