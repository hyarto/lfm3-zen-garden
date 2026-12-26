/* Art and layout for the maps outside the garden (foothill town, back mountain). Loaded before scene.js.
   Each map: hub, at (zone anchors), labels, lights, footprints, background(g, env), scene(env) -> [[sortY, draw]]. */
(() => {
  const TAU = Math.PI * 2;
  const SERIF = '"Songti SC","Noto Serif SC","STSong","Noto Serif CJK SC",serif';
  const fill = (g, c) => { g.fillStyle = c; g.fill(); };
  const ell = (g, x, y, rx, ry, c, rot = 0) => { g.beginPath(); g.ellipse(x, y, rx, ry, rot, 0, TAU); fill(g, c); };
  const poly = (g, pts, c) => { g.beginPath(); pts.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.closePath(); fill(g, c); };
  const rect = (g, x, y, w, h, c) => { g.fillStyle = c; g.fillRect(x, y, w, h); };
  const path = (g, pts, c, w) => { g.beginPath(); pts.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.strokeStyle = c; g.lineWidth = w; g.stroke(); };
  const noise = i => { const v = Math.sin(i * 127.1) * 43758.5453; return v - Math.floor(v); };

  function sky(g, env, ridges) {
    const gr = g.createLinearGradient(0, 0, 0, 120);
    gr.addColorStop(0, env.top); gr.addColorStop(1, env.low); g.fillStyle = gr; g.fillRect(0, 0, 880, 120);
    for (const [base, amp, col, seed] of ridges) {
      g.beginPath(); g.moveTo(0, 110);
      for (let x = 0; x <= 890; x += 20) g.lineTo(x, base - Math.abs(Math.sin(x * .009 + seed) + Math.sin(x * .023 + seed * 3) * .5) * amp);
      g.lineTo(880, 110); g.closePath(); fill(g, col);
    }
  }
  function speckle(g, n, light, dark) {
    for (let i = 0; i < n; i++) ell(g, noise(i) * 880, 95 + noise(i + 999) * 445, .6 + noise(i + 7) * 1.6, .5 + noise(i + 3), noise(i + 5) > .5 ? light : dark);
  }
  function road(g, from, to, col) {
    g.lineCap = 'round';
    path(g, [from, [(from[0] + to[0]) / 2 + 18, (from[1] + to[1]) / 2], to], col, 26);
    g.lineCap = 'butt';
  }
  // crates pile up beside a workplace when its people don't turn up
  function crates(g, x, y, n) {
    for (let i = 0; i < n; i++) {
      const cx = x + (i % 2) * 17, cy = y - Math.floor(i / 2) * 13;
      rect(g, cx, cy, 15, 12, '#a0754a'); path(g, [[cx, cy], [cx + 15, cy + 12]], '#6a4a30', 1.4); path(g, [[cx + 15, cy], [cx, cy + 12]], '#6a4a30', 1.4);
    }
  }
  function pine(g, x, y, s, winter) {
    ell(g, x, y + 4, s * .7, s * .16, 'rgba(0,0,0,.28)');
    rect(g, x - s * .07, y - s * .4, s * .14, s * .45, '#4a3628');
    for (let i = 0; i < 3; i++) {
      const top = y - s * (.75 + i * .38), w = s * (.62 - i * .13);
      poly(g, [[x - w, top + s * .5], [x, top], [x + w, top + s * .5]], ['#2f5a45', '#38694e', '#437657'][i]);
      if (winter) poly(g, [[x - w * .4, top + s * .2], [x, top], [x + w * .4, top + s * .2]], '#eef2f4');
    }
  }

  function shop(g, env, x, y, roofCol, curtain, sign) { // (x, y) = middle of the doorstep
    ell(g, x, y + 3, 80, 11, 'rgba(0,0,0,.3)');
    rect(g, x - 62, y - 70, 124, 70, '#8a6a4c');
    for (let k = -56; k < 62; k += 15) path(g, [[x + k, y - 68], [x + k, y]], 'rgba(40,22,12,.28)', 1);
    rect(g, x - 34, y - 48, 68, 48, env.dark > .4 ? '#ffce73' : '#35271d');
    for (let i = 0; i < 4; i++) rect(g, x - 34 + i * 17.3, y - 48, 15.6, 20 + Math.sin(env.t * 1.6 + i + x) * 1.6, curtain);
    g.font = `bold 15px ${SERIF}`; g.textAlign = 'center'; g.fillStyle = '#f6eed9'; g.fillText(sign, x - 0.5, y - 32);
    poly(g, [[x - 82, y - 66], [x - 42, y - 98], [x + 42, y - 98], [x + 82, y - 66]], roofCol);
    for (let k = -64; k <= 64; k += 12) path(g, [[x + k * .66, y - 97], [x + k * 1.2, y - 67]], 'rgba(0,0,0,.25)', 2);
    rect(g, x - 44, y - 103, 88, 7, '#232a2e');
    if (env.winter) rect(g, x - 42, y - 98, 84, 8, 'rgba(240,245,248,.85)');
  }

  const TOWN = {
    hub: { x: 440, y: 350 },
    at: { town_square: [440, 320], tea_shop: [190, 190], fish_shop: [440, 145], print_shop: [690, 195], workshop: [230, 420] },
    labels: { town_square: [440, 408], tea_shop: [190, 272], fish_shop: [440, 228], print_shop: [690, 277], workshop: [230, 504] },
    lights: [[190, 190, 70], [440, 145, 70], [690, 195, 70], [230, 420, 70], [548, 330, 60], [332, 330, 60]],
    footprints: [[190, 193, 130, 90], [440, 148, 130, 90], [690, 198, 130, 90], [230, 423, 130, 90]],
    background(g, env) {
      sky(g, env, [[82, 22, 'rgba(62,76,96,.5)', 2], [96, 14, 'rgba(40,54,62,.75)', 5]]);
      rect(g, 0, 94, 880, 446, env.winter ? '#a9b0b2' : '#8b7d66');
      for (const p of [[190, 215], [440, 170], [690, 220], [230, 445]]) road(g, [440, 350], p, '#b3a48a');
      road(g, [440, 350], [900, 470], '#b3a48a');
      ell(g, 440, 345, 150, 82, '#b9aa90');
      for (let i = 0; i < 210; i++) {
        const a = noise(i) * TAU, r = Math.sqrt(noise(i + 50));
        ell(g, 440 + Math.cos(a) * r * 142, 345 + Math.sin(a) * r * 76, 7, 4, i % 2 ? '#a2947c' : '#c7b99e');
      }
      speckle(g, 800, 'rgba(255,245,220,.14)', 'rgba(30,20,10,.16)');
      // canal with a plank bridge on the way out of town
      path(g, [[880, 300], [760, 350], [700, 440], [640, 560]], '#3f6f78', 34);
      path(g, [[880, 300], [760, 350], [700, 440], [640, 560]], 'rgba(200,240,245,.18)', 8);
      g.save(); g.translate(724, 399); g.rotate(.45);
      rect(g, -36, -16, 72, 32, '#80603f'); for (let k = -30; k < 36; k += 11) path(g, [[k, -16], [k, 16]], '#57402d', 1.5);
      g.restore();
    },
    scene(env) {
      const g = env.ctx, t = env.t, lit = env.dark > .4;
      const backlog = z => env.zoneState(z).backlog || 0;
      const shopAt = (z, x, y, roof, curtain, sign) => [y, () => { shop(g, env, x, y, roof, curtain, sign); crates(g, x + 68, y - 12, backlog(z)); }];
      const lantern = (x, y) => [y + 30, () => {
        path(g, [[x, y + 30], [x, y - 14]], '#4f3826', 4);
        ell(g, x, y - 16 + Math.sin(t * 1.7 + x) * .8, 9, 12, lit ? '#ffb347' : '#c2573f');
        rect(g, x - 5, y - 30, 10, 3, '#2b2320'); rect(g, x - 5, y - 5, 10, 3, '#2b2320');
      }];
      return [
        shopAt('tea_shop', 190, 190, '#3f5b55', '#37607d', '茶'),
        shopAt('fish_shop', 440, 145, '#4b4a52', '#2f6a78', '魚'),
        shopAt('print_shop', 690, 195, '#554b44', '#4a3f6b', '書'),
        shopAt('workshop', 230, 420, '#5d4a39', '#8a5a34', '木'),
        [305, () => { // the well
          ell(g, 440, 308, 34, 9, 'rgba(0,0,0,.3)'); rect(g, 414, 282, 52, 24, '#8b8d83'); ell(g, 440, 282, 26, 9, '#a3a498'); ell(g, 440, 282, 18, 5, '#1d3a44');
          path(g, [[416, 282], [416, 248]], '#5b3f2c', 4); path(g, [[464, 282], [464, 248]], '#5b3f2c', 4);
          poly(g, [[404, 252], [440, 232], [476, 252]], '#6c4a38'); path(g, [[440, 252], [440, 270 + Math.sin(t) * 3]], '#d8cbb0', 1);
        }],
        [350, () => { // candy stall
          ell(g, 548, 352, 36, 8, 'rgba(0,0,0,.3)'); rect(g, 520, 328, 56, 20, '#80603f');
          for (let i = 0; i < 5; i++) ell(g, 528 + i * 10, 327, 4.5, 3.5, i % 2 ? '#f3d9a0' : '#d98a6a');
          path(g, [[522, 348], [522, 298]], '#5b3f2c', 3); path(g, [[574, 348], [574, 298]], '#5b3f2c', 3);
          for (let i = 0; i < 6; i++) poly(g, [[514 + i * 11.4, 292], [525.4 + i * 11.4, 292], [521 + i * 11.4, 310], [514 + i * 11.4, 306]], i % 2 ? '#f1e6c8' : '#b9493a');
        }],
        lantern(332, 326), lantern(618, 270), lantern(92, 300),
        [455, () => { for (let i = 0; i < 4; i++) path(g, [[330, 434 + i * 7], [396, 428 + i * 7]], i % 2 ? '#b98a55' : '#a0754a', 6); }],
        [250, () => { for (const [x, c] of [[372, '#6a8fa0'], [512, '#8a6445']]) { ell(g, x, 218, 14, 8, c); rect(g, x - 14, 218, 28, 20, c); ell(g, x, 238, 14, 7, c); ell(g, x, 218, 11, 5, '#2c5866'); } }],
      ];
    },
  };

  const MOUNTAIN = {
    hub: { x: 430, y: 330 },
    at: { mountain_gate: [420, 410], stone_yard: [200, 270], observatory: [640, 170], hot_spring: [690, 390] },
    labels: { mountain_gate: [420, 506], stone_yard: [200, 352], observatory: [640, 258], hot_spring: [690, 482] },
    lights: [[378, 420, 55], [462, 420, 55], [640, 170, 55], [200, 270, 50]],
    footprints: [[420, 405, 90, 90], [700, 165, 40, 60]],
    background(g, env) {
      sky(g, env, []);
      poly(g, [[-40, 150], [150, 8], [330, 150]], '#4d5b6e'); poly(g, [[150, 8], [112, 38], [150, 32], [186, 40]], '#e9eef1');
      poly(g, [[250, 150], [470, 26], [700, 150]], '#5b6879'); poly(g, [[470, 26], [432, 48], [470, 44], [510, 49]], '#e9eef1');
      poly(g, [[560, 160], [790, 14], [960, 160]], '#47546a'); poly(g, [[790, 14], [750, 40], [790, 36], [828, 40]], '#e9eef1');
      rect(g, 0, 118, 880, 422, env.winter ? '#97a29c' : '#566a48');
      for (let i = 0; i < 34; i++) ell(g, noise(i + 11) * 880, 124 + noise(i + 21) * 400, 46 + noise(i) * 44, 18 + noise(i + 2) * 18, env.winter ? 'rgba(236,241,244,.35)' : 'rgba(40,66,44,.28)');
      road(g, [420, 560], [420, 380], '#9b8a6c');
      for (const p of [[200, 300], [620, 210], [670, 420]]) road(g, [420, 380], p, '#9b8a6c');
      speckle(g, 900, 'rgba(230,240,200,.12)', 'rgba(10,20,12,.2)');
      for (const [x, y, s] of [[40, 190, 52], [96, 165, 40], [320, 175, 44], [368, 156, 34], [840, 250, 54], [800, 205, 38], [52, 470, 60], [130, 512, 46], [262, 440, 50], [848, 500, 52], [545, 520, 44], [330, 270, 36]]) pine(g, x, y, s, env.winter);
    },
    scene(env) {
      const g = env.ctx, t = env.t;
      const backlog = z => env.zoneState(z).backlog || 0;
      return [
        [262, () => { // quarry blocks
          poly(g, [[104, 262], [130, 190], [182, 172], [228, 196], [296, 188], [310, 262]], '#6f756f');
          poly(g, [[130, 190], [182, 172], [228, 196], [180, 214]], '#8a908a');
          for (const [x, y, w] of [[130, 238, 34], [170, 248, 28], [252, 236, 40], [148, 220, 24]]) { rect(g, x, y, w, 20, '#9ca29b'); rect(g, x, y, w, 5, '#bcc1ba'); }
          crates(g, 288, 250, backlog('stone_yard'));
        }],
        [190, () => { // observatory terrace
          ell(g, 640, 194, 86, 22, 'rgba(0,0,0,.3)'); ell(g, 640, 184, 80, 22, '#7d8178'); ell(g, 640, 178, 80, 22, '#a3a498');
          g.save(); g.translate(682, 150); g.rotate(-.6 + Math.sin(t * .2) * .12);
          rect(g, -6, -5, 44, 10, '#b8914c'); rect(g, 34, -7, 8, 14, '#d7a84a'); g.restore();
          path(g, [[668, 178], [682, 150], [696, 178]], '#4f3826', 4);
          path(g, [[590, 176], [590, 120]], '#4f3826', 3); poly(g, [[590, 122], [622 + Math.sin(t * 2) * 3, 130], [590, 142]], '#26345e');
          if (env.dark > .4) for (let i = 0; i < 6; i++) ell(g, 596 + i * 17, 98 + Math.sin(i * 2) * 14, 1.8, 1.8, '#ffe69a');
          crates(g, 558, 176, backlog('observatory'));
        }],
        [372, () => { // hot spring
          ell(g, 700, 392, 84, 38, '#73776c'); ell(g, 700, 392, 70, 30, '#4f93a0'); ell(g, 690, 386, 44, 14, 'rgba(220,250,250,.25)');
          for (let i = 0; i < 16; i++) { const a = i / 16 * TAU; ell(g, 700 + Math.cos(a) * 76, 392 + Math.sin(a) * 34, 11, 7, i % 2 ? '#8a8d80' : '#686c62'); }
          for (let i = 0; i < 7; i++) { const k = (t * .28 + i / 7) % 1; ell(g, 660 + i * 13 + Math.sin(k * 6 + i) * 6, 390 - k * 52, 4 + k * 9, 5 + k * 10, `rgba(245,250,250,${.28 * (1 - k)})`); }
        }],
        [412, () => { // the old gate
          ell(g, 420, 414, 66, 9, 'rgba(0,0,0,.3)');
          rect(g, 374, 340, 9, 72, '#8e3327'); rect(g, 457, 340, 9, 72, '#8e3327');
          rect(g, 362, 352, 116, 8, '#7c2d22'); poly(g, [[350, 332], [490, 332], [478, 344], [362, 344]], '#b9493a'); rect(g, 352, 326, 136, 7, '#2a3136');
        }],
      ];
    },
  };

  window.ZEN_MAPS = { town: TOWN, mountain: MOUNTAIN };
})();
