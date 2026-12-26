/* Map switcher and the 工作 tab. DOM text only: nothing from the server is parsed as HTML. */
(() => {
  const $ = id => document.getElementById(id);
  const el = (tag, cls, text) => Object.assign(document.createElement(tag), { className: cls || '', textContent: text ?? '' });
  const DUTY = { on: '上班中', before: '今天有班', off: '下班 / 休息', holiday: '园丁给假', suspended: '停工中' };
  const VERDICT = { diligent: '勤恳 👍', slacker: '摸鱼 🐟', lazy: '偷懒 💤', skipped: '请假没去 🙅', absent: '旷工 ❌' };
  // what they are doing about today's shift, right now
  const NOW = { work: '⚒️ 正在认真干活', slack_off: '🐟 正在摸鱼', nap_on_job: '💤 正在偷懒打盹' };
  function liveStatus(r, w) {
    if (w.duty !== 'on') return '';
    if (w.shift?.truant) return '🎈 翘班中';
    if (w.shift?.skipped) return '🙅 请假了';
    if (r.zone_id !== w.zone) return '❓ 还没到岗';
    const ev = events.find(e => e.resident_id === r.id && NOW[e.action_type] && e.tick === state.tick);  // global in index.html
    return NOW[ev?.action_type] || '📍 已到岗';
  }
  const zoneName = id => state.zones.find(z => z.id === id)?.name_zh || id;
  const mapOf = id => state.zones.find(z => z.id === id)?.map || 'garden';

  function showMap(id) {
    window.curMap = id;
    renderMapBar(true);
  }

  let barSig = '';
  function renderMapBar(force) {
    if (!state?.maps) return;
    const items = state.maps.map(m => [m, state.residents.filter(r => mapOf(r.zone_id) === m.id), mapOf(state.cat_zone) === m.id]);
    const sig = window.curMap + items.map(([m, rs, cat]) => `${m.id}:${rs.map(r => r.id)}:${cat}`).join('|');
    if (sig === barSig && !force) return;
    barSig = sig;
    $('mapBar').replaceChildren(...items.map(([m, rs, cat]) => {
      const b = el('button', window.curMap === m.id ? 'active' : '', `${m.icon} ${m.name_zh}${cat ? ' 🐈' : ''}`);
      b.dataset.map = m.id;
      for (const r of rs) {
        const dot = el('span', 'res-dot');
        dot.style.background = r.color;
        dot.title = r.name_zh;
        b.append(dot);
      }
      b.onclick = () => showMap(m.id);
      return b;
    }));
  }

  async function order(resident_id, kind, note) {
    const res = await fetch('/api/gardener/work', { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ resident_id, order: kind }) });
    toast(res.ok ? note : '指令没有送达');
    window.poll();
  }

  let paneSig = '';
  window.renderWork = function () {
    if (!state?.work) return;
    const sig = JSON.stringify([state.work, state.work_log?.[0]?.id,
      state.residents.map(r => [r.zone_id, liveStatus(r, state.work[r.id] || {})])]);
    if (sig === paneSig) return;
    paneSig = sig;
    const cards = [];
    for (const r of state.residents) {
      const w = state.work[r.id];
      if (!w) continue;
      const card = el('div', 'chron-card work-card');
      const head = el('div', 'ev-top');
      const who = el('span', 'ev-who');
      const dot = el('span', 'res-dot');
      dot.style.background = r.color;
      who.append(dot, el('span', '', `${r.name_zh} · ${w.title_zh}`));
      head.append(who, el('span', `tag duty-${w.duty}`, DUTY[w.duty] || w.duty));
      const place = el('button', 'work-link', `📍 ${zoneName(w.zone)}`);
      place.onclick = () => showMap(mapOf(w.zone));
      const meta = el('div', 'ev-meta', `班次 ${String(w.start).padStart(2, '0')}:00–${w.end}:00 · 掌柜 ${w.boss_zh} · 现在在 ${zoneName(r.zone_id)}`);
      const money = el('div', 'ev-act', `💰 ${w.coins} 文　口碑 ${w.rep}/100${w.rep < 30 ? '（停薪观察，工钱减半）' : ''}　连续勤恳 ${w.streak}${w.hungry ? '　🍚 没钱吃饭' : ''}`);
      const bar = el('div', 'rep-bar');
      const inner = el('i');
      inner.style.width = `${w.rep}%`;
      bar.append(inner);
      card.append(head, place, meta, money, bar);
      const now = liveStatus(r, w);
      if (now) card.insertBefore(el('div', 'work-now', now), place);
      if (w.shift) {
        const s = w.shift;
        card.append(el('div', 'ev-thought', `本班：干活 ${s.work} · 摸鱼 ${s.slack} · 偷懒 ${s.lazy} · 缺勤 ${s.absent}${s.caught ? ` · 被抓 ${s.caught}` : ''}${s.skipped ? ' · 已请假' : ''}`));
      }
      if (w.last) card.append(el('div', 'ev-thought', `上次（第${w.last.day}天）：${VERDICT[w.last.verdict]}，工钱 ${w.last.pay + w.last.bonus} 文`));
      const row = el('div', 'dock-row');
      for (const [kind, label, note] of [['urge', '📣 催工', `催了催${r.name_zh}`], ['holiday', '🏖️ 放假', `${r.name_zh}今天放假`], ['bonus', '🧧 打赏', `给了${r.name_zh} 10 文`]]) {
        const b = el('button', '', label);
        b.onclick = () => order(r.id, kind, note);
        row.append(b);
      }
      card.append(row);
      cards.push(card);
    }
    const log = el('div', 'chron-card');
    log.append(el('strong', '', '🧾 工钱账本'));
    const names = Object.fromEntries(state.residents.map(r => [r.id, r.name_zh]));
    for (const l of state.work_log || []) log.append(el('div', 'ev-meta', `第${l.sim_day}天 ${names[l.resident_id] || l.resident_id}：${VERDICT[l.verdict]} · +${l.pay} 文 · 口碑 ${l.rep}`));
    if (!state.work_log?.length) log.append(el('div', 'ev-thought', '还没有人下过班。'));
    $('paneWork').replaceChildren(...cards, log);
  };

  let zoneSig = '';
  function fillDropZones() {
    const sig = state.zones.map(z => z.id).join();
    if (sig === zoneSig) return;
    zoneSig = sig;
    const select = $('dropZone'), keep = select.value;
    select.replaceChildren(...state.maps.map(m => {
      const group = document.createElement('optgroup');
      group.label = m.name_zh;
      group.append(...state.zones.filter(z => z.map === m.id).map(z => new Option(z.name_zh, z.id)));
      return group;
    }));
    select.value = keep || 'tea_pavilion';
  }

  // picking a resident anywhere takes you to the map they are on
  const baseInspect = window.inspectResident;
  window.inspectResident = function (id) {
    const r = state?.residents.find(x => x.id === id);
    if (r) showMap(mapOf(r.zone_id));
    return baseInspect(id);
  };

  const baseRefresh = window.onGardenRefresh;
  window.onGardenRefresh = () => {
    baseRefresh?.();
    if (!state?.maps) return;
    renderMapBar();
    fillDropZones();
    if (curTab === 'work') window.renderWork();
  };
})();
