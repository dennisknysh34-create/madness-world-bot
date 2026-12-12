(() => {
  const tg = window.Telegram && window.Telegram.WebApp ? window.Telegram.WebApp : null;
  if (tg) {
    tg.ready();
    tg.expand();
  }

  const initData = tg ? tg.initData || "" : "";

  const stateStore = {
    user: null,
    botUsername: "",
    roomCode: null,
    inviteLink: "",
    game: null,
    pollTimer: null,
    trashMode: false,
    busy: false,
  };

  const $ = (id) => document.getElementById(id);

  function esc(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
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

  function formatEffect(eff) {
    if (!eff) return "";
    const parts = [];
    if (eff.influence > 0) parts.push(`+${eff.influence}⚡`);
    if (eff.madness > 0) parts.push(`+${eff.madness}💀`);
    if (eff.heal > 0) parts.push(`+${eff.heal}🧠`);
    if (eff.draw > 0) parts.push(`+${eff.draw}🃏`);
    if (eff.trash > 0) parts.push(`+${eff.trash}🗑`);
    if (eff.opp_discard > 0) parts.push(`Сброс врагу (${eff.opp_discard})`);
    return parts.join(" ");
  }

  function showView(name) {
    $("lobby-view").classList.toggle("hidden", name !== "lobby");
    $("game-view").classList.toggle("hidden", name !== "game");
  }

  function stopPolling() {
    if (stateStore.pollTimer) {
      clearInterval(stateStore.pollTimer);
      stateStore.pollTimer = null;
    }
  }

  function startPolling() {
    stopPolling();
    stateStore.pollTimer = setInterval(async () => {
      if (!stateStore.roomCode || !stateStore.game) return;
      const st = stateStore.game;
      if (st.status === "finished" || st.status === "cancelled") {
        stopPolling();
        return;
      }
      if (st.status === "waiting" || !st.is_my_turn) {
        try {
          const data = await api(`/api/rooms/${stateStore.roomCode}/state`);
          stateStore.game = data.state;
          stateStore.inviteLink = data.invite_link || stateStore.inviteLink;
          renderGame();
        } catch (_) {}
      }
    }, 2500);
  }

  async function loadLobby() {
    stopPolling();
    stateStore.roomCode = null;
    stateStore.game = null;
    stateStore.trashMode = false;
    showView("lobby");

    try {
      const data = await api("/api/bootstrap");
      stateStore.user = data.user;
      stateStore.botUsername = data.bot_username || "";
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
            const modeLabel = r.mode === "solo" ? "🤖 ИИ" : "⚔️ PvP";
            let statusText = "Ожидание";
            let cls = "";
            if (r.status === "active") {
              statusText = r.is_my_turn ? "Твой ход!" : "Ход врага";
              cls = r.is_my_turn ? "my-turn" : "";
            }
            return `
              <div class="room-item" data-open-room="${esc(r.code)}">
                <div class="room-item-left">
                  <span class="room-item-code">${modeLabel} · ${esc(r.code)}</span>
                  <span class="room-item-opp">${esc(r.opponent_name)} (Ход ${r.turn})</span>
                </div>
                <span class="room-item-status ${cls}">${statusText}</span>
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
    if (stateStore.busy) return;
    stateStore.busy = true;
    try {
      const data = await api("/api/rooms/create", {
        method: "POST",
        body: { mode },
      });
      haptic("medium");
      stateStore.roomCode = data.code;
      stateStore.inviteLink = data.invite_link || "";
      stateStore.game = data.state;
      stateStore.trashMode = false;
      showView("game");
      renderGame();
      startPolling();
    } catch (err) {
      haptic("error");
      showToast(err.message, true);
    } finally {
      stateStore.busy = false;
    }
  }

  async function joinRoom(code) {
    const clean = (code || "").trim().toUpperCase();
    if (!clean) {
      showToast("Введите код комнаты", true);
      return;
    }
    if (stateStore.busy) return;
    stateStore.busy = true;
    try {
      const data = await api("/api/rooms/join", {
        method: "POST",
        body: { code: clean },
      });
      haptic("medium");
      stateStore.roomCode = data.code;
      stateStore.inviteLink = data.invite_link || "";
      stateStore.game = data.state;
      stateStore.trashMode = false;
      showView("game");
      renderGame();
      startPolling();
    } catch (err) {
      haptic("error");
      showToast(err.message, true);
    } finally {
      stateStore.busy = false;
    }
  }

  async function sendAction(payload) {
    if (stateStore.busy || !stateStore.roomCode) return;
    stateStore.busy = true;
    try {
      const data = await api(`/api/rooms/${stateStore.roomCode}/action`, {
        method: "POST",
        body: payload,
      });
      stateStore.game = data.state;
      if (stateStore.game.pool.trash <= 0) {
        stateStore.trashMode = false;
      }
      renderGame();
      if (!stateStore.game.is_my_turn && stateStore.game.status === "active") {
        startPolling();
      }
    } catch (err) {
      haptic("error");
      showToast(err.message, true);
    } finally {
      stateStore.busy = false;
    }
  }

  function renderCardHtml(card, extraClass = "", showCost = true) {
    const effText = formatEffect(card.effect);
    const comboText = formatEffect(card.combo);
    const typeTag =
      card.type === "location"
        ? `Локация · ${card.guardian ? "🛡" : "🏛"}${card.defense}`
        : card.faction_name;

    return `
      <div class="game-card ${extraClass}" data-uid="${esc(card.uid)}" style="border-top-color: ${esc(card.faction_color)}">
        <div class="card-top">
          ${showCost ? `<span class="card-cost">${card.cost}⚡</span>` : `<span>${esc(card.faction_badge)}</span>`}
          <span class="card-info-btn" data-info-uid="${esc(card.uid)}">?</span>
        </div>
        <div class="card-mid">
          <span class="card-icon">${esc(card.icon)}</span>
          <span class="card-name">${esc(card.name)}</span>
          <span class="card-type-tag">${esc(typeTag)}</span>
        </div>
        <div class="card-effects">
          <div>${esc(effText || "—")}</div>
          ${comboText ? `<div class="card-combo">✨ ${esc(comboText)}</div>` : ""}
        </div>
      </div>
    `;
  }

  function openCardModal(card) {
    const effText = formatEffect(card.effect) || "Нет";
    const comboText = formatEffect(card.combo);
    const locInfo =
      card.type === "location"
        ? `<p><strong>Тип:</strong> Локация (Прочность: ${card.defense}${card.guardian ? ", 🛡 Страж — блокирует прямой урон по игроку" : ""})</p>`
        : `<p><strong>Тип:</strong> Существо / Заклинание</p>`;

    $("card-modal-body").innerHTML = `
      <div class="modal-header">
        <h3>${esc(card.icon)} ${esc(card.name)}</h3>
        <button id="btn-close-card-modal" class="btn-mini">✕</button>
      </div>
      <p><strong>Фракция:</strong> ${esc(card.faction_badge)} ${esc(card.faction_name)}</p>
      <p><strong>Стоимость:</strong> ${card.cost}⚡</p>
      ${locInfo}
      <p style="margin-top:8px;"><strong>Базовый эффект:</strong> ${esc(effText)}</p>
      ${comboText ? `<p style="color:#f0c674;margin-top:4px;"><strong>✨ Фракционное комбо (2+ карты фракции в ход):</strong> ${esc(comboText)}</p>` : ""}
    `;
    $("card-modal").classList.remove("hidden");
    $("btn-close-card-modal").onclick = () => $("card-modal").classList.add("hidden");
  }

  function openDiscardModal() {
    const st = stateStore.game;
    if (!st) return;
    const canTrash = st.is_my_turn && st.pool.trash > 0;
    $("discard-modal-title").textContent = canTrash
      ? `Сброс — выберите карту для изгнания (${st.pool.trash}🗑)`
      : `Ваш сброс (${st.me.discard.length})`;

    if (st.me.discard.length === 0) {
      $("discard-cards-list").innerHTML = `<p style="color:var(--muted)">Сброс пока пуст.</p>`;
    } else {
      $("discard-cards-list").innerHTML = st.me.discard
        .map(
          (c) => `
          <div class="discard-item">
            <div>
              <strong>${esc(c.icon)} ${esc(c.name)}</strong>
              <div style="font-size:11px;color:var(--muted)">${esc(formatEffect(c.effect))}</div>
            </div>
            ${
              canTrash
                ? `<button class="btn-mini btn-danger" data-trash-discard-uid="${esc(c.uid)}">🗑 Изгнать</button>`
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
    const st = stateStore.game;
    if (!st) return;

    $("room-badge").textContent = st.code;

    // Waiting state
    const isWaiting = st.status === "waiting";
    $("waiting-box").classList.toggle("hidden", !isWaiting);
    if (isWaiting) {
      $("wait-code").textContent = st.code;
    }

    // Opponent
    if (st.opponent) {
      $("opp-name").textContent = st.opponent.name;
      $("opp-sanity").textContent = st.opponent.sanity;
      $("opp-counts").textContent = `Колода: ${st.opponent.deck_count} · Рука: ${st.opponent.hand_count} · Сброс: ${st.opponent.discard_count}`;

      const atkBtn = $("btn-attack-player");
      if (st.is_my_turn && st.pool.madness > 0) {
        atkBtn.classList.remove("hidden");
        if (st.opponent.has_guardian) {
          atkBtn.textContent = "🛡 Блок Стражем";
          atkBtn.classList.add("guarded");
        } else {
          atkBtn.textContent = `💀 Ударить (-${st.pool.madness})`;
          atkBtn.classList.remove("guarded");
        }
      } else {
        atkBtn.classList.add("hidden");
      }

      // Opponent locations
      $("opp-locations").innerHTML = (st.opponent.locations || [])
        .map((loc) => {
          const canHit =
            st.is_my_turn &&
            st.pool.madness > 0 &&
            (!st.opponent.has_guardian || loc.guardian);
          return `
            <div class="loc-chip ${canHit ? "targetable" : ""}" data-opp-loc="${esc(loc.uid)}" style="border-left-color:${esc(loc.faction_color)}">
              <div class="loc-top">
                <span>${esc(loc.icon)} ${esc(loc.name)}</span>
                <span>${loc.guardian ? "🛡" : "🏛"}${loc.hp}/${loc.max_hp}</span>
              </div>
              <div class="loc-sub">${canHit ? "⚔️ Нажмите для атаки" : esc(formatEffect(loc.effect))}</div>
            </div>
          `;
        })
        .join("");

      $("opp-inplay").innerHTML = (st.opponent.in_play || [])
        .map(
          (c) =>
            `<span class="mini-chip ${c.combo_triggered ? "combo-on" : ""}">${esc(c.icon)} ${esc(c.name)}</span>`
        )
        .join("");
    } else {
      $("opp-name").textContent = "Ожидание соперника...";
      $("opp-sanity").textContent = "50";
      $("opp-counts").textContent = "Поделитесь ссылкой с другом";
      $("btn-attack-player").classList.add("hidden");
      $("opp-locations").innerHTML = "";
      $("opp-inplay").innerHTML = "";
    }

    // Logs
    const logs = st.log || [];
    $("log-latest").textContent = logs.length ? logs[logs.length - 1] : "Партия началась";
    $("log-history").innerHTML = logs
      .slice()
      .reverse()
      .map((line) => `<div>• ${esc(line)}</div>`)
      .join("");

    // Market
    $("market-deck-count").textContent = `(${st.market_deck_count})`;
    const stapleBtn = $("btn-buy-staple");
    const canBuyStaple = st.is_my_turn && st.pool.influence >= st.staple.cost;
    stapleBtn.classList.toggle("affordable", canBuyStaple);

    $("market-cards").innerHTML = (st.market || [])
      .map((card) => {
        const canBuy = st.is_my_turn && st.pool.influence >= card.cost;
        return renderCardHtml(card, canBuy ? "affordable" : "", true);
      })
      .join("");

    // Pool & Controls
    $("pool-inf").textContent = st.pool.influence;
    $("pool-mad").textContent = st.pool.madness;

    const hasTrash = st.is_my_turn && st.pool.trash > 0;
    $("pool-trash-wrap").classList.toggle("hidden", !hasTrash);
    $("pool-trash").textContent = st.pool.trash;
    $("btn-trash-mode").classList.toggle("hidden", !hasTrash);
    $("btn-trash-mode").classList.toggle("active", stateStore.trashMode);
    $("btn-trash-discard").classList.toggle("hidden", !hasTrash);

    const synBadges = [];
    const af = st.active_factions || {};
    if (af.cult) synBadges.push(`<span class="syn-pill">🔴 ${af.cult}</span>`);
    if (af.investigator) synBadges.push(`<span class="syn-pill">🔵 ${af.investigator}</span>`);
    if (af.elder) synBadges.push(`<span class="syn-pill">🟣 ${af.elder}</span>`);
    $("faction-synergies").innerHTML = synBadges.join("");

    const canPlayAll = st.is_my_turn && st.me.hand.length > 0;
    $("btn-play-all").classList.toggle("hidden", !canPlayAll);

    const endBtn = $("btn-end-turn");
    endBtn.disabled = !st.is_my_turn;
    endBtn.textContent = st.is_my_turn ? "✅ Конец хода" : "⏳ Ждём...";

    // My board (locations + in_play)
    const hasBoard = (st.me.locations || []).length > 0 || (st.me.in_play || []).length > 0;
    document.querySelector(".my-board-zone").classList.toggle("empty-board", !hasBoard);

    $("my-locations").innerHTML = (st.me.locations || [])
      .map(
        (loc) => `
        <div class="loc-chip" style="border-left-color:${esc(loc.faction_color)}">
          <div class="loc-top">
            <span>${esc(loc.icon)} ${esc(loc.name)} ${loc.combo_triggered ? "✨" : ""}</span>
            <span>${loc.guardian ? "🛡" : "🏛"}${loc.hp}/${loc.max_hp}</span>
          </div>
          <div class="loc-sub">${esc(formatEffect(loc.effect))}</div>
        </div>
      `
      )
      .join("");

    $("my-inplay").innerHTML = (st.me.in_play || [])
      .map(
        (c) =>
          `<span class="mini-chip ${c.combo_triggered ? "combo-on" : ""}">${esc(c.icon)} ${esc(c.name)} ${c.combo_triggered ? "✨" : ""}</span>`
      )
      .join("");

    // My hand & status
    $("my-name").textContent = st.me.name;
    $("my-sanity").textContent = st.me.sanity;
    $("my-deck-cnt").textContent = st.me.deck_count;
    $("my-discard-cnt").textContent = st.me.discard_count;
    $("my-exiled-cnt").textContent = st.me.exiled_count;

    const turnBadge = $("turn-indicator");
    turnBadge.textContent = st.is_my_turn ? `Ход ${st.turn} · Ваш ход` : `Ход ${st.turn} · Ход врага`;
    turnBadge.classList.toggle("wait", !st.is_my_turn);

    $("my-hand").innerHTML = (st.me.hand || [])
      .map((card) => {
        let cls = "";
        if (st.is_my_turn) {
          cls = stateStore.trashMode ? "trash-target" : "playable";
        }
        return renderCardHtml(card, cls, false);
      })
      .join("");

    // Game Over modal
    if (st.status === "finished") {
      stopPolling();
      const won = Number(st.winner_id) === Number(st.me.user_id);
      $("gameover-icon").textContent = won ? "🏆" : "💀";
      $("gameover-title").textContent = won ? "Победа!" : "Поражение";
      $("gameover-desc").textContent = won
        ? `Вы сокрушили рассудок соперника (${st.opponent ? st.opponent.name : ""})!`
        : "Ваш рассудок не выдержал шёпота Древних.";
      $("gameover-modal").classList.remove("hidden");
    } else {
      $("gameover-modal").classList.add("hidden");
    }
  }

  function findCardAnywhere(uid) {
    const st = stateStore.game;
    if (!st) return null;
    const pools = [
      ...(st.market || []),
      ...(st.me.hand || []),
      ...(st.me.in_play || []),
      ...(st.me.locations || []),
      ...(st.me.discard || []),
      ...(st.opponent ? st.opponent.locations || [] : []),
      ...(st.opponent ? st.opponent.in_play || [] : []),
    ];
    return pools.find((c) => c.uid === uid) || null;
  }

  // Event bindings
  $("btn-create-solo").onclick = () => createRoom("solo");
  $("btn-create-pvp").onclick = () => createRoom("pvp");
  $("btn-join-room").onclick = () => joinRoom($("input-room-code").value);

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

  $("log-bar").onclick = () => {
    $("log-history").classList.toggle("hidden");
  };

  $("btn-buy-staple").onclick = () => {
    const st = stateStore.game;
    if (!st || !st.is_my_turn) return;
    if (st.pool.influence < st.staple.cost) {
      showToast(`Нужно ${st.staple.cost}⚡ влияния`, true);
      return;
    }
    haptic("light");
    sendAction({ action: "buy_staple" });
  };

  $("market-cards").onclick = (e) => {
    const infoBtn = e.target.closest("[data-info-uid]");
    if (infoBtn) {
      const card = findCardAnywhere(infoBtn.getAttribute("data-info-uid"));
      if (card) openCardModal(card);
      return;
    }
    const cardEl = e.target.closest("[data-uid]");
    if (!cardEl || !stateStore.game) return;
    const uid = cardEl.getAttribute("data-uid");
    const card = findCardAnywhere(uid);
    if (!card) return;

    if (!stateStore.game.is_my_turn || stateStore.game.pool.influence < card.cost) {
      openCardModal(card);
      return;
    }
    haptic("light");
    sendAction({ action: "buy", uid });
  };

  $("my-hand").onclick = (e) => {
    const infoBtn = e.target.closest("[data-info-uid]");
    if (infoBtn) {
      const card = findCardAnywhere(infoBtn.getAttribute("data-info-uid"));
      if (card) openCardModal(card);
      return;
    }
    const cardEl = e.target.closest("[data-uid]");
    if (!cardEl || !stateStore.game) return;
    const uid = cardEl.getAttribute("data-uid");
    const card = findCardAnywhere(uid);
    if (!card) return;

    if (!stateStore.game.is_my_turn) {
      openCardModal(card);
      return;
    }

    if (stateStore.trashMode) {
      haptic("warning");
      sendAction({ action: "trash", zone: "hand", uid });
      return;
    }

    haptic("light");
    sendAction({ action: "play", uid });
  };

  $("opp-locations").onclick = (e) => {
    const locEl = e.target.closest("[data-opp-loc]");
    if (!locEl || !stateStore.game) return;
    const uid = locEl.getAttribute("data-opp-loc");
    const loc = findCardAnywhere(uid);
    if (!loc) return;

    if (!stateStore.game.is_my_turn || stateStore.game.pool.madness <= 0) {
      openCardModal(loc);
      return;
    }
    haptic("medium");
    sendAction({ action: "attack_location", uid });
  };

  $("btn-attack-player").onclick = () => {
    haptic("heavy");
    sendAction({ action: "attack_player" });
  };

  $("btn-play-all").onclick = () => {
    haptic("medium");
    sendAction({ action: "play_all" });
  };

  $("btn-end-turn").onclick = () => {
    haptic("medium");
    stateStore.trashMode = false;
    sendAction({ action: "end_turn" });
  };

  $("btn-trash-mode").onclick = () => {
    stateStore.trashMode = !stateStore.trashMode;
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
    const link = stateStore.inviteLink;
    if (!link) {
      showToast("Ссылка приглашения пока недоступна", true);
      return;
    }
    const text = encodeURIComponent(`🐙 Вызываю тебя на дуэль в «Миры Безумия»! Комната: ${stateStore.roomCode}`);
    const shareUrl = `https://t.me/share/url?url=${encodeURIComponent(link)}&text=${text}`;
    if (tg && tg.openTelegramLink) {
      tg.openTelegramLink(shareUrl);
    } else {
      window.open(shareUrl, "_blank");
    }
  };

  $("btn-copy-link").onclick = async () => {
    const link = stateStore.inviteLink || stateStore.roomCode;
    try {
      await navigator.clipboard.writeText(link);
      haptic("success");
      showToast("Ссылка скопирована!");
    } catch (_) {
      showToast(`Код комнаты: ${stateStore.roomCode}`);
    }
  };

  $("btn-cancel-wait").onclick = async () => {
    if (!stateStore.roomCode) return;
    try {
      await api(`/api/rooms/${stateStore.roomCode}/surrender`, { method: "POST" });
      loadLobby();
    } catch (err) {
      showToast(err.message, true);
    }
  };

  $("btn-surrender").onclick = async () => {
    if (!stateStore.roomCode) return;
    if (!confirm("Точно сдаться в этой партии?")) return;
    try {
      const data = await api(`/api/rooms/${stateStore.roomCode}/surrender`, { method: "POST" });
      stateStore.game = data.state;
      renderGame();
    } catch (err) {
      showToast(err.message, true);
    }
  };

  // Close modals on backdrop tap
  document.querySelectorAll(".modal-backdrop").forEach((bg) => {
    bg.onclick = () => bg.parentElement.classList.add("hidden");
  });

  // Init
  async function boot() {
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
