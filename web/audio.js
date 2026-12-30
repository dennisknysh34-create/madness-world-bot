(() => {
  let ctx = null;
  let noiseBuf = null;
  let customSfxUrls = {};
  const sfxAudioPool = {};
  let unlocked = false;

  // Контекстные треки: { ambient, lobby, battle, campaign, cmp_act1..4, cmp_boss_p2 }
  let musicTracks = {};
  let currentContext = "lobby";
  let activeAudio = null;
  let activeUrl = "";
  let fadingAudio = null;
  let fadeRaf = 0;

  const CROSSFADE_MS = 650;

  function getSettings() {
    if (window.GameSettings) return window.GameSettings.get();
    return { musicEnabled: true, musicVolume: 0.45, sfxEnabled: true };
  }

  function targetMusicVolume() {
    const st = getSettings();
    if (!st.musicEnabled || document.hidden) return 0;
    return Math.max(0, Math.min(1, Number(st.musicVolume) || 0));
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

  function resolveUrlForContext(ctxName) {
    const key = String(ctxName || "lobby").trim().toLowerCase();
    const chain = [];
    if (key === "cmp_boss_p2") {
      chain.push("cmp_boss_p2", "cmp_act4", "campaign", "battle", "ambient", "lobby");
    } else if (key.startsWith("cmp_act")) {
      chain.push(key, "campaign", "battle", "ambient", "lobby");
    } else if (key === "campaign") {
      chain.push("campaign", "battle", "ambient", "lobby");
    } else if (key === "battle") {
      chain.push("battle", "ambient", "lobby");
    } else {
      chain.push("lobby", "ambient");
    }
    for (const k of chain) {
      if (musicTracks[k]) return musicTracks[k];
    }
    return "";
  }

  function stopFadeLoop() {
    if (fadeRaf) {
      cancelAnimationFrame(fadeRaf);
      fadeRaf = 0;
    }
  }

  function disposeFading() {
    if (fadingAudio) {
      try {
        fadingAudio.pause();
        fadingAudio.src = "";
      } catch (_) {}
      fadingAudio = null;
    }
  }

  function createLoopAudio(url) {
    const el = new Audio(url);
    el.loop = true;
    el.preload = "auto";
    el.volume = 0;
    return el;
  }

  function switchTrack(nextUrl) {
    const vol = targetMusicVolume();
    if (!nextUrl) {
      stopFadeLoop();
      disposeFading();
      if (activeAudio) {
        try { activeAudio.pause(); } catch (_) {}
      }
      activeUrl = "";
      return;
    }

    if (nextUrl === activeUrl && activeAudio) {
      syncAudioState();
      return;
    }

    stopFadeLoop();
    disposeFading();

    const prevAudio = activeAudio;
    const prevStartVol = prevAudio ? prevAudio.volume : 0;
    const nextAudio = createLoopAudio(nextUrl);

    activeAudio = nextAudio;
    activeUrl = nextUrl;

    if (!unlocked || vol <= 0.005) {
      if (prevAudio) {
        try { prevAudio.pause(); prevAudio.src = ""; } catch (_) {}
      }
      nextAudio.volume = vol;
      return;
    }

    nextAudio.volume = prevAudio ? 0 : vol;
    nextAudio.play().catch(() => {});

    if (!prevAudio || prevStartVol <= 0.005) {
      if (prevAudio) {
        try { prevAudio.pause(); prevAudio.src = ""; } catch (_) {}
      }
      nextAudio.volume = vol;
      return;
    }

    fadingAudio = prevAudio;
    const t0 = performance.now();
    const step = (now) => {
      if (document.hidden || activeAudio !== nextAudio) {
        stopFadeLoop();
        disposeFading();
        return;
      }
      const p = Math.min(1, (now - t0) / CROSSFADE_MS);
      const curTarget = targetMusicVolume();
      if (fadingAudio) fadingAudio.volume = Math.max(0, prevStartVol * (1 - p));
      if (activeAudio) activeAudio.volume = Math.max(0, curTarget * p);
      if (p < 1) {
        fadeRaf = requestAnimationFrame(step);
      } else {
        fadeRaf = 0;
        disposeFading();
        if (activeAudio) activeAudio.volume = targetMusicVolume();
      }
    };
    fadeRaf = requestAnimationFrame(step);
  }

  function syncAudioState() {
    const vol = targetMusicVolume();
    const wantedUrl = resolveUrlForContext(currentContext);

    if (!wantedUrl) {
      stopFadeLoop();
      disposeFading();
      if (activeAudio) {
        try { activeAudio.pause(); } catch (_) {}
      }
      return;
    }

    if (wantedUrl !== activeUrl || !activeAudio) {
      switchTrack(wantedUrl);
      return;
    }

    if (unlocked && vol > 0.005) {
      if (!fadeRaf) activeAudio.volume = vol;
      if (activeAudio.paused) {
        activeAudio.play().catch(() => {});
      }
    } else {
      stopFadeLoop();
      disposeFading();
      activeAudio.volume = 0;
      if (!activeAudio.paused) {
        try { activeAudio.pause(); } catch (_) {}
      }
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
    if (!next) return;
    if (musicTracks.ambient === next) return;
    musicTracks.ambient = next;
    syncAudioState();
  }

  function setMusicTracks(map) {
    if (!map || typeof map !== "object") return;
    const next = {};
    Object.keys(map).forEach((k) => {
      const val = String(map[k] || "").trim();
      if (val) next[k.toLowerCase()] = val;
    });
    if (!next.ambient && musicTracks.ambient) {
      next.ambient = musicTracks.ambient;
    }
    musicTracks = next;
    syncAudioState();
  }

  function setMusicContext(ctxName) {
    const next = String(ctxName || "lobby").trim().toLowerCase();
    if (next === currentContext && activeAudio) return;
    currentContext = next;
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
    return Object.keys(musicTracks).length > 0;
  }

  function getMusicTrackCount() {
    return Object.keys(musicTracks).length;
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

    if (customSfxUrls[kind]) {
      try {
        const base = sfxAudioPool[kind];
        const inst = base ? base.cloneNode() : new Audio(customSfxUrls[kind]);
        inst.volume = 0.65;
        inst.play().catch(() => {});
        return;
      } catch (_) {}
    }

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
    setMusicTracks,
    setMusicContext,
    setCustomSfxUrls,
    hasAmbientTrack,
    getMusicTrackCount,
    playSfx,
  };
})();
