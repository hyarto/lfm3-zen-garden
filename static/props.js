/* Clickable scenery and the small things on all three maps. Ids match props.py (which decides what a click does
   to the world). P(id, map, x, y, opts): (x, y) = foot of the object; opts.draw(g, env, k, on) paints new objects
   (objects already in the map art only need a hit circle). k = seconds since it was last poked. */
(() => {
  const K = window.ZK;
  const { W, H, TAU, noise, fill, stroke, ell, poly, path, rect, rr, quad, lg, glow, shadow, text } = K;

  const ALL = {}, BY_MAP = { garden: [], town: [], mountain: [] };
  function P(id, map, x, y, o) {
    const p = { id, map, x, y, r: 24, lift: 14, fx: 'spark', sort: y, ...o };
    ALL[id] = p;
    if (map) BY_MAP[map].push(p); else BY_MAP.garden.push(p);
    return p;
  }
  const bounce = (k, dur = .8) => (k < dur ? Math.sin(k * 18) * (1 - k / dur) : 0);
  const snow = (g, env, x, y, rx, ry = 2.4) => { if (env.winter) ell(g, x, y, rx, ry, '#eef3f5'); };

  // ================================================================ zen garden
  P('g_bell', 'garden', 58, 300, { r: 34, lift: 36, fx: 'rings', zh: '梵钟', draw(g, env, k) {
    const swing = k < 3 ? Math.sin(k * 7) * .34 * (1 - k / 3) : Math.sin(env.t * .9) * .015;
    shadow(g, 60, 302, 38, 10, .4);
    rr(g, 24, 294, 68, 9, 3, '#8a8d80'); rect(g, 26, 294, 64, 3, '#aaad9e');
    for (const x of [31, 80]) { rect(g, x, 242, 6, 54, '#6e452c'); rect(g, x, 242, 2, 54, '#8c5c3a'); }
    rect(g, 28, 247, 62, 5, '#5f3b25');
    g.save(); g.translate(58, 250); g.rotate(swing);
    path(g, [[0, 0], [0, 6]], '#3a2c20', 3);
    g.beginPath(); g.moveTo(-10, 8); g.quadraticCurveTo(0, 1, 10, 8); g.lineTo(13, 34); g.quadraticCurveTo(0, 39, -13, 34); g.closePath();
    fill(g, lg(g, -13, 0, 13, 0, ['#4d6459', '#8aa393', '#3d5148']));
    for (const y of [14, 28]) path(g, [[-11, y], [11, y]], 'rgba(230,200,120,.55)', 1.2);
    ell(g, 0, 22, 3, 3, '#c9a24e');
    g.restore();
    const hit = k < .5 ? Math.sin(k * TAU) * 9 : 0; // the striker log
    rr(g, 76 - hit, 270, 22, 6, 3, '#a8824f'); path(g, [[82 - hit, 270], [83, 250]], '#c9b48a', .8);
    K.roof(g, 60, 248, 86, 25, '#3f5b55', env.winter);
  } });

  P('g_shishi', 'garden', 508, 348, { r: 26, lift: 14, fx: 'splash', zh: '惊鹿', draw(g, env, k) {
    const cycle = (env.t % 6) / 6, tip = k < 1.2 ? Math.sin(Math.min(1, k / 1.2) * Math.PI) : cycle > .86 ? Math.sin((cycle - .86) / .14 * Math.PI) : 0;
    shadow(g, 510, 350, 34, 9);
    ell(g, 494, 346, 17, 8, '#6d7168'); ell(g, 494, 343, 13, 5.5, '#2c5866'); ell(g, 490, 342, 5, 1.4, 'rgba(190,230,240,.6)');
    K.rock(g, 527, 348, 9, 6, env.season);
    for (const x of [508, 520]) rect(g, x, 322, 3.5, 26, '#6a5a32');
    g.save(); g.translate(514, 326); g.rotate(-.42 + tip * .78);
    rr(g, -24, -4, 46, 8, 3, '#9dad5e'); rect(g, -24, -4, 46, 2.5, '#c4d281');
    for (const x of [-9, 8]) rect(g, x, -4, 2, 8, '#6f7e3c');
    ell(g, -24, 0, 2.6, 4, '#4f5a2c');
    g.restore();
    path(g, [[466, 318], [488, 318]], '#8fa052', 5); path(g, [[466, 318], [466, 348]], '#7d8c45', 4);
    for (let i = 0; i < 3; i++) { const d = (env.t * 1.6 + i / 3) % 1; ell(g, 489, 320 + d * 20, 1.1, 2, `rgba(200,235,250,${.85 - d * .5})`); }
    K.ripples(g, 493, 343, env.t * 1.3, 9, .7);
  } });

  P('g_tsukubai', 'garden', 298, 312, { r: 24, lift: 10, fx: 'splash', zh: '蹲踞水钵', draw(g, env, k) {
    shadow(g, 300, 314, 30, 9);
    for (const [x, y, r] of [[274, 312, 6], [322, 314, 7], [288, 319, 5], [312, 320, 4.5]]) K.rock(g, x, y, r, r * .65, env.season);
    poly(g, [[281, 297], [315, 297], [310, 314], [286, 314]], '#7c8177'); ell(g, 298, 297, 17, 7.5, '#a2a79a'); ell(g, 298, 297, 12, 5, '#1f4752');
    ell(g, 294, 296, 4, 1.2, 'rgba(200,235,240,.7)');
    K.ripples(g, 298, 297, k < 3 ? env.t * 3 : env.t * .7, 10, k < 3 ? .9 : .35);
    const dip = k < 1.4 ? Math.sin(k / 1.4 * Math.PI) * 6 : 0;
    path(g, [[288, 291 + dip], [320, 287 + dip * .3]], '#d6b46a', 2.4); rr(g, 282, 287 + dip, 9, 7, 2, '#b8914c');
  } });

  P('g_incense', 'garden', 492, 286, { r: 18, lift: 16, fx: 'smoke', zh: '香炉', draw(g, env, k) {
    shadow(g, 493, 288, 18, 5);
    rr(g, 480, 280, 24, 7, 2, '#8a8d80');
    for (const d of [-7, 7]) path(g, [[492 + d, 274], [492 + d * 1.25, 281]], '#5a4a2c', 2.6);
    ell(g, 492, 270, 11, 8, '#7d6636'); ell(g, 489, 268, 4, 3, 'rgba(255,230,160,.35)');
    ell(g, 492, 264, 10, 3.4, '#a8894a'); ell(g, 492, 263, 6, 2, '#3a2e1c');
    path(g, [[492, 262], [492, 252]], '#8c4a35', 1); ell(g, 492, 251.5, 1.2, 1.2, '#ffb852');
    K.smoke(g, 492, 250, env.t, k < 6 ? 1.3 : .4, '220,222,235');
  } });

  P('g_pine', 'garden', 266, 374, { r: 30, lift: 36, fx: 'needles', zh: '老松', draw(g, env, k) {
    g.save(); g.translate(266, 374); g.transform(1, 0, bounce(k, 1.2) * .08, 1, 0, 0);
    K.pine(g, 0, 0, 58, env.winter, 0);
    g.restore();
    K.rock(g, 244, 376, 11, 7, env.season); K.rock(g, 287, 378, 8, 5, env.season);
  } });

  P('g_lantern', 'garden', 628, 352, { r: 22, lift: 24, fx: 'spark', zh: '石灯笼', lamp: [628, 320, 58], draw(g, env, k, on) {
    g.save(); g.translate(628, 352); g.scale(1.3, 1.3); K.stoneLantern(g, 0, 0, env.winter); g.restore();
    if (on) { rect(g, 624, 312, 8, 9, '#ffd27a'); glow(g, 628, 317, 14, '255,190,90', .7); }
  } });

  P('g_bamboo', 'garden', 848, 372, { r: 24, lift: 34, fx: 'leaves', zh: '细竹丛', draw(g, env, k) {
    shadow(g, 848, 374, 24, 7);
    [[836, 370], [848, 376], [860, 368], [868, 378]].forEach(([x, base], i) => {
      const sway = Math.sin(env.t * 1.5 + i) * 2 + bounce(k, 1.3) * 9, h = 52 + (i * 17) % 24;
      quad(g, [x, base], [x, base - h * .5], [x + sway, base - h], i % 2 ? '#6fa862' : '#578f57', 3);
      for (let j = 1; j <= 3; j++) for (const d of [-1, 1]) ell(g, x + sway * j / 3 + d * 6, base - h * j / 3 - 2, 6.5, 1.7, env.winter ? '#9dbda4' : '#86bd72', d * .55);
    });
  } });

  P('g_fox', 'garden', 852, 506, { r: 26, lift: 20, fx: 'notes', zh: '狐仙小祠', lamp: [852, 488, 30], draw(g, env, k) {
    shadow(g, 854, 508, 30, 8);
    rr(g, 832, 498, 42, 9, 2, '#8a8d80');
    rect(g, 840, 478, 26, 21, '#a33d2c'); rect(g, 846, 483, 14, 16, '#3a2016');
    K.roof(g, 853, 479, 38, 15, '#4c3c3a', env.winter);
    for (const [x, d] of [[830, 1], [876, -1]]) { // two stone foxes
      ell(g, x, 499, 5, 7, '#d8d3c4'); ell(g, x + d, 490, 4.4, 4, '#e8e3d4');
      for (const s of [-1, 1]) poly(g, [[x + d + s * 4, 488], [x + d + s * 3.6, 481], [x + d + s, 486]], '#d8d3c4');
      ell(g, x + d * 2.4, 489.6, .8, k < 2 && Math.sin(k * 9) > 0 ? 1.6 : .7, '#8a2f2f'); rect(g, x - 4, 494, 8, 2.6, '#c24436');
      quad(g, [x - d * 4, 503], [x - d * 11, 500], [x - d * 8, 490], '#d8d3c4', 3);
    }
    const sw = bounce(k, 1.6) * 3; path(g, [[853, 473], [853 + sw, 481]], '#d8c49a', 1); ell(g, 853 + sw, 483, 2.6, 2.6, '#d7a84a');
  } });

  P('g_frog', 'garden', 614, 300, { r: 18, lift: 8, fx: 'splash', zh: '石上青蛙', draw(g, env, k) {
    K.rock(g, 614, 300, 13, 8, env.season);
    const jump = k < 1 ? Math.sin(k * Math.PI) : 0, x = 613 - jump * 22, y = 290 - jump * 30;
    if (env.winter && !jump) { snow(g, env, 613, 292, 9, 3); return; }
    ell(g, x, y, 7, 5, '#5f9a48'); ell(g, x + 1, y + 2, 4.5, 2.4, '#cde08a');
    for (const d of [-3.4, 3.4]) { ell(g, x + d, y - 4.4, 2.4, 2.4, '#6fae54'); ell(g, x + d, y - 4.7, 1, 1.2, '#1e140e'); }
    if (Math.sin(env.t * 1.3) > .85 && !jump) ell(g, x - 2, y + 1, 4, 3.6, 'rgba(240,245,210,.85)');
  } });

  P('g_turtle', 'garden', 576, 312, { r: 20, lift: 6, fx: 'hearts', zh: '晒背的龟', draw(g, env, k) {
    const neck = k < 3 ? 5 * Math.sin(Math.min(1, k / 3) * Math.PI) : 0;
    shadow(g, 576, 315, 18, 6);
    for (const [dx, dy] of [[-9, 2], [7, 2], [-5, 4], [4, 4]]) ell(g, 576 + dx, 310 + dy, 3, 2.4, '#7a8a52');
    ell(g, 588 + neck, 307 - neck * .4, 4.6, 3.8, '#8a9a5c'); ell(g, 590 + neck, 306 - neck * .4, .9, .9, '#1e140e');
    g.beginPath(); g.ellipse(576, 309, 12, 9, 0, Math.PI, TAU); g.closePath(); fill(g, '#5d6b38');
    for (const [dx, dy] of [[-5, -3], [1, -6], [6, -3]]) ell(g, 576 + dx, 309 + dy, 2.6, 2, '#8c9a54');
    path(g, [[564, 309], [588, 309]], '#3f4a24', 2);
  } });

  P('g_fishfood', 'garden', 622, 262, { r: 18, lift: 14, fx: 'crumbs', zh: '鱼食匣', draw(g, env, k) {
    shadow(g, 622, 264, 14, 4);
    path(g, [[622, 262], [646, 240]], '#5b3f2c', 3.4); rr(g, 611, 240, 22, 11, 2, '#8a6445'); rect(g, 611, 240, 22, 3, '#b88a57');
    g.save(); g.translate(612, 240); g.rotate(k < 1.5 ? -Math.sin(k / 1.5 * Math.PI) * .7 : 0); rect(g, -1, -3, 24, 3.4, '#6a4a30'); g.restore();
    text(g, '餌', 622, 250, 8, '#f6eed9');
  } });

  P('g_go', 'garden', 272, 446, { r: 30, lift: 12, fx: 'spark', zh: '石桌棋盘', draw(g, env, k) {
    shadow(g, 272, 450, 40, 11);
    for (const x of [238, 306]) { ell(g, x, 446, 10, 5, '#6d7168'); ell(g, x, 442, 10, 5, '#9ba092'); }
    rect(g, 265, 436, 14, 14, '#7c8177'); poly(g, [[250, 424], [294, 424], [300, 440], [244, 440]], '#b4b6a6'); rect(g, 244, 440, 56, 4, '#83877b');
    for (let i = 0; i <= 5; i++) { path(g, [[253 + i * 7.6, 426], [249 + i * 9.2, 438]], 'rgba(50,45,35,.5)', .7); path(g, [[251 - i * .6, 426 + i * 2.4], [293 + i * .6, 426 + i * 2.4]], 'rgba(50,45,35,.5)', .7); }
    const n = 7 + ((state?.props?.count?.g_go || 0) % 10);
    for (let i = 0; i < n; i++) ell(g, 254 + Math.floor(noise(i + 4) * 5) * 8.6, 427 + Math.floor(noise(i + 21) * 5) * 2.4, 2.4, 1.6, i % 2 ? '#f6f3ea' : '#22262a');
    snow(g, env, 272, 424, 18);
  } });

  P('g_bonsai', 'garden', 36, 430, { r: 30, lift: 20, fx: 'leaves', zh: '盆景架', draw(g, env, k) {
    shadow(g, 38, 432, 34, 8);
    for (const x of [12, 60]) rect(g, x, 406, 4, 26, '#5b3f2c');
    for (const y of [406, 420]) { rect(g, 8, y, 60, 4, '#8a6445'); rect(g, 8, y, 60, 1.4, '#b08a5e'); }
    const c = K.LEAF[env.season];
    [[22, 406, 'maple'], [50, 406, 'green'], [36, 420, 'blossom']].forEach(([x, y, kind], i) => {
      poly(g, [[x - 9, y - 7], [x + 9, y - 7], [x + 7, y], [x - 7, y]], ['#4a6a8a', '#8c5530', '#6a7a5a'][i]);
      quad(g, [x, y - 7], [x - 6 + i * 3, y - 14], [x + 3 + bounce(k) * 3, y - 18], '#4b3527', 2.4);
      for (const [dx, dy, r] of [[-5, -17, 5], [5, -20, 6], [0, -15, 4.5]]) ell(g, x + dx + bounce(k) * 2, y + dy, r, r * .62, c[kind][1 + (i % 2)]);
    });
  } });

  P('g_catbowl', 'garden', 468, 500, { r: 20, lift: 6, fx: 'hearts', zh: '猫饭碗', draw(g, env, k) {
    shadow(g, 468, 503, 30, 8);
    ell(g, 462, 498, 17, 7, '#8d4b43'); ell(g, 462, 496, 13, 5, '#b86b5c');
    ell(g, 486, 499, 9, 4.4, '#4a6a8a'); ell(g, 486, 497, 7, 3, '#cfd8dc');
    for (let i = 0; i < 6; i++) ell(g, 482 + noise(i) * 8, 496 + noise(i + 3) * 2, 1.2, 1, '#8a5a30');
    path(g, [[446, 502], [438, 490]], '#c9b48a', 1); ell(g, 436 + Math.sin(env.t * 2 + k) * 2, 488, 3.4, 3.4, '#d9822b');
  } });

  P('g_plum', 'garden', 794, 438, { r: 34, lift: 46, fx: 'leaves', zh: '柿子树', draw(g, env, k) {
    g.save(); g.translate(794, 438); g.transform(1, 0, bounce(k, 1.2) * .09, 1, 0, 0);
    K.sprite(g, env, 'gardenplum', -46, -84, 92, 92, s => {
      K.tree(s, 0, 0, 31, env.season, env.season === 0 ? 'blossom' : 'green', 14);
      if (env.season === 1 || env.season === 2) for (let i = 0; i < 17; i++) {
        const x = (noise(i + 2) - .5) * 54, y = -42 + (noise(i + 60) - .5) * 36;
        ell(s, x, y, 3.6, 3.3, env.season === 2 ? '#ee7a22' : '#b9c04a'); ell(s, x - 1, y - 1, 1.2, 1, 'rgba(255,230,180,.8)'); path(s, [[x, y - 3], [x + 1, y - 5]], '#4a3628', 1);
      }
    });
    g.restore();
  } });

  P('g_mushroom', 'garden', 390, 514, { r: 22, lift: 8, fx: 'spores', zh: '蘑菇圈', draw(g, env, k) {
    for (let i = 0; i < 7; i++) {
      const a = i / 7 * TAU + .4, x = 390 + Math.cos(a) * 20, y = 512 + Math.sin(a) * 8, s = (.7 + noise(i) * .6) * (1 + (k < 1 ? bounce(k, 1) * .25 : 0));
      rect(g, x - 1.5 * s, y - 5 * s, 3 * s, 6 * s, '#efe6cf');
      g.beginPath(); g.ellipse(x, y - 5 * s, 5.5 * s, 4.5 * s, 0, Math.PI, TAU); g.closePath(); fill(g, i % 3 ? '#c2503c' : '#d9954a');
      ell(g, x - 1.6 * s, y - 7 * s, 1, .9, '#fff6e8'); ell(g, x + 2 * s, y - 6 * s, .8, .7, '#fff6e8');
      snow(g, env, x, y - 9 * s, 4 * s, 1.6);
    }
  } });

  // Mochi is wherever the engine says she is (scene.js draws her)
  const mochi = P('mochi', null, -99, -99, { r: 20, lift: 4, fx: 'hearts', zh: '麻糬（摸摸）' });

  // ================================================================ foothill town
  P('t_well', 'town', 440, 306, { r: 30, lift: 30, fx: 'splash', zh: '老井' });
  P('t_candy', 'town', 549, 350, { r: 32, lift: 34, fx: 'steam', zh: '糖糕摊' });
  P('t_drum', 'town', 646, 326, { r: 24, lift: 30, fx: 'rings', zh: '更鼓', draw(g, env, k) {
    const b = bounce(k, 1.4) * 2.5;
    shadow(g, 648, 328, 28, 8);
    for (const d of [-1, 1]) path(g, [[646 + d * 24, 328], [646 + d * 12, 280]], '#6e452c', 4);
    path(g, [[628, 312], [664, 312]], '#5f3b25', 3.4);
    ell(g, 646, 296, 19 + b, 19 - b, '#8d3a2c'); ell(g, 646, 296, 14 + b, 14 - b, '#e8dcc0'); ell(g, 646, 296, 14 + b, 14 - b); stroke(g, '#4a2018', 2);
    for (let i = 0; i < 12; i++) ell(g, 646 + Math.cos(i / 12 * TAU) * 16.5, 296 + Math.sin(i / 12 * TAU) * 16.5, 1.3, 1.3, '#d6a84c');
    text(g, '鼓', 646, 300.5, 12, '#7a2a1e');
    K.roof(g, 646, 275, 54, 13, '#4d5560', env.winter);
  } });
  P('t_tanuki', 'town', 138, 322, { r: 20, lift: 20, fx: 'hearts', zh: '招福狸', draw(g, env, k) {
    const s = 1 + bounce(k) * .12;
    shadow(g, 139, 324, 18, 6);
    g.save(); g.translate(138, 322); g.scale(s, 2 - s);
    ell(g, 13, -8, 8, 6, '#6a4a30', -.5); ell(g, 0, -13, 13, 14, '#8a6844'); ell(g, 0, -10, 9, 10, '#e8d5a8');
    ell(g, 0, -29, 11, 9, '#8a6844'); for (const d of [-1, 1]) { ell(g, d * 8, -37, 3.6, 3.6, '#6a4a30'); ell(g, d * 4.4, -30, 4, 3.4, '#4a3628'); ell(g, d * 4.2, -30, 1.3, 1.4, '#fff'); }
    ell(g, 0, -25.6, 2, 1.6, '#2a1c14');
    poly(g, [[-15, -36], [0, -47], [15, -36]], '#d6b46a'); path(g, [[-15, -36], [15, -36]], '#8d6c33', 1.4);
    rr(g, -17, -16, 7, 10, 3, '#f1e6c8'); text(g, '福', -13.5, -8.5, 6, '#b9493a');
    g.restore();
    snow(g, env, 138, 275, 9);
  } });
  P('t_mail', 'town', 804, 268, { r: 18, lift: 22, fx: 'letters', zh: '信筒', draw(g, env, k) {
    shadow(g, 805, 270, 14, 5);
    rect(g, 801, 252, 6, 18, '#4a3628'); rr(g, 793, 228 + bounce(k) * 2, 22, 28, 7, '#b9493a'); rect(g, 793, 236 + bounce(k) * 2, 22, 3, '#8a2f26');
    rect(g, 798, 243, 12, 2.6, '#2b1c18'); text(g, '〒', 804, 234, 8, '#f6eed9'); snow(g, env, 804, 228, 11);
  } });
  P('t_chime', 'town', 318, 268, { r: 30, lift: 34, fx: 'notes', zh: '风铃车', draw(g, env, k) {
    shadow(g, 319, 270, 32, 8);
    for (const x of [300, 338]) { ell(g, x, 263, 8, 8); stroke(g, '#4a3324', 2.6); path(g, [[x - 7, 263], [x + 7, 263]], '#4a3324', 1.2); }
    K.planks(g, 294, 248, 50, 13, '#8a6445', 10);
    for (const x of [297, 341]) path(g, [[x, 248], [x, 206]], '#5b3f2c', 2.6);
    path(g, [[293, 208], [345, 208]], '#5b3f2c', 3.4); path(g, [[295, 224], [343, 224]], '#5b3f2c', 2);
    for (let i = 0; i < 10; i++) {
      const x = 302 + (i % 5) * 8.6, y = i < 5 ? 209 : 225, sw = Math.sin(env.t * 2 + i) * 1.6 + bounce(k, 2) * 5;
      path(g, [[x, y], [x + sw * .5, y + 5]], '#d8cbb0', .7);
      ell(g, x + sw * .5, y + 8, 3.6, 3.4, ['#9fd0e8', '#f4a8c0', '#ffe39a', '#a8d8a0', '#d9b6ff'][i % 5]);
      rect(g, x - 1.5 + sw, y + 11, 3, 5, '#f6eed9');
    }
  } });
  P('t_dog', 'town', 354, 468, { r: 24, lift: 8, fx: 'bark', zh: '黄狗' });
  P('t_hens', 'town', 596, 500, { r: 34, lift: 8, fx: 'feathers', zh: '母鸡' });
  P('t_veg', 'town', 446, 508, { r: 46, lift: 8, fx: 'dust', zh: '菜畦' });
  P('t_mill', 'town', 697, 512, { r: 34, lift: 24, fx: 'splash', zh: '水车' });
  P('t_cart', 'town', 622, 446, { r: 30, lift: 18, fx: 'leaves', zh: '菜担车', draw(g, env, k) {
    shadow(g, 624, 448, 36, 8);
    path(g, [[650, 430], [668, 422]], '#5b3f2c', 3); path(g, [[596, 437], [590, 447]], '#5b3f2c', 3);
    poly(g, [[594, 424], [652, 424], [645, 440], [601, 440]], '#8a6445'); rect(g, 594, 424, 58, 3, '#b88a57');
    for (let i = 0; i < 17; i++) { const x = 601 + (i % 7) * 7.4 + (i > 6 ? 3 : 0) + (i > 12 ? 4 : 0), y = 422 - (i > 6 ? 6 : 0) - (i > 12 ? 5 : 0) - bounce(k + i * .03) * 5; ell(g, x, y, 4.4, 4, ['#9fc04a', '#e88a34', '#c84a4a', '#7aa84a'][i % 4]); ell(g, x - 1.4, y - 1.4, 1.3, 1, 'rgba(255,255,230,.7)'); }
    ell(g, 622, 441, 9, 9); stroke(g, '#4a3324', 3); for (let i = 0; i < 4; i++) { const a = i / 4 * Math.PI; path(g, [[622 - Math.cos(a) * 8, 441 - Math.sin(a) * 8], [622 + Math.cos(a) * 8, 441 + Math.sin(a) * 8]], '#4a3324', 1.1); }
    snow(g, env, 622, 408, 16);
  } });
  P('t_sign', 'town', 300, 354, { r: 22, lift: 24, fx: 'spark', zh: '路牌', draw(g, env, k) {
    shadow(g, 301, 356, 14, 4.5); path(g, [[300, 355], [300, 308]], '#5b3f2c', 4);
    [[312, 1, '茶'], [323, -1, '山']].forEach(([y, d, s], i) => {
      const w = Math.cos(k < 2 ? k * Math.PI * 3 : 0) * d;
      g.save(); g.translate(300, y); g.scale(w || .05, 1); poly(g, [[-4, -5], [20, -5], [26, 0], [20, 5], [-4, 5]], i ? '#9a764e' : '#b08a5e'); g.restore();
      text(g, s, 300 + w * 10, y + 3.4, 8, '#2f2016');
    });
    snow(g, env, 300, 306, 6);
  } });
  P('t_roofcat', 'town', 204, 318, { r: 18, lift: 6, fx: 'hearts', zh: '屋顶的猫', sort: 423, draw(g, env, k) {
    const up = k < 2.5 ? Math.sin(k / 2.5 * Math.PI) * 7 : 0;
    quad(g, [214, 317], [226, 314], [222, 304 - up + Math.sin(env.t * 2) * 3], '#2b2a30', 3.4);
    ell(g, 206, 316 - up * .5, 11, 6 + up * .4, '#2b2a30');
    const hx = 196, hy = 311 - up;
    ell(g, hx, hy, 6, 5.4, '#2b2a30'); for (const d of [-1, 1]) poly(g, [[hx + d * 5.6, hy - 1], [hx + d * 4.4, hy - 9], [hx + d, hy - 4.6]], '#2b2a30');
    const open = up || env.dark > .5 || Math.sin(env.t * .7) > .7;
    for (const d of [-2.4, 2.4]) open ? ell(g, hx + d, hy, 1.1, 1.4, '#ffd84a') : path(g, [[hx + d - 1.2, hy], [hx + d + 1.2, hy]], '#d8d3c4', .8);
  } });
  P('t_boat', 'town', 788, 340, { r: 30, lift: 4, fx: 'splash', zh: '乌篷船' });

  // ================================================================ back mountain
  P('m_rope', 'mountain', 420, 384, { r: 26, lift: 14, fx: 'rings', zh: '山门铃绳', draw(g, env, k) {
    const sw = Math.sin(env.t * 1.4) * 1 + bounce(k, 2) * 8;
    quad(g, [420, 370], [420 + sw * .4, 382], [420 + sw, 392], '#c24436', 3); ell(g, 420 + sw, 371, 6, 5.5, '#d7a84a'); rect(g, 417 + sw * .2, 374, 6, 1.6, '#6a4a20');
    for (const d of [-3, 0, 3]) path(g, [[420 + sw, 392], [420 + sw + d, 399]], '#c24436', 1.4);
  }, sort: 413 });
  P('m_fire', 'mountain', 316, 486, { r: 26, lift: 14, fx: 'embers', zh: '樵夫火堆' });
  P('m_deer', 'mountain', 236, 456, { r: 30, lift: 20, fx: 'hearts', zh: '梅花鹿' });
  P('m_rabbit', 'mountain', 120, 366, { r: 22, lift: 8, fx: 'dust', zh: '野兔', move(t) { const c = (t * .09) % 2; this.x = 70 + (c < 1 ? c : 2 - c) * 110; } });
  P('m_crystal', 'mountain', 334, 322, { r: 20, lift: 14, fx: 'spark', zh: '晶石', lamp: [334, 310, 30], draw(g, env, k) {
    K.rock(g, 334, 320, 17, 9, env.season, 1);
    for (const [dx, h, w, a] of [[-8, 18, 5, -.3], [1, 27, 6.5, .05], [10, 16, 5, .4]]) {
      g.save(); g.translate(334 + dx, 316); g.rotate(a);
      poly(g, [[-w, 0], [-w, -h + 6], [0, -h], [w, -h + 6], [w, 0]], '#8fd3e0'); poly(g, [[0, -h], [w, -h + 6], [w, 0], [1, 0]], '#5ba3bd'); path(g, [[-w + 2, -2], [-w + 2, -h + 7]], '#eafcff', 1.2);
      g.restore();
    }
    glow(g, 334, 302, 24, '150,230,250', (.16 + Math.sin(env.t * 2) * .08) + (k < 2 ? .6 * (1 - k / 2) : 0));
  } });
  P('m_scope', 'mountain', 696, 164, { r: 24, lift: 16, fx: 'spark', zh: '铜窥管' });
  P('m_monkey', 'mountain', 716, 392, { r: 24, lift: 14, fx: 'splash', zh: '泡汤的猴子' });
  P('m_egg', 'mountain', 812, 452, { r: 20, lift: 10, fx: 'steam', zh: '温泉蛋篮', draw(g, env, k) {
    const up = k < 3 ? Math.sin(Math.min(1, k / 3) * Math.PI) * 12 : 0;
    shadow(g, 813, 454, 16, 5);
    path(g, [[796, 454], [801, 418], [818, 424 - up * .3]], '#76553c', 3);
    path(g, [[818, 424 - up * .3], [814, 438 - up]], '#d8cbb0', 1);
    for (const [dx, dy] of [[-4, 0], [4, 0], [0, -3]]) ell(g, 814 + dx, 442 + dy - up, 4, 5, '#f1dfc0');
    g.beginPath(); g.ellipse(814, 444 - up, 11, 9, 0, 0, Math.PI); g.closePath(); fill(g, '#a8824f');
    for (const d of [-5, 0, 5]) path(g, [[814 + d, 444 - up], [814 + d * .7, 452 - up]], '#6a4a30', .9);
    path(g, [[803, 444 - up], [825, 444 - up]], '#6a4a30', 1.8);
    K.smoke(g, 814, 438 - up, env.t + 2, .5, '240,248,250');
  } });
  P('m_jizo', 'mountain', 796, 508, { r: 36, lift: 16, fx: 'hearts', zh: '地藏石像' });
  P('m_shroom', 'mountain', 250, 516, { r: 20, lift: 8, fx: 'spores', zh: '山菌', draw(g, env, k) {
    shadow(g, 252, 518, 22, 6);
    path(g, [[232, 516], [272, 510]], '#5b3f2c', 7); ell(g, 272, 510, 3, 3.6, '#c9a474');
    [[244, 514, 1], [256, 517, 1.3], [265, 513, .75]].forEach(([x, y, s], i) => {
      const h = s * (1 + bounce(k + i * .08) * .3);
      rect(g, x - 2 * s, y - 7 * h, 4 * s, 8 * h, '#efe0c0');
      g.beginPath(); g.ellipse(x, y - 7 * h, 7 * s, 5.5 * s, 0, Math.PI, TAU); g.closePath(); fill(g, '#8a5a34');
      ell(g, x - 2 * s, y - 9.5 * h, 2 * s, 1.2 * s, 'rgba(255,230,200,.45)'); snow(g, env, x, y - 11 * h, 5 * s, 1.8);
    });
  } });
  P('m_fisher', 'mountain', 622, 522, { r: 26, lift: 18, fx: 'splash', zh: '溪边钓翁', draw(g, env, k) {
    const yank = k < 1.4 ? Math.sin(k / 1.4 * Math.PI) : 0, bob = Math.sin(env.t * 2.2) * 1.2;
    K.rock(g, 626, 522, 17, 9, env.season);
    poly(g, [[614, 518], [618, 498], [632, 498], [638, 518]], '#6a6f4a'); ell(g, 624, 493, 6.6, 6.4, '#eecaa4');
    quad(g, [620, 496], [622, 504], [626, 497], '#e8e8e2', 2.6);
    poly(g, [[610, 491], [624, 480], [638, 491]], '#c9a558'); path(g, [[610, 491], [638, 491]], '#8d6c33', 1.4);
    const tip = [582 + yank * 14, 484 - yank * 20];
    quad(g, [618, 506], [602, 488 - yank * 8], tip, '#c9b48a', 2);
    const end = [574 + yank * 26, 526 + bob - yank * 56];
    path(g, [tip, end], 'rgba(235,245,250,.75)', .8);
    if (yank) ell(g, end[0], end[1] + 3, 5, 4, '#9ea497'); else { ell(g, end[0], end[1], 2.4, 2, '#d0503c'); K.ripples(g, end[0], end[1] + 2, env.t, 9, .7); }
  } });
  P('m_owl', 'mountain', 122, 424, { r: 20, lift: 28, fx: 'notes', zh: '猫头鹰', sort: 425, draw(g, env, k) {
    shadow(g, 123, 426, 13, 4); rect(g, 117, 398, 11, 28, '#5b3f2c'); rect(g, 117, 398, 3, 28, '#7a5638'); ell(g, 122.5, 398, 6.4, 3, '#c9a474');
    const tilt = k < 2.5 ? Math.sin(k * 5) * .35 : 0;
    ell(g, 122, 387, 9, 11, '#8a6a48'); ell(g, 122, 390, 6, 7, '#d8c09a');
    g.save(); g.translate(122, 376); g.rotate(tilt);
    ell(g, 0, 0, 9.5, 8, '#8a6a48'); for (const d of [-1, 1]) { poly(g, [[d * 9, -2], [d * 8, -11], [d * 3, -6]], '#6e5036'); ell(g, d * 3.8, 0, 3.6, 3.6, '#f4ead0'); ell(g, d * 3.8, 0, env.dark > .5 || k < 3 ? 2 : 1.1, env.dark > .5 || k < 3 ? 2 : .6, '#2a1c14'); }
    poly(g, [[-1.6, 2.4], [1.6, 2.4], [0, 5.6]], '#eea13a'); g.restore();
    snow(g, env, 122, 366, 7);
  } });
  P('m_cairn', 'mountain', 362, 540, { r: 22, lift: 18, fx: 'dust', zh: '石塔', draw(g, env, k) {
    const n = 4 + ((state?.props?.count?.m_cairn || 0) % 4);
    shadow(g, 364, 542, 20, 6);
    for (let i = 0, y = 537; i < n; i++) { const rx = 14 - i * 1.6, x = 362 + (noise(i + 2) - .5) * 4 + bounce(k + i * .05) * 3; ell(g, x, y, rx, 5 - i * .25, i % 2 ? '#8d9085' : '#a2a598'); ell(g, x - rx * .25, y - 1.6, rx * .45, 1.4, 'rgba(255,255,240,.3)'); y -= 8 - i * .4; }
    snow(g, env, 362, 540 - n * 7.6, 6);
  } });
  P('m_falls', 'mountain', 432, 214, { r: 34, lift: 34, fx: 'rainbow', zh: '飞瀑' });

  // ================================================================ state
  const fired = {}, caption = {}; // id -> seconds timestamp of the last poke
  let seen = null, now = 0, hoverId = null;
  const since = id => (id in fired ? now - fired[id] : Infinity);
  const counts = () => state?.props?.count || {};

  function sync(env) { // pokes made from other clients animate too
    now = env.t;
    const c = counts();
    if (seen) for (const id in c) if (c[id] > (seen[id] || 0)) fired[id] = now;
    seen = { ...(seen || {}), ...c };
    for (const p of BY_MAP[window.curMap] || []) p.move?.(env.t);
    const at = window.mochiPos?.();
    if (at && window.onThisMap(state.cat_zone)) { mochi.x = at.x; mochi.y = at.y; } else { mochi.x = mochi.y = -99; }
  }
  const list = () => [...(BY_MAP[window.curMap] || []), ...(window.curMap === 'garden' ? [] : [mochi])];

  function entries(env) {
    sync(env);
    return list().filter(p => p.draw).map(p => [p.sort, () => {
      const odd = (counts()[p.id] || 0) % 2 === 1;
      p.draw(env.ctx, env, since(p.id), p.lamp ? (env.dark > .4) !== odd : odd);
    }]);
  }

  function glows(env) {
    if (env.dark < .25) return;
    const g = env.ctx;
    g.save(); g.globalCompositeOperation = 'lighter';
    for (const p of list()) {
      if (!p.lamp || (counts()[p.id] || 0) % 2 === 1) continue;
      const [x, y, r] = p.lamp;
      glow(g, x, y, r, p.id === 'm_crystal' ? '110,200,255' : '255,170,70', .5 * env.dark);
    }
    g.restore();
  }

  // ---------------------------------------------------------------- reactions
  function burst(g, p, k) {
    const x = p.x, y = p.y - p.lift, fade = Math.max(0, 1 - k / 2.2);
    if (!fade) return;
    g.save(); g.globalAlpha = fade;
    if (p.fx === 'rings') for (let i = 0; i < 3; i++) { const q = k * 1.1 - i * .25; if (q > 0) { ell(g, x, y, q * 46, q * 30); stroke(g, '#ffe7a8', 2); } }
    else if (p.fx === 'rainbow') ['#ff8a80', '#ffd27a', '#fff59d', '#a5d6a7', '#90caf9', '#b39ddb'].forEach((c, i) => { g.beginPath(); g.arc(x, p.y, 64 - i * 4, Math.PI, TAU); stroke(g, c, 3.6); });
    else for (let i = 0; i < 12; i++) {
      const a = noise(i + p.x) * TAU, v = 18 + noise(i + 5) * 34;
      let px = x + Math.cos(a) * v * Math.min(1, k * 1.4), py = y + Math.sin(a) * v * .5 * Math.min(1, k * 1.4);
      if (['splash', 'crumbs', 'embers', 'dust'].includes(p.fx)) py += -40 * k + 46 * k * k;
      else if (['leaves', 'needles', 'feathers'].includes(p.fx)) { py += 30 * k; px += Math.sin(k * 6 + i) * 6; }
      else py -= (20 + noise(i + 9) * 24) * k;
      if (p.fx === 'hearts' && i < 6) text(g, '♥', px, py, 13, '#ff7a8a');
      else if (p.fx === 'notes' && i < 6) text(g, i % 2 ? '♪' : '♫', px, py, 15, '#ffe27a');
      else if (p.fx === 'letters' && i < 4) { rect(g, px - 5, py - 3.5, 10, 7, '#f6eed9'); path(g, [[px - 5, py - 3.5], [px, py], [px + 5, py - 3.5]], '#b9493a', .8); }
      else if (p.fx === 'bark') { if (i < 3) text(g, '汪!', x + (i - 1) * 24, y - 14 - k * 20 - (i % 2) * 8, 13, '#fff6d8'); }
      else if (p.fx === 'spark') text(g, '✦', px, py, 8 + noise(i) * 8, '#fff1a8');
      else if (p.fx === 'splash') ell(g, px, py, 1.8, 2.6, '#d8f4ff');
      else if (p.fx === 'leaves') ell(g, px, py, 4, 2, ['#e07b2f', '#8fbf62', '#d6ad45'][i % 3], a + k * 4);
      else if (p.fx === 'needles') path(g, [[px, py], [px + Math.cos(a + k * 5) * 6, py + Math.sin(a + k * 5) * 6]], '#9fc58a', 1.2);
      else if (p.fx === 'feathers') ell(g, px, py, 4, 1.6, '#fff6e8', a + Math.sin(k * 7));
      else if (p.fx === 'embers') ell(g, px, py, 1.6, 1.6, i % 2 ? '#ffb13b' : '#ff6a2a');
      else if (p.fx === 'crumbs') ell(g, px, py, 1.5, 1.3, '#c99a5a');
      else if (p.fx === 'dust') ell(g, px, py, 2.4 + k * 3, 2 + k * 2, 'rgba(190,165,120,.6)');
      else if (p.fx === 'spores') ell(g, px, py, 1.6, 1.6, '#f4ffd0');
      else if (p.fx === 'steam' || p.fx === 'smoke') glow(g, px, py, 6 + k * 10, '245,248,250', .5);
    }
    g.restore();
  }

  function overlay(env, small) {
    const g = env.ctx, s = small ? 1.6 : 1, c = counts(), mine = list().filter(p => p.x > 0);
    g.textAlign = 'center';
    mine.forEach((p, i) => {
      const k = since(p.id);
      burst(g, p, k);
      if (!c[p.id] && p.id !== 'mochi' && (env.t * .32 + i * .37) % 3 < .3) { // a glint on things not yet found
        const a = Math.sin(((env.t * .32 + i * .37) % 3) / .3 * Math.PI);
        text(g, '✦', p.x + p.r * .5, p.y - p.lift - p.r * .6, 7 + a * 6, `rgba(255,244,170,${a})`);
      }
    });
    for (const p of mine) {
      const k = since(p.id), said = caption[p.id];
      if (said && k < 3.6) {
        g.font = `${11 * s}px ${K.SERIF}`;
        const w = g.measureText(said).width + 16, x = Math.max(w / 2 + 4, Math.min(W - w / 2 - 4, p.x)), y = Math.max(20, p.y - p.lift - p.r - 12 - Math.min(1, k * 3) * 6);
        g.globalAlpha = Math.min(1, (3.6 - k) * 2);
        rr(g, x - w / 2, y - 12 * s, w, 19 * s, 6, 'rgba(36,30,22,.86)'); g.fillStyle = '#ffefc2'; g.textAlign = 'center'; g.fillText(said, x, y + 1 * s);
        g.globalAlpha = 1;
      }
    }
    const h = hoverId && ALL[hoverId];
    if (h && since(h.id) > 3.6) {
      g.save(); g.setLineDash([5, 4]); g.lineDashOffset = -env.t * 14; ell(g, h.x, h.y, h.r, h.r * .36); stroke(g, '#ffe9a0', 2); g.restore();
      const s2 = `${h.zh} · 点一下`; g.font = `${11 * s}px ${K.SERIF}`;
      const w = g.measureText(s2).width + 16, x = Math.max(w / 2 + 4, Math.min(W - w / 2 - 4, h.x)), y = Math.max(18, h.y - h.lift - h.r - 6);
      rr(g, x - w / 2, y - 12 * s, w, 18 * s, 9, 'rgba(253,248,234,.96)'); g.fillStyle = '#3a2c1c'; g.fillText(s2, x, y + 1 * s);
    }
    const here = BY_MAP[window.curMap].filter(p => p.id !== 'mochi'), found = here.filter(p => c[p.id]).length;
    const label = `✦ 探索 ${found}/${here.length}${found === here.length ? ' 全部发现' : ''}`;
    g.font = `${11 * s}px ${K.SERIF}`;
    const w = g.measureText(label).width + 18;
    rr(g, W - w - 8, H - 17 * s - 8, w, 17 * s, 8, 'rgba(24,20,16,.62)');
    g.textAlign = 'center'; g.fillStyle = found === here.length ? '#ffe27a' : '#f1e8d2'; g.fillText(label, W - 8 - w / 2, H - 8 - 5 * s);
  }

  // ---------------------------------------------------------------- pointer
  function hit(x, y, small) {
    let best = null, bestD = 1;
    for (const p of list()) {
      const r = p.r * (small ? 1.4 : 1), d = Math.hypot(x - p.x, y - (p.y - p.lift)) / r;
      if (d < bestD) { best = p; bestD = d; }
    }
    return best;
  }
  async function poke(p) {
    fired[p.id] = now;
    seen = seen || {};
    seen[p.id] = (counts()[p.id] || 0) + 1; // our own echo must not restart the animation
    delete caption[p.id];
    try {
      const res = await fetch('/api/gardener/interact', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ prop: p.id }) });
      if (!res.ok) throw new Error(res.status);
      const d = await res.json(), en = state?.lang === 'en';
      for (const k in caption) delete caption[k]; // one caption at a time
      caption[p.id] = en ? d.line_en : d.line_zh;
      if (d.item) window.toast?.(`🎁 掉下了一件东西：${d.item}`);
      window.poll?.();
    } catch (e) { window.toast?.('没有反应：' + e.message); }
  }

  window.ZenProps = { entries, glows, overlay, hit, poke, since, hover: id => { hoverId = id; }, all: ALL };
})();
