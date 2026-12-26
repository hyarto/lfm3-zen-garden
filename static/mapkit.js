/* Shared brushes for the town and mountain art (zero assets, zero build). Load before town.js / mountain.js.
   A map registers itself in window.ZEN_MAPS with:
     hub, at, labels, lights, footprints   - anchors (880x540 logical)
     sky(g, env)         cached: sky and whatever the sun / moon passes in front of
     background(g, env)  cached: transparent above the horizon
     animate(env)        every frame, under residents (water, clouds)
     scene(env)          -> [[sortY, draw]] sorted together with residents
     glow(env)           every frame, after the night tint (windows, lanterns, stars) */
(() => {
  const W = 880, H = 540, TAU = Math.PI * 2;
  const SERIF = '"Songti SC","Noto Serif SC","STSong","Noto Serif CJK SC",serif';
  const noise = i => { const v = Math.sin(i * 127.1 + 311.7) * 43758.5453; return v - Math.floor(v); };

  const fill = (g, c) => { g.fillStyle = c; g.fill(); };
  const stroke = (g, c, w) => { g.strokeStyle = c; g.lineWidth = w; g.stroke(); };
  const ell = (g, x, y, rx, ry, c, rot = 0) => { g.beginPath(); g.ellipse(x, y, Math.max(0, rx), Math.max(0, ry), rot, 0, TAU); if (c) fill(g, c); };
  const trace = (g, pts) => { g.beginPath(); pts.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); };
  const poly = (g, pts, c) => { trace(g, pts); g.closePath(); if (c) fill(g, c); };
  const path = (g, pts, c, w) => { trace(g, pts); stroke(g, c, w); };
  const rect = (g, x, y, w, h, c) => { g.fillStyle = c; g.fillRect(x, y, w, h); };
  const rr = (g, x, y, w, h, r, c) => {
    g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r);
    g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath(); if (c) fill(g, c);
  };
  const quad = (g, a, c, b, col, w) => { g.beginPath(); g.moveTo(...a); g.quadraticCurveTo(c[0], c[1], b[0], b[1]); stroke(g, col, w); };
  const lg = (g, x0, y0, x1, y1, stops) => { const gr = g.createLinearGradient(x0, y0, x1, y1); stops.forEach((s, i) => gr.addColorStop(i / (stops.length - 1), s)); return gr; };
  const glow = (g, x, y, r, rgb, a) => {
    if (a <= .01) return;
    const gr = g.createRadialGradient(x, y, 0, x, y, r);
    gr.addColorStop(0, `rgba(${rgb},${a})`); gr.addColorStop(1, `rgba(${rgb},0)`);
    ell(g, x, y, r, r, gr);
  };
  const shadow = (g, x, y, rx, ry, a = .3) => {
    g.save(); g.translate(x, y); g.scale(1, ry / rx); glow(g, 0, 0, rx * 1.15, '10,12,18', a); g.restore();
  };
  const text = (g, s, x, y, size, col, weight = 'bold') => { g.font = `${weight} ${size}px ${SERIF}`; g.textAlign = 'center'; g.fillStyle = col; g.fillText(s, x, y); };

  // ---------------------------------------------------------------- paths along Catmull-Rom curves
  function spline(pts, step = 6) {
    const out = [];
    for (let i = 0; i < pts.length - 1; i++) {
      const p0 = pts[i - 1] || pts[i], p1 = pts[i], p2 = pts[i + 1], p3 = pts[i + 2] || p2;
      const n = Math.max(2, Math.ceil(Math.hypot(p2[0] - p1[0], p2[1] - p1[1]) / step));
      for (let j = 0; j < n; j++) {
        const t = j / n, t2 = t * t, t3 = t2 * t;
        out.push([0, 1].map(k => .5 * (2 * p1[k] + (p2[k] - p0[k]) * t + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2 + (3 * p1[k] - p0[k] - 3 * p2[k] + p3[k]) * t3)));
      }
    }
    out.push(pts[pts.length - 1]);
    return out;
  }
  const along = (line, k) => { // point and tangent angle at fraction k of a spline() result
    const f = Math.max(0, Math.min(.9999, k)) * (line.length - 1), i = Math.floor(f), a = line[i], b = line[i + 1];
    return [a[0] + (b[0] - a[0]) * (f - i), a[1] + (b[1] - a[1]) * (f - i), Math.atan2(b[1] - a[1], b[0] - a[0])];
  };

  // ---------------------------------------------------------------- nature
  const LEAF = [ // broadleaf colours by season: spring, summer, autumn, winter
    { blossom: ['#d98ca6', '#eeaec1', '#f8cdd8'], maple: ['#5f8f4a', '#77a857', '#93bf68'], green: ['#4f8044', '#679a50', '#85b562'] },
    { blossom: ['#3f7249', '#548c55', '#6fa862'], maple: ['#3f7a48', '#549054', '#6fa862'], green: ['#346a41', '#47844c', '#63a05a'] },
    { blossom: ['#a9702c', '#c99038', '#e2b24c'], maple: ['#9c2f25', '#cc4a26', '#ea7a2c'], green: ['#96702a', '#b98d30', '#d6ad45'] },
    { blossom: ['#8f9da4', '#cdd8dd', '#f2f6f8'], maple: ['#8f9da4', '#cdd8dd', '#f2f6f8'], green: ['#86959a', '#c3d0d4', '#eef3f5'] },
  ];

  function tree(g, x, y, r, season, kind = 'green', seed = 1) { // (x, y) = foot of the trunk
    const cy = y - r * 1.35, cols = LEAF[season][kind];
    shadow(g, x + r * .2, y, r * .95, r * .28);
    poly(g, [[x - r * .14, y + 2], [x - r * .07, cy], [x + r * .08, cy], [x + r * .16, y + 2]], '#4b3527');
    for (const [dx, dy] of [[-.6, -.2], [.55, -.35], [-.15, -.55], [.3, .1]]) quad(g, [x, cy + r * .6], [x + dx * r * .2, cy + r * .2], [x + dx * r, cy + dy * r], '#4b3527', Math.max(1.5, r * .08));
    const blobs = [[-.62, .12, .55], [.62, .08, .55], [0, .2, .62], [-.3, -.35, .58], [.35, -.34, .55], [0, -.62, .46]];
    blobs.forEach(([dx, dy, s]) => ell(g, x + dx * r + 2, cy + dy * r + 3, s * r, s * r * .82, cols[0]));
    blobs.forEach(([dx, dy, s]) => ell(g, x + dx * r - 1, cy + dy * r - 1, s * r * .84, s * r * .68, cols[1]));
    for (let i = 0; i < Math.round(r * 2.6); i++) {
      const a = noise(seed + i) * TAU, d = Math.sqrt(noise(seed + i + 71)) * r;
      const px = x + Math.cos(a) * d * 1.08, py = cy + Math.sin(a) * d * .78 - r * .08;
      ell(g, px, py, 1.4 + noise(i + 3) * 2.2, 1 + noise(i + 5) * 1.4, cols[py < cy ? 2 : noise(i) > .5 ? 1 : 0], a);
    }
  }

  function pine(g, x, y, s, winter, tint = 0) {
    const cols = [['#213f36', '#2d5446', '#3a6a54'], ['#2a4c3c', '#386450', '#4a7e60'], ['#1c353a', '#27484c', '#345c5c']][tint];
    shadow(g, x + s * .12, y + 2, s * .62, s * .16);
    rect(g, x - s * .06, y - s * .35, s * .12, s * .38, '#463224');
    for (let i = 0; i < 4; i++) {
      const top = y - s * (.72 + i * .3), w = s * (.56 - i * .1), base = top + s * .5;
      g.beginPath(); g.moveTo(x, top);
      g.quadraticCurveTo(x + w * .35, base - s * .18, x + w, base);
      g.quadraticCurveTo(x + w * .45, base - s * .07, x, base + s * .02);
      g.quadraticCurveTo(x - w * .45, base - s * .07, x - w, base);
      g.quadraticCurveTo(x - w * .35, base - s * .18, x, top);
      fill(g, cols[1]);
      poly(g, [[x, top], [x + w * .9, base - 1], [x + w * .1, base - s * .06]], cols[0]);
      path(g, [[x - 1, top + s * .06], [x - w * .6, base - s * .08]], cols[2], Math.max(1, s * .04));
      if (winter) poly(g, [[x, top - 1], [x + w * .45, top + s * .24], [x + w * .1, top + s * .18], [x - w * .15, top + s * .25], [x - w * .45, top + s * .23]], '#eef3f5');
    }
  }

  function rock(g, x, y, rx, ry, season = 0, tone = 0) {
    const cols = [['#565e5a', '#7b837c', '#98a096'], ['#5d5850', '#837c70', '#a29b8c']][tone];
    shadow(g, x + 2, y + ry * .65, rx * 1.15, ry * .55);
    poly(g, [[x - rx, y + ry * .55], [x - rx * .78, y - ry * .5], [x - rx * .18, y - ry], [x + rx * .55, y - ry * .75], [x + rx, y + ry * .25], [x + rx * .55, y + ry * .72], [x - rx * .55, y + ry * .78]], cols[0]);
    poly(g, [[x - rx * .78, y - ry * .5], [x - rx * .18, y - ry], [x + rx * .55, y - ry * .75], [x + rx * .2, y - ry * .15], [x - rx * .4, y - ry * .05]], cols[1]);
    path(g, [[x - rx * .72, y - ry * .48], [x - rx * .18, y - ry * .94], [x + rx * .45, y - ry * .74]], cols[2], 1.4);
    ell(g, x - rx * .28, y - ry * .7, rx * .36, ry * .17, season === 3 ? '#eef3f5' : '#6f8f48', -.18);
  }

  function bush(g, x, y, r, season, flower) {
    shadow(g, x, y + r * .4, r * 1.1, r * .35, .24);
    const c = LEAF[season].green;
    for (const [dx, dy, s] of [[-.55, .1, .65], [.55, .12, .62], [0, -.2, .82]]) ell(g, x + dx * r, y + dy * r, s * r, s * r * .72, c[0]);
    for (let i = 0; i < r * 2; i++) ell(g, x + (noise(i + x) - .5) * r * 1.8, y + (noise(i + y) - .65) * r * .9, 2, 1.4, c[1 + (i % 2)]);
    if (flower && season !== 3) for (let i = 0; i < 6; i++) ell(g, x + (noise(i + x + 9) - .5) * r * 1.6, y + (noise(i + y + 4) - .7) * r * .8, 1.9, 1.9, flower);
  }

  function tuft(g, x, y, h, col) {
    g.beginPath(); g.moveTo(x - h * .5, y - h * .7); g.lineTo(x, y); g.lineTo(x, y - h); g.moveTo(x, y); g.lineTo(x + h * .55, y - h * .65); stroke(g, col, 1);
  }

  function meadow(g, season, seed, n, y0, y1) { // tufts and small flowers
    const petals = [['#f8d3de', '#fff2a8', '#ffffff'], ['#ffe16b', '#d9b6ff', '#ffffff'], ['#e8903a', '#d65a3a', '#e9c25a'], ['#ffffff', '#dfe8ee', '#ffffff']][season];
    for (let i = 0; i < n; i++) {
      const x = noise(seed + i) * W, y = y0 + noise(seed + i + 500) * (y1 - y0);
      tuft(g, x, y, 3 + noise(i) * 4, season === 3 ? 'rgba(110,120,110,.55)' : season === 2 ? 'rgba(190,160,80,.55)' : 'rgba(165,195,110,.55)');
      if (i % 9 === 0) for (let k = 0; k < 4; k++) ell(g, x + noise(i + k) * 14 - 7, y + noise(i + k + 3) * 8 - 4, 1.5, 1.3, petals[(i / 9 + k) % 3 | 0]);
    }
  }

  function ridge(g, base, amp, seed, floor, col, snow) { // a mountain range; optional snow on the high points
    const pts = [];
    for (let x = -10; x <= W + 10; x += 10) {
      const v = Math.abs(Math.sin(x * .0085 + seed)) * .72 + Math.abs(Math.sin(x * .021 + seed * 3)) * .28;
      pts.push([x, base - v * amp - noise(seed * 50 + x) * 3]);
    }
    poly(g, [...pts, [W + 10, floor], [-10, floor]], col);
    if (!snow) return;
    g.save(); poly(g, [...pts, [W + 10, floor], [-10, floor]]); g.clip();
    const line = base - amp * .68;
    for (let i = 1; i < pts.length - 1; i++) {
      const [x, y] = pts[i];
      if (y > line) continue;
      const d = (line - y) * .9 + 4;
      poly(g, [[x - 12, pts[i - 1][1] - 2], [x, y - 2], [x + 12, pts[i + 1][1] - 2], [x + 5, y + d * .55], [x, y + d], [x - 4, y + d * .45]], snow);
    }
    g.restore();
  }

  function cloud(g, x, y, s, a, rgb = '255,252,245') {
    for (const [dx, dy, r] of [[-26, 4, 16], [-8, -4, 22], [16, 0, 19], [34, 6, 12], [2, 7, 24]]) {
      g.save(); g.translate(x + dx * s, y + dy * s); g.scale(1.5, 1); glow(g, 0, 0, r * s, rgb, a); g.restore();
    }
  }

  // ---------------------------------------------------------------- architecture
  function roof(g, cx, eave, w, h, col, winter) { // curved tiled roof; eave = y of the eave line
    const half = w / 2, top = eave - h, ridge = w * .3, f = Math.min(1, w / 115); // f: flourishes shrink on small roofs
    const shape = () => {
      g.beginPath(); g.moveTo(cx - half - 7, eave - 6);
      g.quadraticCurveTo(cx - ridge - 8, eave - h * .28, cx - ridge, top);
      g.lineTo(cx + ridge, top);
      g.quadraticCurveTo(cx + ridge + 8, eave - h * .28, cx + half + 7, eave - 6);
      g.quadraticCurveTo(cx + half - 6, eave + 3, cx + half - 20, eave + 2);
      g.quadraticCurveTo(cx, eave - 3, cx - half + 20, eave + 2);
      g.quadraticCurveTo(cx - half + 6, eave + 3, cx - half - 7, eave - 6);
    };
    shape(); fill(g, col);
    g.save(); shape(); g.clip();
    rect(g, cx - half - 10, top - 2, w + 20, h + 8, lg(g, 0, top, 0, eave, ['rgba(255,255,255,.2)', 'rgba(0,0,0,0)', 'rgba(0,0,0,.28)']));
    for (let k = -half; k <= half; k += 8) {
      path(g, [[cx + k * .6, top], [cx + k * 1.06, eave + 3]], 'rgba(0,0,0,.3)', 2.4);
      path(g, [[cx + k * .6 + 2.4, top], [cx + k * 1.06 + 3.4, eave + 3]], 'rgba(255,255,255,.11)', 1);
    }
    for (let y = top + 9; y < eave; y += 9) path(g, [[cx - half - 8, y], [cx + half + 8, y]], 'rgba(0,0,0,.14)', 1);
    g.restore();
    for (let k = -half + 14; k <= half - 14; k += 8) ell(g, cx + k, eave + .5 - (1 - (k / half) ** 2) * 2.5, 2.6 * f, 2.4 * f, '#20272b');
    rr(g, cx - ridge - 4 * f, top - 5 * f, ridge * 2 + 8 * f, 7 * f, 2 * f, '#252d32');
    rect(g, cx - ridge - 2 * f, top - 4 * f, ridge * 2 + 4 * f, 1.5 * f, 'rgba(255,255,255,.16)');
    for (const d of [-1, 1]) poly(g, [[cx + d * (ridge + 2 * f), top - 5 * f], [cx + d * (ridge + 9 * f), top - 12 * f], [cx + d * (ridge + 7 * f), top + 2 * f]], '#252d32');
    if (winter) {
      g.beginPath(); g.moveTo(cx - ridge - 2, top - 4); g.lineTo(cx + ridge + 2, top - 4);
      for (let i = 0; i <= 10; i++) { const x = cx + ridge * 1.5 - i * ridge * .3; g.quadraticCurveTo(x + ridge * .15, top + h * .55 + (i % 2) * 5, x, top + h * .36); }
      g.closePath(); fill(g, 'rgba(240,246,250,.92)');
      path(g, [[cx - half - 4, eave - 6], [cx - half + 20, eave]], 'rgba(240,246,250,.9)', 3);
      path(g, [[cx + half + 4, eave - 6], [cx + half - 20, eave]], 'rgba(240,246,250,.9)', 3);
    }
  }

  function planks(g, x, y, w, h, col, step = 9) {
    rect(g, x, y, w, h, col);
    for (let k = step; k < w; k += step) { rect(g, x + k, y, 1, h, 'rgba(35,20,10,.3)'); rect(g, x + k + 1, y, 1, h, 'rgba(255,230,200,.08)'); }
    for (let i = 0; i < w * h / 160; i++) rect(g, x + noise(i + x) * (w - 3), y + noise(i + y) * (h - 4), 1, 3, 'rgba(35,20,10,.22)');
  }

  function lattice(g, x, y, w, h, col = '#e9dfc4') { // shoji window
    rect(g, x - 2, y - 2, w + 4, h + 4, '#4a3324'); rect(g, x, y, w, h, col);
    for (let k = x + 7; k < x + w - 2; k += 7) rect(g, k, y, 1.2, h, '#6a4c34');
    rect(g, x, y + h / 2, w, 1.2, '#6a4c34');
  }

  function stoneLantern(g, x, y, winter) { // (x, y) = foot
    shadow(g, x + 2, y + 1, 13, 4);
    rr(g, x - 9, y - 5, 18, 6, 2, '#777d74'); rect(g, x - 4, y - 19, 8, 15, '#8d9389'); rect(g, x - 4, y - 19, 3, 15, '#a6ab9f');
    rr(g, x - 9, y - 23, 18, 5, 1, '#9aa095'); rect(g, x - 6, y - 33, 12, 10, '#858b81'); rect(g, x - 3, y - 31, 6, 7, '#3a3226');
    poly(g, [[x - 13, y - 32], [x - 5, y - 41], [x + 5, y - 41], [x + 13, y - 32]], '#6f756c');
    path(g, [[x - 11, y - 33], [x - 4, y - 40]], '#a6ab9f', 1.2); ell(g, x, y - 43, 3, 3.2, '#858b81');
    if (winter) ell(g, x, y - 39, 9, 2.8, '#eef3f5');
  }

  function paperLantern(g, x, y, lit, s = 1, col = '#c2503c') {
    ell(g, x, y, 6.5 * s, 8.5 * s, lit ? '#ffb852' : col);
    for (const k of [-.55, 0, .55]) path(g, [[x - 5.8 * s, y + k * 7 * s], [x + 5.8 * s, y + k * 7 * s]], 'rgba(80,20,10,.28)', .9);
    ell(g, x - 2 * s, y - 2 * s, 1.8 * s, 3.5 * s, 'rgba(255,240,210,.35)');
    rect(g, x - 3.5 * s, y - 10.5 * s, 7 * s, 2.6 * s, '#2b2320'); rect(g, x - 3.5 * s, y + 7.6 * s, 7 * s, 2.6 * s, '#2b2320');
  }

  function crates(g, x, y, n) { // they pile up beside a workplace when its people don't turn up
    for (let i = 0; i < n; i++) {
      const cx = x + (i % 2) * 17, cy = y - Math.floor(i / 2) * 14;
      if (i < 2) shadow(g, cx + 8, cy + 14, 13, 4);
      rect(g, cx, cy, 16, 13, '#a87c4e'); rect(g, cx, cy, 16, 3, '#c49a68');
      path(g, [[cx + 1, cy + 1], [cx + 15, cy + 12]], '#6a4a30', 1.3); path(g, [[cx + 15, cy + 1], [cx + 1, cy + 12]], '#6a4a30', 1.3);
      g.strokeStyle = '#5a3d27'; g.lineWidth = 1; g.strokeRect(cx, cy, 16, 13);
    }
  }

  function smoke(g, x, y, t, strength = 1, rgb = '225,228,232') {
    for (let i = 0; i < 6; i++) {
      const k = (t * .16 + i / 6) % 1;
      glow(g, x + Math.sin(k * 5 + i) * 5 + k * 16, y - k * 46, 4 + k * 11, rgb, .55 * (1 - k) * strength);
    }
  }

  // ---------------------------------------------------------------- creatures
  function bird(g, x, y, s, flap, col = '#2c3138') {
    g.beginPath(); g.moveTo(x - s, y - flap * s * .6); g.quadraticCurveTo(x - s * .45, y - s * .35, x, y);
    g.quadraticCurveTo(x + s * .45, y - s * .35, x + s, y - flap * s * .6); stroke(g, col, Math.max(1, s * .18));
  }
  function butterfly(g, x, y, t, col) {
    const w = Math.abs(Math.sin(t * 11)) * 3.4 + .6;
    for (const d of [-1, 1]) { ell(g, x + d * w * .7, y - 1, w * .8, 2.6, col, d * .5); ell(g, x + d * w * .5, y + 2, w * .55, 1.6, col, -d * .4); }
    rect(g, x - .6, y - 3, 1.2, 6, '#3a2c28');
  }
  function ripples(g, x, y, t, r = 14, a = .6) {
    for (let i = 0; i < 2; i++) { const k = (t * .55 + i / 2) % 1; ell(g, x, y, 3 + k * r, 1.2 + k * r * .38); stroke(g, `rgba(220,245,250,${a * (1 - k)})`, 1); }
  }

  // ---------------------------------------------------------------- sprites: rich art painted once
  const sprites = new Map();
  /** Paint `draw(g)` once in map coordinates inside the box (x, y, w, h), then blit it every frame. */
  function sprite(g, env, key, x, y, w, h, draw) {
    const id = `${key}|${env.dpr}|${env.season}`;
    let c = sprites.get(id);
    if (!c) {
      if (sprites.size > 90) sprites.clear();
      c = document.createElement('canvas');
      c.width = Math.ceil(w * env.dpr); c.height = Math.ceil(h * env.dpr);
      const s = c.getContext('2d');
      s.setTransform(env.dpr, 0, 0, env.dpr, -x * env.dpr, -y * env.dpr);
      draw(s); sprites.set(id, c);
    }
    g.drawImage(c, x, y, w, h);
  }

  window.ZK = { W, H, TAU, SERIF, noise, fill, stroke, ell, trace, poly, path, rect, rr, quad, lg, glow, shadow, text, spline, along,
    LEAF, tree, pine, rock, bush, tuft, meadow, ridge, cloud, roof, planks, lattice, stoneLantern, paperLantern, crates, smoke,
    bird, butterfly, ripples, sprite };
  window.ZEN_MAPS = window.ZEN_MAPS || {};
})();
