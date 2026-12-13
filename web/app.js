(() => {
  const tg = window.Telegram && window.Telegram.WebApp ? window.Telegram.WebApp : null;
  if (tg) {
    tg.ready();
    tg.expand();
  }

  const initData = tg ? tg.initData || "" : "";
  const BOARD_STORAGE_KEY = "cthulhu_board_pref_v1";

  const BOARD_LIST = [
    { id: "random", name: "Случайное поле", sub: "Новое на каждую партию" },
    { id: "board_cult", name: "Храм Багрового Ордена", sub: "Алтарь Культистов" },
    { id: "board_arkham", name: "Кабинет в Аркхэме", sub: "Стол Сыщика" },
    { id: "board_rlyeh", name: "Затонувший Р'льех", sub: "Святилище Древних" },
  ];

  const ICONS = {
    influence: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none"><path d="M12 2L14.8 9.2L22 12L14.8 14.8L12 22L9.2 14.8L2 12L9.2 9.2L12 2Z" fill="#5aa8ff" stroke="#d0e8ff" stroke-width="1.3"/></svg>`,
    madness: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none"><path d="M12 2.5C8 6.8 6.5 9.6 6.5 13.2C6.5 16.9 9 20 12 21.5C15 20 17.5 16.9 17.5 13.2C17.5 9.6 16 6.8 12 2.5Z" fill="#e04646" stroke="#ffadad" stroke-width="1.3"/><circle cx="12" cy="13.5" r="2.2" fill="#1a0608"/></svg>`,
    sanity: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none"><path d="M2.5 12C5 7.2 8.2 5 12 5C15.8 5 19 7.2 21.5 12C19 16.8 15.8 19 12 19C8.2 19 5 16.8 2.5 12Z" stroke="currentColor" stroke-width="1.8"/><circle cx="12" cy="12" r="3.2" fill="currentColor"/></svg>`,
    heal: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none"><path d="M12 3L14.5 9.5H20L15.5 13.5L17.2 20L12 16.2L6.8 20L8.5 13.5L4 9.5H9.5L12 3Z" fill="#3cd397" stroke="#b9fae0" stroke-width="1.2"/></svg>`,
    draw: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none"><rect x="4" y="5" width="10" height="14" rx="2" stroke="#b5c9db" stroke-width="1.6" fill="#192836"/><rect x="10" y="3" width="10" height="14" rx="2" stroke="#f0d28c" stroke-width="1.6" fill="#223447"/></svg>`,
    cards: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none"><rect x="3" y="6" width="11" height="15" rx="2" stroke="currentColor" stroke-width="1.7"/><rect x="10" y="3" width="11" height="15" rx="2" fill="#18222c" stroke="currentColor" stroke-width="1.7"/></svg>`,
    board: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none"><rect x="3" y="3" width="18" height="18" rx="3" stroke="currentColor" stroke-width="1.7"/><path d="M3 10H21M10 10V21" stroke="currentColor" stroke-width="1.5"/></svg>`,
    trash: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none"><path d="M12 3C9.5 7 7 9.5 7 13.5C7 16.8 9.2 19.5 12 21C14.8 19.5 17 16.8 17 13.5C17 9.5 14.5 7 12 3Z" stroke="#d6ae63" stroke-width="1.7" fill="rgba(214,174,99,0.22)"/><path d="M9 15L15 9M15 15L9 9" stroke="#f6e3be" stroke-width="1.4"/></svg>`,
    discard: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none"><rect x="5" y="3" width="14" height="18" rx="2" stroke="#e07070" stroke-width="1.6"/><path d="M9 9L15 15M15 9L9 15" stroke="#ff9a9a" stroke-width="1.8"/></svg>`,
    shield: `<svg viewBox="0 0 24 24" width="13" height="13" fill="none"><path d="M12 2L20 5.5V11.5C20 16.8 16.6 20.6 12 22C7.4 20.6 4 16.8 4 11.5V5.5L12 2Z" fill="rgba(214,174,99,0.28)" stroke="#d6ae63" stroke-width="1.8"/></svg>`,
    pillar: `<svg viewBox="0 0 24 24" width="13" height="13" fill="none"><path d="M4 20H20M6 20V8M12 20V8M18 20V8M3 8L12 3L21 8H3Z" stroke="#a6bdd2" stroke-width="1.7" stroke-linejoin="round"/></svg>`,
    back: `<svg viewBox="0 0 24 24" width="17" height="17" fill="none"><path d="M15 6L9 12L15 18" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
    book: `<svg viewBox="0 0 24 24" width="18" height="18" fill="none"><path d="M4 5.5C4 4.7 4.7 4 5.5 4H11C12.1 4 13 4.9 13 6V20C13 19.2 12.1 18.5 11 18.5H5.5C4.7 18.5 4 17.8 4 17V5.5Z" stroke="currentColor" stroke-width="1.7"/><path d="M20 5.5C20 4.7 19.3 4 18.5 4H13C11.9 4 11 4.9 11 6V20C11 19.2 11.9 18.5 13 18.5H18.5C19.3 18.5 20 17.8 20 17V5.5Z" stroke="currentColor" stroke-width="1.7"/></svg>`,
    flag: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none"><path d="M5 3V21M5 4H17L14.5 8.5L17 13H5" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
    bot: `<svg viewBox="0 0 24 24" width="18" height="18" fill="none"><rect x="4" y="7" width="16" height="12" rx="3" stroke="currentColor" stroke-width="1.8"/><path d="M12 3V7M9 12.5H9.01M15 12.5H15.01M9.5 16H14.5" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>`,
    swords: `<svg viewBox="0 0 24 24" width="18" height="18" fill="none"><path d="M14.5 17.5L3 6V3H6L17.5 14.5M13 19L19 13M16 16L21 21M9.5 6.5L18 3H21V6L12.5 14.5M5 13L11 19M8 16L3 21" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
    crown: `<svg viewBox="0 0 64 64" width="68" height="68" fill="none"><circle cx="32" cy="32" r="29" fill="rgba(214,174,99,0.12)" stroke="#d6ae63" stroke-width="2"/><path d="M14 42L18 22L28 31L32 18L36 31L46 22L50 42H14Z" fill="#d6ae63" stroke="#fff3d1" stroke-width="1.5" stroke-linejoin="round"/><rect x="16" y="45" width="32" height="4" rx="2" fill="#f2d598"/></svg>`,
    defeat: `<svg viewBox="0 0 64 64" width="68" height="68" fill="none"><circle cx="32" cy="32" r="29" fill="rgba(224,70,70,0.12)" stroke="#e04646" stroke-width="2"/><path d="M20 26C20 19 25.4 15 32 15C38.6 15 44 19 44 26C44 31.5 41 35 39 38V45H25V38C23 35 20 31.5 20 26Z" fill="#2b1114" stroke="#ff7e7e" stroke-width="2"/><circle cx="27" cy="28" r="3" fill="#ff5e5e"/><circle cx="37" cy="28" r="3" fill="#ff5e5e"/><path d="M29 45V40M35 45V40" stroke="#ff7e7e" stroke-width="2"/></svg>`,
    sigil: `<svg viewBox="0 0 100 100" fill="none"><circle cx="50" cy="50" r="44" stroke="#2ec486" stroke-opacity="0.35" stroke-width="1.5" stroke-dasharray="4 4" class="svg-spin-slow" style="transform-origin:50px 50px"/><circle cx="50" cy="50" r="34" stroke="#d6ae63" stroke-opacity="0.55" stroke-width="1.5"/><path d="M50 18C38 18 30 27 30 39C30 48 35 55 41 59C37 64 31 70 28 78C34 75 40 70 44 63C44 71 42 78 40 84C46 79 49 71 50 64C51 71 54 79 60 84C58 78 56 71 56 63C60 70 66 75 72 78C69 70 63 64 59 59C65 55 70 48 70 39C70 27 62 18 50 18Z" fill="url(#sg)" stroke="#9cf5d0" stroke-width="1.4"/><ellipse cx="42" cy="40" rx="4" ry="2.2" fill="#060a0d"/><ellipse cx="58" cy="40" rx="4" ry="2.2" fill="#060a0d"/><circle cx="42" cy="40" r="1.4" fill="#ff6b6b" class="svg-pulse"/><circle cx="58" cy="40" r="1.4" fill="#ff6b6b" class="svg-pulse"/><defs><linearGradient id="sg" x1="50" y1="18" x2="50" y2="84" gradientUnits="userSpaceOnUse"><stop stop-color="#3cd397"/><stop offset="1" stop-color="#0f4739"/></linearGradient></defs></svg>`,
  };

  function getSavedBoardPref() {
    try {
      return localStorage.getItem(BOARD_STORAGE_KEY) || "random";
    } catch (_) {
      return "random";
    }
  }

  function saveBoardPref(id) {
    try {
      localStorage.setItem(BOARD_STORAGE_KEY, id);
    } catch (_) {}
  }

  const store = {
    user: null,
    botUsername: "",
    roomCode: null,
    inviteLink: "",
    game: null,
    catalog: [],
    boards: {},
    boardPref: getSavedBoardPref(),
    activeBoardId: null,
    galleryFilter: "all",
    pollTimer: null,
    trashMode: false,
    selectedHandUid: null,
    busy: false,
    prevSanity: { me: null, opp: null },
    longPressBlockUntil: 0,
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
      .replace(/⚡/g, " Влияние")
      .replace(/💀/g, " Урон")
      .replace(/🧠/g, " Рассудок")
      .replace(/🃏/g, " Карт")
      .replace(/🗑/g, " Очистка")
      .replace(/🛡/g, "Защита ")
      .replace(/[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}\uFE0F]/gu, "")
      .replace(/\s+/g, " ")
      .trim();
  }

  function renderCardArt(cardId, faction) {
    if (window.CardArt && typeof window.CardArt.render === "function") {
      return window.CardArt.render(cardId, faction);
    }
    return "";
  }

  function injectStaticIcons() {
    $("hero-sigil").innerHTML = ICONS.sigil;
    $("btn-rules").innerHTML = ICONS.book;
    $("btn-back-lobby").innerHTML = ICONS.back;
    $("btn-game-board").innerHTML = ICONS.board;
    $("btn-surrender").innerHTML = ICONS.flag;

    document.querySelectorAll("[data-icon]").forEach((el) => {
      const key = el.getAttribute("data-icon");
      if (ICONS[key]) el.innerHTML = ICONS[key];
    });
  }

  function applyBoard(forceNewRandom = false) {
    const bgEl = $("board-bg");
    if (!bgEl) return;

    const availableIds = Object.keys(store.boards || {});
    if (availableIds.length === 0) {
      bgEl.classList.remove("active");
      bgEl.style.backgroundImage = "";
      document.body.classList.remove("has-board");
      return;
    }

    let chosenId = store.boardPref;
    if (chosenId === "random" || !store.boards[chosenId]) {
      if (forceNewRandom || !store.activeBoardId || !store.boards[store.activeBoardId]) {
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
      document.body.classList.add("has-board");
    }
  }

  function openBoardsModal() {
    const grid = $("boards-grid");
    grid.innerHTML = BOARD_LIST.map((b) => {
      const isSelected = store.boardPref === b.id;
      const url = b.id === "random" ? "" : store.boards[b.id] || "";
      const bgStyle = url ? `style="background-image:url('${esc(url)}')"` : "";
      const bgClass = b.id === "random" ? "board-card-bg random-bg" : "board-card-bg";
      const missingNote = b.id !== "random" && !url ? " (файл не загружен)" : "";
      return `
        <div class="board-card ${isSelected ? "selected" : ""}" data-board-id="${esc(b.id)}">
          <div class="${bgClass}" ${bgStyle}></div>
          <div class="board-card-scrim"></div>
          ${isSelected ? `<span class="board-card-badge">Выбрано</span>` : ""}
          <div class="board-card-info">
            <div class="board-card-title">${esc(b.name)}</div>
            <div class="board-card-sub">${esc(b.sub + missingNote)}</div>
          </div>
        </div>
      `;
    }).join("");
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
  function showToast(msg, isError = false) {
    const el = $("toast");
    el.textContent = msg;
    el.classList.toggle("error", isError);
    el.classList.remove("hidden");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.add("hidden"), 2800);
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

  async function api(path, options = {}) {
    const res = await fetch(path, {
      method: options.method || "GET",
      headers: {
        "Content-Type": "application/json",
        "X-Telegram-Init-Data": initData,
      },
      body: options.body ? JSON.stringify(options.body) : undefined,
    });
    const data = await res.json();
    if (!res.ok || !data.ok) {
      throw new Error(data.error || "Ошибка запроса к серверу");
    }
    return data;
  }

  function getEffectRows(eff) {
    if (!eff) return [];
    const rows = [];
    if (eff.influence > 0) rows.push({ icon: ICONS.influence, cls: "st-inf", num: `+${eff.influence}`, text: `+${eff.influence} Влияние`, full: `Влияние +${eff.influence} (на покупку карт)` });
    if (eff.madness > 0) rows.push({ icon: ICONS.madness, cls: "st-mad", num: `+${eff.madness}`, text: `+${eff.madness} Урон`, full: `Безумие +${eff.madness} (урон сопернику)` });
    if (eff.heal > 0) rows.push({ icon: ICONS.heal, cls: "st-heal", num: `+${eff.heal}`, text: `+${eff.heal} Рассудок`, full: `Восстановление +${eff.heal} рассудка` });
    if (eff.draw > 0) rows.push({ icon: ICONS.draw, cls: "st-draw", num: `+${eff.draw}`, text: `Добор +${eff.draw}`, full: `Взять карт из колоды: ${eff.draw}` });
    if (eff.trash > 0) rows.push({ icon: ICONS.trash, cls: "st-trash", num: `${eff.trash}`, text: `Очистка ${eff.trash}`, full: `Изгнать карт из руки или сброса: ${eff.trash}` });
    if (eff.opp_discard > 0) rows.push({ icon: ICONS.discard, cls: "st-disc", num: `-${eff.opp_discard}`, text: `Сброс врагу`, full: `Соперник сбросит карт в начале хода: ${eff.opp_discard}` });
    return rows;
  }

  function effectShortSummary(eff) {
    return getEffectRows(eff).map((r) => r.text).join(" · ") || "—";
  }

  function showView(name) {
    $("lobby-view").classList.toggle("hidden", name !== "lobby");
    $("game-view").classList.toggle("hidden", name !== "game");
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
      if (!store.roomCode || !store.game) return;
      const st = store.game;
      if (st.status === "finished" || st.status === "cancelled") {
        stopPolling();
        return;
      }
      if (st.status === "waiting" || !st.is_my_turn) {
        try {
          const data = await api(`/api/rooms/${store.roomCode}/state`);
          applyNewState(data.state, data.invite_link);
        } catch (_) {}
      }
    }, 2500);
  }

  function applyNewState(nextState, inviteLink) {
    if (inviteLink) store.inviteLink = inviteLink;

    const prevMe = store.prevSanity.me;
    const prevOpp = store.prevSanity.opp;
    const nextMe = nextState.me ? nextState.me.sanity : null;
    const nextOpp = nextState.opponent ? nextState.opponent.sanity : null;

    store.game = nextState;
    if (store.game.pool.trash <= 0) store.trashMode = false;
    if (store.selectedHandUid && !store.game.me.hand.some((c) => c.uid === store.selectedHandUid)) {
      store.selectedHandUid = null;
    }

    renderGame();

    if (prevMe !== null && nextMe !== null && prevMe !== nextMe) {
      triggerFx("my-sanity-box", nextMe - prevMe);
    }
    if (prevOpp !== null && nextOpp !== null && prevOpp !== nextOpp) {
      triggerFx("opp-sanity-box", nextOpp - prevOpp);
    }
    store.prevSanity.me = nextMe;
    store.prevSanity.opp = nextOpp;
  }

  function syncAssets(data) {
    if (!data) return;
    if (data.arts && window.CardArt) window.CardArt.setManifest(data.arts);
    if (data.boards && typeof data.boards === "object") {
      store.boards = { ...data.boards };
      applyBoard(false);
    }
    if (Array.isArray(data.catalog) && data.catalog.length > 0) {
      store.catalog = data.catalog;
      const lbl = $("btn-gallery-label");
      if (lbl) lbl.textContent = `Карты (${data.catalog.length})`;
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
    store.roomCode = null;
    store.game = null;
    store.trashMode = false;
    store.selectedHandUid = null;
    store.prevSanity = { me: null, opp: null };
    showView("lobby");

    try {
      const data = await api("/api/bootstrap");
      syncAssets(data);
      store.user = data.user;
      store.botUsername = data.bot_username || "";
      $("player-name").textContent = data.user.name;
      $("stat-wins").textContent = data.stats.wins;
      $("stat-solo").textContent = data.stats.solo_wins;
      $("stat-losses").textContent = data.stats.losses;

      const rooms = data.active_rooms || [];
      const block = $("active-rooms-block");
      const list = $("active-rooms-list");
      if (rooms.length === 0) {
        block.classList.add("hidden");
      } else {
        block.classList.remove("hidden");
        list.innerHTML = rooms
          .map((r) => {
            const modeLabel = r.mode === "solo" ? "Против ИИ" : "Дуэль PvP";
            let statusText = "Ожидание";
            let cls = "";
            if (r.status === "active") {
              statusText = r.is_my_turn ? "Ваш ход" : "Ход врага";
              cls = r.is_my_turn ? "my-turn" : "";
            }
            return `
              <div class="room-item" data-open-room="${esc(r.code)}">
                <div>
                  <div class="room-item-title">${modeLabel} · ${esc(r.code)}</div>
                  <div class="room-item-sub">${esc(r.opponent_name)} · Ход ${r.turn}</div>
                </div>
                <span class="room-badge-state ${cls}">${statusText}</span>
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
      const data = await api("/api/rooms/create", { method: "POST", body: { mode } });
      haptic("medium");
      store.roomCode = data.code;
      store.prevSanity = { me: null, opp: null };
      if (store.boardPref === "random") applyBoard(true);
      showView("game");
      applyNewState(data.state, data.invite_link);
      startPolling();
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
      store.prevSanity = { me: null, opp: null };
      if (store.boardPref === "random") applyBoard(true);
      showView("game");
      applyNewState(data.state, data.invite_link);
      startPolling();
    } catch (err) {
      haptic("error");
      showToast(err.message, true);
    } finally {
      store.busy = false;
    }
  }

  async function sendAction(payload) {
    if (store.busy || !store.roomCode) return;
    store.busy = true;
    try {
      const data = await api(`/api/rooms/${store.roomCode}/action`, {
        method: "POST",
        body: payload,
      });
      applyNewState(data.state, data.invite_link);
      if (!store.game.is_my_turn && store.game.status === "active") {
        startPolling();
      }
    } catch (err) {
      haptic("error");
      showToast(err.message, true);
    } finally {
      store.busy = false;
    }
  }

  function renderTcgCard(card, opts = {}) {
    const effRows = getEffectRows(card.effect);
    const comboRows = getEffectRows(card.combo);
    const classes = ["tcg-card", `f-${card.faction}`];
    if (card.cost >= 6) classes.push("card-mythic");
    if (opts.galleryMode) classes.push("gallery-card");
    if (opts.extraClass) classes.push(opts.extraClass);
    if (opts.selected) classes.push("selected");

    const costOrb = opts.showCost ? `<div class="tcg-cost-orb">${card.cost}</div>` : `<div></div>`;
    const defBadge =
      card.type === "location"
        ? `<div class="tcg-def-badge">${card.guardian ? ICONS.shield : ICONS.pillar}<span>${card.defense}</span></div>`
        : "";

    const isComboLit = opts.comboLit || card.combo_triggered;

    const bottomInner = opts.galleryMode
      ? `
        <div class="tcg-title-line">
          <span class="title-f-dot" style="background:${esc(card.faction_color)};color:${esc(card.faction_color)}"></span>
          <span class="tcg-title">${esc(card.name)}</span>
        </div>
        <div class="gallery-sub-tag" style="color:${esc(card.faction_color)}">${esc(card.faction_name)}</div>
      `
      : `
        <div class="tcg-title-line">
          <span class="title-f-dot" style="background:${esc(card.faction_color)};color:${esc(card.faction_color)}"></span>
          <span class="tcg-title">${esc(card.name)}</span>
        </div>

        <div class="tcg-stat-row">
          ${effRows
            .map((r) => `<span class="stat-pill ${r.cls}">${r.icon}<span>${esc(r.num)}</span></span>`)
            .join("")}
        </div>

        ${
          comboRows.length
            ? `
          <div class="tcg-combo ${isComboLit ? "active-combo" : ""}">
            <span class="combo-prefix">Комбо</span>
            ${comboRows
              .map((r) => `<span class="combo-item">${r.icon}<span>${esc(r.num)}</span></span>`)
              .join("")}
          </div>`
            : ""
        }
      `;

    return `
      <div class="${classes.join(" ")}" data-uid="${esc(card.uid)}">
        <div class="tcg-full-bg">
          ${renderCardArt(card.card_id, card.faction)}
        </div>
        <div class="tcg-scrim"></div>

        <div class="tcg-top-bar">
          ${costOrb}
          ${defBadge}
        </div>

        <div class="tcg-bottom">
          ${bottomInner}
        </div>
      </div>
    `;
  }

  function getGalleryCards() {
    if (store.catalog && store.catalog.length > 0) return store.catalog;
    return (window.CardArt && window.CardArt.SHOWCASE_CARDS) || [];
  }

  function renderGalleryContent() {
    const allCards = getGalleryCards();
    const matchFaction = (card, filter) => {
      if (filter === "all") return true;
      if (filter === "starter") return card.faction === "starter" || card.faction === "neutral";
      return card.faction === filter;
    };

    const tabs = [
      { id: "all", label: "Все" },
      { id: "starter", label: "Базовые" },
      { id: "cult", label: "Культисты" },
      { id: "investigator", label: "Сыщики" },
      { id: "elder", label: "Древние" },
    ];

    $("gallery-title").textContent = `Галерея карт (${allCards.length})`;
    $("gallery-tabs").innerHTML = tabs
      .map((t) => {
        const cnt = allCards.filter((c) => matchFaction(c, t.id)).length;
        const active = store.galleryFilter === t.id ? "active" : "";
        return `<button class="gal-tab ${active}" data-gal-filter="${t.id}">${t.label} (${cnt})</button>`;
      })
      .join("");

    const filtered = allCards.filter((c) => matchFaction(c, store.galleryFilter));
    $("gallery-grid").innerHTML = filtered
      .map((card) => renderTcgCard(card, { showCost: card.cost > 0, galleryMode: true }))
      .join("");
  }

  function openGalleryModal() {
    renderGalleryContent();
    $("gallery-modal").classList.remove("hidden");
  }

  function openCardModal(card, context = "view") {
    const st = store.game;
    const effRows = getEffectRows(card.effect);
    const comboRows = getEffectRows(card.combo);

    let actionBtnHtml = "";
    if (context === "market" && st && st.is_my_turn) {
      const canBuy = st.pool.influence >= card.cost;
      actionBtnHtml = canBuy
        ? `<button id="btn-modal-buy" class="btn btn-eldritch btn-sm">Купить за ${card.cost} Влияния</button>`
        : `<button class="btn btn-ghost btn-sm" disabled>Нужно ${card.cost} Влияния (есть ${st.pool.influence})</button>`;
    } else if (context === "hand" && st && st.is_my_turn) {
      if (store.trashMode) {
        actionBtnHtml = `<button id="btn-modal-trash" class="btn btn-crimson btn-sm">Изгнать карту навсегда</button>`;
      } else {
        actionBtnHtml = `<button id="btn-modal-play" class="btn btn-eldritch btn-sm">Разыграть карту</button>`;
      }
    }

    const typeDesc =
      card.type === "location"
        ? card.guardian
          ? `Локация-Страж · Прочность ${card.defense} (блокирует прямой урон по игроку)`
          : `Локация · Прочность ${card.defense} (активируется в начале каждого хода)`
        : "Существо / Заклинание (уходит в сброс в конце хода)";

    const mythicClass = card.cost >= 6 ? "card-mythic" : "";

    $("card-modal-body").innerHTML = `
      <div class="modal-header sticky-header">
        <h3>${esc(card.name)}</h3>
        <button id="btn-close-card-modal" class="icon-btn icon-btn-sm">✕</button>
      </div>
      <div class="preview-art-wrap ${mythicClass}">
        ${renderCardArt(card.card_id, card.faction)}
      </div>
      <div class="preview-meta-row">
        <span class="preview-faction-pill">${esc(card.faction_name)}</span>
        <span class="preview-cost-pill">Цена: ${card.cost} Влияния</span>
      </div>
      <div class="preview-box">
        <div class="preview-box-title">${esc(typeDesc)}</div>
        ${effRows
          .map((r) => `<div class="preview-eff-item">${r.icon}<span>${esc(r.full)}</span></div>`)
          .join("")}
      </div>
      ${
        comboRows.length
          ? `
        <div class="preview-box combo-box">
          <div class="preview-box-title">Комбо (если 2+ карты «${esc(card.faction_name)}» на столе)</div>
          ${comboRows
            .map((r) => `<div class="preview-eff-item">${r.icon}<span>${esc(r.full)}</span></div>`)
            .join("")}
        </div>`
          : ""
      }
      ${actionBtnHtml ? `<div class="preview-actions">${actionBtnHtml}</div>` : ""}
    `;

    $("card-modal").classList.remove("hidden");
    $("btn-close-card-modal").onclick = () => $("card-modal").classList.add("hidden");

    const buyBtn = $("btn-modal-buy");
    if (buyBtn) {
      buyBtn.onclick = () => {
        $("card-modal").classList.add("hidden");
        haptic("medium");
        sendAction({ action: "buy", uid: card.uid });
      };
    }
    const playBtn = $("btn-modal-play");
    if (playBtn) {
      playBtn.onclick = () => {
        $("card-modal").classList.add("hidden");
        store.selectedHandUid = null;
        haptic("light");
        sendAction({ action: "play", uid: card.uid });
      };
    }
    const trashBtn = $("btn-modal-trash");
    if (trashBtn) {
      trashBtn.onclick = () => {
        $("card-modal").classList.add("hidden");
        store.selectedHandUid = null;
        haptic("warning");
        sendAction({ action: "trash", zone: "hand", uid: card.uid });
      };
    }
  }

  function openDiscardModal() {
    const st = store.game;
    if (!st) return;
    const canTrash = st.is_my_turn && st.pool.trash > 0;
    $("discard-modal-title").textContent = canTrash
      ? `Изгнание из сброса (осталось: ${st.pool.trash})`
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
            ${
              canTrash
                ? `<button class="btn btn-crimson btn-sm" data-trash-discard-uid="${esc(c.uid)}">Изгнать</button>`
                : ""
            }
          </div>
        `
        )
        .join("");
    }
    $("discard-modal").classList.remove("hidden");
  }

  function renderGame() {
    const st = store.game;
    if (!st) return;

    $("room-badge").textContent = st.code;
    $("my-panel").classList.toggle("is-my-turn", st.is_my_turn);

    const isWaiting = st.status === "waiting";
    $("waiting-box").classList.toggle("hidden", !isWaiting);
    if (isWaiting) $("wait-code").textContent = st.code;

    if (st.opponent) {
      $("opp-name").textContent = st.opponent.name;
      $("opp-sanity").textContent = st.opponent.sanity;
      const oppPct = Math.max(0, Math.min(100, (st.opponent.sanity / st.opponent.max_sanity) * 100));
      $("opp-sanity-bar").style.width = `${oppPct}%`;
      $("opp-counts").textContent = `Колода ${st.opponent.deck_count} · Рука ${st.opponent.hand_count} · Сброс ${st.opponent.discard_count}`;

      const atkBtn = $("btn-attack-player");
      if (st.is_my_turn && st.pool.madness > 0) {
        atkBtn.classList.remove("hidden");
        if (st.opponent.has_guardian) {
          atkBtn.innerHTML = `${ICONS.shield}<span>Блок Стража</span>`;
          atkBtn.classList.add("guarded");
        } else {
          atkBtn.innerHTML = `${ICONS.madness}<span>Удар -${st.pool.madness}</span>`;
          atkBtn.classList.remove("guarded");
        }
      } else {
        atkBtn.classList.add("hidden");
      }

      $("opp-locations").innerHTML = (st.opponent.locations || [])
        .map((loc) => {
          const canHit =
            st.is_my_turn &&
            st.pool.madness > 0 &&
            (!st.opponent.has_guardian || loc.guardian);
          const hpPct = Math.max(0, Math.min(100, (loc.hp / loc.max_hp) * 100));
          return `
            <div class="loc-card ${canHit ? "targetable" : ""}" data-opp-loc="${esc(loc.uid)}" style="border-left-color:${esc(loc.faction_color)}">
              <div class="loc-card-head">
                <span class="loc-name">${esc(loc.name)}</span>
                <span class="loc-hp-badge ${loc.guardian ? "guardian" : ""}">
                  ${loc.guardian ? ICONS.shield : ICONS.pillar}${loc.hp}/${loc.max_hp}
                </span>
              </div>
              <div class="loc-hp-track"><div class="loc-hp-fill" style="width:${hpPct}%"></div></div>
              <div class="loc-desc ${canHit ? "hit-hint" : ""}">
                ${canHit ? "Нажмите для атаки · Удержание: инфо" : esc(effectShortSummary(loc.effect))}
              </div>
            </div>
          `;
        })
        .join("");

      $("opp-inplay").innerHTML = (st.opponent.in_play || [])
        .map(
          (c) => `
          <span class="played-chip ${c.combo_triggered ? "combo-on" : ""}">
            <span class="f-dot" style="background:${esc(c.faction_color)}"></span>
            <span>${esc(c.name)}</span>
          </span>`
        )
        .join("");
    } else {
      $("opp-name").textContent = "Ожидание соперника";
      $("opp-sanity").textContent = "50";
      $("opp-sanity-bar").style.width = "83%";
      $("opp-counts").textContent = "Отправьте приглашение другу";
      $("btn-attack-player").classList.add("hidden");
      $("opp-locations").innerHTML = "";
      $("opp-inplay").innerHTML = "";
    }

    const logs = (st.log || []).map(cleanLogText).filter(Boolean);
    $("log-latest").textContent = logs.length ? logs[logs.length - 1] : "Партия началась";
    $("log-history").innerHTML = logs
      .slice()
      .reverse()
      .map((line) => `<div>— ${esc(line)}</div>`)
      .join("");

    $("market-deck-count").textContent = st.market_deck_count;
    const canBuyStaple = st.is_my_turn && st.pool.influence >= st.staple.cost;
    $("btn-buy-staple").classList.toggle("affordable", canBuyStaple);

    const af = st.active_factions || {};
    $("market-cards").innerHTML = (st.market || [])
      .map((card) => {
        const canBuy = st.is_my_turn && st.pool.influence >= card.cost;
        return renderTcgCard(card, {
          showCost: true,
          extraClass: canBuy ? "affordable" : "",
          comboLit: false,
        });
      })
      .join("");

    $("pool-inf").textContent = st.pool.influence;
    $("pool-mad").textContent = st.pool.madness;

    const hasTrash = st.is_my_turn && st.pool.trash > 0;
    $("pool-trash-wrap").classList.toggle("hidden", !hasTrash);
    $("pool-trash").textContent = st.pool.trash;
    $("btn-trash-mode").classList.toggle("hidden", !hasTrash);
    $("btn-trash-mode").classList.toggle("active", store.trashMode);
    $("btn-trash-discard").classList.toggle("hidden", !hasTrash);

    const synMap = [
      { key: "cult", label: "Культ", color: "#e04646" },
      { key: "investigator", label: "Сыщ.", color: "#4897f7" },
      { key: "elder", label: "Древ.", color: "#a86ef7" },
    ];
    $("faction-synergies").innerHTML = synMap
      .filter((s) => af[s.key] > 0)
      .map(
        (s) => `
        <span class="syn-chip ${af[s.key] >= 2 ? "syn-active" : ""}">
          <span class="f-dot" style="background:${s.color}"></span>
          <span>${s.label} ${af[s.key]}</span>
        </span>`
      )
      .join("");

    const canPlayAll = st.is_my_turn && st.me.hand.length > 0 && !store.trashMode;
    $("btn-play-all").classList.toggle("hidden", !canPlayAll);

    const endBtn = $("btn-end-turn");
    endBtn.disabled = !st.is_my_turn;
    endBtn.textContent = st.is_my_turn ? "Завершить ход" : "Ход соперника";

    const hasBoard = (st.me.locations || []).length > 0 || (st.me.in_play || []).length > 0;
    $("my-board-zone").classList.toggle("empty-board", !hasBoard);

    $("my-locations").innerHTML = (st.me.locations || [])
      .map((loc) => {
        const hpPct = Math.max(0, Math.min(100, (loc.hp / loc.max_hp) * 100));
        return `
          <div class="loc-card" data-my-loc="${esc(loc.uid)}" style="border-left-color:${esc(loc.faction_color)}">
            <div class="loc-card-head">
              <span class="loc-name">${esc(loc.name)}</span>
              <span class="loc-hp-badge ${loc.guardian ? "guardian" : ""}">
                ${loc.guardian ? ICONS.shield : ICONS.pillar}${loc.hp}/${loc.max_hp}
              </span>
            </div>
            <div class="loc-hp-track"><div class="loc-hp-fill" style="width:${hpPct}%"></div></div>
            <div class="loc-desc">${esc(effectShortSummary(loc.effect))}</div>
          </div>`;
      })
      .join("");

    $("my-inplay").innerHTML = (st.me.in_play || [])
      .map(
        (c) => `
        <span class="played-chip ${c.combo_triggered ? "combo-on" : ""}">
          <span class="f-dot" style="background:${esc(c.faction_color)}"></span>
          <span>${esc(c.name)}</span>
        </span>`
      )
      .join("");

    $("my-name").textContent = st.me.name;
    $("my-sanity").textContent = st.me.sanity;
    const myPct = Math.max(0, Math.min(100, (st.me.sanity / st.me.max_sanity) * 100));
    $("my-sanity-bar").style.width = `${myPct}%`;
    $("my-deck-cnt").textContent = st.me.deck_count;
    $("my-discard-cnt").textContent = st.me.discard_count;
    $("my-exiled-cnt").textContent = st.me.exiled_count;

    const turnBadge = $("turn-indicator");
    turnBadge.textContent = st.is_my_turn ? `Ход ${st.turn} · Ваш ход` : `Ход ${st.turn} · Ожидание`;
    turnBadge.classList.toggle("wait", !st.is_my_turn);

    const selectedCard = store.selectedHandUid
      ? (st.me.hand || []).find((c) => c.uid === store.selectedHandUid)
      : null;

    if (selectedCard && st.is_my_turn) {
      $("hand-action-bar").classList.remove("hidden");
      $("selected-card-label").textContent = selectedCard.name;
      const actBtn = $("btn-selected-action");
      actBtn.textContent = store.trashMode ? "Изгнать" : "Разыграть";
      actBtn.className = store.trashMode ? "ctrl-btn ctrl-trash active" : "ctrl-btn ctrl-primary";
    } else {
      $("hand-action-bar").classList.add("hidden");
    }

    $("my-hand").innerHTML = (st.me.hand || [])
      .map((card) => {
        let cls = "";
        if (st.is_my_turn) {
          cls = store.trashMode ? "trash-target" : "playable";
        }
        const wouldCombo = card.faction !== "starter" && (af[card.faction] || 0) >= 1;
        return renderTcgCard(card, {
          showCost: false,
          extraClass: cls,
          selected: store.selectedHandUid === card.uid,
          comboLit: wouldCombo,
        });
      })
      .join("");

    if (st.status === "finished") {
      stopPolling();
      const won = Number(st.winner_id) === Number(st.me.user_id);
      $("gameover-icon").innerHTML = won ? ICONS.crown : ICONS.defeat;
      $("gameover-title").textContent = won ? "Победа!" : "Поражение";
      $("gameover-desc").textContent = won
        ? `Вы сокрушили рассудок соперника (${st.opponent ? st.opponent.name : ""}).`
        : "Ваш рассудок не выдержал шёпота Древних.";
      $("gameover-modal").classList.remove("hidden");
    } else {
      $("gameover-modal").classList.add("hidden");
    }
  }

  function findCardAnywhere(uid) {
    const st = store.game;
    const pools = [
      ...(store.catalog || []),
      ...((window.CardArt && window.CardArt.SHOWCASE_CARDS) || []),
      ...(st ? st.market || [] : []),
      ...(st && st.me ? st.me.hand || [] : []),
      ...(st && st.me ? st.me.in_play || [] : []),
      ...(st && st.me ? st.me.locations || [] : []),
      ...(st && st.me ? st.me.discard || [] : []),
      ...(st && st.opponent ? st.opponent.locations || [] : []),
      ...(st && st.opponent ? st.opponent.in_play || [] : []),
    ];
    return pools.find((c) => c.uid === uid) || null;
  }

  function attachLongPress(container, selector, attrName, context) {
    let timer = null;
    let startX = 0;
    let startY = 0;

    const clear = () => {
      if (timer) {
        clearTimeout(timer);
        timer = null;
      }
    };

    container.addEventListener(
      "pointerdown",
      (e) => {
        const el = e.target.closest(selector);
        if (!el) return;
        const uid = el.getAttribute(attrName);
        if (!uid) return;
        startX = e.clientX;
        startY = e.clientY;
        clear();
        timer = setTimeout(() => {
          timer = null;
          const card = findCardAnywhere(uid);
          if (card) {
            store.longPressBlockUntil = Date.now() + 450;
            haptic("medium");
            openCardModal(card, context);
          }
        }, 380);
      },
      { passive: true }
    );

    container.addEventListener(
      "pointermove",
      (e) => {
        if (!timer) return;
        if (Math.hypot(e.clientX - startX, e.clientY - startY) > 9) {
          clear();
        }
      },
      { passive: true }
    );

    container.addEventListener("pointerup", clear, { passive: true });
    container.addEventListener("pointercancel", clear, { passive: true });
    container.addEventListener("contextmenu", (e) => {
      if (e.target.closest(selector)) e.preventDefault();
    });
  }

  attachLongPress($("my-hand"), "[data-uid]", "data-uid", "hand");
  attachLongPress($("market-cards"), "[data-uid]", "data-uid", "market");
  attachLongPress($("opp-locations"), "[data-opp-loc]", "data-opp-loc", "view");
  attachLongPress($("my-locations"), "[data-my-loc]", "data-my-loc", "view");

  /* События */
  $("btn-create-solo").onclick = () => createRoom("solo");
  $("btn-create-pvp").onclick = () => createRoom("pvp");
  $("btn-join-room").onclick = () => joinRoom($("input-room-code").value);

  $("btn-gallery").onclick = () => {
    haptic("light");
    openGalleryModal();
  };
  $("btn-close-gallery").onclick = () => $("gallery-modal").classList.add("hidden");

  $("btn-boards").onclick = () => {
    haptic("light");
    openBoardsModal();
  };
  $("btn-game-board").onclick = () => {
    haptic("light");
    openBoardsModal();
  };
  $("btn-close-boards").onclick = () => $("boards-modal").classList.add("hidden");

  $("boards-grid").onclick = (e) => {
    const card = e.target.closest("[data-board-id]");
    if (!card) return;
    const id = card.getAttribute("data-board-id") || "random";
    store.boardPref = id;
    saveBoardPref(id);
    applyBoard(id === "random");
    haptic("success");
    $("boards-modal").classList.add("hidden");
    const found = BOARD_LIST.find((b) => b.id === id);
    if (found) showToast(`Поле боя: ${found.name}`);
  };

  $("gallery-tabs").onclick = (e) => {
    const tab = e.target.closest("[data-gal-filter]");
    if (!tab) return;
    store.galleryFilter = tab.getAttribute("data-gal-filter") || "all";
    haptic("light");
    renderGalleryContent();
  };

  $("gallery-grid").onclick = (e) => {
    const cardEl = e.target.closest("[data-uid]");
    if (!cardEl) return;
    const card = findCardAnywhere(cardEl.getAttribute("data-uid"));
    if (card) {
      haptic("light");
      openCardModal(card, "view");
    }
  };

  $("active-rooms-list").onclick = (e) => {
    const item = e.target.closest("[data-open-room]");
    if (item) joinRoom(item.getAttribute("data-open-room"));
  };

  $("btn-back-lobby").onclick = () => loadLobby();
  $("btn-go-lobby").onclick = () => {
    $("gameover-modal").classList.add("hidden");
    loadLobby();
  };

  $("btn-rules").onclick = () => $("rules-modal").classList.remove("hidden");
  $("btn-close-rules").onclick = () => $("rules-modal").classList.add("hidden");

  $("log-bar").onclick = () => $("log-history").classList.toggle("hidden");

  $("btn-buy-staple").onclick = () => {
    const st = store.game;
    if (!st || !st.is_my_turn) return;
    if (st.pool.influence < st.staple.cost) {
      showToast(`Нужно ${st.staple.cost} Влияния`, true);
      return;
    }
    haptic("light");
    sendAction({ action: "buy_staple" });
  };

  $("market-cards").onclick = (e) => {
    if (Date.now() < store.longPressBlockUntil) return;
    const cardEl = e.target.closest("[data-uid]");
    if (!cardEl) return;
    const card = findCardAnywhere(cardEl.getAttribute("data-uid"));
    if (card) {
      haptic("light");
      openCardModal(card, "market");
    }
  };

  $("my-hand").onclick = (e) => {
    if (Date.now() < store.longPressBlockUntil) return;
    const cardEl = e.target.closest("[data-uid]");
    if (!cardEl || !store.game) return;
    const uid = cardEl.getAttribute("data-uid");
    const card = findCardAnywhere(uid);
    if (!card) return;

    if (!store.game.is_my_turn) {
      openCardModal(card, "view");
      return;
    }

    if (store.selectedHandUid === uid) {
      store.selectedHandUid = null;
      if (store.trashMode) {
        haptic("warning");
        sendAction({ action: "trash", zone: "hand", uid });
      } else {
        haptic("light");
        sendAction({ action: "play", uid });
      }
      return;
    }

    haptic("light");
    store.selectedHandUid = uid;
    renderGame();
  };

  $("btn-selected-action").onclick = () => {
    if (!store.selectedHandUid) return;
    const uid = store.selectedHandUid;
    store.selectedHandUid = null;
    if (store.trashMode) {
      haptic("warning");
      sendAction({ action: "trash", zone: "hand", uid });
    } else {
      haptic("light");
      sendAction({ action: "play", uid });
    }
  };

  $("btn-selected-info").onclick = () => {
    if (!store.selectedHandUid) return;
    const card = findCardAnywhere(store.selectedHandUid);
    if (card) openCardModal(card, "hand");
  };

  $("opp-locations").onclick = (e) => {
    if (Date.now() < store.longPressBlockUntil) return;
    const locEl = e.target.closest("[data-opp-loc]");
    if (!locEl || !store.game) return;
    const uid = locEl.getAttribute("data-opp-loc");
    const loc = findCardAnywhere(uid);
    if (!loc) return;

    if (!store.game.is_my_turn || store.game.pool.madness <= 0) {
      openCardModal(loc, "view");
      return;
    }
    haptic("medium");
    sendAction({ action: "attack_location", uid });
  };

  $("my-locations").onclick = (e) => {
    if (Date.now() < store.longPressBlockUntil) return;
    const locEl = e.target.closest("[data-my-loc]");
    if (!locEl) return;
    const loc = findCardAnywhere(locEl.getAttribute("data-my-loc"));
    if (loc) openCardModal(loc, "view");
  };

  $("btn-attack-player").onclick = () => {
    haptic("heavy");
    sendAction({ action: "attack_player" });
  };

  $("btn-play-all").onclick = () => {
    store.selectedHandUid = null;
    haptic("medium");
    sendAction({ action: "play_all" });
  };

  $("btn-end-turn").onclick = () => {
    store.selectedHandUid = null;
    store.trashMode = false;
    haptic("medium");
    sendAction({ action: "end_turn" });
  };

  $("btn-trash-mode").onclick = () => {
    store.trashMode = !store.trashMode;
    store.selectedHandUid = null;
    renderGame();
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
    if (!link) {
      showToast("Ссылка приглашения пока недоступна", true);
      return;
    }
    const text = encodeURIComponent(`Вызываю тебя на дуэль в «Миры Безумия»! Комната: ${store.roomCode}`);
    const shareUrl = `https://t.me/share/url?url=${encodeURIComponent(link)}&text=${text}`;
    if (tg && tg.openTelegramLink) {
      tg.openTelegramLink(shareUrl);
    } else {
      window.open(shareUrl, "_blank");
    }
  };

  $("btn-copy-link").onclick = async () => {
    const link = store.inviteLink || store.roomCode;
    try {
      await navigator.clipboard.writeText(link);
      haptic("success");
      showToast("Ссылка скопирована");
    } catch (_) {
      showToast(`Код комнаты: ${store.roomCode}`);
    }
  };

  $("btn-cancel-wait").onclick = async () => {
    if (!store.roomCode) return;
    try {
      await api(`/api/rooms/${store.roomCode}/surrender`, { method: "POST" });
      loadLobby();
    } catch (err) {
      showToast(err.message, true);
    }
  };

  $("btn-surrender").onclick = async () => {
    if (!store.roomCode) return;
    if (!confirm("Точно сдаться в этой партии?")) return;
    try {
      const data = await api(`/api/rooms/${store.roomCode}/surrender`, { method: "POST" });
      applyNewState(data.state);
    } catch (err) {
      showToast(err.message, true);
    }
  };

  document.querySelectorAll(".modal-backdrop").forEach((bg) => {
    bg.onclick = () => bg.parentElement.classList.add("hidden");
  });

  async function boot() {
    injectStaticIcons();
    await loadArtManifest();

    const urlParams = new URLSearchParams(window.location.search);
    let initialRoom = (urlParams.get("room") || "").trim().toUpperCase();
    if (!initialRoom && tg && tg.initDataUnsafe && tg.initDataUnsafe.start_param) {
      initialRoom = String(tg.initDataUnsafe.start_param)
        .replace(/^join_/i, "")
        .trim()
        .toUpperCase();
    }

    await loadLobby();
    if (initialRoom) {
      await joinRoom(initialRoom);
    }
  }

  boot();
})();
