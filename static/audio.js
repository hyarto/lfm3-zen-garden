/* Zero-asset Web Audio soundscape + "radio mode" narration through the existing TTS endpoint. */
(() => {
  let ac = null, rainGain, waterGain, timer = null, radio = false;
  let lastChron = null, lastEvent = 0, lastSpoke = 0, lastBell = null;
  const MOOD_EMOTION = { warm: 'warm', cozy: 'warm', happy: 'playful', amused: 'playful', curious: 'playful', proud: 'dry', inspired: 'warm', pleased: 'tender', calm: 'auto' };

  function noise(freq, type) {
    const buf = ac.createBuffer(1, ac.sampleRate * 2, ac.sampleRate);
    const d = buf.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    const src = ac.createBufferSource(); src.buffer = buf; src.loop = true;
    const f = ac.createBiquadFilter(); f.type = type; f.frequency.value = freq;
    const g = ac.createGain(); g.gain.value = 0;
    src.connect(f).connect(g).connect(ac.destination); src.start();
    return g;
  }
  function ping(freq, vol, dur, when = 0) {
    const o = ac.createOscillator(), g = ac.createGain(), t = ac.currentTime + when;
    o.frequency.value = freq; o.connect(g).connect(ac.destination);
    g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.start(t); o.stop(t + dur);
  }
  const bell = () => [196, 392.8, 527, 783].forEach((f, i) => ping(f, 0.14 / (i + 1), 5 - i));

  function update() {
    if (!ac || !state) return;
    const w = state.weather, t = ac.currentTime;
    rainGain.gain.setTargetAtTime(w === 'rain' ? 0.09 : w === 'sunshower' ? 0.05 : 0, t, 1);
    waterGain.gain.setTargetAtTime(0.012 + 0.01 * Math.random(), t, 0.6);
    const chime = state.zones.find(z => z.id === 'bamboo_path')?.state.chime;
    if (chime === 'chiming' && Math.random() < 0.35)
      [0, 0.18].forEach(d => ping([1047, 1175, 1319, 1568, 1760][Math.floor(Math.random() * 5)], 0.035, 1.8, d));
  }

  window.toggleSound = async function (btn) {
    if (ac) { clearInterval(timer); await ac.close(); ac = null; }
    else {
      ac = new (window.AudioContext || window.webkitAudioContext)();
      rainGain = noise(1800, 'highpass'); waterGain = noise(320, 'lowpass');
      timer = setInterval(update, 1000);
    }
    btn.classList.toggle('active', !!ac);
  };
  window.toggleRadio = function (btn) {
    radio = !radio;
    lastChron = state?.chronicles?.[0]?.created_at ?? null;
    lastEvent = events[0]?.id || 0;
    btn.classList.toggle('active', radio);
    toast(radio ? '📻 电台模式开启：日报与精彩发言将自动朗读' : '📻 电台模式关闭');
  };

  // called by explore.js after every refresh
  window.onGardenRefresh = function () {
    const b = (state?.notices || []).find(n => n.author === 'Temple Bell');
    if (b && lastBell !== null && b.id > lastBell && ac) bell();
    if (state) lastBell = b ? b.id : 0;
    if (!radio || !state || Date.now() - lastSpoke < 20000) return;
    const aud = document.getElementById('ttsAudio');
    if (!aud.paused && !aud.ended) return;
    const c = state.chronicles?.[0];
    if (c && c.created_at !== lastChron) {
      lastChron = c.created_at; lastSpoke = Date.now();
      speakText(`${c.headline}. ${c.summary}`, 'warm');
      return;
    }
    const e = events.find(e => e.id > lastEvent && e.say && ['whisper', 'reply', 'start_ritual'].includes(e.action_type));
    if (e) {
      lastSpoke = Date.now();
      const mood = state.residents.find(r => r.id === e.resident_id)?.mood;
      speakText(e.say, MOOD_EMOTION[mood] || 'auto');
    }
    lastEvent = events[0]?.id || lastEvent;
  };
})();
