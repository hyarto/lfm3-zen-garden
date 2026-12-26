/* SSE push, ambient mode, and the "Explore" tab (graph, time travel, studio, whisper, export). */
(() => {
  const $ = id => document.getElementById(id);
  let replay = false, live = [];

  // ---- refresh hook + replay freeze
  const basePoll = window.poll;
  window.poll = async function () {
    if (replay) return;
    await basePoll();
    window.onGardenRefresh?.();
    fillSelects(); renderGraph(); renderTraditions(); renderAmbient(); renderMystery(); renderCluster();
  };

  // ---- mysteries & legends (textContent only: model text never becomes HTML)
  function renderMystery() {
    if (!state) return;
    const m = state.mystery, box = $('mysteryBox');
    const name = id => state.residents.find(r => r.id === id)?.name_zh || id;
    const lines = m ? [`《${m.title_zh}》 · 第${m.start_day}天开始`,
      ...m.clues.map((c, i) => `线索 ${i + 1}：${c.found_by.length ? '已被 ' + c.found_by.map(name).join('、') + ' 发现' : '还没人注意到'}`),
      ...m.theories.slice(-3).map(t => `${t.name}：“${t.text}”`)] : ['园子里暂时风平浪静。'];
    const row = text => Object.assign(document.createElement('div'), { textContent: text });
    box.replaceChildren(...lines.map(row));
    $('legends').replaceChildren(...(state.legends || []).map(l => row(`📜 第${l.sim_day}天 ${l.content}`)));
    $('myStart').disabled = !!m;
  }
  function renderCluster() {
    const c = state?.cluster;
    if (!c) return;
    $('clOn').checked = !!c.enabled;
    const m = c.metrics || {};
    const parts = [m.temp != null && `最高温 ${m.temp}°C`, m.load != null && `平均负载 ${Math.round(m.load * 100)}%`,
      m.images != null && `图片 ${m.images}`, { humid: '闷热', thunder: '远雷', quiet: '流萤夜' }[c.mood]].filter(Boolean);
    $('clInfo').textContent = !c.enabled ? '已关闭' : c.error || parts.join(' · ') || '等待第一次读数…';
  }
  $('clOn').onchange = async () => { if (await post('/api/control/cluster', { enabled: $('clOn').checked })) window.poll(); };
  $('myStart').onclick = async () => {
    if (await post('/api/gardener/mystery', { key: $('myKey').value })) { toast('🕵️ 园子里有什么东西不对劲了…'); window.poll(); }
  };

  // ---- SSE with polling fallback
  if (window.EventSource) {
    let pending = null;
    const es = new EventSource('/api/stream');
    es.addEventListener('change', () => { clearTimeout(pending); pending = setTimeout(window.poll, 80); });
    es.onopen = () => { clearInterval(pollTimer); pollTimer = setInterval(window.poll, 15000); };
    es.onerror = () => { clearInterval(pollTimer); pollTimer = setInterval(window.poll, 3000); };
  }

  async function post(url, body, method = 'POST') {
    const r = await fetch(url, { method, headers: { 'Content-Type': 'application/json' }, body: body && JSON.stringify(body) });
    const d = await r.json().catch(() => ({}));
    if (!r.ok) { toast('失败: ' + (typeof d.detail === 'string' ? d.detail : r.status)); return null; }
    return d;
  }

  function fillSelects() {
    if (!state) return;
    for (const [id, list] of [['wsWho', state.residents], ['stZone', state.zones]]) {
      const el = $(id), sig = list.map(x => x.id + x.name_zh).join();
      if (el.dataset.sig === sig) continue;
      el.dataset.sig = sig;
      el.replaceChildren(...list.map(x => new Option(x.name_zh, x.id)));
    }
    const guests = state.residents.filter(r => r.is_custom);
    $('stGuests').replaceChildren(...guests.map(g => {
      const b = document.createElement('button');
      b.textContent = `送别 ${g.name_zh}` + (g.leaves_day ? `（第${g.leaves_day}天离开）` : '');
      b.onclick = async () => { if (await post('/api/residents/' + g.id, null, 'DELETE')) window.poll(); };
      return b;
    }));
  }

  function renderGraph() {
    const c = $('relGraph');
    if (!state || curTab !== 'explore') return;
    const g = c.getContext('2d'), W = c.width, H = c.height, pos = {};
    g.clearRect(0, 0, W, H);
    state.residents.forEach((r, i) => {
      const a = i / state.residents.length * Math.PI * 2 - Math.PI / 2;
      pos[r.id] = { x: W / 2 + Math.cos(a) * W * 0.36, y: H / 2 + Math.sin(a) * H * 0.36, r };
    });
    for (const rl of state.relationships) {
      const a = pos[rl.res_a], b = pos[rl.res_b];
      if (!a || !b || Math.abs(rl.affinity) < 0.1) continue;
      g.strokeStyle = rl.affinity > 0 ? 'rgba(110,231,183,.45)' : 'rgba(248,113,113,.7)';
      g.lineWidth = Math.min(7, 0.6 + Math.abs(rl.affinity) * 0.7);
      g.beginPath(); g.moveTo(a.x, a.y); g.lineTo(b.x, b.y); g.stroke();
    }
    g.textAlign = 'center'; g.font = '12px sans-serif';
    for (const p of Object.values(pos)) {
      g.fillStyle = p.r.color; g.beginPath(); g.arc(p.x, p.y, 12, 0, 7); g.fill();
      g.fillStyle = '#ece9e0'; g.fillText(p.r.name_zh, p.x, p.y + 26);
    }
  }

  function renderTraditions() {
    if (!state || curTab !== 'explore') return;
    const names = Object.fromEntries(state.residents.map(r => [r.id, r.name_zh]));
    const lines = (state.projects || []).filter(p => names[p.resident_id])
      .map(p => `🎯 ${names[p.resident_id]}：${p.title_zh}（${p.progress}/5）`)
      .concat((state.rituals || []).map(r => `🏮 ${r.name} · ${String(r.hour).padStart(2, '0')}:00 · ${r.founder} 发起`));
    $('traditions').innerHTML = lines.map(l => `<div>${esc(l)}</div>`).join('') || '还没有项目或仪式';
  }

  // ---- time travel
  async function loadRange() {
    const d = await fetch('/api/history/range').then(r => r.json());
    Object.assign($('ttSlider'), { min: d.min_tick, max: d.max_tick, value: d.max_tick });
    const h = await fetch('/api/history/highlights?limit=20').then(r => r.json());
    $('highlights').innerHTML = h.events.map(e =>
      `<div>D${e.sim_day} ${esc(e.sim_time)} ${e.vision_used ? '👁️' : '✨'} ${esc(e.resident_name)}：${esc(e.action_detail)}</div>`).join('') || '暂无戏剧性时刻';
  }
  async function scrub(tick) {
    if (!replay) live = state.residents;
    replay = true;
    const d = await fetch('/api/history/tick/' + tick).then(r => r.json());
    const by = Object.fromEntries(d.events.map(e => [e.resident_id, e]));
    // only show those who had a turn around that tick
    state.residents = live.filter(r => by[r.id]).map(r =>
      ({ ...r, zone_id: by[r.id].zone_id, last_say: by[r.id].say, last_thought: by[r.id].thought }));
    const any = d.events[0];
    if (any) Object.assign(state, { sim_day: any.sim_day, sim_time: any.sim_time, weather: any.weather });
    events = d.events;
    updateTargets(); renderHeader(); renderRoster();
    $('ttLabel').textContent = any ? `回放 Day ${any.sim_day} ${any.sim_time}` : '无记录';
  }

  // ---- ambient ("screensaver") mode
  function renderAmbient() {
    const e = events.find(x => x.say);
    $('ambientLine').textContent = e ? `${e.resident_name}：“${e.say}”` : '';
  }
  function setAmbient(on) {
    document.body.classList.toggle('ambient', on);
    if (on) document.documentElement.requestFullscreen?.().catch(() => {});
    else if (document.fullscreenElement) document.exitFullscreen();
  }
  document.addEventListener('keydown', e => { if (e.key === 'Escape') setAmbient(false); });
  document.addEventListener('fullscreenchange', () => { if (!document.fullscreenElement) setAmbient(false); });

  // ---- wiring
  const baseSwitch = window.switchTab;
  window.switchTab = function (t) {
    baseSwitch(t);
    $('tabExplore').classList.toggle('active', t === 'explore');
    $('paneExplore').style.display = t === 'explore' ? 'flex' : 'none';
    if (t === 'explore') { fillSelects(); renderGraph(); renderTraditions(); loadRange(); }
  };
  $('tabExplore').onclick = () => switchTab('explore');
  $('btnAmbient').onclick = () => setAmbient(true);
  $('ambientExit').onclick = () => setAmbient(false);
  $('btnSound').onclick = e => toggleSound(e.currentTarget);
  $('btnRadio').onclick = e => toggleRadio(e.currentTarget);
  $('wsSend').onclick = async () => {
    const d = await post('/api/gardener/whisper', { resident_id: $('wsWho').value, message: $('wsMsg').value, gift: $('wsGift').value });
    if (d) { $('wsReply').textContent = `${d.event.resident_name}：${d.event.say || '（沉默）'}`; $('wsMsg').value = $('wsGift').value = ''; window.poll(); }
  };
  $('cmdSend').onclick = async () => {
    const d = await post('/api/gardener/command', { text: $('cmdText').value });
    if (d) { toast('已执行: ' + d.actions.map(a => a.type).join(', ')); $('cmdText').value = ''; window.poll(); }
  };
  $('stCreate').onclick = async () => {
    const d = await post('/api/residents', { name: $('stName').value, persona: $('stPersona').value, color: $('stColor').value,
      zone_id: $('stZone').value, visitor_days: $('stVisitor').checked ? 2 : 0 });
    if (d) { $('stName').value = $('stPersona').value = ''; window.poll(); }
  };
  $('ttSlider').oninput = e => scrub(+e.target.value);
  $('ttLive').onclick = () => { replay = false; $('ttLabel').textContent = '实时'; window.poll(); };
  for (const fmt of ['md', 'html']) $('exp_' + fmt).onclick = () => window.open(`/api/export/day/${state?.sim_day || 1}?fmt=${fmt}`, '_blank');
})();
