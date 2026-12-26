/* 居民档案: profile view, edit / new-resident form and goals.
   DOM APIs only (names and personas are user text). Forms live in a <dialog> appended to <body>,
   so the per-tick refresh of the pane never wipes what is being typed. */
(() => {
  const el = (tag, cls, text) => {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  };
  const button = (text, onclick, cls) => {
    const b = el('button', cls, text);
    b.type = 'button';
    b.onclick = onclick;
    return b;
  };
  const card = (title, ...children) => {
    const c = el('div', 'chron-card pf-card');
    if (title) c.append(el('div', 'pf-title', title));
    c.append(...children.filter(Boolean));
    return c;
  };
  const row = (...children) => {
    const r = el('div', 'dock-row');
    r.append(...children.filter(Boolean));
    return r;
  };
  const pane = () => document.getElementById('paneSoul');
  let options = [];

  async function api(url, body, method = 'POST') {
    try {
      const r = await fetch(url, { method, headers: { 'Content-Type': 'application/json' }, body: body && JSON.stringify(body) });
      const d = await r.json().catch(() => ({}));
      if (r.ok) return d;
      const detail = Array.isArray(d.detail) ? d.detail.map(x => x.msg).join('; ') : d.detail;
      return { error: detail || `HTTP ${r.status}` };
    } catch (e) { return { error: e.message }; }
  }

  async function loadOptions() {
    if (!options.length) options = (await api('/api/goal_options', null, 'GET')).actions || [];
    return options;
  }

  async function refresh(resId) {
    await window.poll();
    if (resId) { selectedResId = resId; renderRoster(); switchTab('soul'); await window.loadSoul(resId); }
  }

  // ---------------------------------------------------------------- dialog
  function field(label, value = '', { max, area, type = 'text', placeholder = '' } = {}) {
    const wrap = el('label', 'pf-field');
    const input = el(area ? 'textarea' : 'input');
    if (!area) input.type = type;
    if (max) input.maxLength = max;
    input.placeholder = placeholder;
    input.value = value;
    wrap.append(el('span', '', label), input);
    return { wrap, input };
  }
  function select(label, choices, value) {
    const wrap = el('label', 'pf-field');
    const input = el('select');
    input.append(...choices.map(([v, t]) => new Option(t, v)));
    if (value != null) input.value = value;
    wrap.append(el('span', '', label), input);
    return { wrap, input };
  }
  const pair = (a, b) => { const g = el('div', 'pf-pair'); g.append(a.wrap, b.wrap); return g; };

  function openDialog(title, nodes, submitText, onSubmit) {
    document.getElementById('pfDialog')?.remove();
    const dlg = el('dialog', 'pf-dialog');
    dlg.id = 'pfDialog';
    const form = el('form');
    const error = el('div', 'pf-error');
    error.setAttribute('role', 'alert');
    const ok = el('button', 'jade', submitText);
    ok.type = 'submit';
    const actions = row(button('取消', () => dlg.close()), ok);
    actions.classList.add('pf-actions');
    form.append(el('h3', '', title), ...nodes, error, actions);
    form.onsubmit = async e => {
      e.preventDefault();
      ok.disabled = true;
      error.textContent = '';
      const problem = await onSubmit();
      ok.disabled = false;
      if (problem) error.textContent = '失败：' + problem;
      else dlg.close();
    };
    dlg.append(form);
    dlg.onclose = () => dlg.remove();
    document.body.append(dlg);
    dlg.showModal();
  }

  // ---------------------------------------------------------------- goal form fields
  function goalFields(goal = {}) {
    const title = field('目标（想让 TA 做成什么）', goal.title || '', { max: 100, placeholder: '如：把锦鲤喂胖一点' });
    const purpose = field('目的（为什么，可留空）', goal.purpose || '', { max: 100, placeholder: '如：茶眠说它们太瘦了' });
    const action = select('怎样算进度', [['', '开放目标：只影响言行，由园丁判定完成'],
      ...options.map(o => [o.id, o.label_zh])], goal.action || '');
    const zone = select('要去的地方', state.zones.map(z => [z.id, z.name_zh]), goal.zone_id || undefined);
    const target = field('需要做成几次（1–20）', goal.target || 3, { type: 'number' });
    Object.assign(target.input, { min: 1, max: 20 });
    const sync = () => {
      zone.wrap.hidden = action.input.value !== 'visit';
      target.wrap.hidden = ['', 'visit'].includes(action.input.value);
    };
    action.input.onchange = sync;
    sync();
    return {
      title, nodes: [title.wrap, purpose.wrap, action.wrap, zone.wrap, target.wrap],
      value: () => ({ title: title.input.value.trim(), purpose: purpose.input.value, action: action.input.value,
        zone_id: zone.input.value, target: Number(target.input.value) || 1 }),
    };
  }

  async function openGoal(res, current) {
    await loadOptions();
    const g = goalFields(current);
    g.title.input.required = true;
    openDialog(`🎯 给 ${res.name_zh} 设置目标`, g.nodes, '交给 TA', async () => {
      const d = await api(`/api/residents/${res.id}/goal`, g.value());
      if (d.error) return d.error;
      toast(`🎯 ${res.name_zh} 收到了新目标`);
      refresh(res.id);
    });
  }

  // ---------------------------------------------------------------- create / edit
  async function openProfile(res) {
    await loadOptions();
    const creating = !res;
    const v = res || { color: '#facc15' };
    const f = {
      name_zh: field('名字（中文）', v.name_zh, { max: 30 }), name_en: field('Name (English)', v.name_en, { max: 30 }),
      role_zh: field('身份（中文）', v.role_zh, { max: 40 }), role_en: field('Role (English)', v.role_en, { max: 40 }),
      persona_zh: field('性格（中文模式下模型读这一栏）', v.persona_zh, { max: 300, area: true }),
      persona_en: field('Personality (read in English mode)', v.persona_en, { max: 300, area: true }),
      quirk_zh: field('小怪癖（中文）', v.quirk_zh, { max: 160 }), quirk_en: field('Quirk (English)', v.quirk_en, { max: 160 }),
      color: field('代表色', v.color, { type: 'color' }),
    };
    const hint = el('div', 'pf-hint', `居民当前说${state.lang === 'zh' ? '中文' : '英文'}。` +
      (creating ? '名字和性格至少填中文或英文一种，另一种留空会照抄。' : '两种语言分开保存，只改一栏不会改另一栏。'));
    const nodes = [hint, pair(f.name_zh, f.name_en), pair(f.role_zh, f.role_en), f.persona_zh.wrap, f.persona_en.wrap,
      pair(f.quirk_zh, f.quirk_en), f.color.wrap];
    let zone, visitor, goal;
    if (creating) {
      zone = select('出现在哪里', state.zones.map(z => [z.id, z.name_zh]), 'tea_pavilion');
      visitor = el('input');
      visitor.type = 'checkbox';
      const check = el('label', 'pf-check');
      check.append(visitor, document.createTextNode(' 只是旅人（住 2 天后离开）'));
      goal = goalFields();
      const more = el('details', 'pf-more');
      more.append(el('summary', '', '🎯 顺便给 TA 一个目标（可选）'), ...goal.nodes);
      nodes.push(zone.wrap, check, more);
    } else {
      for (const k of ['name_zh', 'name_en', 'role_zh', 'role_en', 'persona_zh', 'persona_en']) f[k].input.required = true;
    }
    const values = () => Object.fromEntries(Object.entries(f).map(([k, x]) => [k, x.input.value.trim()]));

    openDialog(creating ? '🧑‍🎨 邀请新居民' : `✏️ 编辑 ${res.name_zh} 的档案`, nodes, creating ? '邀请入园' : '保存', async () => {
      const x = values();
      if (!creating) {
        const d = await api(`/api/residents/${res.id}`, x, 'PATCH');
        if (d.error) return d.error;
        const [read, unread] = state.lang === 'zh' ? ['persona_zh', 'persona_en'] : ['persona_en', 'persona_zh'];
        toast(x[unread] !== res[unread] && x[read] === res[read]
          ? `✅ 已保存。注意：居民现在说${state.lang === 'zh' ? '中文' : '英文'}，这次改的性格要切换语言后才生效`
          : '✅ 档案已保存，下一拍生效');
        refresh(res.id);
        return;
      }
      const name = x.name_en || x.name_zh, persona = x.persona_en || x.persona_zh;
      if (!name || !persona) return '请填写名字和性格';
      const d = await api('/api/residents', {
        name, persona, name_zh: x.name_zh || name, persona_zh: x.persona_zh || persona,
        role: x.role_en || x.role_zh, role_zh: x.role_zh || x.role_en,
        quirk: x.quirk_en || x.quirk_zh, quirk_zh: x.quirk_zh || x.quirk_en,
        color: x.color, zone_id: zone.input.value, visitor_days: visitor.checked ? 2 : 0,
      });
      if (d.error) return d.error;
      const wanted = goal.value();
      if (wanted.title) {
        const g = await api(`/api/residents/${d.resident.id}/goal`, wanted);
        if (g.error) toast('居民已入园，但目标没有设置成功：' + g.error);
      }
      toast(`🧑‍🎨 ${d.resident.name_zh} 入园了`);
      refresh(d.resident.id);
    });
  }

  // ---------------------------------------------------------------- pane
  const newButton = () => button(`＋ 新居民（${state.residents.length}/10）`, () => openProfile(null), 'jade pf-new');

  function goalCard(res, goals) {
    const active = goals.find(g => g.status === 'active');
    const c = card('🎯 目标');
    if (active) {
      const head = el('div', 'pf-goal', active.title);
      c.append(head);
      if (active.purpose) c.append(el('div', 'pf-hint', `目的：${active.purpose}`));
      if (active.action) {
        const label = options.find(o => o.id === active.action)?.label_zh || active.action;
        const where = active.action === 'visit' ? state.zones.find(z => z.id === active.zone_id)?.name_zh : '';
        const bar = el('progress');
        bar.max = active.target;
        bar.value = active.progress;
        c.append(el('div', 'pf-hint', `${label}${where ? '：' + where : ''} · ${active.progress}/${active.target}`), bar);
      } else c.append(el('div', 'pf-hint', '开放目标：完成与否由你判定'));
      const finish = status => async () => {
        const d = await api(`/api/residents/${res.id}/goal/finish`, { status });
        if (d.error) toast('失败：' + d.error);
        else refresh(res.id);
      };
      c.append(row(button('✅ 标记完成', finish('done')), button('放弃', finish('dropped')),
        button('换一个', () => openGoal(res))));
    } else {
      c.append(row(button('🎯 设置目标', () => openGoal(res), 'jade')));
    }
    for (const g of goals.filter(g => g.status !== 'active').slice(0, 5)) {
      c.append(el('div', 'pf-line', `${g.status === 'done' ? '✅' : '✖️'} Day ${g.end_day} · ${g.title}`));
    }
    return c;
  }

  function render(d) {
    const r = d.resident;
    const zh = state.lang === 'zh';
    const name = id => state.residents.find(x => x.id === id)?.name_zh || id;
    const dot = el('span', 'res-dot');
    dot.style.background = r.color;
    const head = el('div', 'res-head');
    head.append(dot, el('strong', '', `${r.name_zh} · ${r.name_en}`), el('span', 'tag', `${r.role_zh} / ${r.role_en}`));
    const quirk = zh ? r.quirk_zh : r.quirk_en;
    const other = el('details', 'pf-hint');
    other.append(el('summary', '', zh ? 'English' : '中文'), el('div', '', zh ? r.persona_en : r.persona_zh),
      el('div', '', zh ? r.quirk_en : r.quirk_zh));
    const retire = async () => {
      if (!confirm(`送别 ${r.name_zh}？`)) return;
      const d2 = await api(`/api/residents/${r.id}`, null, 'DELETE');
      if (d2.error) return toast('失败：' + d2.error);
      selectedResId = null;
      await window.poll();
      showEmpty();
    };
    const reset = async () => {
      if (!confirm(`把 ${r.name_zh} 的档案恢复成最初设定？`)) return;
      const d2 = await api(`/api/residents/${r.id}/reset`);
      if (d2.error) return toast('失败：' + d2.error);
      toast('↺ 已恢复原设定');
      refresh(r.id);
    };

    const list = (title, items, empty) => card(title, ...(items.length ? items : [el('div', 'pf-hint', empty)]));
    pane().replaceChildren(
      newButton(),
      card('', head,
        el('div', 'pf-persona', zh ? r.persona_zh : r.persona_en),
        quirk ? el('div', 'pf-quirk', `小怪癖：${quirk}`) : null,
        other,
        r.last_thought ? el('div', 'ev-thought', `最近内心独白：${r.last_thought}`) : null,
        row(button('✏️ 编辑档案', () => openProfile(r)),
          r.is_custom ? button('👋 送别', retire) : button('↺ 恢复原设定', reset))),
      goalCard(r, d.goals || []),
      list('🧠 长期记忆（午夜梦境沉淀）', (d.memories || []).map(m => el('div', 'pf-line', `Day ${m.sim_day} · ${m.content}`)),
        '暂无长期记忆（经过午夜或点击编史后生成）'),
      list('🤝 邻里好感', (d.relationships || []).map(rl => {
        const line = el('div', 'pf-rel');
        const score = el('span', rl.affinity >= 0 ? 'pf-plus' : 'pf-minus', `${rl.affinity >= 0 ? '+' : ''}${rl.affinity}`);
        line.append(el('span', '', name(rl.res_b)), score);
        return line;
      }), '刚搬进来，尚未熟络'),
      list('📓 近期个人日记', (d.events || []).slice(0, 10).map(e => {
        const line = el('div', 'pf-line', `D${e.sim_day} ${e.sim_time} · ${e.action_detail}`);
        if (e.say) line.append(el('div', 'pf-say', `“${e.say}”`));
        return line;
      }), '还没有日记'),
    );
  }

  function showEmpty() {
    if (!state) return;
    pane().replaceChildren(newButton(), el('div', 'pf-hint', '点下面的居民或画布上的小人查看档案。'),
      row(...state.residents.map(r => {
        const b = button(r.name_zh, () => inspectResident(r.id));
        b.style.borderColor = r.color;
        return b;
      })));
  }

  // ---------------------------------------------------------------- wiring (replaces the read-only view in index.html)
  window.loadSoul = async function (resId) {
    await loadOptions();
    const d = await api(`/api/residents/${encodeURIComponent(resId)}`, null, 'GET');
    if (selectedResId !== resId) return; // another resident was picked meanwhile
    if (d.resident) return render(d);
    selectedResId = null; // they have left the garden
    showEmpty();
  };
  const baseRender = window.renderActivePane;
  window.renderActivePane = function () {
    if (state && curTab === 'soul' && !selectedResId) showEmpty();
    else baseRender();
  };
  const baseRoster = window.renderRoster;
  window.renderRoster = function () {
    baseRoster();
    const busy = new Set((state?.goals || []).map(g => g.resident_id));
    document.querySelectorAll('#rosterBar .res-chip').forEach((chip, i) => {
      if (busy.has(state.residents[i]?.id)) chip.querySelector('.res-head').append(el('span', '', '🎯'));
    });
  };
})();
