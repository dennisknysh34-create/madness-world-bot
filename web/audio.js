(() => {
  let ctx = null;
  let masterGain = null;
  let ambientGain = null;
  let sfxGain = null;
  let ambientRunning = false;
  let chimeTimer = null;
  let customAudioEl = null;
  let customAmbientUrl = "";
  let unlocked = false;
  let synthNodes = [];

  function getSettings() {
    if (window.GameSettings) return window.GameSettings.get();
    return { musicEnabled: true, musicVolume: 0.45, sfxEnabled: true };
  }

  function ensureContext() {
    if (ctx) return ctx;
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return null;
    ctx = new AudioCtx();

    masterGain = ctx.createGain();
    masterGain.gain.value = 1.0;
    masterGain.connect(ctx.destination);

    ambientGain = ctx.createGain();
    ambientGain.gain.value = 0.0001;
    ambientGain.connect(masterGain);

    sfxGain = ctx.createGain();
    sfxGain.gain.value = 0.32;
    sfxGain.connect(masterGain);

    return ctx;
  }

  function createNoiseBuffer(audioCtx, seconds = 4) {
    const length = Math.floor(audioCtx.sampleRate * seconds);
    const buffer = audioCtx.createBuffer(1, length, audioCtx.sampleRate);
    const data = buffer.getChannelData(0);
    let lastOut = 0.0;
    // Мягкий коричневый (глубокий) шум для эффекта подземного ветра/океана
    for (let i = 0; i < length; i++) {
      const white = Math.random() * 2 - 1;
      data[i] = (lastOut + 0.02 * white) / 1.02;
      lastOut = data[i];
      data[i] *= 2.4;
    }
    return buffer;
  }

  function startProceduralAmbient() {
    if (ambientRunning) return;
    const audioCtx = ensureContext();
    if (!audioCtx) return;

    ambientRunning = true;
    synthNodes = [];

    // Общий тёмный фильтр для густых обволакивающих пэдов (D Phrygian / Lovecraftian drone)
    const padFilter = audioCtx.createBiquadFilter();
    padFilter.type = "lowpass";
    padFilter.frequency.value = 260;
    padFilter.Q.value = 2.2;
    padFilter.connect(ambientGain);

    // Медленное "дыхание" фильтра
    const filterLfo = audioCtx.createOscillator();
    const filterLfoGain = audioCtx.createGain();
    filterLfo.type = "sine";
    filterLfo.frequency.value = 0.065;
    filterLfoGain.gain.value = 120;
    filterLfo.connect(filterLfoGain);
    filterLfoGain.connect(padFilter.frequency);
    filterLfo.start();
    synthNodes.push(filterLfo, filterLfoGain, padFilter);

    // 4 расстроенных голоса мрачного дрона (D1, D2, A1, Eb2 — лёгкое мистическое напряжение)
    const voices = [
      { freq: 36.71, type: "sine", gain: 0.34, detune: -4 },     // D1 саб-бас
      { freq: 73.42, type: "triangle", gain: 0.14, detune: 5 },  // D2 основа
      { freq: 110.0, type: "sine", gain: 0.11, detune: -6 },     // A2 квинта
      { freq: 155.56, type: "sine", gain: 0.055, detune: 9 },    // Eb3 фригийская секунда
    ];

    voices.forEach((v, idx) => {
      const osc = audioCtx.createOscillator();
      const vGain = audioCtx.createGain();
      osc.type = v.type;
      osc.frequency.value = v.freq;
      osc.detune.value = v.detune;
      vGain.gain.value = v.gain;

      // Микро-дрейф высоты для "живого" оркестрового гула
      const lfo = audioCtx.createOscillator();
      const lfoG = audioCtx.createGain();
      lfo.type = "sine";
      lfo.frequency.value = 0.04 + idx * 0.017;
      lfoG.gain.value = 7 + idx * 3;
      lfo.connect(lfoG);
      lfoG.connect(osc.detune);

      osc.connect(vGain);
      vGain.connect(padFilter);
      osc.start();
      lfo.start();
      synthNodes.push(osc, vGain, lfo, lfoG);
    });

    // Атмосферный шёпот ветра / глубины океана
    const noiseSrc = audioCtx.createBufferSource();
    noiseSrc.buffer = createNoiseBuffer(audioCtx, 6);
    noiseSrc.loop = true;

    const windFilter = audioCtx.createBiquadFilter();
    windFilter.type = "bandpass";
    windFilter.frequency.value = 320;
    windFilter.Q.value = 3.5;

    const windLfo = audioCtx.createOscillator();
    const windLfoG = audioCtx.createGain();
    windLfo.type = "sine";
    windLfo.frequency.value = 0.09;
    windLfoG.gain.value = 170;
    windLfo.connect(windLfoG);
    windLfoG.connect(windFilter.frequency);

    const windGain = audioCtx.createGain();
    windGain.gain.value = 0.14;

    noiseSrc.connect(windFilter);
    windFilter.connect(windGain);
    windGain.connect(ambientGain);
    noiseSrc.start();
    windLfo.start();
    synthNodes.push(noiseSrc, windFilter, windLfo, windLfoG, windGain);

    // Периодические далёкие храмовые переливы / колокола бездны
    const scaleNotes = [293.66, 311.13, 349.23, 440.0, 466.16, 587.33]; // D minor / Phrygian
    const scheduleChime = () => {
      if (!ambientRunning) return;
      const delayMs = 6500 + Math.random() * 8500;
      chimeTimer = setTimeout(() => {
        if (!ambientRunning || !ctx || document.hidden) {
          scheduleChime();
          return;
        }
        const st = getSettings();
        if (st.musicEnabled && st.musicVolume > 0.01) {
          playDarkChime(scaleNotes[Math.floor(Math.random() * scaleNotes.length)]);
        }
        scheduleChime();
      }, delayMs);
    };
    scheduleChime();
  }

  function playDarkChime(freq) {
    if (!ctx || !ambientGain) return;
    const now = ctx.currentTime;
    const osc = ctx.createOscillator();
    const overtone = ctx.createOscillator();
    const g = ctx.createGain();
    const filter = ctx.createBiquadFilter();

    osc.type = "sine";
    osc.frequency.setValueAtTime(freq, now);
    overtone.type = "triangle";
    overtone.frequency.setValueAtTime(freq * 1.503, now); // слегка мрачный обертон

    filter.type = "lowpass";
    filter.frequency.setValueAtTime(900, now);
    filter.frequency.exponentialRampToValueAtTime(180, now + 5.2);

    g.gain.setValueAtTime(0.0001, now);
    g.gain.linearRampToValueAtTime(0.075, now + 0.35);
    g.gain.exponentialRampToValueAtTime(0.0001, now + 5.6);

    osc.connect(filter);
    overtone.connect(filter);
    filter.connect(g);
    g.connect(ambientGain);

    osc.start(now);
    overtone.start(now);
    osc.stop(now + 5.8);
    overtone.stop(now + 5.8);
  }

  function stopProceduralAmbient() {
    ambientRunning = false;
    if (chimeTimer) {
      clearTimeout(chimeTimer);
      chimeTimer = null;
    }
    synthNodes.forEach((n) => {
      try { if (typeof n.stop === "function") n.stop(); } catch (_) {}
      try { if (typeof n.disconnect === "function") n.disconnect(); } catch (_) {}
    });
    synthNodes = [];
  }

  function syncAudioState() {
    const st = getSettings();
    const vol = st.musicEnabled && !document.hidden ? Math.max(0, Math.min(1, st.musicVolume)) : 0;

    if (customAmbientUrl) {
      if (!customAudioEl) {
        customAudioEl = new Audio(customAmbientUrl);
        customAudioEl.loop = true;
      }
      customAudioEl.volume = vol;
      if (unlocked && vol > 0) {
        customAudioEl.play().catch(() => {});
      } else {
        customAudioEl.pause();
      }
      if (ambientRunning) stopProceduralAmbient();
      return;
    }

    if (!unlocked) return;
    const audioCtx = ensureContext();
    if (!audioCtx || !ambientGain) return;

    if (vol > 0.005) {
      if (audioCtx.state === "suspended") {
        audioCtx.resume().catch(() => {});
      }
      if (!ambientRunning) startProceduralAmbient();
      const now = audioCtx.currentTime;
      ambientGain.gain.cancelScheduledValues(now);
      ambientGain.gain.setTargetAtTime(vol * 0.42, now, 0.35);
    } else if (ambientRunning) {
      const now = audioCtx.currentTime;
      ambientGain.gain.cancelScheduledValues(now);
      ambientGain.gain.setTargetAtTime(0.0001, now, 0.25);
    }
  }

  function unlock() {
    if (unlocked) {
      syncAudioState();
      return;
    }
    unlocked = true;
    const audioCtx = ensureContext();
    if (audioCtx && audioCtx.state === "suspended") {
      audioCtx.resume().catch(() => {});
    }
    syncAudioState();
  }

  function setCustomAmbientUrl(url) {
    const next = String(url || "").trim();
    if (next === customAmbientUrl) return;
    customAmbientUrl = next;
    if (customAudioEl) {
      customAudioEl.pause();
      customAudioEl = null;
    }
    syncAudioState();
  }

  /* Короткие ненавязчивые звуки действий (SFX) */
  function playSfx(kind) {
    const st = getSettings();
    if (!st.sfxEnabled || !unlocked) return;
    const audioCtx = ensureContext();
    if (!audioCtx || !sfxGain) return;
    if (audioCtx.state === "suspended") audioCtx.resume().catch(() => {});

    const now = audioCtx.currentTime;
    const osc = audioCtx.createOscillator();
    const g = audioCtx.createGain();

    if (kind === "play") {
      osc.type = "triangle";
      osc.frequency.setValueAtTime(220, now);
      osc.frequency.exponentialRampToValueAtTime(340, now + 0.09);
      g.gain.setValueAtTime(0.001, now);
      g.gain.linearRampToValueAtTime(0.18, now + 0.015);
      g.gain.exponentialRampToValueAtTime(0.001, now + 0.12);
      osc.connect(g); g.connect(sfxGain);
      osc.start(now); osc.stop(now + 0.13);
    } else if (kind === "buy") {
      osc.type = "sine";
      osc.frequency.setValueAtTime(520, now);
      osc.frequency.setValueAtTime(740, now + 0.06);
      g.gain.setValueAtTime(0.001, now);
      g.gain.linearRampToValueAtTime(0.16, now + 0.015);
      g.gain.exponentialRampToValueAtTime(0.001, now + 0.22);
      osc.connect(g); g.connect(sfxGain);
      osc.start(now); osc.stop(now + 0.24);
    } else if (kind === "combo") {
      [440, 554.37, 659.25].forEach((f, i) => {
        const o = audioCtx.createOscillator();
        const gg = audioCtx.createGain();
        o.type = "sine";
        o.frequency.setValueAtTime(f, now + i * 0.055);
        gg.gain.setValueAtTime(0.001, now + i * 0.055);
        gg.gain.linearRampToValueAtTime(0.14, now + i * 0.055 + 0.02);
        gg.gain.exponentialRampToValueAtTime(0.001, now + i * 0.055 + 0.35);
        o.connect(gg); gg.connect(sfxGain);
        o.start(now + i * 0.055); o.stop(now + i * 0.055 + 0.38);
      });
    } else if (kind === "hit") {
      osc.type = "sawtooth";
      osc.frequency.setValueAtTime(140, now);
      osc.frequency.exponentialRampToValueAtTime(42, now + 0.22);
      const filt = audioCtx.createBiquadFilter();
      filt.type = "lowpass";
      filt.frequency.setValueAtTime(420, now);
      g.gain.setValueAtTime(0.001, now);
      g.gain.linearRampToValueAtTime(0.28, now + 0.015);
      g.gain.exponentialRampToValueAtTime(0.001, now + 0.25);
      osc.connect(filt); filt.connect(g); g.connect(sfxGain);
      osc.start(now); osc.stop(now + 0.27);
    } else if (kind === "heal") {
      osc.type = "sine";
      osc.frequency.setValueAtTime(392, now);
      osc.frequency.exponentialRampToValueAtTime(587.33, now + 0.22);
      g.gain.setValueAtTime(0.001, now);
      g.gain.linearRampToValueAtTime(0.14, now + 0.03);
      g.gain.exponentialRampToValueAtTime(0.001, now + 0.32);
      osc.connect(g); g.connect(sfxGain);
      osc.start(now); osc.stop(now + 0.34);
    }
  }

  document.addEventListener("pointerdown", unlock, { passive: true });
  document.addEventListener("visibilitychange", syncAudioState);

  if (window.GameSettings) {
    window.GameSettings.subscribe(syncAudioState);
  }

  window.GameAudio = {
    unlock,
    sync: syncAudioState,
    setCustomAmbientUrl,
    playSfx,
  };
})();
