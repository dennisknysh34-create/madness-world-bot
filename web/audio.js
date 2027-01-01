(() => {
  let ctx = null;
  let noiseBuf = null;
  let customSfxUrls = {};
  const sfxAudioPool = {};
  let unlocked = false;
  let suspended = false;

  // Контекстные треки: { ambient, lobby, battle, campaign, cmp_act1..4, cmp_boss_p2 }
  let musicTracks = {};
  let currentContext = "lobby";
  let activeUrl = "";

  // Два переиспользуемых аудио-дека для бесшовного петлевого и контекстного кроссфейда
  // без перекодирования и потери качества звука
  const SILENT_WAV = "data:audio/wav;base64,UklGRigAAABXQVZFZm10IBIAAAABAAEARKwAAIhYAQACABAAAABkYXRhAgAAAAEA";
  const SWITCH_XFADE_MS = 650;
  const LOOP_XFADE_SEC = 1.8;
  const LOOP_XFADE_MS = 1650;
  const MIN_DUR_FOR_XFADE = 8.0;

  let deckA = null;
  let deckB = null;
  let activeDeck = null;
  let standbyDeck = null;
  let standbyPrimed = false;
  let loopStarting = false;
  let fadeRaf = 0;
  let fadingOutDeck = null;

  function getSettings() {
    if (window.GameSettings) return window.GameSettings.get();
    return { musicEnabled: true, musicVolume: 0.45, sfxEnabled: true };
  }

  function targetMusicVolume() {
    const st = getSettings();
    if (!st.musicEnabled || document.hidden || suspended) return 0;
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

  function finishFadingOut() {
    if (fadingOutDeck) {
      try {
        fadingOutDeck.pause();
        fadingOutDeck.volume = 0;
      } catch (_) {}
      fadingOutDeck = null;
    }
  }

  function startEqualPowerCrossfade(outDeck, inDeck, outStartVol, durationMs) {
    stopFadeLoop();
    fadingOutDeck = outDeck;
    const t0 = performance.now();
    const halfPi = Math.PI * 0.5;

    const step = (now) => {
      if (document.hidden || suspended || activeDeck !== inDeck) {
        stopFadeLoop();
        finishFadingOut();
        return;
      }
      const p = Math.min(1, (now - t0) / durationMs);
      const curTarget = targetMusicVolume();
      // Equal-power кривая (cos/sin) исключает провал громкости на стыке
      const outGain = Math.cos(p * halfPi);
      const inGain = Math.sin(p * halfPi);
      if (fadingOutDeck) {
        fadingOutDeck.volume = Math.max(0, Math.min(1, outStartVol * outGain));
      }
      if (activeDeck === inDeck) {
        inDeck.volume = Math.max(0, Math.min(1, curTarget * inGain));
      }
      if (p < 1) {
        fadeRaf = requestAnimationFrame(step);
      } else {
        fadeRaf = 0;
        finishFadingOut();
        if (activeDeck === inDeck) {
          inDeck.volume = targetMusicVolume();
        }
      }
    };
    fadeRaf = requestAnimationFrame(step);
  }

  function triggerLoopCrossfade(el) {
    if (loopStarting || fadeRaf || !unlocked || document.hidden || suspended) return;
    if (el !== activeDeck || !activeUrl) return;
    const vol = targetMusicVolume();
    if (vol <= 0.005) return;

    loopStarting = true;
    const nextDeck = standbyDeck;
    const outDeck = activeDeck;
    const outStartVol = outDeck.volume || vol;

    if (nextDeck._trackUrl !== activeUrl) {
      nextDeck.src = activeUrl;
      nextDeck._trackUrl = activeUrl;
    }
    nextDeck.loop = false;
    nextDeck.volume = 0;
    try {
      nextDeck.currentTime = 0;
    } catch (_) {}

    const p = nextDeck.play();
    if (p && typeof p.then === "function") {
      p.then(() => {
        loopStarting = false;
        if (document.hidden || suspended || outDeck !== activeDeck || nextDeck._trackUrl !== activeUrl) {
          try { nextDeck.pause(); } catch (_) {}
          return;
        }
        activeDeck = nextDeck;
        standbyDeck = outDeck;
        const remainingMs = Number.isFinite(outDeck.duration)
          ? Math.max(450, Math.min(LOOP_XFADE_MS, (outDeck.duration - outDeck.currentTime) * 1000))
          : LOOP_XFADE_MS;
        startEqualPowerCrossfade(outDeck, nextDeck, outStartVol, remainingMs);
      }).catch(() => {
        loopStarting = false;
        // Безопасный фолбэк для строгих мобильных WebView: включаем нативный loop
        if (outDeck === activeDeck) {
          outDeck.loop = true;
        }
      });
    } else {
      loopStarting = false;
      activeDeck = nextDeck;
      standbyDeck = outDeck;
      startEqualPowerCrossfade(outDeck, nextDeck, outStartVol, LOOP_XFADE_MS);
    }
  }

  function attachDeckEvents(el) {
    // Нативное событие timeupdate (~4 раза/сек, без фонового rAF) отслеживает стык петли
    el.addEventListener("timeupdate", () => {
      if (el !== activeDeck || el.loop || loopStarting || fadeRaf || document.hidden || suspended) return;
      if (!Number.isFinite(el.duration) || el.duration < MIN_DUR_FOR_XFADE) return;
      const rem = el.duration - el.currentTime;
      if (rem > 0 && rem <= LOOP_XFADE_SEC) {
        triggerLoopCrossfade(el);
      }
    });

    // Страховка: если вкладка тормознула timeupdate и трек дошёл до конца — перезапускаем без тишины
    el.addEventListener("ended", () => {
      if (el !== activeDeck || document.hidden || suspended) return;
      const vol = targetMusicVolume();
      if (!unlocked || vol <= 0.005) return;
      try {
        el.currentTime = 0;
        el.volume = vol;
        el.play().catch(() => {});
      } catch (_) {}
    });
  }

  function ensureDecks() {
    if (deckA && deckB) return;
    deckA = new Audio();
    deckB = new Audio();
    [deckA, deckB].forEach((d) => {
      d.preload = "auto";
      d.loop = false;
      d.volume = 0;
      d._trackUrl = "";
      attachDeckEvents(d);
    });
    activeDeck = deckA;
    standbyDeck = deckB;
  }

  function primeStandbyDeck() {
    if (standbyPrimed) return;
    standbyPrimed = true;
    // Тихо разблокируем пустые деки внутри пользовательского жеста (для iOS/Telegram WebView)
    [deckA, deckB].forEach((d) => {
      if (!d || d._trackUrl) return;
      try {
        d.src = SILENT_WAV;
        d.volume = 0;
        const p = d.play();
        if (p && typeof p.then === "function") {
          p.then(() => {
            if (!d._trackUrl) {
              try { d.pause(); } catch (_) {}
            }
          }).catch(() => {});
        }
      } catch (_) {}
    });
  }

  function switchTrack(nextUrl) {
    ensureDecks();
    const vol = targetMusicVolume();

    if (!nextUrl) {
      stopFadeLoop();
      finishFadingOut();
      loopStarting = false;
      if (activeDeck) {
        try { activeDeck.pause(); } catch (_) {}
      }
      activeUrl = "";
      return;
    }

    if (nextUrl === activeUrl && activeDeck && activeDeck._trackUrl === nextUrl) {
      syncAudioState();
      return;
    }

    stopFadeLoop();
    finishFadingOut();
    loopStarting = false;

    const prevDeck = activeDeck;
    const prevWasPlaying = Boolean(prevDeck && prevDeck._trackUrl && !prevDeck.paused && prevDeck.volume > 0.005);
    const prevStartVol = prevWasPlaying ? prevDeck.volume : 0;

    // Для переключения контекста берём свободный дек (если прошлый играет)
    const nextDeck = prevWasPlaying ? standbyDeck : prevDeck;
    if (nextDeck._trackUrl !== nextUrl) {
      nextDeck.src = nextUrl;
      nextDeck._trackUrl = nextUrl;
    }
    nextDeck.loop = false;
    try {
      nextDeck.currentTime = 0;
    } catch (_) {}

    if (prevWasPlaying) {
      activeDeck = nextDeck;
      standbyDeck = prevDeck;
    }
    activeUrl = nextUrl;

    if (!unlocked || vol <= 0.005) {
      if (prevWasPlaying && prevDeck !== nextDeck) {
        try { prevDeck.pause(); prevDeck.volume = 0; } catch (_) {}
      }
      nextDeck.volume = vol;
      return;
    }

    if (!prevWasPlaying) {
      nextDeck.volume = vol;
      nextDeck.play().catch(() => {});
      return;
    }

    nextDeck.volume = 0;
    nextDeck.play().then(() => {
      if (document.hidden || suspended || activeDeck !== nextDeck) {
        try { nextDeck.pause(); } catch (_) {}
        return;
      }
      startEqualPowerCrossfade(prevDeck, nextDeck, prevStartVol, SWITCH_XFADE_MS);
    }).catch(() => {
      try { prevDeck.pause(); prevDeck.volume = 0; } catch (_) {}
      nextDeck.volume = vol;
    });
  }

  function syncAudioState() {
    const vol = targetMusicVolume();
    const wantedUrl = resolveUrlForContext(currentContext);

    if (!wantedUrl) {
      stopFadeLoop();
      finishFadingOut();
      loopStarting = false;
      if (activeDeck) {
        try { activeDeck.pause(); } catch (_) {}
      }
      return;
    }

    ensureDecks();

    if (wantedUrl !== activeUrl || !activeDeck || activeDeck._trackUrl !== wantedUrl) {
      switchTrack(wantedUrl);
      return;
    }

    if (unlocked && vol > 0.005) {
      if (!fadeRaf) activeDeck.volume = vol;
      if (activeDeck.paused) {
        activeDeck.play().catch(() => {});
      }
    } else {
      stopFadeLoop();
      finishFadingOut();
      loopStarting = false;
      activeDeck.volume = 0;
      if (!activeDeck.paused) {
        try { activeDeck.pause(); } catch (_) {}
      }
      if (standbyDeck && !standbyDeck.paused) {
        try { standbyDeck.pause(); standbyDeck.volume = 0; } catch (_) {}
      }
    }
  }

  function unlock() {
    ensureDecks();
    if (!unlocked) {
      unlocked = true;
    }
    primeStandbyDeck();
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
    if (next === currentContext && activeDeck && activeDeck._trackUrl) return;
    currentContext = next;
    syncAudioState();
  }

  function setSuspended(flag) {
    const next = Boolean(flag);
    if (suspended === next) return;
    suspended = next;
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
    setSuspended,
    setCustomSfxUrls,
    hasAmbientTrack,
    getMusicTrackCount,
    playSfx,
  };
})();
