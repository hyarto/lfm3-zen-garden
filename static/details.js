/* Ambient life and small things that make the town and the mountain feel lived in (not clickable; see props.js
   for the things that are). Wraps the two maps' background / scene / animate hooks. */
(() => {
  const K = window.ZK;
  const { W, TAU, noise, fill, stroke, ell, poly, path, rect, rr, quad, glow, shadow, text, spline, along } = K;
  const snow = (g, env, x, y, rx) => { if (env.winter) ell(g, x, y, rx, 2.2, '#eef3f5'); };

  // ---------------------------------------------------------------- passers-by
  const ROBES = ['#8a7a68', '#5f6f7a', '#7a5f68', '#6d7452', '#94704e'];
  function walker(env, line, speed, offset, i) {
    const k = (env.t * speed + offset) % 2, back = k > 1, [x, y] = along(line, back ? 2 - k : k);
    return [y + 8, () => {
      const g = env.ctx, step = Math.sin(env.t * 9 + i), by = y - Math.abs(step) * 1.4;
      shadow(g, x, y + 8, 9, 3);
      for (const d of [-1, 1]) path(g, [[x + d * 2.4, by + 2], [x + d * 2.4 + step * d * 2.6, y + 8]], '#3a2c22', 2.2);
      poly(g, [[x - 7, by + 4], [x - 4, by - 9], [x + 4, by - 9], [x + 7, by + 4]], ROBES[i % ROBES.length]);
      path(g, [[x - 5, by - 2], [x + 5, by - 2]], 'rgba(40,25,15,.5)', 1.8);
      ell(g, x, by - 13.5, 5, 5, '#eecaa4');
      if (env.wet) { path(g, [[x, by - 6], [x, by - 24]], '#6a4a30', 1.2); g.beginPath(); g.moveTo(x - 13, by - 20); g.quadraticCurveTo(x, by - 35, x + 13, by - 20); g.closePath(); fill(g, ['#c9a96a', '#7c96a8', '#b9685a'][i % 3]); }
      else if (i % 2) poly(g, [[x - 9, by - 15], [x, by - 23], [x + 9, by - 15]], '#c9a558');
      else { g.beginPath(); g.arc(x, by - 15, 5.4, Math.PI, TAU); fill(g, '#2b2320'); ell(g, x, by - 21, 2.6, 2.4, '#2b2320'); }
      if (i % 3 === 0) { rr(g, x + 5, by - 6, 8, 9, 3, '#a8824f'); path(g, [[x + 5, by - 6], [x + 9, by - 10], [x + 13, by - 6]], '#6a4a30', .9); }
      if (env.dark > .4) { const lx = x - 10, ly = by; path(g, [[x - 5, by - 5], [lx, ly - 5]], '#4a3628', 1); glow(g, lx, ly, 17, '255,180,80', .6 * env.dark); ell(g, lx, ly, 3, 4, '#ffc266'); }
    }];
  }

  function drift(env, list, cols) { // fallen petals / leaves lying about
    const g = env.ctx || env;
    for (const [x, y, n] of list) for (let i = 0; i < n; i++) ell(g, x + (noise(x + i) - .5) * 46, y + (noise(y + i) - .5) * 16, 2.6, 1.4, cols[i % cols.length], noise(i + x) * 3);
  }
  const FALLEN = [['#f4b7c6', '#f9d0da'], ['#8fbf62', '#a5cc70'], ['#d9642a', '#e9a53a', '#a93a2a'], ['#f4f8fb', '#dfe8ee']];

  // ---------------------------------------------------------------- foothill town
  const town = window.ZEN_MAPS.town;
  const LANES = [[[190, 214], [224, 250], [318, 300], [412, 344]], [[478, 340], [562, 302], [646, 248], [688, 216]], [[910, 470], [760, 428], [620, 404], [520, 372]]].map(p => spline(p));
  function townGround(g, env) {
    for (const [cx, cy, w] of [[190, 198, 130], [440, 154, 140], [690, 204, 140], [230, 428, 130]]) // flagstone forecourts
      for (let r = 0; r < 2; r++) for (let x = -w / 2; x < w / 2; x += 17) rr(g, cx + x + r * 8, cy + r * 8, 15.5, 7, 2, env.winter ? '#c4c8c6' : ['#aa9c80', '#b9ab8e', '#9e9076'][(noise(x + r + cx) * 3) | 0]);
    for (const [x, y] of [[112, 196], [268, 196], [366, 150], [514, 150], [612, 200], [770, 200], [156, 426], [306, 426]]) { // potted plants by the doors
      shadow(g, x, y + 8, 10, 3); poly(g, [[x - 7, y], [x + 7, y], [x + 5, y + 9], [x - 5, y + 9]], '#8c5236'); rect(g, x - 8, y - 1, 16, 3, '#a86a48');
      for (let i = 0; i < 9; i++) ell(g, x + (noise(i + x) - .5) * 13, y - 4 - noise(i + y) * 9, 3.6, 2.6, env.winter ? '#9fb0a8' : ['#4f8044', '#679a50', '#85b562'][i % 3]);
      if (!env.winter) for (let i = 0; i < 3; i++) ell(g, x + (i - 1) * 4.4, y - 8 - (i % 2) * 4, 2, 2, ['#f2607a', '#ffd86b', '#ffffff'][(x + i) % 3]);
    }
    for (const [x, y] of [[282, 150], [760, 152], [140, 396]]) for (let s = 0; s < 3; s++) { // strings of drying chillies and corn
      path(g, [[x + s * 7, y], [x + s * 7, y + 26]], '#6a4a30', .9);
      for (let i = 0; i < 6; i++) ell(g, x + s * 7 + (i % 2 ? 2 : -2), y + 4 + i * 4, 1.7, 3, s === 1 ? '#e8b53a' : '#c2392c', i % 2 ? -.5 : .5);
    }
    drift(g, [[60, 196, 18], [104, 392, 18], [334, 196, 10], [590, 176, 12], [820, 200, 14], [330, 450, 10], [600, 240, 8]], FALLEN[env.season]);
  }
  const townBg = town.background;
  town.background = (g, env) => { townBg(g, env); townGround(g, env); };
  const townAnim = town.animate;
  town.animate = env => {
    townAnim(env);
    const g = env.ctx, canal = [[862, 303], [818, 322], [742, 382], [690, 462], [672, 516]];
    canal.forEach(([x, y], i) => { // lily pads riding the current
      const bx = x + Math.sin(env.t * .6 + i) * 2, by = y + Math.cos(env.t * .8 + i) * 1.4;
      if (env.winter) return;
      g.beginPath(); g.moveTo(bx, by); g.ellipse(bx, by, 7.5, 3.8, 0, .5, TAU - .1); g.closePath(); fill(g, '#4f8a52');
      if (i % 2 === 0 && env.season < 2) { for (let p = -2; p <= 2; p++) ell(g, bx + p * 1.8, by - 3 + Math.abs(p) * .6, 1.5, 3.4, '#f4b7c6', p * .35); ell(g, bx, by - 2, 1.4, 1.1, '#f9d56a'); }
    });
  };
  const townScene = town.scene;
  town.scene = env => [...townScene(env), ...LANES.map((l, i) => walker(env, l, env.wet ? .05 : .033 + i * .006, i * .71, i + (env.season % 2)))];
  const townGlow = town.glow;
  town.glow = env => { townGlow(env); fireflies(env, [[760, 360], [704, 446], [832, 310], [120, 470], [330, 520], [56, 300]]); };

  function fireflies(env, spots) {
    if (env.dark < .5 || env.wet || env.season > 2) return;
    const g = env.ctx;
    g.save(); g.globalCompositeOperation = 'lighter';
    spots.forEach(([x, y], j) => { for (let i = 0; i < 3; i++) {
      const fx = x + Math.sin(env.t * .5 + i * 2.1 + j) * 24, fy = y + Math.cos(env.t * .7 + i + j * 3) * 13, a = Math.max(0, Math.sin(env.t * 1.8 + i * 2 + j));
      glow(g, fx, fy, 7, '190,255,100', .45 * a); ell(g, fx, fy, 1.4, 1.4, `rgba(240,255,170,${a})`);
    } });
    g.restore();
  }

  // ---------------------------------------------------------------- back mountain
  const mt = window.ZEN_MAPS.mountain;
  const TRAILS = [[[420, 560], [426, 500], [420, 440]], [[414, 388], [356, 360], [300, 336]]].map(p => spline(p));
  function flags(env, a, b, sag) { // prayer flags strung between two poles
    const g = env.ctx, mx = (a[0] + b[0]) / 2, my = Math.max(a[1], b[1]) + sag;
    for (const [x, y] of [a, b]) path(g, [[x, y + 30], [x, y - 3]], '#5b3f2c', 2.4);
    quad(g, a, [mx, my], b, '#4a3a2c', .9);
    for (let i = 1; i < 11; i++) {
      const k = i / 11, x = (1 - k) ** 2 * a[0] + 2 * k * (1 - k) * mx + k * k * b[0], y = (1 - k) ** 2 * a[1] + 2 * k * (1 - k) * my + k * k * b[1];
      const f = Math.sin(env.t * 3 + i) * (env.weather === 'breeze' ? 3.4 : 1.6);
      poly(g, [[x - 3.6, y], [x + 3.6, y], [x + 3.6 + f, y + 10], [x - 3.6 + f, y + 9]], ['#c2503c', '#e9c25a', '#5f9a68', '#4b7ab0', '#e8e4da'][i % 5]);
    }
  }
  function mountainGround(g, env) {
    for (const [x, y] of [[300, 420], [330, 446], [480, 468], [508, 446], [600, 344], [258, 392], [756, 500], [40, 296], [470, 530]]) { // flowers and spider lilies
      for (let i = 0; i < 7; i++) {
        const fx = x + (noise(i + x) - .5) * 30, fy = y + (noise(i + y) - .5) * 12;
        path(g, [[fx, fy], [fx, fy - 7]], env.winter ? '#8a8a72' : '#4f7a3c', 1);
        if (env.winter) continue;
        if (env.season === 2) for (let p = 0; p < 6; p++) quad(g, [fx, fy - 7], [fx + Math.cos(p) * 5, fy - 13], [fx + Math.cos(p) * 6, fy - 8 + Math.sin(p) * 2], '#d8392c', 1);
        else ell(g, fx, fy - 8, 2.4, 2, env.season ? '#ffffff' : '#c9a2ff');
      }
    }
    // woodpile and chopping stump by the fire
    shadow(g, 272, 506, 30, 8);
    for (let r = 0; r < 3; r++) for (let i = 0; i < 5 - r; i++) { const x = 254 + i * 9.6 + r * 4.8, y = 502 - r * 8; ell(g, x, y, 4.8, 4.6, '#6a4a30'); ell(g, x, y, 3, 2.9, '#c9a474'); ell(g, x, y, 1.1, 1.1, '#8a6a48'); }
    rect(g, 344, 494, 18, 10, '#6a4a30'); ell(g, 353, 494, 9, 4, '#c9a474'); path(g, [[353, 493], [364, 478]], '#8a6445', 2.6); poly(g, [[349, 488], [357, 492], [354, 496], [348, 494]], '#aab0b4');
    // a fallen log with moss
    shadow(g, 668, 530, 42, 7); path(g, [[636, 522], [700, 534]], '#5b3f2c', 12); ell(g, 700, 534, 4.4, 6, '#c9a474'); for (let i = 0; i < 5; i++) ell(g, 646 + i * 11, 518 + i * 2.2, 7, 2.4, env.winter ? '#eef3f5' : '#6f9a48', .18);
    drift(g, [[92, 392, 16], [268, 452, 8], [560, 330, 8], [806, 340, 14], [520, 500, 10]], FALLEN[env.season]);
  }
  const mtBg = mt.background;
  mt.background = (g, env) => { mtBg(g, env); mountainGround(g, env); };
  const mtAnim = mt.animate;
  mt.animate = env => {
    mtAnim(env);
    const g = env.ctx;
    if (env.winter) return;
    for (const [i, x, y] of [[0, 556, 350], [1, 552, 444], [2, 500, 272]]) { // fish leaping in the stream
      const k = (env.t * .19 + i * .37) % 1;
      if (k > .16) continue;
      const q = k / .16, fx = x - 10 + q * 20, fy = y - Math.sin(q * Math.PI) * 17;
      g.save(); g.translate(fx, fy); g.rotate((q - .5) * 2.2); ell(g, 0, 0, 6, 2.4, '#cfe3e8'); poly(g, [[-5, 0], [-9, -3], [-9, 3]], '#8fb4c0'); g.restore();
      K.ripples(g, q < .5 ? x - 10 : x + 10, y + 1, env.t * 2, 10, .8);
    }
  };
  function squirrel(env) {
    const g = env.ctx, c = (env.t * .06) % 2, x = 776 + (c < 1 ? c : 2 - c) * 74, dir = c < 1 ? 1 : -1, hop = Math.abs(Math.sin(env.t * 6)) * (Math.sin(env.t * .9) > .2 ? 5 : 0), y = 344;
    shadow(g, x, y + 4, 8, 2.6);
    g.save(); g.translate(x, y - hop); g.scale(dir, 1);
    quad(g, [-5, 0], [-16, -3], [-10, -14], '#b46a34', 5.5); ell(g, 0, -2, 6, 4.4, '#a55a2c'); ell(g, 5.6, -6, 3.6, 3.4, '#b86c38'); ell(g, 6.8, -6.6, .9, .9, '#1e140e');
    poly(g, [[4, -8.6], [4.6, -12.6], [6.6, -9]], '#8a4a22'); g.restore();
  }
  const mtScene = mt.scene;
  mt.scene = env => [...mtScene(env),
    [196, () => flags(env, [282, 100], [386, 94], 14)], [300, () => flags(env, [760, 262], [862, 248], 14)],
    [348, () => squirrel(env)], walker(env, TRAILS[0], .045, .3, 4), walker(env, TRAILS[1], .037, 1.2, 1)];
  const mtGlow = mt.glow;
  mt.glow = env => { mtGlow(env); fireflies(env, [[100, 500], [600, 340], [500, 470], [300, 420], [800, 500]]); };
})();
