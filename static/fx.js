/* Art layer drawn on top of the base canvas: seasons, sun/moon, lanterns, raking trail,
   splashes, stepping-stone walking, held items, umbrellas, Mochi, gallery easel. */
(() => {
  const HUB = { x: 396, y: 302 };
  const SEASONS = [
    { zh: '春', col: '#f9a8d4', n: 36, vy: 0.55 },
    { zh: '夏', col: '#86efac', n: 8, vy: 0.3 },
    { zh: '秋', col: '#ea580c', n: 30, vy: 0.7 },
    { zh: '冬', col: '#f1f5f9', n: 70, vy: 0.45 },
  ];
  const petals = Array.from({ length: 70 }, () => ({ x: Math.random() * 880, y: Math.random() * 540, ph: Math.random() * 6.28 }));
  const route = {};            // resident id -> {key, points}
  let rake = null, lastRakeId = null;

  const baseTargets = window.updateTargets;
  window.updateTargets = function () {
    baseTargets();
    if (!state) return;
    for (const r of state.residents) {
      const p = resPos[r.id];
      if (!p) continue;
      const prev = route[r.id];
      if (!prev || prev.zone !== r.zone_id) {
        const points = [{ x: p.tx, y: p.ty }];
        if (prev) points.unshift(HUB);     // walk via the central stepping stones
        route[r.id] = { zone: r.zone_id, points };
      } else prev.points[prev.points.length - 1] = { x: p.tx, y: p.ty };
    }
  };

  function steer() {
    for (const [id, rt] of Object.entries(route)) {
      const p = resPos[id];
      if (!p || !rt.points.length) continue;
      if (rt.points.length > 1 && Math.hypot(p.x - rt.points[0].x, p.y - rt.points[0].y) < 20) rt.points.shift();
      p.tx = rt.points[0].x; p.ty = rt.points[0].y;
    }
  }

  function glow(x, y, rad, a) {
    const g = ctx.createRadialGradient(x, y, 2, x, y, rad);
    g.addColorStop(0, `rgba(251,191,36,${a})`);
    g.addColorStop(1, 'rgba(251,191,36,0)');
    ctx.fillStyle = g;
    ctx.beginPath(); ctx.arc(x, y, rad, 0, 7); ctx.fill();
  }

  function sky() {
    const [h, m] = (state.sim_time || '12:00').split(':').map(Number);
    const hour = h + m / 60;
    const day = hour >= 6 && hour < 18;
    const k = ((hour - (day ? 6 : 18) + 24) % 24) / 12;
    const x = 30 + k * 820, y = 66 - Math.sin(k * Math.PI) * 46;
    ctx.fillStyle = day ? '#fde68a' : '#e2e8f0';
    ctx.beginPath(); ctx.arc(x, y, day ? 11 : 9, 0, 7); ctx.fill();
    if (!day) { ctx.fillStyle = '#0f141a'; ctx.beginPath(); ctx.arc(x + 4, y - 2, 8, 0, 7); ctx.fill(); }
    if (hour >= 17 || hour < 7) for (const [lx, ly] of [[345, 262], [447, 262], [515, 402], [635, 402], [712, 262]]) {
      glow(lx, ly, 34, 0.4); ctx.fillStyle = '#fbbf24'; ctx.fillRect(lx - 3, ly - 4, 6, 8);
    }
  }

  function season(t) {
    const s = SEASONS[Math.floor((state.sim_day - 1) / 7) % 4];
    ctx.fillStyle = s.col;
    ctx.globalAlpha = 0.65;
    for (const p of petals.slice(0, s.n)) {
      p.y = (p.y + s.vy) % 540;
      p.x = (p.x + Math.sin(t + p.ph) * 0.4 + 880) % 880;
      ctx.beginPath(); ctx.ellipse(p.x, p.y, 3, 1.8, p.ph + t, 0, 7); ctx.fill();
    }
    ctx.globalAlpha = 1;
    ctx.font = '11px sans-serif'; ctx.textAlign = 'left';
    ctx.fillStyle = 'rgba(236,233,224,.7)';
    ctx.fillText(`${s.zh} · Day ${state.sim_day}`, 12, 528);
    ctx.textAlign = 'center';
  }

  function sand(t) {
    const zone = state.zones.find(z => z.id === 'sand_court');
    const ev = events.find(e => e.action_type === 'rake_sand');
    if (ev && ev.id !== lastRakeId) {
      if (lastRakeId !== null) rake = { start: t, spiral: zone?.state.sand === 'raked_spiral' };
      lastRakeId = ev.id;
    }
    if (rake) {
      const k = (t - rake.start) / 6;
      if (k > 1) rake = null;
      else {
        const pt = u => rake.spiral
          ? { x: 220 + Math.cos(u * 25) * u * 92, y: 162 + Math.sin(u * 25) * u * 58 }
          : { x: 130 + u * 180, y: 162 + Math.sin(u * 30) * 40 };
        ctx.strokeStyle = 'rgba(255,248,225,.75)'; ctx.lineWidth = 2.4;
        ctx.beginPath();
        for (let u = 0; u <= k; u += 0.005) { const q = pt(u); u ? ctx.lineTo(q.x, q.y) : ctx.moveTo(q.x, q.y); }
        ctx.stroke();
        const head = pt(k);
        ctx.font = '14px sans-serif'; ctx.fillText('🧹', head.x, head.y);
      }
    }
    if (state.weather === 'rain' || state.weather === 'sunshower') {
      ctx.strokeStyle = 'rgba(186,230,253,.5)'; ctx.lineWidth = 1;
      for (let i = 0; i < 14; i++) {
        const k = (t * 1.6 + i * 0.37) % 1, c = Math.floor(t * 1.6 + i * 0.37);
        const x = 125 + ((i * 53 + c * 31) % 190), y = 102 + ((i * 29 + c * 47) % 118);
        ctx.beginPath(); ctx.ellipse(x, y, 2 + k * 7, 1 + k * 3, 0, 0, 7); ctx.stroke();
      }
    }
  }

  function easel() {
    const z = state.zones.find(z => z.id === 'gallery_easel');
    if (!z) return;
    const x = z.x * 880, y = z.y * 540;
    ctx.strokeStyle = '#8b6a48'; ctx.lineWidth = 3;
    ctx.beginPath(); ctx.moveTo(x - 24, y + 30); ctx.lineTo(x, y - 26); ctx.lineTo(x + 24, y + 30); ctx.stroke();
    ctx.fillStyle = '#efe6cf'; ctx.fillRect(x - 19, y - 16, 38, 28);
    if (state.items.some(i => i.zone_id === z.id && i.image_path)) { ctx.font = '18px sans-serif'; ctx.fillText('🖼️', x, y + 4); }
  }

  function people(t) {
    const wet = state.weather === 'rain' || state.weather === 'sunshower';
    ctx.font = '13px sans-serif';
    for (const r of state.residents) {
      const p = resPos[r.id];
      if (!p) continue;
      const bob = Math.sin(t * 2.4 + r.id.length) * 2.2;
      const held = state.items.find(i => i.holder_id === r.id);
      if (held) ctx.fillText(/ladle|勺/i.test(held.name) ? '🥄' : held.image_path ? '🖼️' : '🎒', p.x + 16, p.y + bob + 6);
      if (wet && !['tea_pavilion', 'book_hut', 'rain_veranda'].includes(r.zone_id)) ctx.fillText('☂️', p.x - 15, p.y + bob - 6);
    }
  }

  function mochi(t) {
    const z = state.zones.find(z => z.id === state.cat_zone);
    if (!z) return;
    const chasing = z.id === 'koi_pond';
    const x = z.x * 880 + 38 + (chasing ? Math.sin(t * 1.3) * 26 : 0), y = z.y * 540 + 22;
    const asleep = !chasing && state.phase !== 'dusk' && state.phase !== 'night';
    ctx.strokeStyle = '#d97706'; ctx.lineWidth = 3; ctx.lineCap = 'round';
    ctx.beginPath(); ctx.moveTo(x - 9, y); ctx.quadraticCurveTo(x - 20, y - 2, x - 17, y - 9 + Math.sin(t * 3) * 4); ctx.stroke();
    ctx.lineCap = 'butt';
    ctx.fillStyle = '#f5efe0'; ctx.beginPath(); ctx.ellipse(x, y, 11, asleep ? 7 + Math.sin(t * 1.5) * 0.6 : 6, 0, 0, 7); ctx.fill();
    ctx.fillStyle = '#d97706'; ctx.beginPath(); ctx.ellipse(x - 3, y - 3, 5, 3, 0, 0, 7); ctx.fill();
    const hx = x + 9, hy = y - (asleep ? 1 : 7);
    ctx.fillStyle = '#f5efe0'; ctx.beginPath(); ctx.arc(hx, hy, 5.5, 0, 7); ctx.fill();
    ctx.fillStyle = '#44403c';
    ctx.beginPath(); ctx.moveTo(hx - 5, hy - 2); ctx.lineTo(hx - 3, hy - 9); ctx.lineTo(hx, hy - 4); ctx.lineTo(hx + 3, hy - 9); ctx.lineTo(hx + 5, hy - 2); ctx.fill();
    if (asleep) { ctx.font = '9px sans-serif'; ctx.fillStyle = '#cbd5ce'; ctx.fillText('z', hx + 10, hy - 8 - ((t * 5) % 7)); }
  }

  const baseDraw = window.drawGarden;
  window.drawGarden = function (ts) {
    if (state) steer();
    baseDraw(ts);             // schedules the next frame with this wrapper
    if (!state) return;
    const t = ts * 0.001;
    ctx.save();
    ctx.textAlign = 'center';
    sky(); sand(t); easel(); people(t); mochi(t); season(t);
    ctx.restore();
  };
})();
