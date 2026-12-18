(() => {
  const STORAGE_KEY = "cthulhu_settings_v1";

  const DEFAULTS = {
    myAnimSpeed: "normal",   // off | fast | normal | slow
    oppAnimSpeed: "normal",  // skip | fast | normal | slow
    autoStrike: true,        // авто-удар в конце хода (только если путь не перекрыт Стражем)
    cardFx: true,            // активные анимации на картах (дыхание, световые ауры)
    uiBlur: true,            // размытие интерфейса (backdrop-filter)
    card3dGlare: true,       // 3D-наклон и живой стеклянный блик на просмотре карты
    musicEnabled: true,      // фоновый дарк-эмбиент
    musicVolume: 0.45,       // 0.0 .. 1.0
    sfxEnabled: true,        // звуки карт и эффектов
  };

  const MY_SPEED_MULT = {
    off: 0,
    fast: 0.55,
    normal: 1.0,
    slow: 1.55,
  };

  const OPP_SPEED_MULT = {
    skip: 0,
    fast: 0.55,
    normal: 1.0,
    slow: 1.55,
  };

  let current = { ...DEFAULTS };
  const listeners = new Set();

  function load() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        if (parsed && typeof parsed === "object") {
          current = { ...DEFAULTS, ...parsed };
        }
      }
    } catch (_) {}

    if (!(current.myAnimSpeed in MY_SPEED_MULT)) current.myAnimSpeed = DEFAULTS.myAnimSpeed;
    if (!(current.oppAnimSpeed in OPP_SPEED_MULT)) current.oppAnimSpeed = DEFAULTS.oppAnimSpeed;
    current.autoStrike = Boolean(current.autoStrike);
    current.cardFx = Boolean(current.cardFx);
    current.uiBlur = Boolean(current.uiBlur);
    current.card3dGlare = Boolean(current.card3dGlare);
    current.musicEnabled = Boolean(current.musicEnabled);
    current.sfxEnabled = Boolean(current.sfxEnabled);
    const v = Number(current.musicVolume);
    current.musicVolume = Number.isFinite(v) ? Math.max(0, Math.min(1, v)) : DEFAULTS.musicVolume;

    applyToDom();
    return get();
  }

  function save() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(current));
    } catch (_) {}
  }

  function applyToDom() {
    if (document.body) {
      document.body.classList.toggle("no-card-fx", !current.cardFx);
      document.body.classList.toggle("no-ui-blur", !current.uiBlur);
      document.body.classList.toggle("no-card-3d", !current.card3dGlare);
    }
  }

  function notify() {
    const snap = get();
    listeners.forEach((fn) => {
      try { fn(snap); } catch (_) {}
    });
  }

  function get() {
    return { ...current };
  }

  function update(patch) {
    if (!patch || typeof patch !== "object") return get();
    current = { ...current, ...patch };
    save();
    applyToDom();
    notify();
    return get();
  }

  function getMySpeedMult() {
    return MY_SPEED_MULT[current.myAnimSpeed] ?? 1.0;
  }

  function getOppSpeedMult() {
    return OPP_SPEED_MULT[current.oppAnimSpeed] ?? 1.0;
  }

  function subscribe(fn) {
    if (typeof fn === "function") listeners.add(fn);
    return () => listeners.delete(fn);
  }

  load();

  window.GameSettings = {
    get,
    update,
    load,
    applyToDom,
    getMySpeedMult,
    getOppSpeedMult,
    subscribe,
  };
})();
