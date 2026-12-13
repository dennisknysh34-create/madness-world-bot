(() => {
  let ctx = null;
  let noiseBuf = null;
  let customAudioEl = null;
  let customAmbientUrl = "";
  let customSfxUrls = {};
  const sfxAudioPool = {};
  let unlocked = false;

  function getSettings() {
    if (window.GameSettings) return window.GameSettings.get();
    return { musicEnabled: true, musicVolume: 0.45, sfxEnabled: true };
  }

  function ensureContext() {
    if (ctx) return ctx;
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return null;
    ctx = new AudioCtx();
    return ctx;
  }

  function getWhiteNoiseBuffer(audioCtx) {
    if (noiseBuf && noiseBuf.sampleRate === audioCtx.sampleRate) return noiseBuf;
    const len = Math.floor(audioCtx.sampleRate * 0.4);
    const buf = audioCtx.createBuffer(1, len, audioCtx.sampleRate);
    const data = buf.getChannelData(0);
    for (let i = 0; i < len; i++) {
      data[i] = Math.random() * 2 - 1;
    }
    noiseBuf = buf;
    return buf;
  }

  function syncAudioState() {
    const st = getSettings();
    const vol = st.musicEnabled && !document.hidden ? Math.max(0, Math.min(1, st.musicVolume)) : 0;

    if (!customAmbientUrl) {
      if (customAudioEl) customAudioEl.pause();
      return;
    }

    if (!customAudioEl) {
      customAudioEl = new Audio(customAmbientUrl);
      customAudioEl.loop = true;
      customAudioEl.preload = "auto";
    }
    customAudioEl.volume = vol;

    if (unlocked && vol > 0.005) {
      customAudioEl.play().catch(() => {});
    } else {
      customAudioEl.pause();
    }
  }

  function unlock() {
    if (!unlocked) {
      unlocked = true;
    }
    if (ctx && ctx.state === "suspended") {
      ctx.resume().catch(() => {});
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

  function setCustomSfxUrls(map) {
    if (!map || typeof map !== "object") return;
    customSfxUrls = { ...map };
    Object.keys(customSfxUrls).forEach((k) => {
      const a = new Audio(customSfxUrls[k]);
      a.preload = "auto";
      sfxAudioPool[k] = a;
    });
  }

  function hasAmbientTrack() {
    return Boolean(customAmbientUrl);
  }

  /* Сухой тихий фоли-щелчок бумаги (чистый фильтрованный шум, 0 осцилляторов) */
  function playPaperSlide(audioCtx, startOffset = 0, gainVal = 0.09, freq = 2100) {
    const now = audioCtx.currentTime + startOffset;
    const src = audioCtx.createBufferSource();
    src.buffer = getWhiteNoiseBuffer(audioCtx);

    const bp = audioCtx.createBiquadFilter();
    bp.type = "bandpass";
    bp.frequency.setValueAtTime(freq, now);
    bp.frequency.exponentialRampToValueAtTime(freq * 0.55, now + 0.065);
    bp.Q.value = 0.75;

    const g = audioCtx.createGain();
    g.gain.setValueAtTime(0.0001, now);
    g.gain.linearRampToValueAtTime(gainVal, now + 0.009);
    g.gain.exponentialRampToValueAtTime(0.0001, now + 0.072);

    src.connect(bp);
    bp.connect(g);
    g.connect(audioCtx.destination);
    src.start(now, Math.random() * 0.15, 0.08);
  }

  /* Глухой приглушённый удар по столу для атак */
  function playMutedThud(audioCtx) {
    const now = audioCtx.currentTime;
    const osc = audioCtx.createOscillator();
    const g = audioCtx.createGain();
    osc.type = "sine";
    osc.frequency.setValueAtTime(78, now);
    osc.frequency.exponentialRampToValueAtTime(32, now + 0.14);

    g.gain.setValueAtTime(0.001, now);
    g.gain.linearRampToValueAtTime(0.22, now + 0.012);
    g.gain.exponentialRampToValueAtTime(0.0001, now + 0.16);

    osc.connect(g);
    g.connect(audioCtx.destination);
    osc.start(now);
    osc.stop(now + 0.17);

    // Короткий глухой шум удара
    const src = audioCtx.createBufferSource();
    src.buffer = getWhiteNoiseBuffer(audioCtx);
    const lp = audioCtx.createBiquadFilter();
    lp.type = "lowpass";
    lp.frequency.setValueAtTime(240, now);
    const ng = audioCtx.createGain();
    ng.gain.setValueAtTime(0.001, now);
    ng.gain.linearRampToValueAtTime(0.11, now + 0.01);
    ng.gain.exponentialRampToValueAtTime(0.0001, now + 0.11);

    src.connect(lp);
    lp.connect(ng);
    ng.connect(audioCtx.destination);
    src.start(now, 0, 0.12);
  }

  function playSfx(kind) {
    const st = getSettings();
    if (!st.sfxEnabled || !unlocked) return;

    // 1. Если загружен реальный аудиофайл web/sfx/<kind>.mp3 — играем его
    if (customSfxUrls[kind]) {
      try {
        const base = sfxAudioPool[kind];
        const inst = base ? base.cloneNode() : new Audio(customSfxUrls[kind]);
        inst.volume = 0.65;
        inst.play().catch(() => {});
        return;
      } catch (_) {}
    }

    // 2. Минималистичный сухой фоли-фоллбэк без 8-битных писков
    const audioCtx = ensureContext();
    if (!audioCtx) return;
    if (audioCtx.state === "suspended") audioCtx.resume().catch(() => {});

    if (kind === "play") {
      playPaperSlide(audioCtx, 0, 0.09, 2200);
    } else if (kind === "buy") {
      playPaperSlide(audioCtx, 0, 0.075, 2500);
      playPaperSlide(audioCtx, 0.065, 0.085, 1750);
    } else if (kind === "hit") {
      playMutedThud(audioCtx);
    }
    // Для combo и heal без реальных сэмплов лучше тишина, чем дешёвый синтезаторный перезвон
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
    setCustomSfxUrls,
    hasAmbientTrack,
    playSfx,
  };
})();