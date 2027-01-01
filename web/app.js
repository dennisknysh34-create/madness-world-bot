(() => {
  const tg = window.Telegram && window.Telegram.WebApp ? window.Telegram.WebApp : null;
  if (tg) {
    tg.ready();
    tg.expand();
  }

  const initData = tg ? tg.initData || "" : "";
  const BOARD_STORAGE_KEY = "cthulhu_board_pref_v1";
  const BOT_DIFF_STORAGE_KEY = "cthulhu_bot_diff_v1";
  const CONFIRM_END_STORAGE_KEY = "cthulhu_confirm_end_v1";
  const PLAY_MODE_STORAGE_KEY = "cthulhu_play_mode_v1";
  const LEARN_NUDGE_STORAGE_KEY = "cthulhu_learn_nudge_v1";
  const INTRO_SEEN_STORAGE_KEY = "cthulhu_intro_seen_v1";

  const BOT_DIFF_HINTS = {
    easy: "Спокойный ритм — идеально для первых партий",
    normal: "Сбалансированный ИИ для комфортной партии",
    hard: "Умный тактик: чистит колоду, бережёт комбо и Стражей",
    madness: "Беспощадный просчёт колоды, рынка и добиваний",
  };

  const BOARD_LIST = [
    { id: "random", name: "Случайное поле", sub: "Новое на каждую партию" },
    { id: "board_cult", name: "Храм Багрового Ордена", sub: "Алтарь Культистов" },
    { id: "board_arkham", name: "Кабинет в Аркхэме", sub: "Стол Сыщика" },
    { id: "board_rlyeh", name: "Затонувший Р'льех", sub: "Святилище Древних" },
    { id: "board_cmp_ward", name: "Закрытая палата", sub: "Кошмар · Акт I", campaignAct: 1 },
    { id: "board_cmp_archive", name: "Ночная Библиотека", sub: "Кошмар · Акт II", campaignAct: 2 },
    { id: "board_cmp_catacombs", name: "Тайные катакомбы", sub: "Кошмар · Акт III", campaignAct: 3 },
    { id: "board_cmp_cliff", name: "Дом на туманном утёсе", sub: "Кошмар · Акт IV", campaignAct: 4 },
  ];

  const ICONS = {
    influence: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none"><path d="M12 2L14.8 9.2L22 12L14.8 14.8L12 22L9.2 14.8L2 12L9.2 9.2L12 2Z" fill="#5aa8ff" stroke="#d0e8ff" stroke-width="1.3"/></svg>`,
    madness: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none"><path d="M12 2.5C8 6.8 6.5 9.6 6.5 13.2C6.5 16.9 9 20 12 21.5C15 20 17.5 16.9 17.5 13.2C17.5 9.6 16 6.8 12 2.5Z" fill="#e04646" stroke="#ffadad" stroke-width="1.3"/><circle cx="12" cy="13.5" r="2.2" fill="#1a0608"/></svg>`,
    sanity: `<svg viewBox="0 0 24 24" width="14" height="14" fill="none"><path d="M2.5 12C5 7.2 8.2 5 12 5C15.8 5 19 7.2 21.5 12C19 16.8 15.8 19 12 19C8.2 19 5 16.8 2.5 12Z" stroke="currentColor" stroke-width="1.8"/><circle cx="12" cy="12" r="3.2" fill="currentColor"/></svg>`,
    heal: `<svg viewBox="0 0 24 24" width="14" height="14" fill="none"><path d="M12 3L14.5 9.5H20L15.5 13.5L17.2 20L12 16.2L6.8 20L8.5 13.5L4 9.5H9.5L12 3Z" fill="#3cd397" stroke="#b9fae0" stroke-width="1.2"/></svg>`,
    draw: `<svg viewBox="0 0 24 24" width="14" height="14" fill="none"><rect x="4" y="5" width="10" height="14" rx="2" stroke="#b5c9db" stroke-width="1.6" fill="#192836"/><rect x="10" y="3" width="10" height="14" rx="2" stroke="#f0d28c" stroke-width="1.6" fill="#223447"/></svg>`,
    loot: `<svg viewBox="0 0 24 24" width="14" height="14" fill="none"><path d="M4 9H17L13.5 5.5M20 15H7L10.5 18.5" stroke="#9cd1ff" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
    cards: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none"><rect x="3" y="6" width="11" height="15" rx="2" stroke="currentColor" stroke-width="1.7"/><rect x="10" y="3" width="11" height="15" rx="2" fill="#18222c" stroke="currentColor" stroke-width="1.7"/></svg>`,
    board: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none"><rect x="3" y="3" width="18" height="18" rx="3" stroke="currentColor" stroke-width="1.7"/><path d="M3 10H21M10 10V21" stroke="currentColor" stroke-width="1.5"/></svg>`,
    gear: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none"><circle cx="12" cy="12" r="3" stroke="currentColor" stroke-width="1.8"/><path d="M19.4 15A1.65 1.65 0 0 0 19.73 16.82L19.79 16.88A2 2 0 1 1 16.96 19.71L16.9 19.65A1.65 1.65 0 0 0 15.08 19.32A1.65 1.65 0 0 0 14.08 20.83V21A2 2 0 1 1 10.08 21V20.91A1.65 1.65 0 0 0 9 19.4A1.65 1.65 0 0 0 7.18 19.73L7.12 19.79A2 2 0 1 1 4.29 16.96L4.35 16.9A1.65 1.65 0 0 0 4.68 15.08A1.65 1.65 0 0 0 3.17 14.08H3A2 2 0 1 1 3 10.08H3.09A1.65 1.65 0 0 0 4.6 9A1.65 1.65 0 0 0 4.27 7.18L4.21 7.12A2 2 0 1 1 7.04 4.29L7.1 4.35A1.65 1.65 0 0 0 8.92 4.68H9A1.65 1.65 0 0 0 10 3.17V3A2 2 0 1 1 14 3V3.09A1.65 1.65 0 0 0 15 4.6A1.65 1.65 0 0 0 16.82 4.27L16.88 4.21A2 2 0 1 1 19.71 7.04L19.65 7.1A1.65 1.65 0 0 0 19.32 8.92V9A1.65 1.65 0 0 0 20.83 10H21A2 2 0 1 1 21 14H20.91A1.65 1.65 0 0 0 19.4 15Z" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
    log: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none"><path d="M5 6H19M5 12H19M5 18H13" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/></svg>`,
    trash: `<svg viewBox="0 0 24 24" width="14" height="14" fill="none"><path d="M12 3C9.5 7 7 9.5 7 13.5C7 16.8 9.2 19.5 12 21C14.8 19.5 17 16.8 17 13.5C17 9.5 14.5 7 12 3Z" stroke="#d6ae63" stroke-width="1.7" fill="rgba(214,174,99,0.22)"/><path d="M9 15L15 9M15 15L9 9" stroke="#f6e3be" stroke-width="1.4"/></svg>`,
    discard: `<svg viewBox="0 0 24 24" width="14" height="14" fill="none"><rect x="5" y="3" width="14" height="18" rx="2" stroke="#e07070" stroke-width="1.6"/><path d="M9 9L15 15M15 9L9 15" stroke="#ff9a9a" stroke-width="1.8"/></svg>`,
    destroy: `<svg viewBox="0 0 24 24" width="14" height="14" fill="none"><path d="M12 2L14.5 8.5L21 7L16.5 12.5L21 18L14 16.5L12 22L9.5 16.5L3 18L7.5 12.5L3 7L9.5 8.5L12 2Z" fill="#e04646" stroke="#ffc2c2" stroke-width="1.2"/></svg>`,
    return: `<svg viewBox="0 0 24 24" width="14" height="14" fill="none"><path d="M9 14L4 9L9 4M4 9H15C18.3 9 20 11.2 20 14C20 16.8 18.3 19 15 19H11" stroke="#67ebb4" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
    shield: `<svg viewBox="0 0 24 24" width="12" height="12" fill="none"><path d="M12 2L20 5.5V11.5C20 16.8 16.6 20.6 12 22C7.4 20.6 4 16.8 4 11.5V5.5L12 2Z" fill="rgba(214,174,99,0.28)" stroke="#d6ae63" stroke-width="1.8"/></svg>`,
    pillar: `<svg viewBox="0 0 24 24" width="12" height="12" fill="none"><path d="M4 20H20M6 20V8M12 20V8M18 20V8M3 8L12 3L21 8H3Z" stroke="#a6bdd2" stroke-width="1.7" stroke-linejoin="round"/></svg>`,
    back: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none"><path d="M15 6L9 12L15 18" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
    book: `<svg viewBox="0 0 24 24" width="18" height="18" fill="none"><path d="M4 5.5C4 4.7 4.7 4 5.5 4H11C12.1 4 13 4.9 13 6V20C13 19.2 12.1 18.5 11 18.5H5.5C4.7 18.5 4 17.8 4 17V5.5Z" stroke="currentColor" stroke-width="1.7"/><path d="M20 5.5C20 4.7 19.3 4 18.5 4H13C11.9 4 11 4.9 11 6V20C11 19.2 11.9 18.5 13 18.5H18.5C19.3 18.5 20 17.8 20 17V5.5Z" stroke="currentColor" stroke-width="1.7"/></svg>`,
    flag: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none"><path d="M5 3V21M5 4H17L14.5 8.5L17 13H5" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
    bot: `<svg viewBox="0 0 24 24" width="18" height="18" fill="none"><rect x="4" y="7" width="16" height="12" rx="3" stroke="currentColor" stroke-width="1.8"/><path d="M12 3V7M9 12.5H9.01M15 12.5H15.01M9.5 16H14.5" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>`,
    swords: `<svg viewBox="0 0 24 24" width="18" height="18" fill="none"><path d="M14.5 17.5L3 6V3H6L17.5 14.5M13 19L19 13M16 16L21 21M9.5 6.5L18 3H21V6L12.5 14.5M5 13L11 19M8 16L3 21" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
    trophy: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none"><path d="M8 4H16V9C16 11.8 14.2 14 12 14C9.8 14 8 11.8 8 9V4Z" stroke="#f0cc7c" stroke-width="1.7" fill="rgba(214,174,99,0.22)"/><path d="M8 6H5V8.5C5 10.2 6.2 11.5 8 11.5M16 6H19V8.5C19 10.2 17.8 11.5 16 11.5M12 14V18M8.5 20H15.5M9.5 18H14.5" stroke="#f0cc7c" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
    play: `<svg viewBox="0 0 24 24" width="18" height="18" fill="none"><path d="M7.5 5.5L18.5 12L7.5 18.5V5.5Z" fill="currentColor" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/></svg>`,
    learn: `<svg viewBox="0 0 24 24" width="18" height="18" fill="none"><path d="M4 6.5C4 5.4 4.9 4.5 6 4.5H11C12.1 4.5 13 5.4 13 6.5V19.5C13 18.7 12.1 18 11 18H6C4.9 18 4 17.1 4 16V6.5Z" stroke="currentColor" stroke-width="1.7"/><path d="M20 6.5C20 5.4 19.1 4.5 18 4.5H13C11.9 4.5 11 5.4 11 6.5V19.5C11 18.7 11.9 18 13 18H18C19.1 18 20 17.1 20 16V6.5Z" stroke="currentColor" stroke-width="1.7"/><path d="M16.5 9H17.5M6.5 9H8.5M6.5 12H8.5" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>`,
    friends: `<svg viewBox="0 0 24 24" width="18" height="18" fill="none"><circle cx="9" cy="8.5" r="3.2" stroke="currentColor" stroke-width="1.7"/><path d="M3 19C3 15.8 5.7 13.5 9 13.5C12.3 13.5 15 15.8 15 19" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/><circle cx="16.8" cy="9.2" r="2.5" stroke="currentColor" stroke-width="1.6"/><path d="M16.5 13.8C19 14.1 21 16 21 18.5" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>`,
    crown: `<svg viewBox="0 0 64 64" width="68" height="68" fill="none"><circle cx="32" cy="32" r="29" fill="rgba(214,174,99,0.12)" stroke="#d6ae63" stroke-width="2"/><path d="M14 42L18 22L28 31L32 18L36 31L46 22L50 42H14Z" fill="#d6ae63" stroke="#fff3d1" stroke-width="1.5" stroke-linejoin="round"/><rect x="16" y="45" width="32" height="4" rx="2" fill="#f2d598"/></svg>`,
    defeat: `<svg viewBox="0 0 64 64" width="68" height="68" fill="none"><circle cx="32" cy="32" r="29" fill="rgba(224,70,70,0.12)" stroke="#e04646" stroke-width="2"/><path d="M20 26C20 19 25.4 15 32 15C38.6 15 44 19 44 26C44 31.5 41 35 39 38V45H25V38C23 35 20 31.5 20 26Z" fill="#2b1114" stroke="#ff7e7e" stroke-width="2"/><circle cx="27" cy="28" r="3" fill="#ff5e5e"/><circle cx="37" cy="28" r="3" fill="#ff5e5e"/><path d="M29 45V40M35 45V40" stroke="#ff7e7e" stroke-width="2"/></svg>`,
    sigil: `<svg viewBox="0 0 100 100" fill="none"><circle cx="50" cy="50" r="44" stroke="#2ec486" stroke-opacity="0.35" stroke-width="1.5" stroke-dasharray="4 4" class="svg-spin-slow" style="transform-origin:50px 50px"/><circle cx="50" cy="50" r="34" stroke="#d6ae63" stroke-opacity="0.55" stroke-width="1.5"/><path d="M50 18C38 18 30 27 30 39C30 48 35 55 41 59C37 64 31 70 28 78C34 75 40 70 44 63C44 71 42 78 40 84C46 79 49 71 50 64C51 71 54 79 60 84C58 78 56 71 56 63C60 70 66 75 72 78C69 70 63 64 59 59C65 55 70 48 70 39C70 27 62 18 50 18Z" fill="url(#sg)" stroke="#9cf5d0" stroke-width="1.4"/><ellipse cx="42" cy="40" rx="4" ry="2.2" fill="#060a0d"/><ellipse cx="58" cy="40" rx="4" ry="2.2" fill="#060a0d"/><circle cx="42" cy="40" r="1.4" fill="#ff6b6b" class="svg-pulse"/><circle cx="58" cy="40" r="1.4" fill="#ff6b6b" class="svg-pulse"/><defs><linearGradient id="sg" x1="50" y1="18" x2="50" y2="84" gradientUnits="userSpaceOnUse"><stop stop-color="#3cd397"/><stop offset="1" stop-color="#0f4739"/></linearGradient></defs></svg>`,
  };

  function getSavedBoardPref() {
    try { return localStorage.getItem(BOARD_STORAGE_KEY) || "random"; } catch (_) { return "random"; }
  }
  function saveBoardPref(id) {
    try { localStorage.setItem(BOARD_STORAGE_KEY, id); } catch (_) {}
  }
  function getSavedBotDiff() {
    try {
      const v = localStorage.getItem(BOT_DIFF_STORAGE_KEY) || "normal";
      return (v === "easy" || v === "normal" || v === "hard" || v === "madness") ? v : "normal";
    } catch (_) { return "normal"; }
  }
  function saveBotDiff(d) {
    try { localStorage.setItem(BOT_DIFF_STORAGE_KEY, d); } catch (_) {}
  }
  function getConfirmEndPref() {
    try {
      const v = localStorage.getItem(CONFIRM_END_STORAGE_KEY);
      return v === null ? true : v === "1";
    } catch (_) { return true; }
  }
  function saveConfirmEndPref(flag) {
    try { localStorage.setItem(CONFIRM_END_STORAGE_KEY, flag ? "1" : "0"); } catch (_) {}
  }
  function getSavedPlayMode() {
    try {
      const v = localStorage.getItem(PLAY_MODE_STORAGE_KEY) || "solo";
      return (v === "pvp" || v === "campaign") ? v : "solo";
    } catch (_) { return "solo"; }
  }
  function savePlayMode(mode) {
    try { localStorage.setItem(PLAY_MODE_STORAGE_KEY, mode); } catch (_) {}
  }
  function getLearnNudgeDismissed() {
    try { return localStorage.getItem(LEARN_NUDGE_STORAGE_KEY) === "1"; } catch (_) { return false; }
  }
  function saveLearnNudgeDismissed() {
    try { localStorage.setItem(LEARN_NUDGE_STORAGE_KEY, "1"); } catch (_) {}
  }

  const store = {
    user: null,
    stats: null,
    botUsername: "",
    roomCode: null,
    inviteLink: "",
    game: null,
    catalog: [],
    arts: {},
    boards: {},
    boardPref: getSavedBoardPref(),
    botDifficulty: getSavedBotDiff(),
    playMode: getSavedPlayMode(),
    lobbyTab: "play",
    colSubTab: "cards",
    learnIconsBuilt: false,
    learnNudgeDismissed: getLearnNudgeDismissed(),
    confirmEndTurn: getConfirmEndPref(),
    activeBoardId: null,
    galleryFilter: "all",
    achievements: null,
    achFilter: "all",
    achToastQueue: [],
    achToastRunning: false,
    pollTimer: null,
    trashMode: false,
    destroyMode: false,
    selectedHandUid: null,
    busy: false,
    prevSanity: { me: null, opp: null },
    prevPool: { influence: 0, madness: 0, trash: 0, draw: 0, loot: 0 },
    prevHandUids: new Set(),
    lastMarketUids: "",
    lastHandUids: "",
    lastEventId: 0,
    replaying: false,
    skipReplayFlag: false,
    myEchoTimer: null,
    myEchoExitTimer: null,
    waitResolvers: [],
    longPressBlockUntil: 0,
    recentGames: [],
    recentGamesLoaded: false,
    recentGamesLoading: false,
    logModalState: null,
    logNewestFirst: true,
    mentor: {},
    introVideo: { url: "", poster: "" },
    introActive: false,
    introPlaying: false,
    introFading: false,
    introMode: "intro",
    introOnClose: null,
    introResumeAudio: [],
    introWatchdog: null,
    tutorialProgress: { 1: false, 2: false, 3: false, completed: 0, total: 3 },
    mentorCollapsed: false,
    lastTutorialStepId: "",
    campaignOverview: null,
    campaignDiff: "normal",
    campaignBriefActId: 1,
    lastCampaignDialogSeq: 0,
    statsBreakdown: null,
    statsLoading: false,
    friends: [],
    recentOpponents: [],
    friendsCount: 0,
    friendsLoading: false,
    friendsInviteRoomCode: "",
  };

  const $ = (id) => document.getElementById(id);

  function esc(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function cleanLogText(line) {
    return String(line || "")
      .replace(/[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}\uFE0F]/gu, "")
      .replace(/\s+/g, " ")
      .trim();
  }

  function renderCardArt(cardId, faction, opts) {
    if (window.CardArt && typeof window.CardArt.render === "function") {
      return window.CardArt.render(cardId, faction, opts);
    }
    return "";
  }

  function isAutoStrikeEnabled() {
    if (window.GameSettings && typeof window.GameSettings.get === "function") {
      return Boolean(window.GameSettings.get().autoStrike);
    }
    return true;
  }

  function isCard3dEnabled() {
    if (window.GameSettings && typeof window.GameSettings.get === "function") {
      return Boolean(window.GameSettings.get().card3dGlare);
    }
    return true;
  }

  function injectStaticIcons() {
    const map = {
      "btn-back-lobby": ICONS.back,
      "btn-game-board": ICONS.board,
      "btn-open-log": ICONS.log,
      "btn-lobby-settings": ICONS.gear,
      "btn-game-settings": ICONS.gear,
      "btn-surrender": ICONS.flag,
    };
    Object.keys(map).forEach((id) => {
      const el = $(id);
      if (el) el.innerHTML = map[id];
    });

    document.querySelectorAll("[data-icon]").forEach((el) => {
      const key = el.getAttribute("data-icon");
      if (ICONS[key]) el.innerHTML = ICONS[key];
    });
  }

  function getUnlockedCampaignBoards() {
    const ov = store.campaignOverview;
    const set = new Set();
    if (!ov) return set;
    if (Array.isArray(ov.unlocked_boards)) {
      ov.unlocked_boards.forEach((id) => { if (id) set.add(String(id)); });
    } else if (Array.isArray(ov.acts)) {
      ov.acts.forEach((a) => {
        if (a.nightmare && a.nightmare.completed && a.board_id) {
          set.add(String(a.board_id));
        }
      });
    }
    return set;
  }

  function isBoardUnlocked(boardId) {
    const id = String(boardId || "random");
    if (!id.startsWith("board_cmp_")) return true;
    return getUnlockedCampaignBoards().has(id);
  }

  function isBoardActRevealed(actNum) {
    if (!actNum || actNum <= 1) return true;
    const ov = store.campaignOverview;
    if (!ov || !Array.isArray(ov.acts)) return false;
    const act = ov.acts.find((a) => Number(a.act_id) === Number(actNum));
    return Boolean(act && act.revealed);
  }

  function applyBoard(forceNewRandom = false) {
    const bgEl = $("board-bg");
    if (!bgEl) return;
    const unlockedCmp = getUnlockedCampaignBoards();
    const availableIds = Object.keys(store.boards || {}).filter(
      (k) => !k.startsWith("board_cmp_") || unlockedCmp.has(k)
    );
    if (availableIds.length === 0) {
      bgEl.classList.remove("active");
      bgEl.style.backgroundImage = "";
      return;
    }

    let chosenId = store.boardPref;
    if (chosenId === "random" || !store.boards[chosenId] || !isBoardUnlocked(chosenId)) {
      if (
        forceNewRandom
        || !store.activeBoardId
        || !store.boards[store.activeBoardId]
        || !isBoardUnlocked(store.activeBoardId)
      ) {
        chosenId = availableIds[Math.floor(Math.random() * availableIds.length)];
      } else {
        chosenId = store.activeBoardId;
      }
    }

    store.activeBoardId = chosenId;
    const url = store.boards[chosenId];
    if (url) {
      bgEl.style.backgroundImage = `url("${url}")`;
      bgEl.classList.add("active");
    }
  }

  function applyCampaignBoard(cmp) {
    if (!cmp) return false;
    const bgEl = $("board-bg");
    if (!bgEl || !store.boards) return false;
    const url = (cmp.board_id && store.boards[cmp.board_id])
      || (cmp.board_fallback && store.boards[cmp.board_fallback])
      || "";
    if (!url) return false;
    bgEl.style.backgroundImage = `url("${url}")`;
    bgEl.classList.add("active");
    return true;
  }

  function syncMusicContext() {
    if (!window.GameAudio || typeof window.GameAudio.setMusicContext !== "function") return;
    const inGame = document.body.classList.contains("in-game");
    if (!inGame || !store.game) {
      window.GameAudio.setMusicContext("lobby");
      return;
    }
    const st = store.game;
    if (st.mode === "campaign" && st.campaign) {
      const aid = Number(st.campaign.act_id || 1);
      const ph = Number(st.campaign.phase || 1);
      if (aid === 4 && ph >= 2) {
        window.GameAudio.setMusicContext("cmp_boss_p2");
      } else {
        window.GameAudio.setMusicContext(`cmp_act${aid}`);
      }
      return;
    }
    window.GameAudio.setMusicContext("battle");
  }

  function renderBoardsInto(containerId) {
    const grid = $(containerId);
    if (!grid) return;
    const romans = { 1: "I", 2: "II", 3: "III", 4: "IV" };
    grid.innerHTML = BOARD_LIST.map((b) => {
      const unlocked = isBoardUnlocked(b.id);
      const isSelected = unlocked && store.boardPref === b.id;
      const isCmp = Boolean(b.campaignAct);
      const revealed = !isCmp || unlocked || isBoardActRevealed(b.campaignAct);
      const url = (b.id === "random" || !revealed) ? "" : (store.boards[b.id] || "");
      const bgStyle = url ? `style="background-image:url('${esc(url)}')"` : "";
      const bgClass = b.id === "random"
        ? "board-card-bg random-bg"
        : !revealed
          ? "board-card-bg mystery-bg"
          : "board-card-bg";
      const actRoman = romans[b.campaignAct] || b.campaignAct || "";
      const titleTxt = revealed ? b.name : `Скрытое поле · Акт ${actRoman}`;
      const subTxt = unlocked
        ? b.sub
        : `Пройдите Акт ${actRoman} на Кошмаре`;
      const cls = [
        "board-card",
        isSelected ? "selected" : "",
        !unlocked ? "is-locked" : "",
      ].filter(Boolean).join(" ");
      return `
        <div class="${cls}" data-board-id="${esc(b.id)}">
          <div class="${bgClass}" ${bgStyle}></div>
          <div class="board-card-scrim"></div>
          ${isCmp && unlocked ? `<span class="board-card-tag-nm">Кошмар · ${actRoman}</span>` : ""}
          ${isSelected ? `<span class="board-card-badge">Выбрано</span>` : ""}
          ${!unlocked ? `<span class="board-card-lock">Кошмар</span><div class="board-card-lock-center">🔒</div>` : ""}
          <div class="board-card-info">
            <div class="board-card-title">${esc(titleTxt)}</div>
            <div class="board-card-sub">${esc(subTxt)}</div>
          </div>
        </div>
      `;
    }).join("");
  }

  function handleBoardChoice(id, closeModal = false) {
    const targetId = id || "random";
    const found = BOARD_LIST.find((b) => b.id === targetId);
    if (!isBoardUnlocked(targetId)) {
      const romans = { 1: "I", 2: "II", 3: "III", 4: "IV" };
      const actLbl = found && found.campaignAct ? (romans[found.campaignAct] || found.campaignAct) : "";
      haptic("error");
      showToast(actLbl ? `Откроется после прохождения Акта ${actLbl} на «Кошмаре»` : "Поле боя пока закрыто", true);
      return;
    }
    store.boardPref = targetId;
    saveBoardPref(store.boardPref);
    applyBoard(store.boardPref === "random");
    renderBoardsInto("collection-boards-grid");
    renderBoardsInto("boards-grid");
    haptic("success");
    if (closeModal && $("boards-modal")) $("boards-modal").classList.add("hidden");
    if (found) showToast(`Поле боя: ${found.name}`);
  }

  function openBoardsModal() {
    renderBoardsInto("boards-grid");
    $("boards-modal").classList.remove("hidden");
  }

  function haptic(type = "light") {
    try {
      if (tg && tg.HapticFeedback) {
        if (type === "error" || type === "success" || type === "warning") {
          tg.HapticFeedback.notificationOccurred(type);
        } else {
          tg.HapticFeedback.impactOccurred(type);
        }
      }
    } catch (_) {}
  }

  let toastTimer = null;
  function enqueueAchievementToasts(list) {
    if (!Array.isArray(list) || list.length === 0) return;
    for (const item of list) {
      if (item && item.id) store.achToastQueue.push(item);
    }
    if (!store.achToastRunning) drainAchievementToasts();
  }

  async function drainAchievementToasts() {
    if (store.achToastRunning) return;
    const host = $("ach-toast-host");
    if (!host) {
      store.achToastQueue = [];
      return;
    }
    store.achToastRunning = true;
    while (store.achToastQueue.length > 0) {
      const ach = store.achToastQueue.shift();
      if (!ach) continue;
      haptic("success");
      playSfx("combo");
      const el = document.createElement("div");
      el.className = `ach-toast tier-${esc(ach.tier || "gold")}`;
      const descLine = ach.desc ? `<div class="ach-toast-desc">${esc(ach.desc)}</div>` : "";
      const titleLine = ach.title ? `<div class="ach-toast-title-reward">Титул: «${esc(ach.title)}»</div>` : "";
      el.innerHTML = `
        <div class="ach-toast-ico">${esc(ach.icon || "🏆")}</div>
        <div class="ach-toast-body">
          <div class="ach-toast-kicker">Получено достижение!</div>
          <div class="ach-toast-name">${esc(ach.name || "")}</div>
          ${descLine}
          ${titleLine}
        </div>
      `;
      host.innerHTML = "";
      host.appendChild(el);
      let dismissedEarly = false;
      await new Promise((resolve) => {
        const tm = setTimeout(resolve, 4200);
        el.onclick = () => {
          dismissedEarly = true;
          clearTimeout(tm);
          if (!document.body.classList.contains("in-game")) {
            haptic("light");
            switchLobbyTab("achievements");
          }
          resolve();
        };
      });
      el.classList.add("leaving");
      await new Promise((r) => setTimeout(r, dismissedEarly ? 140 : 260));
      el.remove();
    }
    store.achToastRunning = false;
  }

  function getUserInitials(name) {
    const clean = String(name || "Игрок").trim();
    if (!clean) return "И";
    const parts = clean.split(/\s+/).filter(Boolean);
    if (parts.length >= 2) {
      return (parts[0][0] + parts[1][0]).toUpperCase();
    }
    return clean.slice(0, 2).toUpperCase();
  }

  function getActiveTitleInfo() {
    const ach = store.achievements;
    if (!ach || !ach.active_title) {
      return { label: "", tier: "", icon: "" };
    }
    let tier = ach.active_title_tier || "";
    let icon = ach.active_title_icon || "";
    if ((!tier || !icon) && Array.isArray(ach.items) && ach.active_title_id) {
      const found = ach.items.find((it) => it.id === ach.active_title_id);
      if (found) {
        tier = tier || found.tier || "";
        icon = icon || found.icon || "";
      }
    }
    return { label: ach.active_title, tier, icon };
  }

  function applyTitleBadgeEl(el, info, emptyText = "Без титула", isLarge = false) {
    if (!el) return;
    const base = isLarge ? "title-badge title-badge-lg" : "title-badge";
    if (info && info.label) {
      const tCls = info.tier ? `tier-${info.tier}` : "tier-gold";
      el.className = `${base} ${tCls}`;
      el.textContent = info.icon ? `${info.icon} ${info.label}` : info.label;
    } else {
      el.className = `${base} tier-none`;
      el.textContent = emptyText;
    }
  }

  function applyAvatarWidget(ringId, imgId, fbId, photoUrl, name, tier, isLarge = false) {
    const ring = $(ringId);
    const img = $(imgId);
    const fb = $(fbId);
    if (ring) {
      const sizeCls = isLarge ? "avatar-ring avatar-ring-lg" : "avatar-ring";
      ring.className = `${sizeCls} ${tier ? `tier-${tier}` : "tier-default"}`;
    }
    if (fb) fb.textContent = getUserInitials(name);
    if (!img || !fb) return;

    const url = String(photoUrl || "").trim();
    if (url && (url.startsWith("https://") || url.startsWith("http://"))) {
      if (img.getAttribute("data-src-loaded") !== url) {
        img.setAttribute("data-src-loaded", url);
        img.onerror = () => {
          img.classList.add("hidden");
          fb.classList.remove("hidden");
        };
        img.onload = () => {
          img.classList.remove("hidden");
          fb.classList.add("hidden");
        };
        img.src = url;
      } else if (img.complete && img.naturalWidth > 0) {
        img.classList.remove("hidden");
        fb.classList.add("hidden");
      }
    } else {
      img.removeAttribute("data-src-loaded");
      img.classList.add("hidden");
      fb.classList.remove("hidden");
    }
  }

  function renderProfileUI() {
    const tgUser = tg && tg.initDataUnsafe && tg.initDataUnsafe.user ? tg.initDataUnsafe.user : null;
    const u = store.user || {};
    const name = u.name || (tgUser ? [tgUser.first_name, tgUser.last_name].filter(Boolean).join(" ") || tgUser.username : "") || "Игрок";
    const username = u.username || (tgUser && tgUser.username) || "";
    const photoUrl = u.photo_url || (tgUser && tgUser.photo_url) || "";
    const tInfo = getActiveTitleInfo();

    if ($("player-name")) $("player-name").textContent = name;
    applyAvatarWidget("corner-avatar-ring", "corner-avatar-img", "corner-avatar-fallback", photoUrl, name, tInfo.tier, false);
    applyTitleBadgeEl($("player-title-badge"), tInfo, "Без титула", false);

    if ($("prof-name")) $("prof-name").textContent = name;
    const uEl = $("prof-username");
    if (uEl) {
      uEl.classList.toggle("hidden", !username);
      if (username) uEl.textContent = `@${username}`;
    }
    const myUid = u.user_id || (tgUser && tgUser.id) || "";
    const idBtn = $("btn-copy-my-id");
    const idVal = $("prof-my-id");
    if (idBtn && idVal) {
      idBtn.classList.toggle("hidden", !myUid);
      if (myUid) idVal.textContent = String(myUid);
    }
    applyAvatarWidget("prof-avatar-ring", "prof-avatar-img", "prof-avatar-fallback", photoUrl, name, tInfo.tier, true);
    applyTitleBadgeEl($("prof-title-badge"), tInfo, "Без титула", true);

    const st = store.stats || {};
    const solo = Number(st.solo_wins || 0);
    const pvp = Number(st.wins || 0);
    const losses = Number(st.losses || 0);
    const totalGames = solo + pvp + losses;
    if ($("stat-solo")) $("stat-solo").textContent = String(solo);
    if ($("stat-wins")) $("stat-wins").textContent = String(pvp);
    if ($("stat-losses")) $("stat-losses").textContent = String(losses);
    if ($("stat-winrate")) $("stat-winrate").textContent = totalGames > 0 ? `${Math.round(((solo + pvp) / totalGames) * 100)}%` : "—";
    if ($("stat-streak")) $("stat-streak").textContent = String(st.win_streak || 0);
    if ($("stat-best-streak")) $("stat-best-streak").textContent = String(st.best_win_streak || 0);

    renderStatsBreakdown();

    const ach = store.achievements;
    const totalAch = (ach && ach.total) || 22;
    const unlockedAch = (ach && ach.unlocked) || 0;
    const pct = totalAch > 0 ? Math.round((unlockedAch / totalAch) * 100) : 0;

    if ($("prof-ach-cnt")) $("prof-ach-cnt").textContent = `${unlockedAch} / ${totalAch}`;
    if ($("prof-ach-fill")) $("prof-ach-fill").style.width = `${pct}%`;

    const dockBadge = $("dock-ach-badge");
    if (dockBadge) {
      dockBadge.textContent = `${unlockedAch}/${totalAch}`;
      dockBadge.classList.toggle("hidden", !ach);
    }

    syncLearnNudge(totalGames);
  }

  function syncLearnNudge(totalGamesOverride) {
    const st = store.stats || {};
    const totalGames = typeof totalGamesOverride === "number"
      ? totalGamesOverride
      : Number(st.solo_wins || 0) + Number(st.wins || 0) + Number(st.losses || 0);
    const showNudge = !store.learnNudgeDismissed && store.stats !== null && totalGames === 0;
    const card = $("learn-nudge-card");
    if (card) card.classList.toggle("hidden", !showNudge);
    const dot = $("dock-learn-dot");
    if (dot) dot.classList.toggle("hidden", !showNudge);
  }

  function formatRecentDate(ts) {
    const sec = Number(ts || 0);
    if (!sec) return "";
    try {
      const d = new Date(sec * 1000);
      return d.toLocaleString("ru-RU", {
        day: "2-digit",
        month: "short",
        hour: "2-digit",
        minute: "2-digit",
      });
    } catch (_) {
      return "";
    }
  }

  function formatWinReasonShort(reason) {
    if (reason === "surrender") return "Сдача";
    if (reason === "market_exhausted") return "Колода";
    return "";
  }

  function renderRecentGamesList(errText = "") {
    const listEl = $("prof-recent-list");
    const statusEl = $("prof-recent-status");
    if (!listEl) return;

    if (statusEl) {
      statusEl.textContent = store.recentGamesLoading ? "Обновляем..." : "";
    }

    if (errText && (!store.recentGames || store.recentGames.length === 0)) {
      listEl.innerHTML = `<div class="prof-recent-empty">${esc(errText)}</div>`;
      return;
    }

    if (store.recentGamesLoading && !store.recentGamesLoaded) {
      listEl.innerHTML = `<div class="prof-recent-empty">Загрузка последних партий...</div>`;
      return;
    }

    const games = store.recentGames || [];
    if (games.length === 0) {
      listEl.innerHTML = `<div class="prof-recent-empty">Завершённых партий пока нет.</div>`;
      return;
    }

    const diffRu = { easy: "Новичок", normal: "Обычный", hard: "Мастер", madness: "Безумие" };
    listEl.innerHTML = games
      .map((g, idx) => {
        const resCls = g.won ? "is-win" : "is-loss";
        const resTxt = g.won ? "Победа" : "Поражение";
        let oppLabel = g.opponent_name || "Соперник";
        if (g.mode === "pvp") {
          oppLabel = `PvP · ${oppLabel}`;
        } else if (g.bot_difficulty && !oppLabel.includes("(") && diffRu[g.bot_difficulty]) {
          oppLabel = `${oppLabel} (${diffRu[g.bot_difficulty]})`;
        }
        const metaParts = [
          `Ходов: ${g.turn || 1}`,
          `${g.my_sanity ?? 0}:${g.opponent_sanity ?? 0}`,
        ];
        const reasonTxt = formatWinReasonShort(g.win_reason);
        if (reasonTxt) metaParts.push(reasonTxt);
        const dt = formatRecentDate(g.updated_at);
        if (dt) metaParts.push(dt);

        return `
          <div class="recent-game-row ${resCls}">
            <div class="recent-game-main">
              <div class="recent-game-top">
                <span class="recent-res-pill ${resCls}">${resTxt}</span>
                <span class="recent-opp-name">${esc(oppLabel)}</span>
              </div>
              <div class="recent-game-sub">${esc(metaParts.join(" · "))}</div>
            </div>
            <button class="recent-log-btn" data-recent-log-idx="${idx}" type="button">Лог</button>
          </div>
        `;
      })
      .join("");
  }

  async function loadRecentGames() {
    if (store.recentGamesLoading) return;
    store.recentGamesLoading = true;
    renderRecentGamesList();
    try {
      const data = await api("/api/profile/recent_games");
      store.recentGames = Array.isArray(data.games) ? data.games : [];
      store.recentGamesLoaded = true;
      store.recentGamesLoading = false;
      renderRecentGamesList();
    } catch (err) {
      store.recentGamesLoading = false;
      renderRecentGamesList("Не удалось загрузить историю партий");
    }
  }

  function openRecentGameLog(idx) {
    const g = (store.recentGames || [])[idx];
    if (!g) return;
    const resCls = g.won ? "is-win" : "is-loss";
    const resTxt = g.won ? "Победа" : "Поражение";
    const dt = formatRecentDate(g.updated_at);
    const reasonTxt = formatWinReasonShort(g.win_reason);
    const metaHtml = [
      `<span class="recent-res-pill ${resCls}">${resTxt}</span>`,
      `<strong>${esc(g.opponent_name || "Соперник")}</strong>`,
      `<span class="log-meta-sep">·</span>`,
      `<span>Рассудок ${esc(g.my_sanity)}:${esc(g.opponent_sanity)}</span>`,
      `<span class="log-meta-sep">·</span>`,
      `<span>Ходов: ${esc(g.turn || 1)}</span>`,
      reasonTxt ? `<span class="log-meta-sep">·</span><span>${esc(reasonTxt)}</span>` : "",
      dt ? `<span class="log-meta-sep">·</span><span>${esc(dt)}</span>` : "",
    ].filter(Boolean).join(" ");

    openLogModal({
      title: `Партия ${g.code || ""}`.trim(),
      logs: Array.isArray(g.log) ? g.log : [],
      metaHtml,
    });
  }

  function defaultStatsBreakdown() {
    return {
      rows: [
        { key: "easy", label: "Новичок", wins: 0, losses: 0, games: 0, winrate: null, streak: 0, best_streak: 0 },
        { key: "normal", label: "Обычный", wins: 0, losses: 0, games: 0, winrate: null, streak: 0, best_streak: 0 },
        { key: "hard", label: "Мастер", wins: 0, losses: 0, games: 0, winrate: null, streak: 0, best_streak: 0 },
        { key: "madness", label: "Безумие", wins: 0, losses: 0, games: 0, winrate: null, streak: 0, best_streak: 0 },
        { key: "pvp", label: "PvP 1 на 1", wins: 0, losses: 0, games: 0, winrate: null, streak: 0, best_streak: 0 },
      ],
      has_legacy_untracked: false,
    };
  }

  function renderStatsBreakdown() {
    const listEl = $("prof-diff-list");
    const noteEl = $("prof-diff-note");
    const statusEl = $("prof-stats-status");
    if (statusEl) statusEl.textContent = store.statsLoading ? "Обновляем..." : "";
    if (!listEl) return;

    const bd = (store.statsBreakdown && Array.isArray(store.statsBreakdown.rows))
      ? store.statsBreakdown
      : defaultStatsBreakdown();

    listEl.innerHTML = bd.rows
      .map((r) => {
        const key = String(r.key || "");
        const w = Number(r.wins || 0);
        const l = Number(r.losses || 0);
        const games = w + l;
        const wrTxt = r.winrate !== null && r.winrate !== undefined
          ? `${r.winrate}%`
          : (games > 0 ? `${Math.round((w / games) * 100)}%` : "—");
        const bestSt = Number(r.best_streak || 0);
        const subTxt = bestSt > 0 ? `лучш. серия: ${bestSt}` : "";
        const rowCls = [
          "prof-diff-row",
          `k-${key}`,
          key === "pvp" ? "is-pvp" : "",
          games === 0 ? "is-empty" : "",
        ].filter(Boolean).join(" ");
        return `
          <div class="${rowCls}">
            <div class="prof-diff-mode">
              <span class="prof-diff-dot k-${esc(key)}"></span>
              <div class="prof-diff-name-wrap">
                <span class="prof-diff-name">${esc(r.label || key)}</span>
                ${subTxt ? `<span class="prof-diff-sub">${esc(subTxt)}</span>` : ""}
              </div>
            </div>
            <span class="prof-diff-num is-win">${w}</span>
            <span class="prof-diff-num is-loss">${l}</span>
            <span class="prof-diff-num is-wr ${games === 0 ? "is-none" : ""}">${esc(wrTxt)}</span>
          </div>
        `;
      })
      .join("");

    if (noteEl) {
      const hasLegacy = Boolean(bd.has_legacy_untracked);
      noteEl.classList.toggle("hidden", !hasLegacy);
      if (hasLegacy) {
        noteEl.textContent = "Детализация по режимам считается с этого обновления — прежние партии учтены только в общих итогах.";
      }
    }
  }

  async function refreshProfileStats() {
    if (store.statsLoading) return;
    store.statsLoading = true;
    renderStatsBreakdown();
    try {
      const data = await api("/api/profile/stats");
      if (data.stats && typeof data.stats === "object") {
        store.stats = data.stats;
      }
      if (data.stats_breakdown && typeof data.stats_breakdown === "object") {
        store.statsBreakdown = data.stats_breakdown;
      }
      store.statsLoading = false;
      renderProfileUI();
    } catch (_) {
      store.statsLoading = false;
      renderStatsBreakdown();
    }
  }

  function openProfileModal() {
    renderProfileUI();
    $("profile-modal").classList.remove("hidden");
    refreshProfileStats();
    loadRecentGames();
  }

  function syncFriendsCountUI() {
    const cnt = Number(store.friendsCount || 0);
    const badge = $("lobby-friends-badge");
    if (badge) {
      badge.textContent = String(cnt);
      badge.classList.toggle("hidden", cnt <= 0);
    }
    const lbl = $("btn-pvp-friends-label");
    if (lbl) {
      lbl.textContent = cnt > 0 ? `Вызвать друга (${cnt})` : "Вызвать друга";
    }
  }

  function renderFriendRowHtml(fr, isRecent = false) {
    const tierCls = fr.title_tier ? `tier-${esc(fr.title_tier)}` : "tier-default";
    const initials = getUserInitials(fr.name);
    const subParts = [];
    if (fr.username) subParts.push(`@${fr.username}`);
    subParts.push(`ID ${fr.user_id}`);
    const titleHtml = fr.title
      ? `<span class="friend-title-pill ${fr.title_tier ? `tier-${esc(fr.title_tier)}` : ""}">${fr.title_icon ? `${esc(fr.title_icon)} ` : ""}${esc(fr.title)}</span>`
      : "";
    const actionsHtml = isRecent
      ? `<button class="friend-add-mini-btn" data-quick-add-id="${esc(fr.user_id)}" type="button">+ В друзья</button>`
      : `<button class="friend-challenge-btn" data-invite-friend-id="${esc(fr.user_id)}" type="button">${store.friendsInviteRoomCode ? "Позвать" : "Вызов"}</button>
         <button class="friend-del-btn" data-remove-friend-id="${esc(fr.user_id)}" type="button" title="Удалить" aria-label="Удалить">✕</button>`;

    return `
      <div class="friend-row">
        <div class="avatar-ring ${tierCls}">
          <span class="avatar-initials">${esc(initials)}</span>
        </div>
        <div class="friend-meta">
          <span class="friend-name">${esc(fr.name || "Игрок")}</span>
          ${titleHtml}
          <span class="friend-sub">${esc(subParts.join(" · "))}</span>
        </div>
        <div class="friend-actions">${actionsHtml}</div>
      </div>
    `;
  }

  function renderFriendsModal(errText = "") {
    const subEl = $("friends-modal-sub");
    if (subEl) {
      subEl.textContent = store.friendsInviteRoomCode
        ? `Нажмите «Позвать», чтобы отправить другу приглашение в комнату ${store.friendsInviteRoomCode} прямо в Telegram.`
        : "Нажмите «Вызов», чтобы создать дуэль и отправить другу кнопку входа прямо в Telegram.";
    }
    const statusEl = $("friends-status-lbl");
    if (statusEl) statusEl.textContent = store.friendsLoading ? "Обновляем..." : "";

    const listEl = $("friends-list");
    if (listEl) {
      if (errText && store.friends.length === 0) {
        listEl.innerHTML = `<div class="prof-recent-empty">${esc(errText)}</div>`;
      } else if (store.friendsLoading && store.friends.length === 0) {
        listEl.innerHTML = `<div class="prof-recent-empty">Загрузка списка друзей...</div>`;
      } else if (store.friends.length === 0) {
        listEl.innerHTML = `<div class="prof-recent-empty">Список пуст. Добавьте друга по @username или Telegram ID выше (или выберите из недавних соперников ниже).</div>`;
      } else {
        listEl.innerHTML = store.friends.map((fr) => renderFriendRowHtml(fr, false)).join("");
      }
    }

    const recBlock = $("friends-recent-block");
    const recList = $("friends-recent-list");
    if (recBlock && recList) {
      const rec = store.recentOpponents || [];
      recBlock.classList.toggle("hidden", rec.length === 0);
      recList.innerHTML = rec.map((fr) => renderFriendRowHtml(fr, true)).join("");
    }
  }

  async function loadFriends() {
    if (store.friendsLoading) return;
    store.friendsLoading = true;
    renderFriendsModal();
    try {
      const data = await api("/api/friends");
      store.friends = Array.isArray(data.friends) ? data.friends : [];
      store.recentOpponents = Array.isArray(data.recent_opponents) ? data.recent_opponents : [];
      store.friendsCount = typeof data.friends_count === "number" ? data.friends_count : store.friends.length;
      store.friendsLoading = false;
      syncFriendsCountUI();
      renderFriendsModal();
    } catch (err) {
      store.friendsLoading = false;
      renderFriendsModal(err.message || "Не удалось загрузить друзей");
    }
  }

  function openFriendsModal(roomCode = "") {
    store.friendsInviteRoomCode = String(roomCode || "").trim().toUpperCase();
    renderFriendsModal();
    $("friends-modal").classList.remove("hidden");
    loadFriends();
  }

  async function addFriendByIdentifier(identifier) {
    const clean = String(identifier || "").trim();
    if (!clean) {
      showToast("Введите @username или Telegram ID друга", true);
      return;
    }
    if (store.busy) return;
    store.busy = true;
    try {
      const data = await api("/api/friends/add", { method: "POST", body: { identifier: clean } });
      store.friends = Array.isArray(data.friends) ? data.friends : [];
      store.recentOpponents = Array.isArray(data.recent_opponents) ? data.recent_opponents : [];
      store.friendsCount = store.friends.length;
      if ($("input-friend-id")) $("input-friend-id").value = "";
      syncFriendsCountUI();
      renderFriendsModal();
      haptic("success");
      const tName = (data.target && data.target.name) || clean;
      showToast(data.added ? `${tName} и вы теперь в друзьях (взаимно)` : `${tName} уже в списке друзей`);
    } catch (err) {
      haptic("error");
      showToast(err.message, true);
    } finally {
      store.busy = false;
    }
  }

  async function removeFriendById(friendId) {
    if (store.busy) return;
    store.busy = true;
    try {
      const data = await api("/api/friends/remove", { method: "POST", body: { friend_id: Number(friendId) } });
      store.friends = Array.isArray(data.friends) ? data.friends : [];
      store.recentOpponents = Array.isArray(data.recent_opponents) ? data.recent_opponents : [];
      store.friendsCount = store.friends.length;
      syncFriendsCountUI();
      renderFriendsModal();
      haptic("light");
      showToast("Удалено из друзей (у обоих)");
    } catch (err) {
      haptic("error");
      showToast(err.message, true);
    } finally {
      store.busy = false;
    }
  }

  async function inviteFriendToDuel(friendId) {
    if (store.busy) return;
    store.busy = true;
    try {
      const payload = { friend_id: Number(friendId) };
      if (store.friendsInviteRoomCode) {
        payload.room_code = store.friendsInviteRoomCode;
      }
      const data = await api("/api/friends/invite", { method: "POST", body: payload });
      $("friends-modal").classList.add("hidden");

      const tName = (data.target && data.target.name) || "Друг";
      if (data.created_new && data.state) {
        store.roomCode = data.code;
        store.inviteLink = data.invite_link || "";
        store.lastEventId = 0;
        store.prevHandUids = new Set();
        store.lastMarketUids = "";
        store.lastHandUids = "";
        store.prevSanity = { me: null, opp: null };
        if (store.boardPref === "random") applyBoard(true);
        showView("game");
        await applyNewState(data.state, data.invite_link || "", true);
        startPolling();
      } else if (data.invite_link) {
        store.inviteLink = data.invite_link;
      }

      if (data.sent) {
        haptic("success");
        showToast(`Приглашение в ${data.code} отправлено: ${tName}`);
      } else {
        haptic("warning");
        showToast(data.send_error || `Комната ${data.code} готова — отправь ссылку вручную`, true);
      }
    } catch (err) {
      haptic("error");
      showToast(err.message, true);
    } finally {
      store.busy = false;
    }
  }

  function renderLobbyAchievementsSummary() {
    renderProfileUI();
    if (store.lobbyTab === "achievements") {
      renderAchievementsPage();
    }
  }

  function renderAchievementsPage() {
    const ach = store.achievements;
    if (!ach || !Array.isArray(ach.items)) return;

    const total = ach.total || ach.items.length;
    const unlocked = ach.unlocked || 0;
    const locked = Math.max(0, total - unlocked);
    const pct = total > 0 ? Math.round((unlocked / total) * 100) : 0;

    if ($("ach-summary-cnt")) $("ach-summary-cnt").textContent = `${unlocked} / ${total}`;
    if ($("ach-summary-pct")) $("ach-summary-pct").textContent = `${pct}%`;
    if ($("ach-summary-fill")) $("ach-summary-fill").style.width = `${pct}%`;

    const tInfo = getActiveTitleInfo();
    applyTitleBadgeEl($("ach-active-title-pill"), tInfo, "Не выбран", false);
    if ($("btn-clear-title")) {
      $("btn-clear-title").classList.toggle("hidden", !tInfo.label);
    }

    const tabs = [
      { id: "all", label: `Все (${total})` },
      { id: "unlocked", label: `Открытые (${unlocked})` },
      { id: "locked", label: `Закрытые (${locked})` },
    ];
    if ($("ach-tabs")) {
      $("ach-tabs").innerHTML = tabs
        .map((t) => `<button class="gal-tab ${store.achFilter === t.id ? "active" : ""}" data-ach-filter="${t.id}" type="button">${t.label}</button>`)
        .join("");
    }

    const filtered = ach.items.filter((it) => {
      if (store.achFilter === "unlocked") return it.unlocked;
      if (store.achFilter === "locked") return !it.unlocked;
      return true;
    });

    const tierRu = { pioneer: "Уникальный", blood: "Кровавый", bronze: "Бронза", silver: "Серебро", gold: "Золото", mythic: "Мифик" };
    const listEl = $("achievements-list");
    if (!listEl) return;
    if (filtered.length === 0) {
      listEl.innerHTML = `<p class="ach-empty">В этой категории пока пусто.</p>`;
      return;
    }

    listEl.innerHTML = filtered
      .map((it) => {
        const cls = [
          "ach-card",
          `tier-${it.tier}`,
          it.unlocked ? "is-unlocked" : "is-locked",
          it.secret && !it.unlocked ? "is-secret" : "",
        ].filter(Boolean).join(" ");

        const progHtml = it.has_progress
          ? `<div class="ach-card-prog">
               <div class="ach-card-prog-track"><div class="ach-card-prog-fill" style="width:${Math.min(100, Math.round((it.progress / Math.max(1, it.target)) * 100))}%"></div></div>
               <span class="ach-card-prog-num">${it.progress} / ${it.target}</span>
             </div>`
          : "";

        let titleHtml = "";
        if (it.title) {
          if (it.unlocked) {
            titleHtml = it.title_equipped
              ? `<button class="ach-title-btn equipped" data-equip-title="" type="button">✓ Титул «${esc(it.title)}»</button>`
              : `<button class="ach-title-btn" data-equip-title="${esc(it.id)}" type="button">Надеть титул «${esc(it.title)}»</button>`;
          } else {
            titleHtml = `<div class="ach-title-hint">Награда: титул «${esc(it.title)}»</div>`;
          }
        }

        return `
          <div class="${cls}">
            <div class="ach-card-ico">${esc(it.icon)}</div>
            <div class="ach-card-main">
              <div class="ach-card-top">
                <span class="ach-card-name">${esc(it.name)}</span>
                <span class="ach-tier-pill tier-${esc(it.tier)}">${tierRu[it.tier] || ""}</span>
              </div>
              <div class="ach-card-desc">${esc(it.desc)}</div>
              ${progHtml}
              ${titleHtml}
            </div>
          </div>
        `;
      })
      .join("");
  }

  function renderLearnIcons() {
    if (store.learnIconsBuilt) return;
    const grid = $("learn-icons-grid");
    if (!grid) return;
    const rows = [
      { icon: ICONS.influence, name: "Влияние", desc: "Валюта хода для покупки новых карт с Рынка и найма Послушника." },
      { icon: ICONS.madness, name: "Урон (Безумие)", desc: "Снижает рассудок соперника или пробивает его локации и Стражей." },
      { icon: ICONS.heal, name: "Восстановление", desc: "Возвращает ваш рассудок (вплоть до 99)." },
      { icon: ICONS.draw, name: "Добор (+N)", desc: "Копится кнопкой «Добор» в панели ресурсов — вы сами решаете, когда взять карту из колоды." },
      { icon: ICONS.loot, name: "Прокрутка (+1/-1)", desc: "Копится кнопкой «Прокрутка»: взять 1 карту и сбросить 1 на выбор. Если рука сильная — можно пропустить." },
      { icon: ICONS.trash, name: "Очистка (Изгнание)", desc: "Навсегда удаляет слабую карту из руки/сброса или карту с Рынка ценой ≤6." },
      { icon: ICONS.discard, name: "Сброс врагу", desc: "Соперник начнёт следующий ход со сброса 1 карты из руки." },
      { icon: ICONS.destroy, name: "Разрушение", desc: "Мгновенно сносит любую локацию соперника, игнорируя прочность и Стражей." },
      { icon: ICONS.return, name: "Возврат изгнанной", desc: "Кладёт карту, изгнанную в этот ход (в том числе с Рынка!), на верх вашей колоды." },
    ];
    grid.innerHTML = rows
      .map(
        (r) => `
        <div class="learn-ico-row">
          <div class="learn-ico-box">${r.icon}</div>
          <div>
            <div class="learn-ico-name">${esc(r.name)}</div>
            <div class="learn-ico-desc">${esc(r.desc)}</div>
          </div>
        </div>`
      )
      .join("");
    store.learnIconsBuilt = true;
  }

  function renderLearnProgress() {
    const p = store.tutorialProgress || { 1: false, 2: false, 3: false, completed: 0, total: 3 };
    const completed = Number(p.completed || 0);
    const total = Number(p.total || 3);
    const lbl = $("learn-progress-lbl");
    if (lbl) lbl.textContent = `Курсы: ${completed} / ${total}`;
    for (const id of [1, 2, 3]) {
      const done = Boolean(p[String(id)] || p[id]);
      const card = $(`lesson-card-${id}`);
      const badge = $(`lesson-badge-${id}`);
      if (card) card.classList.toggle("is-done", done);
      if (badge) {
        badge.className = done ? "lesson-pill-done" : "lesson-pill-start";
        badge.textContent = done ? "✓ Пройдено" : "Начать";
      }
    }
  }

  function switchCollectionSubTab(sub) {
    store.colSubTab = sub === "boards" ? "boards" : "cards";
    document.querySelectorAll("[data-col-tab]").forEach((btn) => {
      btn.classList.toggle("active", btn.getAttribute("data-col-tab") === store.colSubTab);
    });
    if ($("col-pane-cards")) $("col-pane-cards").classList.toggle("hidden", store.colSubTab !== "cards");
    if ($("col-pane-boards")) $("col-pane-boards").classList.toggle("hidden", store.colSubTab !== "boards");
    if (store.colSubTab === "cards") renderGalleryContent();
    else renderBoardsInto("collection-boards-grid");
  }

  function switchLobbyTab(tabName) {
    const valid = ["play", "achievements", "collection", "learn"];
    const next = valid.includes(tabName) ? tabName : "play";
    store.lobbyTab = next;

    valid.forEach((t) => {
      const page = $(`tab-${t}`);
      if (page) {
        page.classList.toggle("active", t === next);
        if (t === next) page.scrollTop = 0;
      }
    });

    document.querySelectorAll("[data-lobby-tab]").forEach((btn) => {
      const isAct = btn.getAttribute("data-lobby-tab") === next;
      btn.classList.toggle("active", isAct);
      btn.setAttribute("aria-selected", isAct ? "true" : "false");
    });

    if (next === "achievements") {
      renderAchievementsPage();
    } else if (next === "collection") {
      switchCollectionSubTab(store.colSubTab);
    } else if (next === "learn") {
      renderLearnIcons();
      renderLearnProgress();
      if (!store.learnNudgeDismissed) {
        store.learnNudgeDismissed = true;
        saveLearnNudgeDismissed();
        syncLearnNudge();
      }
    }
  }

  function syncPlayModeUI() {
    document.querySelectorAll("[data-play-mode]").forEach((btn) => {
      btn.classList.toggle("active", btn.getAttribute("data-play-mode") === store.playMode);
    });
    if ($("mode-pane-solo")) $("mode-pane-solo").classList.toggle("hidden", store.playMode !== "solo");
    if ($("mode-pane-campaign")) $("mode-pane-campaign").classList.toggle("hidden", store.playMode !== "campaign");
    if ($("mode-pane-pvp")) $("mode-pane-pvp").classList.toggle("hidden", store.playMode !== "pvp");
    renderCampaignConsoleCard();
  }

  function renderCampaignConsoleCard() {
    const ov = store.campaignOverview;
    if (!ov) return;
    if ($("cmp-console-title")) $("cmp-console-title").textContent = ov.title || "Протокол Седьмой Палаты";
    const normD = Number(ov.normal_done || 0);
    const nmD = Number(ov.nightmare_done || 0);
    const tot = Number(ov.total_acts || 4);
    if ($("cmp-console-prog")) {
      $("cmp-console-prog").textContent = nmD > 0 ? `${normD}/${tot} · Кошмар ${nmD}/${tot}` : `${normD} / ${tot}`;
    }
    if ($("btn-open-campaign-lbl")) {
      $("btn-open-campaign-lbl").textContent = normD > 0 ? "Продолжить главу" : "Начать главу I";
    }
  }

  function renderCampaignModal() {
    const ov = store.campaignOverview;
    if (!ov) return;
    if ($("cmp-modal-title")) $("cmp-modal-title").textContent = ov.title || "Протокол Седьмой Палаты";
    if ($("cmp-modal-subtitle")) $("cmp-modal-subtitle").textContent = ov.subtitle || "";
    if ($("cmp-modal-desc")) $("cmp-modal-desc").textContent = ov.description || "";
    if ($("cmp-norm-cnt")) $("cmp-norm-cnt").textContent = `${ov.normal_done || 0}/${ov.total_acts || 4}`;
    if ($("cmp-nm-cnt")) $("cmp-nm-cnt").textContent = `${ov.nightmare_done || 0}/${ov.total_acts || 4}`;

    document.querySelectorAll("[data-cmp-diff]").forEach((btn) => {
      btn.classList.toggle("active", btn.getAttribute("data-cmp-diff") === store.campaignDiff);
    });

    const listEl = $("cmp-acts-list");
    if (!listEl) return;
    const diff = store.campaignDiff;
    const romans = { 1: "I", 2: "II", 3: "III", 4: "IV" };
    listEl.innerHTML = (ov.acts || [])
      .map((a) => {
        const cfg = a[diff] || a.normal;
        const unlocked = Boolean(cfg.unlocked);
        const done = Boolean(cfg.completed);
        const revealed = a.revealed !== undefined
          ? Boolean(a.revealed)
          : Boolean((a.normal && (a.normal.unlocked || a.normal.completed)) || unlocked || done);
        const cls = [
          "cmp-act-card",
          diff === "nightmare" ? "is-nightmare" : "",
          done ? "is-done" : "",
          !unlocked ? "is-locked" : "",
          !revealed ? "is-mystery" : "",
        ].filter(Boolean).join(" ");
        const stCls = done ? "st-done" : unlocked ? "st-open" : "st-lock";
        const stTxt = done ? "✓ Пройден" : unlocked ? `${cfg.boss_hp} HP` : "Закрыт";
        const romanNum = romans[a.act_id] || a.act_id;

        if (!revealed) {
          const lockNote = cfg.lock_reason || (diff === "nightmare" ? `Откроется после прохождения Акта ${romanNum} на Обычной` : `Сначала пройдите Акт ${Number(a.act_id) - 1}`);
          return `
            <button class="${cls}" data-cmp-act="${a.act_id}" type="button">
              <div class="cmp-act-avatar is-mystery"><span>?</span></div>
              <div class="cmp-act-body">
                <div class="cmp-act-top">
                  <span class="cmp-act-num">Акт ${romanNum} · ???</span>
                  <span class="cmp-act-state ${stCls}">${esc(stTxt)}</span>
                </div>
                <div class="cmp-act-boss">Неизвестный противник</div>
                <div class="cmp-act-lock-msg">${esc(lockNote)}</div>
              </div>
            </button>
          `;
        }

        const avatarInner = a.portrait_url
          ? `<img src="${esc(a.portrait_url)}" alt="${esc(a.boss_name)}" />`
          : `<span>${esc(a.boss_initials || "??")}</span>`;
        return `
          <button class="${cls}" data-cmp-act="${a.act_id}" type="button">
            <div class="cmp-act-avatar">${avatarInner}</div>
            <div class="cmp-act-body">
              <div class="cmp-act-top">
                <span class="cmp-act-num">Акт ${romanNum} · ${esc(a.location_name)}</span>
                <span class="cmp-act-state ${stCls}">${esc(stTxt)}</span>
              </div>
              <div class="cmp-act-boss">${esc(a.boss_name)}</div>
              <div class="cmp-act-passive">${esc(cfg.passive_title)}: ${esc(cfg.passive_short)}</div>
              ${!unlocked && cfg.lock_reason ? `<div class="cmp-act-lock-msg">${esc(cfg.lock_reason)}</div>` : ""}
            </div>
          </button>
        `;
      })
      .join("");
  }

  async function openCampaignModal() {
    if (store.campaignOverview) {
      renderCampaignModal();
    } else if ($("cmp-acts-list")) {
      $("cmp-acts-list").innerHTML = `<div class="prof-recent-empty">Загрузка главы...</div>`;
    }
    $("campaign-modal").classList.remove("hidden");
    try {
      const data = await api("/api/campaign");
      if (data && data.campaign) {
        store.campaignOverview = data.campaign;
        renderCampaignConsoleCard();
        renderCampaignModal();
      }
    } catch (err) {
      if (!store.campaignOverview && $("cmp-acts-list")) {
        const msg = (err && err.message) ? err.message : "Не удалось загрузить кампанию";
        $("cmp-acts-list").innerHTML = `
          <div class="cmp-error-box">
            <div class="cmp-error-text">${esc(msg)}</div>
            <button id="btn-retry-cmp-load" class="btn btn-gold-outline btn-sm" type="button">Повторить</button>
          </div>
        `;
        if ($("btn-retry-cmp-load")) {
          $("btn-retry-cmp-load").onclick = () => openCampaignModal();
        }
      }
    }
  }

  function openCampaignBriefing(actId) {
    const ov = store.campaignOverview;
    if (!ov || !Array.isArray(ov.acts)) return;
    const act = ov.acts.find((a) => Number(a.act_id) === Number(actId));
    if (!act) return;
    const diff = store.campaignDiff;
    const cfg = act[diff] || act.normal;
    if (!cfg.unlocked) {
      haptic("error");
      showToast(cfg.lock_reason || "Этот акт пока закрыт", true);
      return;
    }

    store.campaignBriefActId = Number(act.act_id);
    const romans = { 1: "I", 2: "II", 3: "III", 4: "IV" };
    if ($("cmp-brief-kicker")) $("cmp-brief-kicker").textContent = `Акт ${romans[act.act_id] || act.act_id} · ${act.location_name}`;
    if ($("cmp-brief-boss")) $("cmp-brief-boss").textContent = act.boss_name;
    if ($("cmp-brief-role")) $("cmp-brief-role").textContent = act.boss_title || "";
    if ($("cmp-brief-hp")) $("cmp-brief-hp").textContent = `${cfg.boss_hp} HP`;
    const diffPill = $("cmp-brief-diff-pill");
    if (diffPill) {
      diffPill.textContent = diff === "nightmare" ? "Кошмар" : "Обычная";
      diffPill.classList.toggle("is-nm", diff === "nightmare");
    }
    if ($("cmp-brief-story")) $("cmp-brief-story").textContent = act.story_intro || "";
    if ($("cmp-brief-passive-title")) $("cmp-brief-passive-title").textContent = cfg.passive_title || "";
    if ($("cmp-brief-passive-desc")) $("cmp-brief-passive-desc").textContent = cfg.passive_desc || "";

    const img = $("cmp-brief-img");
    const init = $("cmp-brief-initials");
    if (init) init.textContent = act.boss_initials || "??";
    if (img && init) {
      if (act.portrait_url) {
        img.src = act.portrait_url;
        img.classList.remove("hidden");
        init.classList.add("hidden");
      } else {
        img.classList.add("hidden");
        init.classList.remove("hidden");
      }
    }

    $("campaign-brief-modal").classList.remove("hidden");
  }

  function getCampaignActVideo(actId) {
    const ov = store.campaignOverview;
    if (!ov || !Array.isArray(ov.acts)) return null;
    const act = ov.acts.find((a) => Number(a.act_id) === Number(actId));
    if (act && act.video_url) {
      return { url: String(act.video_url), poster: String(act.video_poster || "") };
    }
    return null;
  }

  async function startCampaignAct(actId, diffOverride = null) {
    if (store.busy) return;
    store.busy = true;
    const aid = Number(actId) || 1;
    const diff = diffOverride || store.campaignDiff || "normal";

    // Запускаем создание комнаты параллельно; если видео акта уже известно локально —
    // стартуем ролик синхронно внутри жеста клика (для звука в мобильном Telegram WebView).
    const localVid = getCampaignActVideo(aid);
    const createPromise = api("/api/rooms/create", {
      method: "POST",
      body: { mode: "campaign", act_id: aid, difficulty: diff },
    });

    let cutscenePromise = null;
    let startedCutscene = false;
    if (localVid && localVid.url) {
      haptic("medium");
      if ($("campaign-brief-modal")) $("campaign-brief-modal").classList.add("hidden");
      if ($("campaign-modal")) $("campaign-modal").classList.add("hidden");
      if ($("gameover-modal")) $("gameover-modal").classList.add("hidden");
      cutscenePromise = playActCutscene(localVid.url, localVid.poster);
      startedCutscene = true;
    }

    try {
      const data = await createPromise;
      const cmpInfo = data.state && data.state.campaign;

      if (!startedCutscene) {
        haptic("medium");
        if ($("campaign-brief-modal")) $("campaign-brief-modal").classList.add("hidden");
        if ($("campaign-modal")) $("campaign-modal").classList.add("hidden");
        if ($("gameover-modal")) $("gameover-modal").classList.add("hidden");
        if (cmpInfo && cmpInfo.video_url) {
          cutscenePromise = playActCutscene(cmpInfo.video_url, cmpInfo.video_poster || "");
          startedCutscene = true;
        }
      }

      if (cutscenePromise) {
        await cutscenePromise;
      }

      store.roomCode = data.code;
      store.inviteLink = "";
      store.lastEventId = 0;
      store.prevHandUids = new Set();
      store.lastMarketUids = "";
      store.lastHandUids = "";
      store.prevSanity = { me: null, opp: null };
      store.mentorCollapsed = false;
      store.lastTutorialStepId = "";
      store.lastCampaignDialogSeq = 0;

      // Применяем атмосферный фон локации акта (с фолбэком, если новый арт ещё не залит)
      applyCampaignBoard(cmpInfo);

      showView("game");
      await applyNewState(data.state, "", true);
      if (startedCutscene) {
        resumeBgAudioAfterIntro();
      }
    } catch (err) {
      if (startedCutscene) {
        closeIntro({ markSeen: false, immediate: true, resumeAudio: true });
      }
      haptic("error");
      showToast(err.message, true);
    } finally {
      store.busy = false;
    }
  }

  async function setPlayerTitle(titleId) {
    if (store.busy) return;
    store.busy = true;
    try {
      const data = await api("/api/profile/title", { method: "POST", body: { title_id: titleId || "" } });
      if (data.achievements) {
        store.achievements = data.achievements;
        renderProfileUI();
        renderAchievementsPage();
      }
      haptic("success");
      showToast(titleId ? `Титул обновлён` : "Титул снят");
    } catch (err) {
      haptic("error");
      showToast(err.message, true);
    } finally {
      store.busy = false;
    }
  }

  function openInfoModal({ eyebrow = "Особое правило", title = "Механика", body = "", speaker = "", status = "", portraitUrl = "", initials = "", phase2 = false } = {}) {
    const modal = $("info-modal");
    if (!modal) return;
    if ($("info-modal-eyebrow")) $("info-modal-eyebrow").textContent = eyebrow;
    if ($("info-modal-title")) $("info-modal-title").textContent = title;
    if ($("info-modal-body")) $("info-modal-body").textContent = body;

    const hero = $("info-modal-hero");
    if (hero) {
      if (speaker) {
        hero.classList.remove("hidden");
        hero.classList.toggle("is-phase2", Boolean(phase2));
        if ($("info-modal-speaker")) $("info-modal-speaker").textContent = speaker;
        const stEl = $("info-modal-status");
        if (stEl) {
          stEl.textContent = status || "";
          stEl.classList.toggle("hidden", !status);
        }
        const img = $("info-modal-img");
        const init = $("info-modal-initials");
        if (init) init.textContent = initials || "??";
        if (img && init) {
          if (portraitUrl) {
            img.src = portraitUrl;
            img.classList.remove("hidden");
            init.classList.add("hidden");
          } else {
            img.classList.add("hidden");
            init.classList.remove("hidden");
          }
        }
      } else {
        hero.classList.add("hidden");
      }
    }
    modal.classList.remove("hidden");
  }

  function closeInfoModal() {
    if ($("info-modal")) $("info-modal").classList.add("hidden");
  }

  function showToast(msg, isError = false) {
    const el = $("toast");
    el.textContent = msg;
    el.classList.toggle("error", isError);
    el.classList.remove("hidden");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.add("hidden"), 2600);
  }

  function triggerFx(targetId, delta) {
    const target = $(targetId);
    const layer = $("fx-layer");
    if (!target || !layer || !delta) return;

    const rect = target.getBoundingClientRect();
    const el = document.createElement("div");
    el.className = `float-num ${delta < 0 ? "dmg" : "heal"}`;
    el.textContent = delta > 0 ? `+${delta}` : `${delta}`;
    el.style.left = `${rect.left + rect.width / 2}px`;
    el.style.top = `${rect.top + rect.height / 2}px`;
    layer.appendChild(el);
    setTimeout(() => el.remove(), 1100);

    const flash = document.createElement("div");
    flash.className = `screen-flash ${delta < 0 ? "dmg" : "heal"}`;
    layer.appendChild(flash);
    setTimeout(() => flash.remove(), 480);

    if (delta < 0) {
      const panel = targetId === "opp-sanity-box" ? $("opp-panel") : $("my-panel");
      if (panel) {
        panel.classList.remove("shake");
        void panel.offsetWidth;
        panel.classList.add("shake");
      }
    }
  }

  function pulseResource(elId, delta, colorCls) {
    const el = $(elId);
    const layer = $("fx-layer");
    if (!el || !delta) return;
    const chip = el.closest(".res-chip") || el;
    chip.classList.remove("res-pop");
    void chip.offsetWidth;
    chip.classList.add("res-pop");

    if (layer && delta > 0) {
      const rect = chip.getBoundingClientRect();
      const d = document.createElement("div");
      d.className = `float-delta ${colorCls}`;
      d.textContent = `+${delta}`;
      d.style.left = `${rect.left + rect.width / 2}px`;
      d.style.top = `${rect.top}px`;
      layer.appendChild(d);
      setTimeout(() => d.remove(), 880);
    }
  }

  function updateSanityMeter(who, val, maxVal) {
    const numEl = $(who === "me" ? "my-sanity" : "opp-sanity");
    const barEl = $(who === "me" ? "my-sanity-bar" : "opp-sanity-bar");
    const denom = Math.max(50, Number(maxVal || 50));
    if (numEl) numEl.textContent = val;
    if (barEl) barEl.style.width = `${Math.max(0, Math.min(100, (val / denom) * 100))}%`;
  }

  /* ===================================================
     ДВИЖОК АНИМАЦИЙ И ПОШАГОВОГО ПОВТОРА ХОДА СОПЕРНИКА
     =================================================== */
  function wakeWaiters() {
    const list = store.waitResolvers;
    if (!list || list.length === 0) return;
    store.waitResolvers = [];
    for (let i = 0; i < list.length; i++) {
      try { list[i](); } catch (_) {}
    }
  }

  function waitMs(ms) {
    if (store.skipReplayFlag || ms <= 0) return Promise.resolve();
    return new Promise((resolve) => {
      let done = false;
      let tid = null;
      const finish = () => {
        if (done) return;
        done = true;
        if (tid !== null) {
          clearTimeout(tid);
          tid = null;
        }
        const idx = store.waitResolvers.indexOf(finish);
        if (idx !== -1) store.waitResolvers.splice(idx, 1);
        resolve();
      };
      store.waitResolvers.push(finish);
      tid = setTimeout(finish, ms);
    });
  }

  function eventBadgeMeta(type) {
    switch (type) {
      case "play": return { text: "Разыграл", cls: "", glow: "" };
      case "location_tick": return { text: "Локация", cls: "t-buy", glow: "" };
      case "combo": return { text: "★ Комбо", cls: "t-combo", glow: "glow-gold" };
      case "buy": return { text: "Купил с рынка", cls: "t-buy", glow: "" };
      case "sacrifice": return { text: "Жертва", cls: "t-sacrifice", glow: "glow-crimson" };
      case "trash": return { text: "Изгнание", cls: "t-trash", glow: "" };
      case "return_exiled": return { text: "Возврат в колоду", cls: "t-return", glow: "glow-gold" };
      case "destroy_loc": return { text: "Разрушил локацию", cls: "t-destroy", glow: "glow-crimson" };
      case "attack_loc": return { text: "Атака локации", cls: "t-attack", glow: "glow-crimson" };
      case "draw": return { text: "Добор", cls: "t-buy", glow: "" };
      case "loot": return { text: "Прокрутка", cls: "t-buy", glow: "" };
      case "discard": return { text: "Сброс", cls: "t-trash", glow: "" };
      default: return { text: "Действие", cls: "", glow: "" };
    }
  }

  /* Схлопываем подряд идущие стартовые карты (напр. 4 Последователя -> x4) для бодрого темпа */
  function collapseStarterEvents(events) {
    const out = [];
    const starters = new Set(["starter_follower", "starter_whisper"]);
    for (const ev of events) {
      const prev = out[out.length - 1];
      if (
        prev &&
        ev.type === "play" &&
        prev.type === "play" &&
        ev.actor_id === prev.actor_id &&
        starters.has(ev.card_id) &&
        ev.card_id === prev.card_id
      ) {
        prev._count = (prev._count || 1) + 1;
        prev.sanities = ev.sanities;
        if (ev.pool) prev.pool = ev.pool;
        if (ev.turn_totals) prev.turn_totals = ev.turn_totals;
        if (ev.card_id === "starter_follower") prev.summary = `+${prev._count} Влияние`;
        else if (ev.card_id === "starter_whisper") prev.summary = `+${prev._count} Урон`;
      } else {
        out.push({ ...ev, _count: 1 });
      }
    }
    return out;
  }

  function playSfx(kind) {
    if (window.GameAudio && typeof window.GameAudio.playSfx === "function") {
      window.GameAudio.playSfx(kind);
    }
  }

  function showMyActionEcho(ev) {
    if (store.replaying) return;
    const myMult = window.GameSettings ? window.GameSettings.getMySpeedMult() : 1.0;
    if (myMult <= 0) return;
    const stage = $("action-stage");
    const slot = $("stage-slot");
    const replayBar = $("replay-bar");
    if (!stage || !slot) return;

    clearTimeout(store.myEchoTimer);
    clearTimeout(store.myEchoExitTimer);
    replayBar.classList.add("hidden");
    stage.classList.remove("blocking");
    stage.classList.remove("hidden");

    const meta = eventBadgeMeta(ev.type);
    if (ev.type === "attack_player") {
      slot.innerHTML = `
        <div class="stage-strike-banner">
          <div class="strike-dmg-big">-${ev.dmg || 0}</div>
          <div class="strike-label">Удар по рассудку соперника</div>
        </div>
      `;
    } else if (ev.card_id) {
      const myLabelMap = {
        play: "Разыграно",
        combo: "★ Комбо",
        buy: "Куплено в сброс",
        sacrifice: "Принесено в жертву",
        trash: "Изгнано",
        return_exiled: "На верх колоды",
        destroy_loc: "Локация разрушена",
        attack_loc: "Атака локации",
      };
      const badgeTxt = myLabelMap[ev.type] || meta.text;
      slot.innerHTML = `
        <div class="stage-card-wrap from-me compact">
          <div class="stage-action-badge ${meta.cls}">${esc(badgeTxt)}</div>
          <div class="stage-art-frame ${meta.glow}">
            ${renderCardArt(ev.card_id, ev.faction || "starter")}
            <div class="stage-art-title">${esc(ev.card_name || "")}</div>
          </div>
          ${ev.summary ? `<div class="stage-summary-pill">${esc(ev.summary)}</div>` : ""}
        </div>
      `;
    } else {
      stage.classList.add("hidden");
      return;
    }

    const baseDur = ev.type === "combo" || ev.type === "attack_player" ? 760 : 540;
    const duration = Math.round(baseDur * myMult);
    store.myEchoTimer = setTimeout(() => {
      if (!store.replaying) {
        const inner = slot.firstElementChild;
        if (inner) inner.classList.add("exiting");
        store.myEchoExitTimer = setTimeout(() => {
          if (!store.replaying) {
            stage.classList.add("hidden");
            slot.innerHTML = "";
          }
        }, 180);
      }
    }, duration);
  }

  async function playOpponentReplay(oppEvents, finalState, prevMeSanity, prevOppSanity) {
    const oppMult = window.GameSettings ? window.GameSettings.getOppSpeedMult() : 1.0;
    if (oppMult <= 0) return { skipped: false, holdFinishBanner: false };
    const collapsed = collapseStarterEvents(oppEvents);
    if (collapsed.length === 0) return { skipped: false, holdFinishBanner: false };

    store.replaying = true;
    store.skipReplayFlag = false;
    clearTimeout(store.myEchoTimer);
    clearTimeout(store.myEchoExitTimer);
    cancelAllLongPresses();

    const stage = $("action-stage");
    const slot = $("stage-slot");
    const replayBar = $("replay-bar");
    const actorLabel = $("replay-actor");

    const myIdStr = String(finalState.me.user_id);
    const oppIdStr = finalState.opponent ? String(finalState.opponent.user_id) : "";
    let curMe = prevMeSanity ?? finalState.me.sanity;
    let curOpp = prevOppSanity ?? (finalState.opponent ? finalState.opponent.sanity : 50);

    // Фиксируем до-ходовый рассудок на экране, чтобы HP менялось строго в момент удара/лечения!
    updateSanityMeter("me", curMe);
    if (finalState.opponent) updateSanityMeter("opp", curOpp);

    const rcMad = $("rc-mad");
    const rcInf = $("rc-inf");
    const rcHeal = $("rc-heal");
    const rcMadWrap = $("rc-mad-wrap");
    const rcInfWrap = $("rc-inf-wrap");
    const rcHealWrap = $("rc-heal-wrap");

    let curTotals = { influence: 0, madness: 0, heal: 0 };
    let lastTurnKey = "";
    const bumpRc = (el) => {
      if (!el) return;
      el.classList.remove("rc-pop");
      void el.offsetWidth;
      el.classList.add("rc-pop");
    };
    const resetReplayCounters = () => {
      curTotals = { influence: 0, madness: 0, heal: 0 };
      if (rcMad) rcMad.textContent = "0";
      if (rcInf) rcInf.textContent = "0";
      if (rcHeal) rcHeal.textContent = "+0";
      if (rcHealWrap) rcHealWrap.classList.add("hidden");
    };
    resetReplayCounters();

    actorLabel.textContent = `Ход: ${collapsed[0].actor_name || "Соперник"}`;
    replayBar.classList.remove("hidden");
    stage.classList.add("blocking");
    stage.classList.remove("hidden");

    for (const ev of collapsed) {
      if (store.skipReplayFlag) break;

      const turnKey = `${ev.turn || 0}:${ev.actor_id}`;
      if (lastTurnKey && turnKey !== lastTurnKey) {
        resetReplayCounters();
      }
      lastTurnKey = turnKey;
      actorLabel.textContent = ev.turn
        ? `Ход ${ev.turn} · ${ev.actor_name || "Соперник"}`
        : `Ход: ${ev.actor_name || "Соперник"}`;

      if (ev.turn_totals) {
        const nextMad = Number(ev.turn_totals.madness || 0);
        const nextInf = Number(ev.turn_totals.influence || 0);
        const nextHeal = Number(ev.turn_totals.heal || 0);
        if (rcMad) {
          rcMad.textContent = String(nextMad);
          if (nextMad > curTotals.madness) bumpRc(rcMadWrap);
        }
        if (rcInf) {
          rcInf.textContent = String(nextInf);
          if (nextInf > curTotals.influence) bumpRc(rcInfWrap);
        }
        if (rcHeal && rcHealWrap) {
          if (nextHeal > 0) {
            rcHealWrap.classList.remove("hidden");
            rcHeal.textContent = `+${nextHeal}`;
            if (nextHeal > curTotals.heal) bumpRc(rcHealWrap);
          } else {
            rcHealWrap.classList.add("hidden");
          }
        }
        curTotals = { influence: nextInf, madness: nextMad, heal: nextHeal };
      }

      const meta = eventBadgeMeta(ev.type);
      const countBadge = ev._count > 1 ? `<span class="stage-count-badge">×${ev._count}</span>` : "";

      if (ev.type === "attack_player") {
        haptic("heavy");
        playSfx("hit");
        slot.innerHTML = `
          <div class="stage-strike-banner">
            <div class="strike-dmg-big">-${ev.dmg || 0}</div>
            <div class="strike-label">${esc(ev.actor_name)} атакует ваш рассудок!</div>
          </div>
        `;
      } else if (ev.card_id) {
        if (ev.type === "combo") { haptic("medium"); playSfx("combo"); }
        else if (ev.type === "destroy_loc" || ev.type === "attack_loc") { haptic("heavy"); playSfx("hit"); }
        else if (ev.type === "buy") { haptic("light"); playSfx("buy"); }
        else { haptic("light"); playSfx("play"); }

        slot.innerHTML = `
          <div class="stage-card-wrap">
            <div class="stage-action-badge ${meta.cls}">${esc(meta.text)}</div>
            <div class="stage-art-frame ${meta.glow}">
              ${renderCardArt(ev.card_id, ev.faction || "starter")}
              ${countBadge}
              <div class="stage-art-title">${esc(ev.card_name || "")}</div>
            </div>
            ${ev.summary ? `<div class="stage-summary-pill">${esc(ev.summary)}</div>` : ""}
          </div>
        `;
      } else {
        continue;
      }

      // Применяем изменение рассудка точно на этом шаге реплея
      if (ev.sanities) {
        const nextMe = ev.sanities[myIdStr];
        const nextOpp = oppIdStr ? ev.sanities[oppIdStr] : undefined;
        if (typeof nextMe === "number" && nextMe !== curMe) {
          triggerFx("my-sanity-box", nextMe - curMe);
          curMe = nextMe;
          updateSanityMeter("me", curMe);
        }
        if (typeof nextOpp === "number" && nextOpp !== curOpp) {
          triggerFx("opp-sanity-box", nextOpp - curOpp);
          curOpp = nextOpp;
          updateSanityMeter("opp", curOpp);
        }
      }

      const baseHold =
        ev.type === "attack_player" || ev.type === "destroy_loc"
          ? 880
          : ev.type === "combo" || ev.type === "sacrifice"
          ? 780
          : 680;
      await waitMs(Math.round(baseHold * oppMult));

      if (!store.skipReplayFlag) {
        const inner = slot.firstElementChild;
        if (inner) inner.classList.add("exiting");
        await waitMs(170);
      }
    }

    const wasSkipped = store.skipReplayFlag;
    if (finalState && finalState.status === "finished" && !wasSkipped) {
      // Оставляем верхнюю полосу с итоговым уроном хода и снимаем затемнение стола для финальной паузы
      stage.classList.remove("blocking");
      slot.innerHTML = "";
      if (actorLabel) {
        actorLabel.textContent = finalState.turn
          ? `Ход ${finalState.turn} · Итог хода`
          : "Итог хода";
      }
      return { skipped: false, holdFinishBanner: true };
    }

    store.replaying = false;
    store.skipReplayFlag = false;
    replayBar.classList.add("hidden");
    stage.classList.remove("blocking");
    stage.classList.add("hidden");
    slot.innerHTML = "";
    return { skipped: wasSkipped, holdFinishBanner: false };
  }

  async function api(path, options = {}) {
    const res = await fetch(path, {
      method: options.method || "GET",
      headers: {
        "Content-Type": "application/json",
        "X-Telegram-Init-Data": initData,
      },
      body: options.body ? JSON.stringify(options.body) : undefined,
    });
    const rawText = await res.text();
    let data = null;
    if (rawText) {
      try {
        data = JSON.parse(rawText);
      } catch (_) {
        data = null;
      }
    }
    if (!data || typeof data !== "object") {
      throw new Error(`Ошибка ответа сервера (HTTP ${res.status}). Попробуйте ещё раз.`);
    }
    if (!res.ok || !data.ok) {
      throw new Error(data.error || `Ошибка запроса к серверу (HTTP ${res.status})`);
    }
    return data;
  }

  function getEffectRows(eff) {
    if (!eff) return [];
    const rows = [];
    if (eff.influence > 0) rows.push({ icon: ICONS.influence, cls: "st-inf", num: `+${eff.influence}`, text: `+${eff.influence} Влияние`, full: `Влияние +${eff.influence} (покупка карт)` });
    if (eff.madness > 0) rows.push({ icon: ICONS.madness, cls: "st-mad", num: `+${eff.madness}`, text: `+${eff.madness} Урон`, full: `Безумие +${eff.madness} (урон сопернику)` });
    if (eff.heal > 0) rows.push({ icon: ICONS.heal, cls: "st-heal", num: `+${eff.heal}`, text: `+${eff.heal} Рассудок`, full: `Восстановление +${eff.heal} рассудка` });
    if (eff.draw > 0) rows.push({ icon: ICONS.draw, cls: "st-draw", num: `+${eff.draw}`, text: `Добор +${eff.draw}`, full: `Взять карт из колоды: ${eff.draw}` });
    if (eff.loot > 0) rows.push({ icon: ICONS.loot, cls: "st-draw", num: `±${eff.loot}`, text: `Прокрутка +${eff.loot}/-${eff.loot}`, full: `Взять ${eff.loot}, затем сбросить ${eff.loot} на выбор` });
    if (eff.trash > 0) rows.push({ icon: ICONS.trash, cls: "st-trash", num: `${eff.trash}`, text: `Очистка ${eff.trash}`, full: `Изгнать карту (рука, сброс или рынок ≤6)` });
    if (eff.opp_discard > 0) rows.push({ icon: ICONS.discard, cls: "st-disc", num: `-${eff.opp_discard}`, text: `Сброс врагу`, full: `Соперник сбросит карт в начале хода: ${eff.opp_discard}` });
    if (eff.destroy_loc > 0) rows.push({ icon: ICONS.destroy, cls: "st-mad", num: `Снос`, text: `Разрушить локацию`, full: `Мгновенно разрушить любую локацию соперника` });
    if (eff.return_exiled > 0) rows.push({ icon: ICONS.return, cls: "st-heal", num: `Возвр`, text: `Возврат изгнанной`, full: `Вернуть изгнанную в этот ход карту на верх колоды` });
    return rows;
  }

  function effectShortSummary(eff) {
    return getEffectRows(eff).map((r) => r.text).join(" · ") || "—";
  }

  function comboReqText(card) {
    const req = card.combo_req || "faction";
    if (req === "exiled") return "Если в этот ход вы изгнали карту";
    if (req === "discarded") return "Если в этот ход был сброс карты";
    if (req === "location") return "Если у вас на столе есть локация";
    return `Если 2+ карты «${card.faction_name}» на столе`;
  }

  function showView(name) {
    const isGame = name === "game";
    document.body.classList.toggle("in-game", isGame);
    $("lobby-view").classList.toggle("hidden", isGame);
    $("game-view").classList.toggle("hidden", !isGame);
    syncMusicContext();
  }

  function stopPolling() {
    if (store.pollTimer) {
      clearInterval(store.pollTimer);
      store.pollTimer = null;
    }
  }

  function startPolling() {
    stopPolling();
    store.pollTimer = setInterval(async () => {
      if (document.hidden || !store.roomCode || !store.game || store.replaying) return;
      const st = store.game;
      if (st.status === "finished" || st.status === "cancelled") {
        stopPolling();
        return;
      }
      if (st.status === "waiting" || !st.is_my_turn) {
        try {
          const data = await api(`/api/rooms/${store.roomCode}/state`);
          await applyNewState(data.state, data.invite_link, false);
          if (data.newly_unlocked) enqueueAchievementToasts(data.newly_unlocked);
        } catch (_) {}
      }
    }, 2500);
  }

  async function applyNewState(nextState, inviteLink, isInitialLoad = false) {
    if (inviteLink) store.inviteLink = inviteLink;

    const prevMe = store.prevSanity.me;
    const prevOpp = store.prevSanity.opp;
    const prevPool = { ...store.prevPool };

    const events = nextState.events || [];
    const maxEvId = events.length ? events[events.length - 1].id : store.lastEventId;
    const newEvents = isInitialLoad ? [] : events.filter((e) => e.id > store.lastEventId);
    store.lastEventId = Math.max(store.lastEventId, maxEvId);

    const myId = nextState.me ? nextState.me.user_id : null;
    const oppEvents = newEvents.filter((e) => Number(e.actor_id) !== Number(myId));
    const myEvents = newEvents.filter((e) => Number(e.actor_id) === Number(myId));

    // Если при завершении хода сработал наш авто-удар перед ходом соперника — покажем его сразу
    let startMeSan = prevMe;
    let startOppSan = prevOpp;
    if (!isInitialLoad && myEvents.length > 0 && oppEvents.length > 0) {
      const oppIdStr = nextState.opponent ? String(nextState.opponent.user_id) : "";
      const lastMyEv = myEvents[myEvents.length - 1];
      if (lastMyEv && lastMyEv.sanities && oppIdStr && typeof lastMyEv.sanities[oppIdStr] === "number") {
        const afterMyOppSan = lastMyEv.sanities[oppIdStr];
        if (typeof prevOpp === "number" && afterMyOppSan !== prevOpp) {
          playSfx("hit");
          triggerFx("opp-sanity-box", afterMyOppSan - prevOpp);
          updateSanityMeter("opp", afterMyOppSan);
          startOppSan = afterMyOppSan;
          await waitMs(380);
        }
      }
    }

    // Если есть события соперника (ход бота или PvP-соперника) — сначала пошагово проигрываем их!
    const oppMult = window.GameSettings ? window.GameSettings.getOppSpeedMult() : 1.0;
    const playedOppReplay = !isInitialLoad && oppEvents.length > 0 && oppMult > 0;
    let replayResult = { skipped: false, holdFinishBanner: false };
    if (playedOppReplay) {
      replayResult = await playOpponentReplay(oppEvents, nextState, startMeSan, startOppSan);
    }

    store.game = nextState;
    if ((store.game.pool.trash || 0) <= 0) store.trashMode = false;
    if ((store.game.pool.destroy_loc || 0) <= 0) store.destroyMode = false;
    if (store.selectedHandUid && !store.game.me.hand.some((c) => c.uid === store.selectedHandUid)) {
      store.selectedHandUid = null;
    }

    const shouldPauseBeforeGameOver =
      nextState.status === "finished" &&
      playedOppReplay &&
      !replayResult.skipped &&
      Boolean(replayResult.holdFinishBanner);

    renderGame({ deferGameOver: shouldPauseBeforeGameOver });

    // Подсветка и живые дельты для собственных действий игрока
    if (!isInitialLoad && !playedOppReplay) {
      const nextMe = nextState.me ? nextState.me.sanity : null;
      const nextOpp = nextState.opponent ? nextState.opponent.sanity : null;
      if (prevMe !== null && nextMe !== null && prevMe !== nextMe) {
        triggerFx("my-sanity-box", nextMe - prevMe);
      }
      if (prevOpp !== null && nextOpp !== null && prevOpp !== nextOpp) {
        triggerFx("opp-sanity-box", nextOpp - prevOpp);
      }

      const np = nextState.pool || {};
      if ((np.influence || 0) > prevPool.influence) pulseResource("pool-inf", (np.influence || 0) - prevPool.influence, "inf");
      if ((np.madness || 0) > prevPool.madness) pulseResource("pool-mad", (np.madness || 0) - prevPool.madness, "mad");
      if ((np.trash || 0) > prevPool.trash) pulseResource("pool-trash", (np.trash || 0) - prevPool.trash, "gold");
      if ((np.draw || 0) > (prevPool.draw || 0)) pulseResource("pool-draw", (np.draw || 0) - (prevPool.draw || 0), "gold");
      if ((np.loot || 0) > (prevPool.loot || 0)) pulseResource("pool-loot", (np.loot || 0) - (prevPool.loot || 0), "inf");

      // Показываем красивый короткий отклик для последнего важного события игрока (комбо имеет приоритет!)
      if (myEvents.length > 0) {
        const comboEv = [...myEvents].reverse().find((e) => e.type === "combo");
        const featured = comboEv || myEvents[myEvents.length - 1];
        if (featured) {
          if (featured.type === "combo") playSfx("combo");
          else if (featured.type === "attack_player" || featured.type === "attack_loc" || featured.type === "destroy_loc") playSfx("hit");
          else if (featured.type === "buy") playSfx("buy");
          else if (featured.healed > 0) playSfx("heal");
          else if (featured.type !== "discard") playSfx("play");
          if (featured.type !== "discard") showMyActionEcho(featured);
        }
      }
    }

    store.prevSanity.me = nextState.me ? nextState.me.sanity : null;
    store.prevSanity.opp = nextState.opponent ? nextState.opponent.sanity : null;
    store.prevPool = {
      influence: (nextState.pool && nextState.pool.influence) || 0,
      madness: (nextState.pool && nextState.pool.madness) || 0,
      trash: (nextState.pool && nextState.pool.trash) || 0,
      draw: (nextState.pool && nextState.pool.draw) || 0,
      loot: (nextState.pool && nextState.pool.loot) || 0,
    };

    if (shouldPauseBeforeGameOver) {
      // Пауза ~1150 мс: игрок видит финальный стол (0 рассудка, снесённые локации) и итоговый урон хода
      await waitMs(1150);
      store.replaying = false;
      store.skipReplayFlag = false;
      if ($("replay-bar")) $("replay-bar").classList.add("hidden");
      if ($("action-stage")) {
        $("action-stage").classList.remove("blocking");
        $("action-stage").classList.add("hidden");
      }
      if ($("stage-slot")) $("stage-slot").innerHTML = "";
      if (store.roomCode === nextState.code && store.game === nextState && nextState.status === "finished") {
        showGameOverModal(nextState);
      }
    }
  }

  function syncAssets(data) {
    if (!data) return;
    if (data.arts) {
      store.arts = { ...data.arts };
      if (window.CardArt) window.CardArt.setManifest(data.arts);
    }
    if (data.boards && typeof data.boards === "object") {
      store.boards = { ...data.boards };
      applyBoard(false);
    }
    if (data.mentor && typeof data.mentor === "object") {
      store.mentor = { ...data.mentor };
    }
    if (data.intro_video && typeof data.intro_video === "object" && data.intro_video.url) {
      store.introVideo = {
        url: String(data.intro_video.url || ""),
        poster: String(data.intro_video.poster || ""),
      };
      const sec = $("settings-intro-section");
      if (sec) sec.classList.remove("hidden");
    }
    if (window.GameAudio) {
      if (data.music_tracks && typeof window.GameAudio.setMusicTracks === "function") {
        window.GameAudio.setMusicTracks(data.music_tracks);
      }
      if (data.ambient_url) window.GameAudio.setCustomAmbientUrl(data.ambient_url);
      if (data.sfx_urls) window.GameAudio.setCustomSfxUrls(data.sfx_urls);
    }
    if (Array.isArray(data.catalog) && data.catalog.length > 0) {
      store.catalog = data.catalog;
    } else if (data.catalogs && Array.isArray(data.catalogs.rebalance) && data.catalogs.rebalance.length > 0) {
      store.catalog = data.catalogs.rebalance;
    }
    syncGalleryButtonLabel();
    if (store.lobbyTab === "collection") {
      if (store.colSubTab === "cards") renderGalleryContent();
      else renderBoardsInto("collection-boards-grid");
    }
  }

  async function loadArtManifest() {
    try {
      const res = await fetch("/api/art-manifest");
      const data = await res.json();
      if (data && data.ok) syncAssets(data);
    } catch (_) {}
  }

  async function loadLobby() {
    stopPolling();
    store.skipReplayFlag = true;
    store.replaying = false;
    wakeWaiters();
    clearTimeout(store.myEchoTimer);
    clearTimeout(store.myEchoExitTimer);
    cancelAllLongPresses();
    if ($("replay-bar")) $("replay-bar").classList.add("hidden");
    $("action-stage").classList.remove("blocking");
    $("action-stage").classList.add("hidden");
    if ($("stage-slot")) $("stage-slot").innerHTML = "";
    store.roomCode = null;
    store.game = null;
    store.trashMode = false;
    store.destroyMode = false;
    store.selectedHandUid = null;
    store.lastEventId = 0;
    store.prevHandUids = new Set();
    store.lastMarketUids = "";
    store.lastHandUids = "";
    store.prevSanity = { me: null, opp: null };
    store.prevPool = { influence: 0, madness: 0, trash: 0, draw: 0, loot: 0 };
    store.mentorCollapsed = false;
    store.lastTutorialStepId = "";
    store.lastCampaignDialogSeq = 0;
    clearTutorialHighlights();
    if ($("mentor-hud")) {
      $("mentor-hud").classList.add("hidden");
      $("mentor-hud").classList.remove("boss-mode", "boss-twist");
    }
    if ($("boss-passive-bar")) $("boss-passive-bar").classList.add("hidden");
    if ($("mentor-mini-btn")) $("mentor-mini-btn").classList.add("hidden");
    if ($("arena-top-strip")) $("arena-top-strip").classList.add("hidden");
    applyBoard(false);
    showView("lobby");

    try {
      const data = await api("/api/bootstrap");
      syncAssets(data);
      store.user = data.user;
      store.stats = data.stats || {};
      if (data.stats_breakdown && typeof data.stats_breakdown === "object") {
        store.statsBreakdown = data.stats_breakdown;
      }
      store.botUsername = data.bot_username || "";
      if (data.achievements) {
        store.achievements = data.achievements;
      }
      if (data.tutorial_progress && typeof data.tutorial_progress === "object") {
        store.tutorialProgress = data.tutorial_progress;
      }
      if (data.campaign && typeof data.campaign === "object") {
        store.campaignOverview = data.campaign;
        renderCampaignConsoleCard();
        applyBoard(false);
      }
      if (typeof data.friends_count === "number") {
        store.friendsCount = data.friends_count;
      }
      syncFriendsCountUI();
      renderProfileUI();
      renderLearnProgress();
      if (Array.isArray(data.newly_unlocked) && data.newly_unlocked.length > 0) {
        enqueueAchievementToasts(data.newly_unlocked);
      }
      if (store.lobbyTab === "achievements") renderAchievementsPage();
      else if (store.lobbyTab === "collection") switchCollectionSubTab(store.colSubTab);

      const rooms = data.active_rooms || [];
      const block = $("active-rooms-block");
      const list = $("active-rooms-list");
      if (rooms.length === 0) {
        block.classList.add("hidden");
      } else {
        block.classList.remove("hidden");
        list.innerHTML = rooms
          .map((r) => {
            const modeLabel = r.mode === "campaign" ? "Кампания" : r.mode === "solo" ? "Против ИИ" : "Дуэль PvP";
            let statusText = "Ожидание";
            let cls = "";
            if (r.status === "active") {
              statusText = r.is_my_turn ? "Ваш ход" : "Ход врага";
              cls = r.is_my_turn ? "my-turn" : "";
            }
            return `
              <div class="room-item" data-open-room="${esc(r.code)}">
                <div class="room-item-main">
                  <div class="room-item-title">${modeLabel} · ${esc(r.code)}</div>
                  <div class="room-item-sub">${esc(r.opponent_name)} · Ход ${r.turn}</div>
                </div>
                <div class="room-item-right">
                  <span class="room-badge-state ${cls}">${statusText}</span>
                  <button class="btn-del-room" data-delete-room="${esc(r.code)}" title="Удалить" aria-label="Удалить">✕</button>
                </div>
              </div>
            `;
          })
          .join("");
      }
    } catch (err) {
      showToast(err.message, true);
    }
  }

  async function createRoom(mode) {
    if (store.busy) return;
    store.busy = true;
    try {
      const body = mode === "solo" ? { mode, difficulty: store.botDifficulty } : { mode };
      const data = await api("/api/rooms/create", { method: "POST", body });
      haptic("medium");
      store.roomCode = data.code;
      store.lastEventId = 0;
      store.prevHandUids = new Set();
      store.lastMarketUids = "";
    store.lastHandUids = "";
      store.prevSanity = { me: null, opp: null };
      if (store.boardPref === "random") applyBoard(true);
      showView("game");
      const botWentFirst = mode === "solo" && data.state && Array.isArray(data.state.events) && data.state.events.length > 0;
      if (botWentFirst) {
        store.game = data.state;
        renderGame();
        store.prevSanity = { me: 50, opp: 50 };
        showToast("Жеребьёвка: первым ходит ИИ (3 карты)");
        await applyNewState(data.state, data.invite_link, false);
      } else {
        await applyNewState(data.state, data.invite_link, true);
        if (mode === "solo") {
          showToast("Жеребьёвка: вы ходите первым (3 карты)");
        }
      }
      startPolling();
    } catch (err) {
      haptic("error");
      showToast(err.message, true);
    } finally {
      store.busy = false;
    }
  }

  async function startTutorial(lessonId) {
    if (store.busy) return;
    store.busy = true;
    try {
      const lid = Number(lessonId) || 1;
      const data = await api("/api/rooms/create", {
        method: "POST",
        body: { mode: "tutorial", lesson_id: lid },
      });
      haptic("medium");
      $("gameover-modal").classList.add("hidden");
      store.roomCode = data.code;
      store.lastEventId = 0;
      store.prevHandUids = new Set();
      store.lastMarketUids = "";
      store.lastHandUids = "";
      store.prevSanity = { me: null, opp: null };
      store.mentorCollapsed = false;
      store.lastTutorialStepId = "";
      if (store.boardPref === "random") applyBoard(true);
      showView("game");
      await applyNewState(data.state, "", true);
    } catch (err) {
      haptic("error");
      showToast(err.message, true);
    } finally {
      store.busy = false;
    }
  }

  async function joinRoom(code) {
    const clean = (code || "").trim().toUpperCase();
    if (!clean) {
      showToast("Введите код комнаты", true);
      return;
    }
    if (store.busy) return;
    store.busy = true;
    try {
      const data = await api("/api/rooms/join", { method: "POST", body: { code: clean } });
      haptic("medium");
      store.roomCode = data.code;
      store.lastEventId = 0;
      store.prevHandUids = new Set();
      store.lastMarketUids = "";
    store.lastHandUids = "";
      store.prevSanity = { me: null, opp: null };
      if (store.boardPref === "random") applyBoard(true);
      showView("game");
      await applyNewState(data.state, data.invite_link, true);
      if (typeof data.friends_count === "number") {
        store.friendsCount = data.friends_count;
        syncFriendsCountUI();
      }
      if (data.friends_added && data.state && data.state.opponent && data.state.opponent.name) {
        showToast(`Вы теперь друзья с ${data.state.opponent.name}`);
      }
      if (data.newly_unlocked) enqueueAchievementToasts(data.newly_unlocked);
      startPolling();
    } catch (err) {
      haptic("error");
      showToast(err.message, true);
    } finally {
      store.busy = false;
    }
  }

  async function sendAction(payload) {
    if (store.busy || store.replaying || !store.roomCode) return;
    cancelAllLongPresses();
    store.busy = true;
    document.body.classList.add("net-busy");
    if (payload && payload.action === "play" && payload.uid) {
      const escUid = window.CSS && CSS.escape ? CSS.escape(payload.uid) : String(payload.uid).replace(/"/g, "");
      const cardEl = document.querySelector(`#my-hand [data-uid="${escUid}"]`);
      if (cardEl) cardEl.classList.add("is-sending");
    }
    try {
      const data = await api(`/api/rooms/${store.roomCode}/action`, {
        method: "POST",
        body: payload,
      });
      await applyNewState(data.state, data.invite_link, false);
      if (data.newly_unlocked) enqueueAchievementToasts(data.newly_unlocked);
      if (!store.game.is_my_turn && store.game.status === "active") {
        startPolling();
      }
    } catch (err) {
      haptic("error");
      showToast(err.message, true);
      // При рассинхроне (например, двойной клик по купленной карте) тихо подтягиваем актуальный стол
      if (store.roomCode && !store.replaying) {
        try {
          const fresh = await api(`/api/rooms/${store.roomCode}/state`);
          if (fresh && fresh.state) await applyNewState(fresh.state, fresh.invite_link, true);
        } catch (_) {}
      }
    } finally {
      store.busy = false;
      document.body.classList.remove("net-busy");
    }
  }

  function renderTcgCard(card, opts = {}) {
    const effRows = getEffectRows(card.effect);
    const comboRows = getEffectRows(card.combo);
    const hasChoices = Array.isArray(card.choices) && card.choices.length >= 2;
    const hasSac = Boolean(card.has_sacrifice);

    const classes = ["tcg-card", `f-${card.faction}`];
    if (card.is_curse) classes.push("card-curse");
    else if (card.is_seal) classes.push("card-seal");
    else if (card.cost >= 6) classes.push("card-mythic");
    if (opts.galleryMode) classes.push("gallery-card");
    if (opts.extraClass) classes.push(opts.extraClass);
    if (opts.selected) classes.push("selected");
    if (opts.animateEnter) classes.push("card-enter");

    const costOrb = (opts.showCost && !card.unbuyable) ? `<div class="tcg-cost-orb">${card.cost}</div>` : `<div></div>`;
    const rightBadges = [];
    if (card.type === "location") {
      rightBadges.push(`<div class="tcg-def-badge">${card.guardian ? ICONS.shield : ICONS.pillar}<span>${card.defense}</span></div>`);
    }
    if (!opts.galleryMode) {
      if (card.is_curse) rightBadges.push(`<span class="tcg-micro-tag tag-curse">прокл.</span>`);
      if (card.is_seal) rightBadges.push(`<span class="tcg-micro-tag tag-seal">печать</span>`);
      if (hasChoices) rightBadges.push(`<span class="tcg-micro-tag tag-or">или</span>`);
      if (hasSac) rightBadges.push(`<span class="tcg-micro-tag tag-sac">жертва</span>`);
    }

    const isComboLit = opts.comboLit || card.combo_triggered;

    let statPillsHtml = "";
    if (hasChoices) {
      const r0 = getEffectRows(card.choices[0])[0];
      const r1 = getEffectRows(card.choices[1])[0];
      statPillsHtml = `
        ${r0 ? `<span class="stat-pill ${r0.cls}">${r0.icon}<span>${esc(r0.num)}</span></span>` : ""}
        <span class="stat-pill st-or">/</span>
        ${r1 ? `<span class="stat-pill ${r1.cls}">${r1.icon}<span>${esc(r1.num)}</span></span>` : ""}
      `;
    } else {
      statPillsHtml = effRows
        .slice(0, 3)
        .map((r) => `<span class="stat-pill ${r.cls}">${r.icon}<span>${esc(r.num)}</span></span>`)
        .join("");
    }

    const bottomInner = opts.galleryMode
      ? `
        <div class="tcg-title-line">
          <span class="title-f-dot" style="background:${esc(card.faction_color)}"></span>
          <span class="tcg-title">${esc(card.name)}</span>
        </div>
        <div class="gallery-sub-tag" style="color:${esc(card.faction_color)}">${esc(card.faction_name)}</div>
      `
      : `
        <div class="tcg-title-line">
          <span class="title-f-dot" style="background:${esc(card.faction_color)}"></span>
          <span class="tcg-title">${esc(card.name)}</span>
        </div>
        <div class="tcg-stat-row">${statPillsHtml}</div>
        ${
          comboRows.length
            ? `<div class="tcg-combo-mini ${isComboLit ? "active-combo" : ""}">
                <span>★</span>
                ${comboRows.slice(0, 2).map((r) => `${r.icon}<span>${esc(r.num)}</span>`).join("")}
              </div>`
            : ""
        }
      `;

    const delayStyle = opts.enterDelay ? `style="animation-delay:${opts.enterDelay}ms"` : "";

    return `
      <div class="${classes.join(" ")}" data-uid="${esc(card.uid)}" ${delayStyle}>
        <div class="tcg-full-bg">
          ${renderCardArt(card.card_id, card.faction, { lazy: Boolean(opts.galleryMode) })}
        </div>
        <div class="tcg-scrim"></div>
        <div class="tcg-top-bar">
          ${costOrb}
          <div class="tcg-badges-right">${rightBadges.join("")}</div>
        </div>
        <div class="tcg-bottom">${bottomInner}</div>
      </div>
    `;
  }

  function openChoiceModal(card) {
    const choices = card.choices || [];
    $("choice-modal-body").innerHTML = `
      <div class="modal-header sticky-header">
        <h3>${esc(card.name)}</h3>
        <button id="btn-close-choice" class="icon-btn icon-btn-sm">✕</button>
      </div>
      <div class="choice-art-mini">${renderCardArt(card.card_id, card.faction)}</div>
      <p class="gallery-hint" style="text-align:center;">Выберите эффект на этот ход:</p>
      <div class="choice-options">
        ${choices
          .map((ch, idx) => {
            const rows = getEffectRows(ch);
            const label = rows.map((r) => `${r.icon}<span>${esc(r.text)}</span>`).join(`<span style="opacity:0.5">·</span>`);
            return `<button class="choice-btn ${idx === 1 ? "opt-b" : ""}" data-pick-choice="${idx}">${label}</button>`;
          })
          .join("")}
      </div>
    `;
    $("choice-modal").classList.remove("hidden");
    $("btn-close-choice").onclick = () => $("choice-modal").classList.add("hidden");
    $("choice-modal-body").querySelectorAll("[data-pick-choice]").forEach((btn) => {
      btn.onclick = () => {
        const idx = Number(btn.getAttribute("data-pick-choice"));
        $("choice-modal").classList.add("hidden");
        store.selectedHandUid = null;
        haptic("medium");
        sendAction({ action: "play", uid: card.uid, choice_idx: idx });
      };
    });
  }

  function triggerPlayCard(card) {
    if (card.choices && card.choices.length >= 2) {
      openChoiceModal(card);
      return;
    }
    store.selectedHandUid = null;
    haptic("light");
    sendAction({ action: "play", uid: card.uid });
  }

  function openReturnExiledModal() {
    const st = store.game;
    if (!st) return;
    const list = st.exiled_this_turn || [];
    if (list.length === 0) {
      $("return-cards-list").innerHTML = `<p style="color:var(--text-dim)">В этом ходу ещё не было изгнанных карт.</p>`;
    } else {
      $("return-cards-list").innerHTML = list
        .map(
          (c) => `
          <div class="discard-card-row">
            <div>
              <div class="discard-name">${esc(c.name)}</div>
              <div class="discard-sub">Цена ${c.cost} · ${esc(c.faction_name)}</div>
            </div>
            <button class="btn btn-eldritch btn-sm" data-return-uid="${esc(c.uid)}">На верх колоды</button>
          </div>
        `
        )
        .join("");
    }
    $("return-modal").classList.remove("hidden");
  }

  function logRowClass(line) {
    if (/^Комбо(?:\s|«|$)/i.test(line)) return "log-combo";
    if (/^Жертва(?:\s|«|$)/i.test(line)) return "log-sac";
    if (/(наносит \d+ урона|разрушает локацию|сводит соперника с ума)/i.test(line)) return "log-dmg";
    if (/(покупает|нанимает)(?:\s|«)/i.test(line)) return "log-buy";
    return "";
  }

  function renderLogModalBody() {
    const data = store.logModalState || { title: "Журнал партии", logs: [], metaHtml: "" };
    if ($("log-modal-title")) $("log-modal-title").textContent = data.title || "Журнал партии";

    const metaEl = $("log-modal-meta");
    if (metaEl) {
      if (data.metaHtml) {
        metaEl.innerHTML = data.metaHtml;
        metaEl.classList.remove("hidden");
      } else {
        metaEl.innerHTML = "";
        metaEl.classList.add("hidden");
      }
    }

    const orderBtn = $("btn-toggle-log-order");
    if (orderBtn) {
      orderBtn.textContent = store.logNewestFirst ? "С конца ↓" : "С начала ↑";
    }

    const logs = (data.logs || []).map(cleanLogText).filter(Boolean);
    if (!logs.length) {
      $("log-modal-list").innerHTML = `<p style="color:var(--text-dim)">Событий пока нет.</p>`;
      return;
    }

    const groups = [];
    let curGroup = null;
    for (const line of logs) {
      const m = line.match(/^===\s*(.+?)\s*===$/);
      if (m) {
        curGroup = { title: m[1], items: [] };
        groups.push(curGroup);
      } else {
        if (!curGroup) {
          curGroup = { title: "Начало партии", items: [] };
          groups.push(curGroup);
        }
        curGroup.items.push(line);
      }
    }

    const nonEmpty = groups.filter((g) => g.items.length > 0);
    const ordered = store.logNewestFirst ? [...nonEmpty].reverse() : nonEmpty;
    const html = ordered
      .map(
        (g) => `
        <div class="log-turn-group">
          <div class="log-turn-head">${esc(g.title)}</div>
          <div class="log-turn-items">
            ${g.items
              .map((item) => `<div class="log-modal-row ${logRowClass(item)}">${esc(item)}</div>`)
              .join("")}
          </div>
        </div>`
      )
      .join("");

    $("log-modal-list").innerHTML = html || `<p style="color:var(--text-dim)">Событий пока нет.</p>`;
  }

  function openLogModal(customPayload = null) {
    if (customPayload && typeof customPayload === "object") {
      store.logModalState = {
        title: customPayload.title || "Журнал партии",
        logs: Array.isArray(customPayload.logs) ? customPayload.logs : [],
        metaHtml: customPayload.metaHtml || "",
      };
    } else {
      const st = store.game;
      store.logModalState = {
        title: st && st.code ? `Журнал · ${st.code}` : "Журнал партии",
        logs: (st && st.log) || [],
        metaHtml: "",
      };
    }
    renderLogModalBody();
    const sheet = $("log-modal") && $("log-modal").querySelector(".modal-sheet");
    if (sheet) sheet.scrollTop = 0;
    $("log-modal").classList.remove("hidden");
  }

  function getGalleryCards() {
    if (store.catalog && store.catalog.length > 0) return store.catalog;
    return (window.CardArt && window.CardArt.SHOWCASE_CARDS) || [];
  }

  function getCampaignCollectionEntries() {
    const ov = store.campaignOverview;
    if (ov && Array.isArray(ov.collection_cards)) return ov.collection_cards;
    return [];
  }

  function renderGalleryContent() {
    const allCards = getGalleryCards();
    const cmpEntries = getCampaignCollectionEntries();
    const cmpUnlocked = cmpEntries.filter((c) => c && c.unlocked).length;
    const cmpTotal = cmpEntries.length;

    const matchFaction = (card, filter) => {
      if (filter === "all") return true;
      if (filter === "starter") return card.faction === "starter" || card.faction === "neutral";
      return card.faction === filter;
    };

    const tabs = [
      { id: "all", label: "Все", countText: String(allCards.length) },
      { id: "starter", label: "Базовые", countText: String(allCards.filter((c) => matchFaction(c, "starter")).length) },
      { id: "cult", label: "Культисты", countText: String(allCards.filter((c) => matchFaction(c, "cult")).length) },
      { id: "investigator", label: "Сыщики", countText: String(allCards.filter((c) => matchFaction(c, "investigator")).length) },
      { id: "elder", label: "Древние", countText: String(allCards.filter((c) => matchFaction(c, "elder")).length) },
    ];
    if (cmpTotal > 0) {
      tabs.push({ id: "campaign", label: "Кампания", countText: `${cmpUnlocked}/${cmpTotal}`, extraClass: "gal-tab-cmp" });
    }

    syncGalleryButtonLabel();
    if ($("gallery-tabs")) {
      $("gallery-tabs").innerHTML = tabs
        .map((t) => {
          const active = store.galleryFilter === t.id ? "active" : "";
          const exCls = t.extraClass ? ` ${t.extraClass}` : "";
          return `<button class="gal-tab${exCls} ${active}" data-gal-filter="${t.id}" type="button">${t.label} (${t.countText})</button>`;
        })
        .join("");
    }

    if ($("gallery-grid")) {
      if (store.galleryFilter === "campaign") {
        const romans = { 1: "I", 2: "II", 3: "III", 4: "IV" };
        $("gallery-grid").innerHTML = cmpEntries
          .map((entry) => {
            if (!entry.unlocked) {
              const r = romans[entry.campaign_act] || entry.campaign_act || "I";
              return `
                <button class="gal-locked-card" data-locked-cmp-act="${entry.campaign_act}" type="button">
                  <div class="gal-locked-ico">🔒</div>
                  <div class="gal-locked-act">Акт ${r}</div>
                  <div class="gal-locked-sub">Пройдите Акт ${r} на Обычной</div>
                </button>
              `;
            }
            return renderTcgCard(entry, { showCost: entry.cost > 0 && !entry.unbuyable, galleryMode: true });
          })
          .join("");
      } else {
        const filtered = allCards.filter((c) => matchFaction(c, store.galleryFilter));
        $("gallery-grid").innerHTML = filtered
          .map((card) => renderTcgCard(card, { showCost: card.cost > 0, galleryMode: true }))
          .join("");
      }
    }
  }

  /* =========================
     2.5D ИНТЕРАКТИВНОЕ СТЕКЛО И ГИРОСКОП (ТОЛЬКО ПРИ ПРОСМОТРЕ КАРТЫ)
     ========================= */
  const preview3d = {
    el: null,
    isMythic: false,
    active: false,
    pointerDown: false,
    rafId: 0,
    targetRx: 0,
    targetRy: 0,
    targetGx: 50,
    targetGy: 28,
    targetGop: 0.14,
    targetHolo: 0,
    baseBeta: null,
    baseGamma: null,
    usingTgGyro: false,
    tgHandler: null,
    winHandler: null,
    cleanupPointer: null,
  };

  function _applyPreview3dVars() {
    preview3d.rafId = 0;
    const el = preview3d.el;
    if (!el) return;
    el.style.setProperty("--rx", `${preview3d.targetRx.toFixed(2)}deg`);
    el.style.setProperty("--ry", `${preview3d.targetRy.toFixed(2)}deg`);
    el.style.setProperty("--gx", `${preview3d.targetGx.toFixed(1)}%`);
    el.style.setProperty("--gy", `${preview3d.targetGy.toFixed(1)}%`);
    const angle = 132 + preview3d.targetRy * 2.2 - preview3d.targetRx * 1.4;
    el.style.setProperty("--glare-angle", `${angle.toFixed(1)}deg`);
    el.style.setProperty("--g-op", preview3d.targetGop.toFixed(3));
    el.style.setProperty("--holo-op", preview3d.targetHolo.toFixed(3));
  }

  function _schedulePreview3d(rx, ry, intensity) {
    const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
    preview3d.targetRx = clamp(rx, -14, 14);
    preview3d.targetRy = clamp(ry, -14, 14);
    // Свет скользит по стеклу противоположно наклону
    preview3d.targetGx = clamp(50 - preview3d.targetRy * 3.1, 8, 92);
    preview3d.targetGy = clamp(42 + preview3d.targetRx * 3.1, 8, 92);
    const mag = clamp(intensity, 0, 1);
    preview3d.targetGop = 0.14 + mag * 0.72;
    preview3d.targetHolo = preview3d.isMythic ? mag * 0.78 : 0;
    if (!preview3d.rafId) {
      preview3d.rafId = requestAnimationFrame(_applyPreview3dVars);
    }
  }

  function _resetPreview3dRest() {
    if (preview3d.el) preview3d.el.classList.remove("is-tilting");
    _schedulePreview3d(0, 0, 0);
  }

  function stopPreview3D() {
    if (preview3d.rafId) {
      cancelAnimationFrame(preview3d.rafId);
      preview3d.rafId = 0;
    }
    if (preview3d.cleanupPointer) {
      try { preview3d.cleanupPointer(); } catch (_) {}
      preview3d.cleanupPointer = null;
    }
    if (preview3d.usingTgGyro && tg) {
      try {
        if (preview3d.tgHandler && typeof tg.offEvent === "function") {
          tg.offEvent("deviceOrientationChanged", preview3d.tgHandler);
        }
        if (tg.DeviceOrientation && typeof tg.DeviceOrientation.stop === "function") {
          tg.DeviceOrientation.stop();
        }
      } catch (_) {}
    }
    if (preview3d.winHandler) {
      window.removeEventListener("deviceorientation", preview3d.winHandler);
      preview3d.winHandler = null;
    }
    preview3d.usingTgGyro = false;
    preview3d.tgHandler = null;
    preview3d.pointerDown = false;
    preview3d.active = false;
    preview3d.baseBeta = null;
    preview3d.baseGamma = null;
    preview3d.el = null;
  }

  function startPreview3D(wrapEl, isMythic) {
    stopPreview3D();
    if (!wrapEl || !isCard3dEnabled() || document.hidden) return;
    preview3d.el = wrapEl;
    preview3d.isMythic = Boolean(isMythic);
    preview3d.active = true;
    preview3d.baseBeta = null;
    preview3d.baseGamma = null;

    // 1. Взаимодействие от пальца / курсора
    const updateFromClient = (clientX, clientY) => {
      const rect = wrapEl.getBoundingClientRect();
      if (!rect.width || !rect.height) return;
      const nx = ((clientX - rect.left) / rect.width) * 2 - 1; // -1..1
      const ny = ((clientY - rect.top) / rect.height) * 2 - 1; // -1..1
      const rx = -ny * 13;
      const ry = nx * 13;
      const mag = Math.min(1, Math.hypot(nx, ny));
      wrapEl.classList.add("is-tilting");
      _schedulePreview3d(rx, ry, Math.max(0.28, mag));
    };

    const onPointerDown = (e) => {
      preview3d.pointerDown = true;
      try { wrapEl.setPointerCapture(e.pointerId); } catch (_) {}
      updateFromClient(e.clientX, e.clientY);
    };
    const onPointerMove = (e) => {
      if (preview3d.pointerDown || e.pointerType === "mouse") {
        updateFromClient(e.clientX, e.clientY);
      }
    };
    const onPointerUp = () => {
      preview3d.pointerDown = false;
      _resetPreview3dRest();
    };

    wrapEl.addEventListener("pointerdown", onPointerDown);
    wrapEl.addEventListener("pointermove", onPointerMove);
    wrapEl.addEventListener("pointerup", onPointerUp);
    wrapEl.addEventListener("pointercancel", onPointerUp);
    wrapEl.addEventListener("pointerleave", onPointerUp);
    preview3d.cleanupPointer = () => {
      wrapEl.removeEventListener("pointerdown", onPointerDown);
      wrapEl.removeEventListener("pointermove", onPointerMove);
      wrapEl.removeEventListener("pointerup", onPointerUp);
      wrapEl.removeEventListener("pointercancel", onPointerUp);
      wrapEl.removeEventListener("pointerleave", onPointerUp);
    };

    // 2. Гироскоп телефона (только пока открыта модалка просмотра карты!)
    const applyGyroDeg = (betaDeg, gammaDeg) => {
      if (!preview3d.active || preview3d.pointerDown) return;
      if (!Number.isFinite(betaDeg) || !Number.isFinite(gammaDeg)) return;
      if (preview3d.baseBeta === null) {
        preview3d.baseBeta = betaDeg;
        preview3d.baseGamma = gammaDeg;
        return;
      }
      // Медленная адаптация базового угла, чтобы не застревало при смене позы
      const dBeta = betaDeg - preview3d.baseBeta;
      const dGamma = gammaDeg - preview3d.baseGamma;
      preview3d.baseBeta += dBeta * 0.015;
      preview3d.baseGamma += dGamma * 0.015;

      const rx = -dBeta * 0.55;
      const ry = dGamma * 0.55;
      const mag = Math.min(1, Math.hypot(rx, ry) / 11);
      if (mag > 0.04) {
        wrapEl.classList.add("is-tilting");
        _schedulePreview3d(rx, ry, mag);
      }
    };

    const hasTgOrientation = Boolean(
      tg && tg.DeviceOrientation && typeof tg.DeviceOrientation.start === "function" && typeof tg.onEvent === "function"
    );
    if (hasTgOrientation) {
      preview3d.tgHandler = () => {
        const o = tg.DeviceOrientation;
        if (!o) return;
        // Telegram DeviceOrientation отдаёт beta/gamma в радианах
        const betaDeg = Number(o.beta) * (180 / Math.PI);
        const gammaDeg = Number(o.gamma) * (180 / Math.PI);
        applyGyroDeg(betaDeg, gammaDeg);
      };
      try {
        tg.onEvent("deviceOrientationChanged", preview3d.tgHandler);
        tg.DeviceOrientation.start({ refresh_rate: 60, need_absolute: false });
        preview3d.usingTgGyro = true;
      } catch (_) {
        preview3d.usingTgGyro = false;
      }
    } else if (
      typeof window.DeviceOrientationEvent !== "undefined" &&
      typeof window.DeviceOrientationEvent.requestPermission !== "function"
    ) {
      // На Android/десктопе без iOS-запроса разрешений
      preview3d.winHandler = (e) => {
        if (e.beta == null || e.gamma == null) return;
        applyGyroDeg(Number(e.beta), Number(e.gamma));
      };
      window.addEventListener("deviceorientation", preview3d.winHandler, { passive: true });
    }
  }

  function closeCardModal() {
    stopPreview3D();
    $("card-modal").classList.add("hidden");
  }

  function openCardModal(card, context = "view") {
    const st = store.game;
    const effRows = getEffectRows(card.effect);
    const comboRows = getEffectRows(card.combo);
    const sacRows = getEffectRows(card.sacrifice);
    const choices = card.choices || [];

    const actionBtns = [];
    if (st && st.is_my_turn && st.me.pending_self_discard === 0) {
      if (context === "market") {
        if (card.unbuyable) {
          actionBtns.push(`<button class="btn btn-ghost btn-sm" disabled>Печать затмения · нельзя купить</button>`);
        } else if (store.trashMode && card.cost <= 6) {
          actionBtns.push(`<button id="btn-modal-trash-market" class="btn btn-crimson btn-sm">Изгнать с рынка (очистка)</button>`);
        } else {
          const canBuy = st.pool.influence >= card.cost;
          actionBtns.push(
            canBuy
              ? `<button id="btn-modal-buy" class="btn btn-eldritch btn-sm">Купить за ${card.cost} Влияния</button>`
              : `<button class="btn btn-ghost btn-sm" disabled>Нужно ${card.cost} Влияния (есть ${st.pool.influence})</button>`
          );
        }
      } else if (context === "hand") {
        if (store.trashMode) {
          actionBtns.push(`<button id="btn-modal-trash" class="btn btn-crimson btn-sm">Изгнать карту навсегда</button>`);
        } else if (card.unplayable) {
          actionBtns.push(`<button class="btn btn-ghost btn-sm" disabled>Проклятие · изгоните или сбросьте прокруткой</button>`);
        } else if (choices.length >= 2) {
          choices.forEach((ch, idx) => {
            actionBtns.push(
              `<button class="btn ${idx === 0 ? "btn-eldritch" : "btn-crimson"} btn-sm" data-modal-choice="${idx}">Разыграть: ${esc(effectShortSummary(ch))}</button>`
            );
          });
        } else {
          actionBtns.push(`<button id="btn-modal-play" class="btn btn-eldritch btn-sm">Разыграть карту</button>`);
        }
      } else if ((context === "in_play" || context === "my_loc") && sacRows.length > 0) {
        actionBtns.push(`<button id="btn-modal-sacrifice" class="btn btn-crimson btn-sm">Принести в жертву (${esc(effectShortSummary(card.sacrifice))})</button>`);
      }
    }

    const typeDesc =
      card.type === "location"
        ? card.guardian
          ? `Локация-Страж · Прочность ${card.defense} (защищает игрока)`
          : `Локация · Прочность ${card.defense} (работает каждый ход)`
        : "Существо / Артефакт";

    const mythicClass = card.cost >= 6 ? "card-mythic" : "";

    let baseHtml = "";
    if (effRows.length) {
      baseHtml += effRows.map((r) => `<div class="preview-eff-item">${r.icon}<span>${esc(r.full)}</span></div>`).join("");
    }
    if (card.custom_desc) {
      baseHtml += `<div class="preview-eff-item" style="color:#f6e2b4;font-weight:500;">${esc(card.custom_desc)}</div>`;
    }
    if (choices.length >= 2) {
      baseHtml += choices
        .map((ch, i) => {
          const txt = getEffectRows(ch).map((r) => r.text).join(" + ");
          return `<div class="preview-eff-item"><strong style="color:#84c5ff;">${i === 0 ? "ЛИБО:" : "ИЛИ:"}</strong><span>${esc(txt)}</span></div>`;
        })
        .join("");
    }

    $("card-modal-body").innerHTML = `
      <div class="modal-header sticky-header">
        <h3>${esc(card.name)}</h3>
        <button id="btn-close-card-modal" class="icon-btn icon-btn-sm">✕</button>
      </div>
      <div class="preview-art-stage">
        <div class="preview-art-wrap ${mythicClass}" id="preview-art-card">
          ${renderCardArt(card.card_id, card.faction)}
          ${card.cost >= 6 ? `<div class="preview-holo-foil"></div>` : ""}
          <div class="preview-glass-glare"></div>
        </div>
      </div>
      <div class="preview-3d-hint">Поверните телефон или проведите пальцем по карте</div>
      <div class="preview-meta-row">
        <span class="preview-faction-pill">${esc(card.faction_name)}</span>
        <span class="preview-cost-pill">${
          card.is_seal
            ? "Особая печать кампании"
            : card.is_curse
              ? "Проклятие кампании"
              : card.is_campaign_card
                ? `Особая карта · Акт ${({ 1: "I", 2: "II", 3: "III", 4: "IV" })[card.campaign_act] || card.campaign_act}`
                : `Цена: ${card.cost} Влияния`
        }</span>
      </div>
      <div class="preview-box">
        <div class="preview-box-title">${esc(typeDesc)}</div>
        ${baseHtml || `<div class="preview-eff-item">—</div>`}
      </div>
      ${
        comboRows.length
          ? `<div class="preview-box combo-box">
              <div class="preview-box-title">Комбо · ${esc(comboReqText(card))}</div>
              ${comboRows.map((r) => `<div class="preview-eff-item">${r.icon}<span>${esc(r.full)}</span></div>`).join("")}
            </div>`
          : ""
      }
      ${
        sacRows.length
          ? `<div class="preview-box sac-box">
              <div class="preview-box-title">Жертва (изгнать со стола навсегда)</div>
              ${sacRows.map((r) => `<div class="preview-eff-item">${r.icon}<span>${esc(r.full)}</span></div>`).join("")}
            </div>`
          : ""
      }
      ${actionBtns.length ? `<div class="preview-actions">${actionBtns.join("")}</div>` : ""}
    `;

    $("card-modal").classList.remove("hidden");
    startPreview3D($("preview-art-card"), card.cost >= 6);
    $("btn-close-card-modal").onclick = () => closeCardModal();

    const buyBtn = $("btn-modal-buy");
    if (buyBtn) buyBtn.onclick = () => { closeCardModal(); haptic("medium"); sendAction({ action: "buy", uid: card.uid }); };

    const trashMarketBtn = $("btn-modal-trash-market");
    if (trashMarketBtn) trashMarketBtn.onclick = () => { closeCardModal(); haptic("warning"); sendAction({ action: "trash", zone: "market", uid: card.uid }); };

    const playBtn = $("btn-modal-play");
    if (playBtn) playBtn.onclick = () => { closeCardModal(); store.selectedHandUid = null; haptic("light"); sendAction({ action: "play", uid: card.uid }); };

    $("card-modal-body").querySelectorAll("[data-modal-choice]").forEach((btn) => {
      btn.onclick = () => {
        const idx = Number(btn.getAttribute("data-modal-choice"));
        closeCardModal();
        store.selectedHandUid = null;
        haptic("medium");
        sendAction({ action: "play", uid: card.uid, choice_idx: idx });
      };
    });

    const trashBtn = $("btn-modal-trash");
    if (trashBtn) trashBtn.onclick = () => { closeCardModal(); store.selectedHandUid = null; haptic("warning"); sendAction({ action: "trash", zone: "hand", uid: card.uid }); };

    const sacBtn = $("btn-modal-sacrifice");
    if (sacBtn) {
      sacBtn.onclick = () => {
        closeCardModal();
        haptic("heavy");
        sendAction({ action: "sacrifice", zone: context === "my_loc" ? "locations" : "in_play", uid: card.uid });
      };
    }
  }

  function openDiscardModal() {
    const st = store.game;
    if (!st) return;
    const canTrash = st.is_my_turn && st.pool.trash > 0 && st.me.pending_self_discard === 0;
    $("discard-modal-title").textContent = canTrash
      ? `Изгнание из сброса (${st.pool.trash})`
      : `Ваш сброс (${st.me.discard.length})`;

    if (st.me.discard.length === 0) {
      $("discard-cards-list").innerHTML = `<p style="color:var(--text-dim)">Сброс пока пуст.</p>`;
    } else {
      $("discard-cards-list").innerHTML = st.me.discard
        .map(
          (c) => `
          <div class="discard-card-row">
            <div>
              <div class="discard-name">${esc(c.name)}</div>
              <div class="discard-sub">${esc(effectShortSummary(c.effect))}</div>
            </div>
            ${canTrash ? `<button class="btn btn-crimson btn-sm" data-trash-discard-uid="${esc(c.uid)}">Изгнать</button>` : ""}
          </div>
        `
        )
        .join("");
    }
    $("discard-modal").classList.remove("hidden");
  }

  function renderModeBanner() {
    const st = store.game;
    if (!st) return;
    const pendingDiscard = (st.me && st.me.pending_self_discard) || 0;
    const banner = $("mode-banner");
    const bannerText = $("mode-banner-text");
    const bannerActs = $("mode-banner-actions");
    banner.classList.remove("mode-danger");

    const selectedCard = store.selectedHandUid
      ? (st.me.hand || []).find((c) => c.uid === store.selectedHandUid)
      : null;

    if (st.is_my_turn && pendingDiscard > 0) {
      banner.classList.remove("hidden");
      banner.classList.add("mode-danger");
      bannerText.textContent = `Сбросьте карту из руки (осталось: ${pendingDiscard})`;
      bannerActs.innerHTML = "";
    } else if (st.is_my_turn && store.destroyMode) {
      banner.classList.remove("hidden");
      banner.classList.add("mode-danger");
      bannerText.textContent = "Нажмите на любую локацию соперника, чтобы разрушить её";
      bannerActs.innerHTML = `<button class="ctrl-mini" id="btn-cancel-mode">Отмена</button>`;
    } else if (st.is_my_turn && store.trashMode) {
      banner.classList.remove("hidden");
      bannerText.textContent = `Очистка (${st.pool.trash}): тапните карту в руке, на рынке (≤6) или в сбросе`;
      bannerActs.innerHTML = `<button class="ctrl-mini" id="btn-cancel-mode">Готово</button>`;
    } else if (selectedCard && st.is_my_turn) {
      banner.classList.remove("hidden");
      bannerText.textContent = selectedCard.name;
      const playLbl = selectedCard.choices && selectedCard.choices.length >= 2 ? "Выбрать" : "Сыграть";
      bannerActs.innerHTML = `
        <button class="ctrl-mini" id="btn-sel-info">Инфо</button>
        <button class="ctrl-mini ctrl-green" id="btn-sel-play">${playLbl}</button>
      `;
    } else {
      banner.classList.add("hidden");
    }

    const cancelBtn = $("btn-cancel-mode");
    if (cancelBtn) {
      cancelBtn.onclick = () => { store.trashMode = false; store.destroyMode = false; renderGame(); };
    }
    const selInfo = $("btn-sel-info");
    if (selInfo && selectedCard) selInfo.onclick = () => openCardModal(selectedCard, "hand");
    const selPlay = $("btn-sel-play");
    if (selPlay && selectedCard) selPlay.onclick = () => triggerPlayCard(selectedCard);
  }

  function selectHandCardFast(uid) {
    cancelAllLongPresses();
    store.selectedHandUid = uid;
    const handEl = $("my-hand");
    if (handEl) {
      handEl.querySelectorAll(".tcg-card").forEach((el) => {
        el.classList.toggle("selected", el.getAttribute("data-uid") === uid);
      });
    }
    renderModeBanner();
  }

  function clearTutorialHighlights() {
    document.querySelectorAll(".tut-highlight").forEach((el) => el.classList.remove("tut-highlight"));
  }

  function applyMentorImg(imgEl, fbEl, url) {
    if (!imgEl || !fbEl) return;
    if (url) {
      if (imgEl.getAttribute("data-mentor-src") !== url) {
        imgEl.setAttribute("data-mentor-src", url);
        imgEl.onerror = () => {
          imgEl.classList.add("hidden");
          fbEl.classList.remove("hidden");
        };
        imgEl.onload = () => {
          imgEl.classList.remove("hidden");
          fbEl.classList.add("hidden");
        };
        imgEl.src = url;
      } else if (imgEl.complete && imgEl.naturalWidth > 0) {
        imgEl.classList.remove("hidden");
        fbEl.classList.add("hidden");
      }
    } else {
      imgEl.removeAttribute("data-mentor-src");
      imgEl.classList.add("hidden");
      fbEl.classList.remove("hidden");
    }
  }

  function updateMentorAnchorPosition() {
    const hud = $("mentor-hud");
    const cmd = $("command-bar");
    if (!hud || !cmd) return;
    const rect = cmd.getBoundingClientRect();
    if (rect.height > 0 && rect.top > 0) {
      const fromBottom = Math.max(124, Math.round(window.innerHeight - rect.top + 8));
      hud.style.setProperty("--mentor-bottom", `${fromBottom}px`);
    }
  }

  function syncArenaTopStripVisibility() {
    const strip = $("arena-top-strip");
    if (!strip) return;
    const bpVis = Boolean($("boss-passive-bar") && !$("boss-passive-bar").classList.contains("hidden"));
    const miniVis = Boolean($("mentor-mini-btn") && !$("mentor-mini-btn").classList.contains("hidden"));
    strip.classList.toggle("hidden", !bpVis && !miniVis);
    strip.classList.toggle("has-boss-bar", bpVis);
  }

  function renderMentorOverlay(st) {
    clearTutorialHighlights();
    const hud = $("mentor-hud");
    const expEl = $("mentor-expanded");
    const miniEl = $("mentor-mini-btn");
    if (!hud) return;

    const cmp = st && st.mode === "campaign" ? st.campaign : null;
    if (cmp && st.status !== "finished" && cmp.dialog && cmp.dialog.text) {
      const dlg = cmp.dialog;
      const seq = Number(dlg.seq || 0);
      if (seq > store.lastCampaignDialogSeq) {
        store.lastCampaignDialogSeq = seq;
        store.mentorCollapsed = false;
      }
      hud.classList.add("boss-mode");
      hud.classList.remove("dock-mid");
      hud.classList.toggle("boss-twist", dlg.tone === "twist");

      const purl = dlg.portrait_url || cmp.portrait_url || "";
      const initTxt = dlg.initials || cmp.boss_initials || "??";
      if ($("mentor-fallback")) $("mentor-fallback").textContent = initTxt;
      if ($("mentor-mini-fb")) $("mentor-mini-fb").textContent = initTxt;
      applyMentorImg($("mentor-img"), $("mentor-fallback"), purl);
      applyMentorImg($("mentor-mini-img"), $("mentor-mini-fb"), purl);

      if ($("mentor-speaker")) $("mentor-speaker").textContent = dlg.speaker || cmp.boss_name;
      if ($("mentor-title")) $("mentor-title").textContent = dlg.title || cmp.location_name;
      if ($("mentor-text")) $("mentor-text").textContent = dlg.text;
      if ($("mentor-mini-lbl")) $("mentor-mini-lbl").textContent = "Реплика";

      hud.classList.toggle("hidden", store.mentorCollapsed);
      if (expEl) expEl.classList.toggle("hidden", store.mentorCollapsed);
      if (miniEl) miniEl.classList.toggle("hidden", !store.mentorCollapsed);
      syncArenaTopStripVisibility();
      if (!store.mentorCollapsed) updateMentorAnchorPosition();
      return;
    }

    hud.classList.remove("boss-mode", "boss-twist", "dock-mid");
    if ($("mentor-fallback")) $("mentor-fallback").textContent = "СБ";
    if ($("mentor-mini-fb")) $("mentor-mini-fb").textContent = "СБ";

    const tut = st && st.mode === "tutorial" ? st.tutorial : null;
    if (!tut || st.status === "finished") {
      hud.classList.add("hidden");
      if (miniEl) miniEl.classList.add("hidden");
      syncArenaTopStripVisibility();
      return;
    }

    const stepChanged = tut.step_id && tut.step_id !== store.lastTutorialStepId;
    if (stepChanged) {
      store.lastTutorialStepId = tut.step_id;
      if (!tut.advisor_mode) {
        store.mentorCollapsed = false;
      }
    }

    const pose = tut.pose || "welcome";
    const mMap = store.mentor || {};
    const spriteUrl = mMap[pose] || mMap.welcome || Object.values(mMap)[0] || "";

    applyMentorImg($("mentor-img"), $("mentor-fallback"), spriteUrl);
    applyMentorImg($("mentor-mini-img"), $("mentor-mini-fb"), spriteUrl);

    if ($("mentor-speaker")) $("mentor-speaker").textContent = tut.speaker || "Профессор Блэквуд";
    if ($("mentor-title")) $("mentor-title").textContent = tut.title || tut.lesson_title || "";
    if ($("mentor-text")) $("mentor-text").textContent = tut.text || "";
    if ($("mentor-mini-lbl")) $("mentor-mini-lbl").textContent = tut.title || "Совет профессора";

    hud.classList.toggle("hidden", store.mentorCollapsed);
    if (expEl) expEl.classList.toggle("hidden", store.mentorCollapsed);
    if (miniEl) miniEl.classList.toggle("hidden", !store.mentorCollapsed);
    syncArenaTopStripVisibility();

    const hl = tut.highlight;
    const dockMid = Boolean(hl && (hl.selector === "#my-hand" || hl.selector === "#command-bar" || hl.selector === "#btn-end-turn"));
    hud.classList.toggle("dock-mid", dockMid);
    if (!store.mentorCollapsed) updateMentorAnchorPosition();

    if (hl && st.is_my_turn) {
      let primarySel = hl.selector || "";
      if (store.trashMode && hl.trash_mode_selector) primarySel = hl.trash_mode_selector;
      else if (store.destroyMode && hl.destroy_mode_selector) primarySel = hl.destroy_mode_selector;

      const highlightTarget = (sel) => {
        if (!sel) return;
        if (sel === "#my-hand") {
          document.querySelectorAll("#my-hand .tcg-card").forEach((c) => c.classList.add("tut-highlight"));
          return;
        }
        if (sel === "#opp-locations") {
          document.querySelectorAll("#opp-locations .loc-pill").forEach((c) => c.classList.add("tut-highlight"));
          return;
        }
        const el = document.querySelector(sel);
        if (el && !el.classList.contains("hidden")) {
          el.classList.add("tut-highlight");
        }
      };

      highlightTarget(primarySel);
      if (hl.alt_selector && primarySel === hl.selector) {
        highlightTarget(hl.alt_selector);
      }
    }
  }

  function showGameOverModal(st) {
    if (!st || st.status !== "finished") return;
    stopPolling();
    closeInfoModal();
    clearTutorialHighlights();
    if ($("mentor-hud")) $("mentor-hud").classList.add("hidden");
    if ($("mentor-mini-btn")) $("mentor-mini-btn").classList.add("hidden");
    if ($("arena-top-strip")) $("arena-top-strip").classList.toggle("hidden", !($("boss-passive-bar") && !$("boss-passive-bar").classList.contains("hidden")));
    store.recentGamesLoaded = false;

    const won = Number(st.winner_id) === Number(st.me.user_id);
    const isTut = st.mode === "tutorial" && st.tutorial;
    const debriefEl = $("gameover-debrief");
    const nextBtn = $("btn-go-next-tut");
    const retryBtn = $("btn-go-retry-tut");

    $("gameover-icon").innerHTML = won ? ICONS.crown : ICONS.defeat;

    if (isTut) {
      const tut = st.tutorial;
      const lid = Number(tut.lesson_id || 1);
      $("gameover-title").textContent = tut.title || (won ? "Курс пройден!" : "Попробуйте снова");
      $("gameover-desc").textContent = tut.text || "";

      if (debriefEl) {
        const lines = Array.isArray(tut.debrief) ? tut.debrief : [];
        const adv = tut.debrief_advice || "";
        if (lines.length > 0 || adv) {
          debriefEl.innerHTML = `
            <div class="go-debrief-title">Разбор партии</div>
            ${lines.map((l) => `<div class="go-debrief-line">${esc(l)}</div>`).join("")}
            ${adv ? `<div class="go-debrief-advice">${esc(adv)}</div>` : ""}
          `;
          debriefEl.classList.remove("hidden");
        } else {
          debriefEl.innerHTML = "";
          debriefEl.classList.add("hidden");
        }
      }

      if (nextBtn) {
        const showNext = won && lid < 3;
        nextBtn.classList.toggle("hidden", !showNext);
        if (showNext) {
          nextBtn.textContent = lid === 1 ? "Перейти к курсу 2 →" : "Перейти к курсу 3 (Экзамен) →";
          nextBtn.onclick = () => startTutorial(lid + 1);
        }
      }
      if (retryBtn) {
        retryBtn.classList.toggle("hidden", won);
        if (!won) retryBtn.onclick = () => startTutorial(lid);
      }
    } else if (st.mode === "campaign" && st.campaign) {
      const cmp = st.campaign;
      const aid = Number(cmp.act_id || 1);
      const diff = cmp.difficulty || "normal";
      const bossLine = (cmp.dialog && cmp.dialog.text) || "";
      $("gameover-title").textContent = won
        ? (aid === 4 ? "Глава I пройдена!" : `Акт ${aid} пройден!`)
        : "Рассудок сломлен";
      $("gameover-desc").textContent = won
        ? (cmp.story_outro || `Вы одолели босса «${cmp.boss_name}».`)
        : (bossLine || `«${cmp.boss_name}» остановил вас в локации «${cmp.location_name}».`);

      if (debriefEl) {
        const rewardPills = [];
        if (won && cmp.board_unlocked_now) {
          rewardPills.push(`<div class="go-reward-pill">🗺 Открыто поле боя «${esc(cmp.location_name)}» (Коллекция → Поле боя)</div>`);
        }
        if (won && Number(cmp.cards_unlocked_now || 0) > 0) {
          const n = Number(cmp.cards_unlocked_now);
          rewardPills.push(`<div class="go-reward-pill">🃏 Открыты карты босса (${n} шт.) в «Коллекция → Кампания» и режим «Кошмар»</div>`);
        }
        const rewardHtml = rewardPills.join("");
        if ((won && bossLine) || rewardHtml) {
          debriefEl.innerHTML = `
            ${won && bossLine ? `<div class="go-debrief-title">${esc(cmp.boss_name)}</div><div class="go-debrief-advice">«${esc(bossLine)}»</div>` : ""}
            ${rewardHtml}
          `;
          debriefEl.classList.remove("hidden");
        } else {
          debriefEl.innerHTML = "";
          debriefEl.classList.add("hidden");
        }
      }
      if (won) {
        api("/api/campaign").then((d) => {
          if (d && d.campaign) {
            store.campaignOverview = d.campaign;
            renderCampaignConsoleCard();
            if (store.lobbyTab === "collection") switchCollectionSubTab(store.colSubTab);
          }
        }).catch(() => {});
      }

      if (nextBtn) {
        const canNext = won && Boolean(cmp.has_next_act) && diff === "normal";
        nextBtn.classList.toggle("hidden", !canNext);
        if (canNext) {
          nextBtn.textContent = `Перейти к Акту ${aid + 1} →`;
          nextBtn.onclick = () => startCampaignAct(aid + 1, "normal");
        }
      }
      if (retryBtn) {
        retryBtn.classList.toggle("hidden", won);
        if (!won) {
          retryBtn.textContent = "Попробовать снова";
          retryBtn.onclick = () => startCampaignAct(aid, diff);
        }
      }
    } else {
      $("gameover-title").textContent = won ? "Победа!" : "Поражение";
      $("gameover-desc").textContent = won
        ? `Вы сокрушили рассудок соперника (${st.opponent ? st.opponent.name : ""}).`
        : "Ваш рассудок не выдержал шёпота Древних.";
      if (debriefEl) {
        debriefEl.innerHTML = "";
        debriefEl.classList.add("hidden");
      }
      if (nextBtn) nextBtn.classList.add("hidden");
      if (retryBtn) retryBtn.classList.add("hidden");
    }

    $("gameover-modal").classList.remove("hidden");
  }

  function renderGame(opts = {}) {
    const st = store.game;
    if (!st) return;

    const pendingDiscard = (st.me && st.me.pending_self_discard) || 0;
    $("room-badge").textContent = st.code;
    $("my-panel").classList.toggle("is-my-turn", st.is_my_turn);

    const isWaiting = st.status === "waiting";
    $("waiting-box").classList.toggle("hidden", !isWaiting);
    if (isWaiting) $("wait-code").textContent = st.code;

    const bpBar = $("boss-passive-bar");
    if (bpBar) {
      const cmp = st.mode === "campaign" ? st.campaign : null;
      bpBar.classList.toggle("hidden", !cmp);
      if (cmp) {
        bpBar.classList.toggle("phase-2", Number(cmp.phase || 1) >= 2);
        if ($("boss-passive-title")) $("boss-passive-title").textContent = cmp.passive_title || "Босс";
        if ($("boss-passive-short")) $("boss-passive-short").textContent = cmp.passive_short || "";
        applyCampaignBoard(cmp);
      }
      syncArenaTopStripVisibility();
    }
    syncMusicContext();

    // 1. Соперник
    const renderHudTitle = (elId, p) => {
      const el = $(elId);
      if (!el) return;
      const t = (p && p.title) || "";
      if (!t) {
        el.className = "hud-title-chip hidden";
        el.textContent = "";
        return;
      }
      const tier = (p && p.title_tier) ? `tier-${p.title_tier}` : "";
      const ico = (p && p.title_icon) ? `${p.title_icon} ` : "";
      el.className = `hud-title-chip ${tier}`.trim();
      el.textContent = `${ico}${t}`;
    };

    if (st.opponent) {
      $("opp-name").textContent = st.opponent.name;
      renderHudTitle("opp-title-chip", st.opponent);
      updateSanityMeter("opp", st.opponent.sanity, st.opponent.max_sanity || 50);
      $("opp-counts").textContent = `К:${st.opponent.deck_count} · Р:${st.opponent.hand_count} · С:${st.opponent.discard_count}`;

      const atkBtn = $("btn-attack-player");
      if (st.is_my_turn && st.pool.madness > 0 && pendingDiscard === 0) {
        atkBtn.classList.remove("hidden");
        if (st.opponent.has_guardian) {
          atkBtn.innerHTML = `${ICONS.shield}<span>Страж</span>`;
          atkBtn.classList.add("guarded");
        } else {
          atkBtn.innerHTML = `${ICONS.madness}<span>-${st.pool.madness}</span>`;
          atkBtn.classList.remove("guarded");
        }
      } else {
        atkBtn.classList.add("hidden");
      }

      const oppLocs = st.opponent.locations || [];
      const oppPlay = st.opponent.in_play || [];
      $("opp-board-lane").classList.toggle("empty-lane", oppLocs.length === 0 && oppPlay.length === 0);

      $("opp-locations").innerHTML = oppLocs
        .map((loc) => {
          const canDestroy = st.is_my_turn && store.destroyMode && st.pool.destroy_loc > 0;
          const canHit = !canDestroy && st.is_my_turn && st.pool.madness > 0 && (!st.opponent.has_guardian || loc.guardian);
          const thumb = store.arts[loc.card_id] || "";
          const cls = canDestroy ? "destroy-target" : canHit ? "targetable" : "";
          return `
            <div class="loc-pill ${cls}" data-opp-loc="${esc(loc.uid)}" style="border-left-color:${esc(loc.faction_color)}">
              ${thumb ? `<img class="loc-thumb" src="${esc(thumb)}" alt="" />` : ""}
              <div class="loc-meta">
                <span class="loc-name">${esc(loc.name)}</span>
                <div class="loc-hp-row">
                  <span class="loc-hp-num">${loc.guardian ? ICONS.shield : ICONS.pillar}${loc.hp}/${loc.max_hp}</span>
                  ${canDestroy ? `<span style="color:#ff8080;font-weight:800;">СНЕСТИ</span>` : canHit ? `<span style="color:#ff8080;">Удар</span>` : ""}
                </div>
              </div>
            </div>
          `;
        })
        .join("");

      const oppGroups = [];
      const oppByCid = new Map();
      for (const c of oppPlay) {
        const existing = oppByCid.get(c.card_id);
        if (existing) {
          existing.count += 1;
          existing.combo_triggered = existing.combo_triggered || Boolean(c.combo_triggered);
        } else {
          const entry = { card: c, count: 1, combo_triggered: Boolean(c.combo_triggered) };
          oppByCid.set(c.card_id, entry);
          oppGroups.push(entry);
        }
      }
      $("opp-inplay").innerHTML = oppGroups
        .map(
          (g) => `<span class="played-pill ${g.combo_triggered ? "combo-on" : ""}" data-view-uid="${esc(g.card.uid)}"><span class="f-dot" style="background:${esc(g.card.faction_color)}"></span><span>${esc(g.card.name)}</span>${g.count > 1 ? `<span class="pill-cnt">×${g.count}</span>` : ""}</span>`
        )
        .join("");
    } else {
      $("opp-name").textContent = "Ожидание...";
      renderHudTitle("opp-title-chip", null);
      updateSanityMeter("opp", 50);
      $("opp-counts").textContent = "Пригласите друга";
      $("btn-attack-player").classList.add("hidden");
      $("opp-board-lane").classList.add("empty-lane");
      $("opp-locations").innerHTML = "";
      $("opp-inplay").innerHTML = "";
    }

    const logs = (st.log || []).map(cleanLogText).filter((l) => l && !/^===\s*.+\s*===$/.test(l));
    $("log-latest").textContent = logs.length ? `· ${logs[logs.length - 1]}` : "";

    // 2. Рынок
    $("market-deck-count").textContent = st.market_deck_count;
    const canBuyStaple = st.is_my_turn && pendingDiscard === 0 && st.pool.influence >= st.staple.cost;
    $("btn-buy-staple").classList.toggle("affordable", canBuyStaple);

    const af = st.active_factions || {};
    const marketItems = (st.market || []).map((card) => {
      let extra = "";
      if (st.is_my_turn && pendingDiscard === 0 && !card.unbuyable) {
        if (store.trashMode && card.cost <= 6) extra = "trash-target";
        else if (st.pool.influence >= card.cost) extra = "affordable";
      }
      return { card, extra };
    });
    const marketUids = marketItems.map((x) => x.card.uid).join("|");
    const marketWrap = $("market-cards");
    if (marketUids !== store.lastMarketUids || marketWrap.children.length !== marketItems.length) {
      cancelAllLongPresses();
      store.lastMarketUids = marketUids;
      marketWrap.innerHTML = marketItems
        .map((x) => renderTcgCard(x.card, { showCost: true, extraClass: x.extra }))
        .join("");
    } else {
      for (let i = 0; i < marketItems.length; i++) {
        const el = marketWrap.children[i];
        if (!el) continue;
        const ex = marketItems[i].extra;
        el.classList.toggle("affordable", ex === "affordable");
        el.classList.toggle("trash-target", ex === "trash-target");
      }
    }

    // 3. Мои локации и сыгранные карты
    const myLocs = st.me.locations || [];
    const myPlay = st.me.in_play || [];
    $("my-board-zone").classList.toggle("empty-lane", myLocs.length === 0 && myPlay.length === 0);

    $("my-locations").innerHTML = myLocs
      .map((loc) => {
        const thumb = store.arts[loc.card_id] || "";
        const canSac = st.is_my_turn && pendingDiscard === 0 && loc.has_sacrifice;
        return `
          <div class="loc-pill ${canSac ? "has-sac" : ""}" data-my-loc="${esc(loc.uid)}" style="border-left-color:${esc(loc.faction_color)}">
            ${thumb ? `<img class="loc-thumb" src="${esc(thumb)}" alt="" />` : ""}
            <div class="loc-meta">
              <span class="loc-name">${esc(loc.name)}</span>
              <div class="loc-hp-row">
                <span class="loc-hp-num">${loc.guardian ? ICONS.shield : ICONS.pillar}${loc.hp}/${loc.max_hp}</span>
                ${canSac ? `<span class="sac-tag">Жертва</span>` : ""}
              </div>
            </div>
          </div>`;
      })
      .join("");

    const mySacItems = [];
    const myPlainGroups = [];
    const myPlainByCid = new Map();
    for (const c of myPlay) {
      const canSac = st.is_my_turn && pendingDiscard === 0 && c.has_sacrifice;
      if (canSac) {
        mySacItems.push(c);
      } else {
        const existing = myPlainByCid.get(c.card_id);
        if (existing) {
          existing.count += 1;
          existing.combo_triggered = existing.combo_triggered || Boolean(c.combo_triggered);
        } else {
          const entry = { card: c, count: 1, combo_triggered: Boolean(c.combo_triggered) };
          myPlainByCid.set(c.card_id, entry);
          myPlainGroups.push(entry);
        }
      }
    }

    const mySacHtml = mySacItems
      .map(
        (c) => `
          <span class="played-pill ${c.combo_triggered ? "combo-on" : ""} has-sac" data-my-inplay="${esc(c.uid)}">
            <span class="f-dot" style="background:${esc(c.faction_color)}"></span>
            <span>${esc(c.name)}</span>
            <span class="sac-tag">Жертва</span>
          </span>`
      )
      .join("");

    const myPlainHtml = myPlainGroups
      .map(
        (g) => `
          <span class="played-pill ${g.combo_triggered ? "combo-on" : ""}" data-my-inplay="${esc(g.card.uid)}">
            <span class="f-dot" style="background:${esc(g.card.faction_color)}"></span>
            <span>${esc(g.card.name)}</span>
            ${g.count > 1 ? `<span class="pill-cnt">×${g.count}</span>` : ""}
          </span>`
      )
      .join("");

    $("my-inplay").innerHTML = mySacHtml + myPlainHtml;

    // 4. Командная полоса ресурсов
    $("pool-inf").textContent = st.pool.influence || 0;
    $("pool-mad").textContent = st.pool.madness || 0;

    const canDrawFromDeck = ((st.me.deck_count || 0) + (st.me.discard_count || 0)) > 0;

    const hasDraw = st.is_my_turn && (st.pool.draw || 0) > 0;
    const drawBtn = $("btn-use-draw");
    drawBtn.classList.toggle("hidden", !hasDraw);
    drawBtn.disabled = !hasDraw || pendingDiscard > 0 || !canDrawFromDeck;
    $("pool-draw").textContent = st.pool.draw || 0;

    const hasLoot = st.is_my_turn && (st.pool.loot || 0) > 0;
    const lootBtn = $("btn-use-loot");
    lootBtn.classList.toggle("hidden", !hasLoot);
    lootBtn.disabled = !hasLoot || pendingDiscard > 0 || !canDrawFromDeck;
    $("pool-loot").textContent = st.pool.loot || 0;

    const hasTrash = st.is_my_turn && (st.pool.trash || 0) > 0;
    $("btn-mode-trash").classList.toggle("hidden", !hasTrash);
    $("btn-mode-trash").classList.toggle("active", store.trashMode);
    $("btn-mode-trash").disabled = !hasTrash || pendingDiscard > 0;
    $("pool-trash").textContent = st.pool.trash || 0;
    $("btn-trash-discard").classList.toggle("hidden", !hasTrash || pendingDiscard > 0);

    const hasDestroy = st.is_my_turn && (st.pool.destroy_loc || 0) > 0;
    $("btn-mode-destroy").classList.toggle("hidden", !hasDestroy);
    $("btn-mode-destroy").classList.toggle("active", store.destroyMode);
    $("btn-mode-destroy").disabled = !hasDestroy || pendingDiscard > 0;
    $("pool-destroy").textContent = st.pool.destroy_loc || 0;

    const hasReturn = st.is_my_turn && (st.pool.return_exiled || 0) > 0 && (st.exiled_this_turn || []).length > 0;
    $("btn-mode-return").classList.toggle("hidden", !hasReturn);
    $("btn-mode-return").disabled = !hasReturn || pendingDiscard > 0;
    $("pool-return").textContent = st.pool.return_exiled || 0;

    const synMap = [
      { key: "cult", color: "#e04646" },
      { key: "investigator", color: "#4897f7" },
      { key: "elder", color: "#a86ef7" },
    ];
    $("faction-synergies").innerHTML = synMap
      .filter((s) => af[s.key] > 0)
      .map(
        (s) => `<span class="syn-dot-pill ${af[s.key] >= 2 ? "syn-active" : ""}"><span class="f-dot" style="background:${s.color}"></span>${af[s.key]}</span>`
      )
      .join("");

    const hasSimpleInHand = (st.me.hand || []).some((c) => !c.unplayable && !(c.choices && c.choices.length >= 2));
    const canPlayAll = st.is_my_turn && pendingDiscard === 0 && !store.trashMode && hasSimpleInHand;
    $("btn-play-all").classList.toggle("hidden", !canPlayAll);

    const endBtn = $("btn-end-turn");
    endBtn.disabled = !st.is_my_turn || pendingDiscard > 0;
    const autoMad = st.is_my_turn && pendingDiscard === 0 ? (st.pool.madness || 0) : 0;
    const oppGuarded = Boolean(st.opponent && st.opponent.has_guardian);
    const willAutoStrike = autoMad > 0 && isAutoStrikeEnabled() && !oppGuarded;
    endBtn.classList.toggle("auto-strike", willAutoStrike);
    if (!st.is_my_turn) {
      endBtn.textContent = "Ход врага";
    } else if (pendingDiscard > 0) {
      endBtn.textContent = `Сброс (${pendingDiscard})`;
    } else if (willAutoStrike) {
      endBtn.textContent = `Удар -${autoMad} · Конец`;
    } else {
      endBtn.textContent = "Конец хода";
    }

    // 5. Баннер активного режима
    renderModeBanner();

    // 6. Моя рука и HUD (с плавным входом новых карт)
    $("my-name").textContent = st.me.name;
    renderHudTitle("my-title-chip", st.me);
    updateSanityMeter("me", st.me.sanity, st.me.max_sanity || 50);
    $("my-deck-cnt").textContent = st.me.deck_count;
    $("my-discard-cnt").textContent = st.me.discard_count;
    $("my-exiled-cnt").textContent = st.me.exiled_count;

    const turnBadge = $("turn-indicator");
    turnBadge.textContent = st.is_my_turn ? `Ход ${st.turn} · Ваш` : `Ход ${st.turn} · Враг`;
    turnBadge.classList.toggle("wait", !st.is_my_turn);

    const handArr = st.me.hand || [];
    const handUids = handArr.map((c) => c.uid).join("|");
    const handWrap = $("my-hand");
    const handMeta = handArr.map((card) => {
      let cls = "";
      if (st.is_my_turn) {
        if (pendingDiscard > 0) cls = "discard-target";
        else if (store.trashMode) cls = "trash-target";
      }
      const wouldCombo =
        (card.combo_req === "exiled" && st.turn_flags && st.turn_flags.exiled) ||
        (card.combo_req === "discarded" && st.turn_flags && st.turn_flags.discarded) ||
        (card.combo_req === "location" && myLocs.length >= 1) ||
        (card.combo_req === "faction" && card.faction !== "starter" && (af[card.faction] || 0) >= 1);
      const selected = pendingDiscard === 0 && store.selectedHandUid === card.uid;
      return { card, cls, wouldCombo, selected };
    });

    const nextHandUids = new Set(handArr.map((c) => c.uid));
    if (handUids !== store.lastHandUids || handWrap.children.length !== handMeta.length) {
      cancelAllLongPresses();
      store.lastHandUids = handUids;
      let newCardCounter = 0;
      handWrap.innerHTML = handMeta
        .map(({ card, cls, wouldCombo, selected }) => {
          const isNewCard = !store.prevHandUids.has(card.uid);
          const delay = isNewCard ? newCardCounter++ * 45 : 0;
          return renderTcgCard(card, {
            showCost: false,
            extraClass: cls,
            selected,
            comboLit: wouldCombo,
            animateEnter: isNewCard,
            enterDelay: delay,
          });
        })
        .join("");
    } else {
      for (let i = 0; i < handMeta.length; i++) {
        const el = handWrap.children[i];
        if (!el) continue;
        const { cls, wouldCombo, selected } = handMeta[i];
        el.classList.toggle("selected", selected);
        el.classList.toggle("discard-target", cls === "discard-target");
        el.classList.toggle("trash-target", cls === "trash-target");
        const comboEl = el.querySelector(".tcg-combo-mini");
        if (comboEl) comboEl.classList.toggle("active-combo", Boolean(wouldCombo));
      }
    }
    store.prevHandUids = nextHandUids;

    // Наставник и подсветка в обучении
    renderMentorOverlay(st);

    // Финал партии
    if (st.status === "finished") {
      stopPolling();
      store.recentGamesLoaded = false;
      if (!opts.deferGameOver) {
        showGameOverModal(st);
      }
    } else {
      $("gameover-modal").classList.add("hidden");
    }
  }

  function findCardAnywhere(uid) {
    if (!uid) return null;
    const st = store.game;
    const lists = st
      ? [
          st.me && st.me.hand,
          st.market,
          st.me && st.me.locations,
          st.me && st.me.in_play,
          st.opponent && st.opponent.locations,
          st.opponent && st.opponent.in_play,
          st.me && st.me.discard,
          st.exiled_this_turn,
          store.catalog,
          getCampaignCollectionEntries().filter((c) => c && c.unlocked),
          window.CardArt && window.CardArt.SHOWCASE_CARDS,
        ]
      : [
          store.catalog,
          getCampaignCollectionEntries().filter((c) => c && c.unlocked),
          window.CardArt && window.CardArt.SHOWCASE_CARDS,
        ];
    for (let i = 0; i < lists.length; i++) {
      const arr = lists[i];
      if (!arr || !arr.length) continue;
      for (let j = 0; j < arr.length; j++) {
        if (arr[j].uid === uid) return arr[j];
      }
    }
    return null;
  }

  const _longPressCancelers = [];
  function cancelAllLongPresses() {
    for (let i = 0; i < _longPressCancelers.length; i++) {
      _longPressCancelers[i]();
    }
  }

  function _hasBlockingModalOpen() {
    const ids = ["card-modal", "choice-modal", "confirm-end-modal", "discard-modal", "return-modal", "gameover-modal", "settings-modal", "info-modal"];
    for (let i = 0; i < ids.length; i++) {
      const el = $(ids[i]);
      if (el && !el.classList.contains("hidden")) return true;
    }
    return false;
  }

  window.addEventListener("pointerup", cancelAllLongPresses, { passive: true });
  window.addEventListener("pointercancel", cancelAllLongPresses, { passive: true });
  window.addEventListener("blur", cancelAllLongPresses, { passive: true });

  function attachLongPress(container, selector, attrName, context) {
    if (!container) return;
    let timer = null;
    let activePid = null;
    let downEl = null;
    let startX = 0;
    let startY = 0;
    let downAt = 0;

    const clear = () => {
      if (timer !== null) {
        clearTimeout(timer);
        timer = null;
      }
      activePid = null;
      downEl = null;
    };
    _longPressCancelers.push(clear);

    container.addEventListener("pointerdown", (e) => {
      if (store.replaying || store.busy || store.introActive || _hasBlockingModalOpen()) return;
      if (e.isPrimary === false) return;
      if (e.pointerType === "mouse" && e.button !== 0) return;
      const el = e.target.closest(selector);
      if (!el) return;
      const uid = el.getAttribute(attrName);
      if (!uid) return;
      clear();
      activePid = e.pointerId;
      downEl = el;
      startX = e.clientX;
      startY = e.clientY;
      downAt = Date.now();
      timer = setTimeout(() => {
        const targetEl = downEl;
        const elapsed = Date.now() - downAt;
        clear();
        if (!targetEl || !targetEl.isConnected) return;
        if (store.replaying || store.busy || store.introActive || _hasBlockingModalOpen()) return;
        if (elapsed < 500) return;
        const card = findCardAnywhere(uid);
        if (card) {
          store.longPressBlockUntil = Date.now() + 360;
          haptic("medium");
          openCardModal(card, context);
        }
      }, 560);
    }, { passive: true });

    container.addEventListener("pointermove", (e) => {
      if (timer === null) return;
      if (activePid !== null && e.pointerId !== activePid) return;
      if (Math.hypot(e.clientX - startX, e.clientY - startY) > 12) clear();
    }, { passive: true });

    container.addEventListener("pointerup", clear, { passive: true });
    container.addEventListener("pointercancel", clear, { passive: true });
    container.addEventListener("scroll", clear, { passive: true });
    container.addEventListener("click", clear, { capture: true, passive: true });
    container.addEventListener("contextmenu", (e) => {
      if (e.target.closest(selector)) e.preventDefault();
    });
  }

  attachLongPress($("my-hand"), "[data-uid]", "data-uid", "hand");
  attachLongPress($("market-cards"), "[data-uid]", "data-uid", "market");
  attachLongPress($("opp-locations"), "[data-opp-loc]", "data-opp-loc", "view");
  attachLongPress($("my-locations"), "[data-my-loc]", "data-my-loc", "my_loc");
  attachLongPress($("my-inplay"), "[data-my-inplay]", "data-my-inplay", "in_play");

  /* События */
  $("btn-skip-replay").onclick = () => {
    haptic("light");
    store.skipReplayFlag = true;
    wakeWaiters();
  };


  function syncBotDiffUI() {
    document.querySelectorAll("[data-bot-diff]").forEach((btn) => {
      btn.classList.toggle("active", btn.getAttribute("data-bot-diff") === store.botDifficulty);
    });
    const hintEl = $("bot-diff-hint");
    if (hintEl) {
      hintEl.textContent = BOT_DIFF_HINTS[store.botDifficulty] || BOT_DIFF_HINTS.normal;
      hintEl.classList.toggle("is-madness", store.botDifficulty === "madness");
    }
  }

  function syncGalleryButtonLabel() {
    const lbl = $("col-cards-label");
    if (lbl) {
      const cnt = (store.catalog && store.catalog.length) || 49;
      lbl.textContent = `Карты (${cnt})`;
    }
  }

  $("lobby-dock").onclick = (e) => {
    const btn = e.target.closest("[data-lobby-tab]");
    if (!btn) return;
    const tab = btn.getAttribute("data-lobby-tab");
    if (tab && tab !== store.lobbyTab) {
      haptic("light");
      switchLobbyTab(tab);
    }
  };

  $("play-mode-switch").onclick = (e) => {
    const btn = e.target.closest("[data-play-mode]");
    if (!btn) return;
    const rawM = btn.getAttribute("data-play-mode") || "solo";
    const mode = (rawM === "pvp" || rawM === "campaign") ? rawM : "solo";
    if (mode !== store.playMode) {
      store.playMode = mode;
      savePlayMode(mode);
      haptic("light");
      syncPlayModeUI();
    }
  };

  if ($("btn-open-campaign")) {
    $("btn-open-campaign").onclick = () => { haptic("light"); openCampaignModal(); };
  }
  if ($("btn-close-campaign")) {
    $("btn-close-campaign").onclick = () => $("campaign-modal").classList.add("hidden");
  }
  if ($("cmp-diff-switch")) {
    $("cmp-diff-switch").onclick = (e) => {
      const btn = e.target.closest("[data-cmp-diff]");
      if (!btn) return;
      const d = btn.getAttribute("data-cmp-diff") === "nightmare" ? "nightmare" : "normal";
      if (d !== store.campaignDiff) {
        store.campaignDiff = d;
        haptic("light");
        renderCampaignModal();
      }
    };
  }
  if ($("cmp-acts-list")) {
    $("cmp-acts-list").onclick = (e) => {
      const card = e.target.closest("[data-cmp-act]");
      if (!card) return;
      haptic("light");
      openCampaignBriefing(Number(card.getAttribute("data-cmp-act")) || 1);
    };
  }
  if ($("btn-close-cmp-brief")) {
    $("btn-close-cmp-brief").onclick = () => $("campaign-brief-modal").classList.add("hidden");
  }
  if ($("btn-start-cmp-act")) {
    $("btn-start-cmp-act").onclick = () => startCampaignAct(store.campaignBriefActId, store.campaignDiff);
  }
  if ($("btn-close-info")) {
    $("btn-close-info").onclick = () => closeInfoModal();
  }
  if ($("btn-ok-info")) {
    $("btn-ok-info").onclick = () => closeInfoModal();
  }
  if ($("boss-passive-bar")) {
    $("boss-passive-bar").onclick = () => {
      const cmp = store.game && store.game.campaign;
      if (!cmp) return;
      haptic("light");
      const romans = { 1: "I", 2: "II", 3: "III", 4: "IV" };
      const diffLbl = cmp.difficulty === "nightmare" ? "Кошмар" : "Обычная";
      const actNum = romans[cmp.act_id] || cmp.act_id || "I";
      openInfoModal({
        eyebrow: `Акт ${actNum} · ${diffLbl}`,
        title: cmp.passive_title || "Особое правило",
        body: cmp.passive_desc || cmp.passive_short || "",
        speaker: cmp.boss_name || "",
        status: cmp.passive_short || "",
        portraitUrl: cmp.portrait_url || "",
        initials: cmp.boss_initials || "??",
        phase2: Number(cmp.phase || 1) >= 2,
      });
    };
  }

  $("bot-diff-bar").onclick = (e) => {
    const btn = e.target.closest("[data-bot-diff]");
    if (!btn) return;
    const diff = btn.getAttribute("data-bot-diff") || "normal";
    store.botDifficulty = diff;
    saveBotDiff(diff);
    haptic("light");
    syncBotDiffUI();
  };

  $("btn-open-profile").onclick = () => { haptic("light"); openProfileModal(); };
  $("btn-close-profile").onclick = () => $("profile-modal").classList.add("hidden");
  if ($("btn-copy-my-id")) {
    $("btn-copy-my-id").onclick = async () => {
      const uid = $("prof-my-id") ? $("prof-my-id").textContent : "";
      if (!uid || uid === "—") return;
      try {
        await navigator.clipboard.writeText(uid);
        haptic("success");
        showToast(`ID ${uid} скопирован`);
      } catch (_) {
        showToast(`Твой ID: ${uid}`);
      }
    };
  }
  if ($("btn-lobby-friends")) {
    $("btn-lobby-friends").onclick = () => {
      haptic("light");
      openFriendsModal("");
    };
  }
  if ($("btn-pvp-friends")) {
    $("btn-pvp-friends").onclick = () => {
      haptic("light");
      openFriendsModal("");
    };
  }
  if ($("btn-invite-friend-wait")) {
    $("btn-invite-friend-wait").onclick = () => {
      haptic("light");
      openFriendsModal(store.roomCode || "");
    };
  }
  if ($("btn-close-friends")) {
    $("btn-close-friends").onclick = () => $("friends-modal").classList.add("hidden");
  }
  if ($("btn-add-friend")) {
    $("btn-add-friend").onclick = () => addFriendByIdentifier($("input-friend-id") ? $("input-friend-id").value : "");
  }
  if ($("input-friend-id")) {
    $("input-friend-id").onkeydown = (e) => {
      if (e.key === "Enter") {
        e.preventDefault();
        addFriendByIdentifier($("input-friend-id").value);
      }
    };
  }
  if ($("friends-list")) {
    $("friends-list").onclick = (e) => {
      const invBtn = e.target.closest("[data-invite-friend-id]");
      if (invBtn) {
        inviteFriendToDuel(invBtn.getAttribute("data-invite-friend-id"));
        return;
      }
      const delBtn = e.target.closest("[data-remove-friend-id]");
      if (delBtn) {
        removeFriendById(delBtn.getAttribute("data-remove-friend-id"));
      }
    };
  }
  if ($("friends-recent-list")) {
    $("friends-recent-list").onclick = (e) => {
      const addBtn = e.target.closest("[data-quick-add-id]");
      if (addBtn) {
        addFriendByIdentifier(addBtn.getAttribute("data-quick-add-id"));
      }
    };
  }
  $("btn-prof-change-title").onclick = () => {
    $("profile-modal").classList.add("hidden");
    haptic("light");
    switchLobbyTab("achievements");
  };
  $("btn-prof-open-ach").onclick = () => {
    $("profile-modal").classList.add("hidden");
    haptic("light");
    switchLobbyTab("achievements");
  };

  if ($("btn-nudge-learn")) {
    $("btn-nudge-learn").onclick = () => {
      haptic("light");
      switchLobbyTab("learn");
    };
  }
  if ($("btn-dismiss-nudge")) {
    $("btn-dismiss-nudge").onclick = (e) => {
      e.stopPropagation();
      store.learnNudgeDismissed = true;
      saveLearnNudgeDismissed();
      haptic("light");
      syncLearnNudge();
    };
  }

  document.querySelectorAll("[data-lesson]").forEach((btn) => {
    btn.onclick = () => {
      const lid = Number(btn.getAttribute("data-lesson")) || 1;
      haptic("medium");
      startTutorial(lid);
    };
  });

  const collapseMentorBubble = () => {
    store.mentorCollapsed = true;
    haptic("light");
    renderMentorOverlay(store.game);
  };
  if ($("btn-mentor-collapse")) {
    $("btn-mentor-collapse").onclick = (e) => {
      e.stopPropagation();
      collapseMentorBubble();
    };
  }
  const mentorBubbleEl = document.querySelector("#mentor-expanded .mentor-bubble");
  if (mentorBubbleEl) {
    mentorBubbleEl.onclick = () => collapseMentorBubble();
  }
  if ($("mentor-mini-btn")) {
    $("mentor-mini-btn").onclick = () => {
      store.mentorCollapsed = false;
      haptic("light");
      renderMentorOverlay(store.game);
    };
  }

  $("col-subtabs").onclick = (e) => {
    const btn = e.target.closest("[data-col-tab]");
    if (!btn) return;
    const sub = btn.getAttribute("data-col-tab") || "cards";
    if (sub !== store.colSubTab) {
      haptic("light");
      switchCollectionSubTab(sub);
    }
  };

  $("btn-create-solo").onclick = () => createRoom("solo");
  $("btn-create-pvp").onclick = () => createRoom("pvp");
  $("btn-join-room").onclick = () => joinRoom($("input-room-code").value);
  $("input-room-code").onkeydown = (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      joinRoom($("input-room-code").value);
    }
  };

  if ($("ach-tabs")) {
    $("ach-tabs").onclick = (e) => {
      const btn = e.target.closest("[data-ach-filter]");
      if (!btn) return;
      store.achFilter = btn.getAttribute("data-ach-filter") || "all";
      haptic("light");
      renderAchievementsPage();
    };
  }
  if ($("achievements-list")) {
    $("achievements-list").onclick = (e) => {
      const btn = e.target.closest("[data-equip-title]");
      if (!btn) return;
      setPlayerTitle(btn.getAttribute("data-equip-title") || "");
    };
  }
  if ($("btn-clear-title")) {
    $("btn-clear-title").onclick = () => setPlayerTitle("");
  }

  $("btn-game-board").onclick = () => { haptic("light"); openBoardsModal(); };
  $("btn-close-boards").onclick = () => $("boards-modal").classList.add("hidden");

  $("btn-open-log").onclick = () => { haptic("light"); openLogModal(); };
  $("btn-close-log").onclick = () => $("log-modal").classList.add("hidden");
  if ($("btn-toggle-log-order")) {
    $("btn-toggle-log-order").onclick = () => {
      store.logNewestFirst = !store.logNewestFirst;
      haptic("light");
      renderLogModalBody();
    };
  }
  if ($("prof-recent-list")) {
    $("prof-recent-list").onclick = (e) => {
      const btn = e.target.closest("[data-recent-log-idx]");
      if (!btn) return;
      const idx = Number(btn.getAttribute("data-recent-log-idx"));
      if (Number.isFinite(idx)) {
        haptic("light");
        openRecentGameLog(idx);
      }
    };
  }

  $("btn-close-return").onclick = () => $("return-modal").classList.add("hidden");
  $("return-cards-list").onclick = (e) => {
    const btn = e.target.closest("[data-return-uid]");
    if (!btn) return;
    const uid = btn.getAttribute("data-return-uid");
    $("return-modal").classList.add("hidden");
    haptic("success");
    sendAction({ action: "return_exiled", uid });
  };

  $("boards-grid").onclick = (e) => {
    const card = e.target.closest("[data-board-id]");
    if (!card) return;
    handleBoardChoice(card.getAttribute("data-board-id") || "random", true);
  };

  $("collection-boards-grid").onclick = (e) => {
    const card = e.target.closest("[data-board-id]");
    if (!card) return;
    handleBoardChoice(card.getAttribute("data-board-id") || "random", false);
  };

  $("gallery-tabs").onclick = (e) => {
    const tab = e.target.closest("[data-gal-filter]");
    if (!tab) return;
    store.galleryFilter = tab.getAttribute("data-gal-filter") || "all";
    haptic("light");
    renderGalleryContent();
  };

  $("gallery-grid").onclick = (e) => {
    const lockedEl = e.target.closest("[data-locked-cmp-act]");
    if (lockedEl) {
      const actNum = Number(lockedEl.getAttribute("data-locked-cmp-act")) || 1;
      const romans = { 1: "I", 2: "II", 3: "III", 4: "IV" };
      haptic("error");
      showToast(`Откроется после прохождения Акта ${romans[actNum] || actNum} на Обычной`, true);
      return;
    }
    const cardEl = e.target.closest("[data-uid]");
    if (!cardEl) return;
    const card = findCardAnywhere(cardEl.getAttribute("data-uid"));
    if (card) { haptic("light"); openCardModal(card, "view"); }
  };

  $("active-rooms-list").onclick = (e) => {
    const delBtn = e.target.closest("[data-delete-room]");
    if (delBtn) {
      e.stopPropagation();
      dismissRoom(delBtn.getAttribute("data-delete-room"));
      return;
    }
    const item = e.target.closest("[data-open-room]");
    if (item) joinRoom(item.getAttribute("data-open-room"));
  };

  /* =========================
     МОДАЛКА НАСТРОЕК
     ========================= */
  function syncSettingsModal() {
    if (!window.GameSettings) return;
    const s = window.GameSettings.get();
    document.querySelectorAll("[data-setting-seg]").forEach((group) => {
      const key = group.getAttribute("data-setting-seg");
      group.querySelectorAll(".seg-btn").forEach((btn) => {
        btn.classList.toggle("active", btn.getAttribute("data-val") === s[key]);
      });
    });
    const asEl = $("set-auto-strike");
    if (asEl) asEl.checked = Boolean(s.autoStrike);
    $("set-card-fx").checked = Boolean(s.cardFx);
    const ubEl = $("set-ui-blur");
    if (ubEl) ubEl.checked = Boolean(s.uiBlur);
    const c3dEl = $("set-card-3d");
    if (c3dEl) c3dEl.checked = Boolean(s.card3dGlare);
    $("set-music-enabled").checked = Boolean(s.musicEnabled);
    $("set-sfx-enabled").checked = Boolean(s.sfxEnabled);
    const ceEl = $("set-confirm-end");
    if (ceEl) ceEl.checked = Boolean(store.confirmEndTurn);
    const pct = Math.round((s.musicVolume || 0) * 100);
    $("set-music-volume").value = String(pct);
    $("set-music-vol-val").textContent = `${pct}%`;
    const mSub = $("music-status-sub");
    if (mSub && window.GameAudio) {
      const mCnt = typeof window.GameAudio.getMusicTrackCount === "function" ? window.GameAudio.getMusicTrackCount() : (window.GameAudio.hasAmbientTrack() ? 1 : 0);
      mSub.textContent = mCnt > 1 ? `Контекстных саундтреков: ${mCnt} (web/music/)` : (mCnt === 1 ? "Саундтрек подключён (добавьте треки в web/music/)" : "Треки не загружены (добавьте web/music/lobby.mp3)");
    }
  }

  function openSettingsModal() {
    syncSettingsModal();
    $("settings-modal").classList.remove("hidden");
  }

  $("btn-lobby-settings").onclick = () => { haptic("light"); openSettingsModal(); };
  $("btn-game-settings").onclick = () => { haptic("light"); openSettingsModal(); };
  $("btn-close-settings").onclick = () => $("settings-modal").classList.add("hidden");

  document.querySelectorAll("[data-setting-seg]").forEach((group) => {
    const key = group.getAttribute("data-setting-seg");
    group.onclick = (e) => {
      const btn = e.target.closest(".seg-btn");
      if (!btn || !window.GameSettings) return;
      haptic("light");
      window.GameSettings.update({ [key]: btn.getAttribute("data-val") });
      syncSettingsModal();
    };
  });

  if ($("set-auto-strike")) {
    $("set-auto-strike").onchange = (e) => {
      if (!window.GameSettings) return;
      haptic("light");
      window.GameSettings.update({ autoStrike: e.target.checked });
      if (store.game) renderGame();
    };
  }

  $("set-card-fx").onchange = (e) => {
    if (!window.GameSettings) return;
    haptic("light");
    window.GameSettings.update({ cardFx: e.target.checked });
  };

  if ($("set-ui-blur")) {
    $("set-ui-blur").onchange = (e) => {
      if (!window.GameSettings) return;
      haptic("light");
      window.GameSettings.update({ uiBlur: e.target.checked });
    };
  }

  if ($("set-card-3d")) {
    $("set-card-3d").onchange = (e) => {
      if (!window.GameSettings) return;
      haptic("light");
      window.GameSettings.update({ card3dGlare: e.target.checked });
      if (!e.target.checked) stopPreview3D();
    };
  }

  $("set-music-enabled").onchange = (e) => {
    if (!window.GameSettings) return;
    haptic("light");
    window.GameSettings.update({ musicEnabled: e.target.checked });
    if (window.GameAudio) window.GameAudio.unlock();
  };

  $("set-music-volume").oninput = (e) => {
    if (!window.GameSettings) return;
    const pct = Number(e.target.value);
    $("set-music-vol-val").textContent = `${pct}%`;
    window.GameSettings.update({ musicVolume: pct / 100 });
    if (window.GameAudio) window.GameAudio.unlock();
  };

  $("set-sfx-enabled").onchange = (e) => {
    if (!window.GameSettings) return;
    haptic("light");
    window.GameSettings.update({ sfxEnabled: e.target.checked });
    if (e.target.checked) playSfx("play");
  };

  if ($("set-confirm-end")) {
    $("set-confirm-end").onchange = (e) => {
      haptic("light");
      store.confirmEndTurn = Boolean(e.target.checked);
      saveConfirmEndPref(store.confirmEndTurn);
    };
  }

  async function dismissRoom(code) {
    if (store.busy) return;
    store.busy = true;
    try {
      await api(`/api/rooms/${code}/dismiss`, { method: "POST" });
      haptic("warning");
      showToast(`Партия ${code} удалена`);
      await loadLobby();
    } catch (err) {
      haptic("error");
      showToast(err.message, true);
    } finally {
      store.busy = false;
    }
  }

  $("btn-clear-rooms").onclick = async () => {
    if (store.busy) return;
    if (!confirm("Очистить все активные партии из списка?")) return;
    store.busy = true;
    try {
      const data = await api("/api/rooms/clear", { method: "POST" });
      haptic("warning");
      showToast(`Удалено партий: ${data.cleared_count || 0}`);
      await loadLobby();
    } catch (err) {
      haptic("error");
      showToast(err.message, true);
    } finally {
      store.busy = false;
    }
  };


  $("btn-back-lobby").onclick = () => loadLobby();
  $("btn-go-lobby").onclick = () => { $("gameover-modal").classList.add("hidden"); loadLobby(); };
  if ($("btn-go-log")) {
    $("btn-go-log").onclick = () => { haptic("light"); openLogModal(); };
  }


  $("btn-buy-staple").onclick = () => {
    const st = store.game;
    if (!st || !st.is_my_turn) return;
    if (st.me.pending_self_discard > 0) { showToast("Сначала сбросьте карту из руки", true); return; }
    if (st.pool.influence < st.staple.cost) { showToast(`Нужно ${st.staple.cost} Влияния`, true); return; }
    haptic("light");
    sendAction({ action: "buy_staple" });
  };

  $("market-cards").onclick = (e) => {
    if (Date.now() < store.longPressBlockUntil || store.replaying || store.busy) return;
    const cardEl = e.target.closest("[data-uid]");
    if (!cardEl || !store.game) return;
    const uid = cardEl.getAttribute("data-uid");
    const card = findCardAnywhere(uid);
    if (!card) return;

    if (store.game.is_my_turn && store.trashMode && store.game.pool.trash > 0) {
      if (card.cost > 6) {
        showToast("С рынка можно изгонять карты ценой 6 или меньше", true);
        return;
      }
      haptic("warning");
      sendAction({ action: "trash", zone: "market", uid });
      return;
    }

    haptic("light");
    openCardModal(card, "market");
  };

  $("my-hand").onclick = (e) => {
    if (Date.now() < store.longPressBlockUntil || store.replaying || store.busy) return;
    const cardEl = e.target.closest("[data-uid]");
    if (!cardEl || !store.game) return;
    const uid = cardEl.getAttribute("data-uid");
    const card = findCardAnywhere(uid);
    if (!card) return;

    if (!store.game.is_my_turn) {
      openCardModal(card, "view");
      return;
    }

    if (store.game.me.pending_self_discard > 0) {
      haptic("warning");
      sendAction({ action: "discard_hand", uid });
      return;
    }

    if (store.trashMode) {
      haptic("warning");
      sendAction({ action: "trash", zone: "hand", uid });
      return;
    }

    if (card.unplayable) {
      openCardModal(card, "hand");
      return;
    }

    if (store.selectedHandUid === uid) {
      triggerPlayCard(card);
      return;
    }

    haptic("light");
    selectHandCardFast(uid);
  };

  $("opp-locations").onclick = (e) => {
    if (Date.now() < store.longPressBlockUntil || store.replaying || store.busy) return;
    const locEl = e.target.closest("[data-opp-loc]");
    if (!locEl || !store.game) return;
    const uid = locEl.getAttribute("data-opp-loc");
    const loc = findCardAnywhere(uid);
    if (!loc) return;

    if (store.game.is_my_turn && store.destroyMode && store.game.pool.destroy_loc > 0) {
      haptic("heavy");
      store.destroyMode = false;
      sendAction({ action: "destroy_location", uid });
      return;
    }

    if (!store.game.is_my_turn || store.game.pool.madness <= 0) {
      openCardModal(loc, "view");
      return;
    }
    haptic("medium");
    sendAction({ action: "attack_location", uid });
  };

  $("my-locations").onclick = (e) => {
    if (Date.now() < store.longPressBlockUntil || store.replaying) return;
    const locEl = e.target.closest("[data-my-loc]");
    if (!locEl) return;
    const loc = findCardAnywhere(locEl.getAttribute("data-my-loc"));
    if (loc) openCardModal(loc, "my_loc");
  };

  $("my-inplay").onclick = (e) => {
    if (Date.now() < store.longPressBlockUntil || store.replaying) return;
    const el = e.target.closest("[data-my-inplay]");
    if (!el) return;
    const card = findCardAnywhere(el.getAttribute("data-my-inplay"));
    if (card) openCardModal(card, "in_play");
  };

  $("opp-inplay").onclick = (e) => {
    if (store.replaying) return;
    const el = e.target.closest("[data-view-uid]");
    if (!el) return;
    const card = findCardAnywhere(el.getAttribute("data-view-uid"));
    if (card) openCardModal(card, "view");
  };

  $("btn-use-draw").onclick = () => {
    const st = store.game;
    if (!st || !st.is_my_turn || store.busy || store.replaying) return;
    if ((st.me && st.me.pending_self_discard) > 0) {
      showToast("Сначала сбросьте карту из руки", true);
      return;
    }
    if (((st.me && st.me.deck_count) || 0) + ((st.me && st.me.discard_count) || 0) <= 0) {
      showToast("В колоде и сбросе не осталось карт", true);
      return;
    }
    store.trashMode = false;
    store.destroyMode = false;
    store.selectedHandUid = null;
    haptic("light");
    sendAction({ action: "use_draw" });
  };

  $("btn-use-loot").onclick = () => {
    const st = store.game;
    if (!st || !st.is_my_turn || store.busy || store.replaying) return;
    if ((st.me && st.me.pending_self_discard) > 0) {
      showToast("Сначала сбросьте карту из руки", true);
      return;
    }
    if (((st.me && st.me.deck_count) || 0) + ((st.me && st.me.discard_count) || 0) <= 0) {
      showToast("В колоде и сбросе не осталось карт", true);
      return;
    }
    store.trashMode = false;
    store.destroyMode = false;
    store.selectedHandUid = null;
    haptic("light");
    sendAction({ action: "use_loot" });
  };

  $("btn-mode-trash").onclick = () => {
    store.trashMode = !store.trashMode;
    store.destroyMode = false;
    store.selectedHandUid = null;
    haptic("light");
    renderGame();
  };

  $("btn-mode-destroy").onclick = () => {
    const st = store.game;
    if (!st || !st.opponent || !(st.opponent.locations || []).length) {
      showToast("У соперника сейчас нет локаций на столе");
      return;
    }
    store.destroyMode = !store.destroyMode;
    store.trashMode = false;
    store.selectedHandUid = null;
    haptic("light");
    renderGame();
  };

  $("btn-mode-return").onclick = () => {
    haptic("light");
    openReturnExiledModal();
  };

  $("btn-attack-player").onclick = () => { haptic("heavy"); sendAction({ action: "attack_player" }); };
  $("btn-play-all").onclick = () => { store.selectedHandUid = null; haptic("medium"); sendAction({ action: "play_all" }); };
  function getEndTurnWarnings(st) {
    if (!st || !st.is_my_turn || st.status !== "active") return [];
    const warnings = [];
    const hand = (st.me && st.me.hand) || [];
    const discard = (st.me && st.me.discard) || [];
    const pool = st.pool || {};
    const market = st.market || [];
    const oppLocs = (st.opponent && st.opponent.locations) || [];
    const exiledTurn = st.exiled_this_turn || [];

    // 1. Неразыгранные карты в руке (проклятия не считаем неразыгранными)
    const playableHand = hand.filter((c) => !c.unplayable);
    if (playableHand.length > 0) {
      warnings.push({
        icon: ICONS.cards,
        high: true,
        text: `В руке остались неразыгранные карты: ${playableHand.length} шт.`,
      });
    }

    // 1.5. Неиспользованный бесплатный добор из пула
    const deckAvail = ((st.me && st.me.deck_count) || 0) + ((st.me && st.me.discard_count) || 0);
    if ((pool.draw || 0) > 0 && deckAvail > 0) {
      warnings.push({
        icon: ICONS.draw,
        high: true,
        text: `Остался неиспользованный добор: ${pool.draw} карт(ы)`,
      });
    }

    // 2. Непотраченное Влияние (только если реально хватает на карту с рынка или Послушника!)
    const inf = pool.influence || 0;
    if (inf > 0) {
      const affordableMarket = market.filter((c) => !c.unbuyable && (c.cost || 0) <= inf);
      const stapleCost = (st.staple && st.staple.cost) || 2;
      if (affordableMarket.length > 0) {
        const bestName = affordableMarket.reduce((a, b) => ((b.cost || 0) > (a.cost || 0) ? b : a)).name;
        warnings.push({
          icon: ICONS.influence,
          high: true,
          text:
            affordableMarket.length === 1
              ? `Непотраченное влияние: ${inf} (можно купить «${bestName}»)`
              : `Непотраченное влияние: ${inf} (доступно карт на рынке: ${affordableMarket.length})`,
        });
      } else if (inf >= stapleCost) {
        warnings.push({
          icon: ICONS.influence,
          high: false,
          text: `Непотраченное влияние: ${inf} (можно нанять «${(st.staple && st.staple.name) || "Послушника"}» за ${stapleCost})`,
        });
      }
    }

    // 3. Неиспользованное мгновенное разрушение локации соперника
    if ((pool.destroy_loc || 0) > 0 && oppLocs.length > 0) {
      warnings.push({
        icon: ICONS.destroy,
        high: true,
        text: `Не использовано разрушение локации соперника (${pool.destroy_loc})`,
      });
    }

    // 4. Неиспользованный возврат изгнанной карты на верх колоды
    if ((pool.return_exiled || 0) > 0 && exiledTurn.length > 0) {
      warnings.push({
        icon: ICONS.return,
        high: false,
        text: `Можно вернуть изгнанную карту на верх колоды (${pool.return_exiled})`,
      });
    }

    // 5. Неиспользованная очистка, если в руке или сбросе ещё есть стартовые карты
    if ((pool.trash || 0) > 0) {
      const hasStarterJunk = [...hand, ...discard].some(
        (c) => c.card_id === "starter_follower" || c.card_id === "starter_whisper"
      );
      if (hasStarterJunk) {
        warnings.push({
          icon: ICONS.trash,
          high: false,
          text: `Осталась очистка (${pool.trash}) — можно изгнать стартовую карту`,
        });
      }
    }

    // 6. Непотраченный урон, который сгорит при завершении хода
    const remMad = pool.madness || 0;
    if (remMad > 0) {
      const oppGuarded = Boolean(st.opponent && st.opponent.has_guardian);
      if (oppGuarded) {
        const canBreakGuard = oppLocs.some((l) => l.guardian && l.hp <= remMad);
        if (canBreakGuard) {
          warnings.push({
            icon: ICONS.madness,
            high: true,
            text: `Остался урон (${remMad}) — хватает на пробой Стража, иначе он сгорит`,
          });
        }
      } else if (!isAutoStrikeEnabled()) {
        warnings.push({
          icon: ICONS.madness,
          high: true,
          text: `Остался неиспользованный урон: ${remMad} (авто-удар отключён)`,
        });
      }
    }

    return warnings;
  }

  function executeEndTurn() {
    $("confirm-end-modal").classList.add("hidden");
    store.selectedHandUid = null;
    store.trashMode = false;
    store.destroyMode = false;
    haptic("medium");
    sendAction({ action: "end_turn", auto_attack: isAutoStrikeEnabled() });
  }

  function openConfirmEndModal(warnings) {
    const st = store.game;
    const listEl = $("confirm-end-list");
    listEl.innerHTML = warnings
      .map(
        (w) => `
        <div class="confirm-warn-item ${w.high ? "warn-high" : ""}">
          <span class="confirm-warn-ico">${w.icon}</span>
          <span>${esc(w.text)}</span>
        </div>`
      )
      .join("");

    const okBtn = $("btn-confirm-end-ok");
    const autoMad = st && st.pool ? st.pool.madness || 0 : 0;
    const oppGuarded = Boolean(st && st.opponent && st.opponent.has_guardian);
    const willAutoStrike = autoMad > 0 && isAutoStrikeEnabled() && !oppGuarded;
    okBtn.textContent = willAutoStrike ? `Удар -${autoMad} и завершить` : "Всё равно завершить";

    haptic("warning");
    $("confirm-end-modal").classList.remove("hidden");
  }

  $("btn-close-confirm-end").onclick = () => $("confirm-end-modal").classList.add("hidden");
  $("btn-confirm-end-cancel").onclick = () => {
    haptic("light");
    $("confirm-end-modal").classList.add("hidden");
  };
  $("btn-confirm-end-ok").onclick = () => executeEndTurn();

  $("btn-end-turn").onclick = () => {
    const st = store.game;
    if (!st || !st.is_my_turn || store.busy || store.replaying) return;
    const isScriptedTut = st.mode === "tutorial" && st.tutorial && !st.tutorial.advisor_mode;
    if (store.confirmEndTurn && !isScriptedTut) {
      const warnings = getEndTurnWarnings(st);
      if (warnings.length > 0) {
        openConfirmEndModal(warnings);
        return;
      }
    }
    executeEndTurn();
  };

  $("btn-trash-discard").onclick = () => openDiscardModal();
  $("btn-open-discard").onclick = () => openDiscardModal();
  $("btn-close-discard").onclick = () => $("discard-modal").classList.add("hidden");

  $("discard-cards-list").onclick = (e) => {
    const btn = e.target.closest("[data-trash-discard-uid]");
    if (!btn) return;
    const uid = btn.getAttribute("data-trash-discard-uid");
    haptic("warning");
    $("discard-modal").classList.add("hidden");
    sendAction({ action: "trash", zone: "discard", uid });
  };

  $("btn-share-invite").onclick = () => {
    const link = store.inviteLink;
    if (!link) { showToast("Ссылка приглашения пока недоступна", true); return; }
    const text = encodeURIComponent(`Вызываю тебя на дуэль в «Миры Безумия»! Комната: ${store.roomCode}`);
    const shareUrl = `https://t.me/share/url?url=${encodeURIComponent(link)}&text=${text}`;
    if (tg && tg.openTelegramLink) tg.openTelegramLink(shareUrl);
    else window.open(shareUrl, "_blank");
  };

  $("btn-copy-link").onclick = async () => {
    const link = store.inviteLink || store.roomCode;
    try { await navigator.clipboard.writeText(link); haptic("success"); showToast("Ссылка скопирована"); }
    catch (_) { showToast(`Код комнаты: ${store.roomCode}`); }
  };

  $("btn-cancel-wait").onclick = async () => {
    if (!store.roomCode) return;
    try { await api(`/api/rooms/${store.roomCode}/surrender`, { method: "POST" }); loadLobby(); }
    catch (err) { showToast(err.message, true); }
  };

  $("btn-surrender").onclick = async () => {
    if (!store.roomCode) return;
    if (!confirm("Точно сдаться в этой партии?")) return;
    try { const data = await api(`/api/rooms/${store.roomCode}/surrender`, { method: "POST" }); await applyNewState(data.state, null, false); }
    catch (err) { showToast(err.message, true); }
  };

  document.querySelectorAll(".modal-backdrop").forEach((bg) => {
    bg.onclick = () => {
      if (bg.parentElement && bg.parentElement.id === "card-modal") {
        closeCardModal();
      } else if (bg.parentElement) {
        bg.parentElement.classList.add("hidden");
      }
    };
  });

  // ==========================================================================
  // v31: КИНЕМАТОГРАФИЧЕСКОЕ ВСТУПЛЕНИЕ (ПЕРВЫЙ ВХОД + ПОВТОР ИЗ НАСТРОЕК)
  // ==========================================================================
  function hasSeenIntro() {
    try {
      return localStorage.getItem(INTRO_SEEN_STORAGE_KEY) === "1";
    } catch (_) {
      return false;
    }
  }

  function markIntroSeen() {
    try {
      localStorage.setItem(INTRO_SEEN_STORAGE_KEY, "1");
    } catch (_) {}
  }

  function pauseBgAudioForIntro() {
    if (window.GameAudio && typeof window.GameAudio.setSuspended === "function") {
      try { window.GameAudio.setSuspended(true); } catch (_) {}
    }
    store.introResumeAudio = [];
    document.querySelectorAll("audio").forEach((el) => {
      if (!el.paused) {
        store.introResumeAudio.push(el);
        try { el.pause(); } catch (_) {}
      }
    });
  }

  function resumeBgAudioAfterIntro() {
    if (window.GameAudio && typeof window.GameAudio.setSuspended === "function") {
      try { window.GameAudio.setSuspended(false); } catch (_) {}
    }
    const list = store.introResumeAudio || [];
    store.introResumeAudio = [];
    list.forEach((el) => {
      try { el.play().catch(() => {}); } catch (_) {}
    });
    const gs = window.GameSettings && typeof window.GameSettings.get === "function" ? window.GameSettings.get() : null;
    if (gs && (gs.musicEnabled || gs.sfxEnabled) && window.GameAudio && typeof window.GameAudio.unlock === "function") {
      try { window.GameAudio.unlock(); } catch (_) {}
    }
  }

  function getIntroVideoEl() {
    return $("intro-video");
  }

  function updateIntroMuteBtn() {
    const btn = $("btn-intro-mute");
    const vid = getIntroVideoEl();
    if (!btn || !vid) return;
    btn.textContent = vid.muted ? "🔇" : "🔊";
  }

  function destroyIntroVideo() {
    const host = $("intro-video-host");
    const vid = getIntroVideoEl();
    if (vid) {
      try { vid.pause(); } catch (_) {}
      vid.onplaying = null;
      vid.ontimeupdate = null;
      vid.onended = null;
      vid.onerror = null;
      vid.removeAttribute("src");
      vid.removeAttribute("poster");
      try { vid.remove(); } catch (_) {}
    }
    if (host) host.innerHTML = "";
  }

  function closeIntro(opts = {}) {
    const isCutscene = store.introMode === "cutscene";
    const {
      markSeen = !isCutscene,
      immediate = false,
      resumeAudio = !isCutscene,
    } = opts;
    if (markSeen) markIntroSeen();
    clearTimeout(store.introWatchdog);
    store.introWatchdog = null;

    const flushOnClose = () => {
      const cb = store.introOnClose;
      store.introOnClose = null;
      if (typeof cb === "function") {
        try { cb(); } catch (_) {}
      }
    };

    const overlay = $("intro-overlay");
    if (!overlay || overlay.classList.contains("hidden")) {
      destroyIntroVideo();
      store.introActive = false;
      store.introPlaying = false;
      store.introFading = false;
      store.introMode = "intro";
      if (resumeAudio) resumeBgAudioAfterIntro();
      flushOnClose();
      return;
    }

    const vid = getIntroVideoEl();
    if (vid) {
      vid.ontimeupdate = null;
      vid.onended = null;
      vid.onerror = null;
      try { vid.pause(); } catch (_) {}
    }

    const finalize = () => {
      destroyIntroVideo();
      const posterBg = $("intro-poster-bg");
      if (posterBg) {
        posterBg.removeAttribute("src");
        posterBg.classList.add("hidden");
      }
      overlay.classList.add("hidden");
      overlay.classList.remove("playing-active", "video-ready", "fading-out", "is-cutscene");
      if ($("intro-controls")) $("intro-controls").classList.add("hidden");
      if ($("intro-loading")) $("intro-loading").classList.add("hidden");
      if ($("intro-progress-fill")) $("intro-progress-fill").style.transform = "scaleX(0)";
      store.introActive = false;
      store.introPlaying = false;
      store.introFading = false;
      store.introMode = "intro";
      if (resumeAudio) resumeBgAudioAfterIntro();
      flushOnClose();
    };

    if (immediate) {
      finalize();
      return;
    }

    if (store.introFading) return;
    store.introFading = true;
    overlay.classList.add("fading-out");
    setTimeout(finalize, 360);
  }

  async function startOverlayVideoPlayback(opts = {}) {
    const {
      url = "",
      poster = "",
      isReplay = false,
      isCutscene = false,
      loadingText = "Загрузка вступления...",
    } = opts;
    const overlay = $("intro-overlay");
    const host = $("intro-video-host");
    const controls = $("intro-controls");
    const loading = $("intro-loading");
    const fill = $("intro-progress-fill");
    const posterBg = $("intro-poster-bg");

    if (!overlay || !host || !url) {
      closeIntro({ markSeen: !isReplay && !isCutscene, immediate: true, resumeAudio: !isCutscene });
      return;
    }

    destroyIntroVideo();
    const vid = document.createElement("video");
    vid.id = "intro-video";
    vid.className = "intro-video";
    vid.playsInline = true;
    vid.setAttribute("playsinline", "");
    vid.setAttribute("webkit-playsinline", "");
    vid.preload = "auto";
    host.appendChild(vid);

    if (!isCutscene) markIntroSeen();
    pauseBgAudioForIntro();
    store.introMode = isCutscene ? "cutscene" : "intro";
    store.introActive = true;
    store.introPlaying = true;
    store.introFading = false;

    if (posterBg) {
      if (poster) {
        posterBg.src = poster;
        posterBg.classList.remove("hidden");
      } else {
        posterBg.removeAttribute("src");
        posterBg.classList.add("hidden");
      }
    }

    overlay.classList.toggle("is-cutscene", isCutscene);
    overlay.classList.remove("hidden", "fading-out", "video-ready");
    overlay.classList.add("playing-active");
    if (controls) controls.classList.remove("hidden");
    if (loading) {
      loading.textContent = loadingText;
      loading.classList.remove("hidden");
    }
    if (fill) fill.style.transform = "scaleX(0)";

    vid.muted = false;
    vid.volume = 0.92;
    if (poster) vid.poster = poster;
    vid.src = url;
    updateIntroMuteBtn();

    clearTimeout(store.introWatchdog);
    store.introWatchdog = setTimeout(() => {
      if (store.introActive && !overlay.classList.contains("video-ready")) {
        if (isReplay) showToast("Не удалось загрузить ролик", true);
        closeIntro({ markSeen: !isCutscene, resumeAudio: !isCutscene });
      }
    }, 12000);

    vid.onplaying = () => {
      clearTimeout(store.introWatchdog);
      store.introWatchdog = null;
      overlay.classList.add("video-ready");
      if (loading) loading.classList.add("hidden");
    };

    vid.ontimeupdate = () => {
      if (!vid.duration || !isFinite(vid.duration)) return;
      const ratio = Math.min(1, Math.max(0, vid.currentTime / vid.duration));
      if (fill) fill.style.transform = `scaleX(${ratio.toFixed(4)})`;
      if (!isCutscene && !store.introFading && vid.duration - vid.currentTime <= 0.55) {
        closeIntro({ markSeen: true, resumeAudio: true });
      }
    };

    vid.onended = () => closeIntro({ markSeen: !isCutscene, resumeAudio: !isCutscene });
    vid.onerror = () => {
      if (isReplay) showToast("Ошибка воспроизведения вступления", true);
      closeIntro({ markSeen: !isCutscene, resumeAudio: !isCutscene });
    };

    try {
      await vid.play();
    } catch (_) {
      try {
        vid.muted = true;
        updateIntroMuteBtn();
        await vid.play();
      } catch (__) {
        if (isReplay) showToast("Не удалось запустить ролик", true);
        closeIntro({ markSeen: !isCutscene, immediate: true, resumeAudio: !isCutscene });
      }
    }
  }

  function startIntroPlayback(isReplay = false) {
    return startOverlayVideoPlayback({
      url: store.introVideo && store.introVideo.url ? store.introVideo.url : "",
      poster: store.introVideo && store.introVideo.poster ? store.introVideo.poster : "",
      isReplay,
      isCutscene: false,
      loadingText: "Загрузка вступления...",
    });
  }

  function playActCutscene(videoUrl, posterUrl = "") {
    if (!videoUrl) return Promise.resolve();
    return new Promise((resolve) => {
      store.introOnClose = resolve;
      startOverlayVideoPlayback({
        url: videoUrl,
        poster: posterUrl || "",
        isReplay: false,
        isCutscene: true,
        loadingText: "Загрузка ролика...",
      });
    });
  }

  function openIntro(opts = {}) {
    const { immediate = false, isReplay = false } = opts;
    const overlay = $("intro-overlay");
    const posterBg = $("intro-poster-bg");
    if (!overlay || !store.introVideo || !store.introVideo.url) return false;

    store.introMode = "intro";
    store.introOnClose = null;
    store.introActive = true;
    store.introPlaying = false;
    store.introFading = false;

    if (posterBg) {
      if (store.introVideo.poster) {
        posterBg.src = store.introVideo.poster;
        posterBg.classList.remove("hidden");
      } else {
        posterBg.classList.add("hidden");
      }
    }

    overlay.classList.remove("hidden", "fading-out", "playing-active", "video-ready", "is-cutscene");
    if ($("intro-controls")) $("intro-controls").classList.add("hidden");
    if ($("intro-loading")) $("intro-loading").classList.add("hidden");
    if ($("intro-progress-fill")) $("intro-progress-fill").style.transform = "scaleX(0)";

    if (immediate) {
      startIntroPlayback(isReplay);
    }
    return true;
  }

  if ($("btn-intro-start")) {
    $("btn-intro-start").onclick = () => {
      haptic("medium");
      startIntroPlayback(false);
    };
  }
  if ($("btn-intro-skip-gate")) {
    $("btn-intro-skip-gate").onclick = () => {
      haptic("light");
      closeIntro({ markSeen: true, resumeAudio: true });
    };
  }
  if ($("btn-intro-skip")) {
    $("btn-intro-skip").onclick = () => {
      haptic("light");
      const isCutscene = store.introMode === "cutscene";
      closeIntro({ markSeen: !isCutscene, resumeAudio: !isCutscene });
    };
  }
  if ($("btn-intro-mute")) {
    $("btn-intro-mute").onclick = () => {
      const vid = $("intro-video");
      if (!vid) return;
      haptic("light");
      vid.muted = !vid.muted;
      updateIntroMuteBtn();
    };
  }
  if ($("btn-replay-intro")) {
    $("btn-replay-intro").onclick = () => {
      haptic("medium");
      $("settings-modal").classList.add("hidden");
      openIntro({ immediate: true, isReplay: true });
    };
  }

  document.addEventListener("visibilitychange", () => {
    document.body.classList.toggle("app-paused", document.hidden);
    if (document.hidden) {
      cancelAllLongPresses();
      stopPreview3D();
      if (store.introPlaying && $("intro-video")) {
        try { $("intro-video").pause(); } catch (_) {}
      }
    } else {
      if (store.introPlaying && $("intro-video") && !store.introFading) {
        try { $("intro-video").play().catch(() => {}); } catch (_) {}
      }
      if (!$("card-modal").classList.contains("hidden") && isCard3dEnabled()) {
        const wrapEl = $("preview-art-card");
        if (wrapEl) startPreview3D(wrapEl, wrapEl.classList.contains("card-mythic"));
      }
    }
  });

  async function boot() {
    if (window.GameSettings) window.GameSettings.applyToDom();
    injectStaticIcons();
    syncPlayModeUI();
    syncBotDiffUI();
    syncGalleryButtonLabel();
    renderProfileUI();
    await loadArtManifest();

    const urlParams = new URLSearchParams(window.location.search);
    let initialRoom = (urlParams.get("room") || "").trim().toUpperCase();
    if (!initialRoom && tg && tg.initDataUnsafe && tg.initDataUnsafe.start_param) {
      initialRoom = String(tg.initDataUnsafe.start_param).replace(/^join_/i, "").trim().toUpperCase();
    }

    if (!initialRoom && store.introVideo && store.introVideo.url && !hasSeenIntro()) {
      openIntro({ immediate: false, isReplay: false });
    }

    await loadLobby();
    if (initialRoom) await joinRoom(initialRoom);
  }

  boot();
})();
