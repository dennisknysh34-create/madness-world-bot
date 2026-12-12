(() => {
  const tg = window.Telegram && window.Telegram.WebApp ? window.Telegram.WebApp : null;
  if (tg) {
    tg.ready();
    tg.expand();
  }

  const initData = tg ? tg.initData || "" : "";

  /* =========================
     Векторные иконки (без эмодзи)
     ========================= */
  const ICONS = {
    influence: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none"><path d="M12 2L14.8 9.2L22 12L14.8 14.8L12 22L9.2 14.8L2 12L9.2 9.2L12 2Z" fill="#5aa8ff" stroke="#d0e8ff" stroke-width="1.3"/></svg>`,
    madness: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none"><path d="M12 2.5C8 6.8 6.5 9.6 6.5 13.2C6.5 16.9 9 20 12 21.5C15 20 17.5 16.9 17.5 13.2C17.5 9.6 16 6.8 12 2.5Z" fill="#e04646" stroke="#ffadad" stroke-width="1.3"/><circle cx="12" cy="13.5" r="2.2" fill="#1a0608"/></svg>`,
    sanity: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none"><path d="M2.5 12C5 7.2 8.2 5 12 5C15.8 5 19 7.2 21.5 12C19 16.8 15.8 19 12 19C8.2 19 5 16.8 2.5 12Z" stroke="currentColor" stroke-width="1.8"/><circle cx="12" cy="12" r="3.2" fill="currentColor"/></svg>`,
    heal: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none"><path d="M12 3L14.5 9.5H20L15.5 13.5L17.2 20L12 16.2L6.8 20L8.5 13.5L4 9.5H9.5L12 3Z" fill="#3cd397" stroke="#b9fae0" stroke-width="1.2"/></svg>`,
    draw: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none"><rect x="4" y="5" width="10" height="14" rx="2" stroke="#b5c9db" stroke-width="1.6" fill="#192836"/><rect x="10" y="3" width="10" height="14" rx="2" stroke="#f0d28c" stroke-width="1.6" fill="#223447"/></svg>`,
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
    sigil: `<svg viewBox="0 0 100 100" fill="none"><circle cx="50" cy="50" r="44" stroke="#2ec486" stroke-opacity="0.35" stroke-width="1.5" stroke-dasharray="4 4"/><circle cx="50" cy="50" r="34" stroke="#d6ae63" stroke-opacity="0.55" stroke-width="1.5"/><path d="M50 18C38 18 30 27 30 39C30 48 35 55 41 59C37 64 31 70 28 78C34 75 40 70 44 63C44 71 42 78 40 84C46 79 49 71 50 64C51 71 54 79 60 84C58 78 56 71 56 63C60 70 66 75 72 78C69 70 63 64 59 59C65 55 70 48 70 39C70 27 62 18 50 18Z" fill="url(#sg)" stroke="#9cf5d0" stroke-width="1.4"/><ellipse cx="42" cy="40" rx="4" ry="2.2" fill="#060a0d"/><ellipse cx="58" cy="40" rx="4" ry="2.2" fill="#060a0d"/><circle cx="42" cy="40" r="1.2" fill="#ff7676"/><circle cx="58" cy="40" r="1.2" fill="#ff7676"/><defs><linearGradient id="sg" x1="50" y1="18" x2="50" y2="84" gradientUnits="userSpaceOnUse"><stop stop-color="#3cd397"/><stop offset="1" stop-color="#0f4739"/></linearGradient></defs></svg>`,
  };

  /* =========================
     Уникальные векторные арты для всех 27 карт
     ========================= */
  function buildCardArt(cardId, faction) {
    const palettes = {
      cult: { bg1: "#3d1016", bg2: "#120608", glow: "#e04646", line: "#ff9a9a", accent: "#f0b86c" },
      investigator: { bg1: "#122a4d", bg2: "#070e1a", glow: "#4897f7", line: "#a8d2ff", accent: "#e8c47a" },
      elder: { bg1: "#29144a", bg2: "#0b0617", glow: "#a86ef7", line: "#d5b8ff", accent: "#4be3a2" },
      starter: { bg1: "#222b34", bg2: "#0c1015", glow: "#8c9db0", line: "#cdd9e5", accent: "#d6ae63" },
    };
    const p = palettes[faction] || palettes.starter;

    const motifs = {
      starter_follower: `<path d="M60 16C50 16 44 26 42 40L32 76H88L78 40C76 26 70 16 60 16Z" fill="#10151c" stroke="${p.line}" stroke-width="1.6"/><circle cx="60" cy="34" r="6" fill="${p.accent}" fill-opacity="0.85"/><path d="M60 44V66M52 55H68" stroke="${p.accent}" stroke-width="1.5"/>`,
      starter_whisper: `<path d="M18 42C30 22 44 16 60 16C76 16 90 22 102 42C90 62 76 68 60 68C44 68 30 62 18 42Z" fill="#0d1118" stroke="${p.line}" stroke-width="1.8"/><circle cx="60" cy="42" r="14" fill="${p.glow}" fill-opacity="0.35"/><ellipse cx="60" cy="42" rx="4.5" ry="12" fill="#05070a" stroke="${p.accent}" stroke-width="1.2"/>`,
      staple_initiate: `<circle cx="60" cy="42" r="24" stroke="${p.accent}" stroke-width="1.5" stroke-dasharray="3 3"/><path d="M60 16L74 42L60 68L46 42L60 16Z" fill="#172432" stroke="${p.line}" stroke-width="1.6"/><circle cx="60" cy="42" r="6" fill="${p.accent}"/>`,
      cult_zealot: `<path d="M60 14L40 44L34 78H86L80 44L60 14Z" fill="#1b080b" stroke="${p.line}" stroke-width="1.6"/><path d="M51 39H57M63 39H69" stroke="${p.accent}" stroke-width="2.4" stroke-linecap="round"/><path d="M60 50L55 68H65L60 50Z" fill="${p.glow}"/>`,
      cult_dagger: `<path d="M88 14L52 50L44 42L38 48L46 56L32 70L37 75L51 61L59 69L65 63L57 55L93 19L88 14Z" fill="${p.line}" stroke="#2b090d" stroke-width="1.3"/><circle cx="76" cy="28" r="5" fill="${p.glow}"/>`,
      cult_ritualist: `<path d="M60 12C48 24 44 34 44 44C44 55 51 64 60 68C69 64 76 55 76 44C76 34 72 24 60 12Z" fill="${p.glow}" fill-opacity="0.65" stroke="${p.accent}" stroke-width="1.6"/><path d="M60 28C54 36 53 42 53 48C53 54 56 59 60 62C64 59 67 54 67 48C67 42 66 36 60 28Z" fill="#ffe0a3"/>`,
      cult_preacher: `<path d="M28 52L76 22V62L28 52Z" fill="#230b0f" stroke="${p.line}" stroke-width="1.8"/><path d="M82 28C92 34 92 50 82 56M90 20C104 30 104 54 90 64" stroke="${p.accent}" stroke-width="2" stroke-linecap="round"/>`,
      cult_altar: `<path d="M22 72H98L90 54H30L22 72Z" fill="#210b0e" stroke="${p.line}" stroke-width="1.6"/><path d="M36 54V36H84V54" stroke="${p.line}" stroke-width="1.6"/><path d="M60 16C52 25 52 33 60 39C68 33 68 25 60 16Z" fill="${p.glow}" stroke="${p.accent}" stroke-width="1.4"/>`,
      cult_catacombs: `<path d="M18 76V40C18 22 36 12 60 12C84 12 102 22 102 40V76H84V44C84 31 74 24 60 24C46 24 36 31 36 44V76H18Z" fill="#1c090c" stroke="${p.line}" stroke-width="1.6"/><path d="M48 76V48C48 40 53 35 60 35C67 35 72 40 72 48V76" stroke="${p.accent}" stroke-width="1.4"/>`,
      cult_high_priest: `<path d="M60 12L44 26L48 56L60 72L72 56L76 26L60 12Z" fill="#22090d" stroke="${p.accent}" stroke-width="1.8"/><path d="M48 34L56 38L48 42M72 34L64 38L72 42" stroke="${p.glow}" stroke-width="2"/><path d="M54 54H66" stroke="${p.line}" stroke-width="2"/>`,
      cult_shoggoth: `<path d="M22 66C18 46 30 22 60 20C90 18 102 42 98 66C84 74 36 74 22 66Z" fill="#1f0912" stroke="${p.glow}" stroke-width="1.8"/><circle cx="44" cy="40" r="5" fill="${p.accent}"/><circle cx="62" cy="34" r="7" fill="${p.accent}"/><circle cx="78" cy="44" r="5" fill="${p.accent}"/><circle cx="54" cy="54" r="4" fill="${p.accent}"/><circle cx="62" cy="34" r="2.5" fill="#120408"/><circle cx="44" cy="40" r="2" fill="#120408"/><circle cx="78" cy="44" r="2" fill="#120408"/>`,
      inv_informant: `<path d="M26 42H94L78 24H42L26 42Z" fill="#0d1b2e" stroke="${p.line}" stroke-width="1.6"/><path d="M36 44L44 74H76L84 44" fill="#0b1524" stroke="${p.line}" stroke-width="1.5"/><circle cx="52" cy="52" r="2.5" fill="${p.accent}"/><circle cx="68" cy="52" r="2.5" fill="${p.accent}"/>`,
      inv_archivist: `<rect x="36" y="16" width="48" height="54" rx="4" fill="#102036" stroke="${p.accent}" stroke-width="1.6"/><path d="M45 28H75M45 38H75M45 48H68M45 58H62" stroke="${p.line}" stroke-width="1.6" stroke-linecap="round"/><circle cx="75" cy="58" r="6" fill="${p.glow}" fill-opacity="0.5" stroke="${p.accent}"/>`,
      inv_detective: `<circle cx="54" cy="38" r="19" fill="rgba(72,151,247,0.18)" stroke="${p.accent}" stroke-width="2.4"/><path d="M68 52L86 70" stroke="${p.accent}" stroke-width="4" stroke-linecap="round"/><circle cx="54" cy="38" r="7" stroke="${p.line}" stroke-width="1.4"/>`,
      inv_exorcist: `<path d="M60 12V72M36 32H84" stroke="${p.accent}" stroke-width="4.5" stroke-linecap="round"/><circle cx="60" cy="32" r="14" stroke="${p.line}" stroke-width="1.5" stroke-dasharray="3 3"/>`,
      inv_library: `<path d="M20 32L60 12L100 32H20Z" fill="#10243d" stroke="${p.accent}" stroke-width="1.6"/><path d="M28 32V68M44 32V68M76 32V68M92 32V68M20 68H100" stroke="${p.line}" stroke-width="2.2"/><path d="M54 68V44C54 40 57 38 60 38C63 38 66 40 66 44V68" fill="#07101c" stroke="${p.accent}" stroke-width="1.5"/>`,
      inv_asylum_ward: `<rect x="26" y="16" width="68" height="56" rx="4" fill="#0c192b" stroke="${p.line}" stroke-width="1.8"/><path d="M40 16V72M53 16V72M67 16V72M80 16V72M26 44H94" stroke="${p.line}" stroke-opacity="0.65" stroke-width="1.5"/><circle cx="60" cy="44" r="10" fill="${p.glow}" fill-opacity="0.35" stroke="${p.accent}" stroke-width="1.5"/>`,
      inv_professor: `<path d="M60 16L22 34L60 52L98 34L60 16Z" fill="#132947" stroke="${p.accent}" stroke-width="1.8"/><path d="M36 42V60C36 66 47 70 60 70C73 70 84 66 84 60V42" stroke="${p.line}" stroke-width="1.6"/><path d="M92 36V58" stroke="${p.accent}" stroke-width="1.8"/>`,
      inv_necronomicon: `<rect x="32" y="12" width="56" height="62" rx="5" fill="#141e33" stroke="${p.accent}" stroke-width="2"/><path d="M42 12V74" stroke="${p.accent}" stroke-width="1.6"/><circle cx="64" cy="43" r="13" stroke="${p.glow}" stroke-width="1.8"/><path d="M64 30L73 51H55L64 30Z" stroke="${p.line}" stroke-width="1.4"/>`,
      eld_totem: `<path d="M46 14H74L78 72H42L46 14Z" fill="#1c1133" stroke="${p.line}" stroke-width="1.8"/><path d="M49 28H71M50 44H70M50 58H70" stroke="${p.accent}" stroke-width="1.6"/><circle cx="55" cy="36" r="2.5" fill="${p.accent}"/><circle cx="65" cy="36" r="2.5" fill="${p.accent}"/>`,
      eld_deep_one: `<path d="M18 58C30 48 42 64 56 54C70 44 82 64 102 52" stroke="${p.accent}" stroke-width="2" stroke-linecap="round"/><path d="M60 16C44 22 38 38 44 54H76C82 38 76 22 60 16Z" fill="#1b1236" stroke="${p.line}" stroke-width="1.6"/><circle cx="52" cy="36" r="3.5" fill="${p.accent}"/><circle cx="68" cy="36" r="3.5" fill="${p.accent}"/>`,
      eld_star_spawn: `<path d="M60 10L68 33L94 34L73 48L80 72L60 58L40 72L47 48L26 34L52 33L60 10Z" fill="rgba(168,110,247,0.28)" stroke="${p.accent}" stroke-width="1.8"/><circle cx="60" cy="43" r="7" fill="${p.line}"/>`,
      eld_dreamer: `<path d="M72 16C54 16 40 30 40 46C40 60 52 72 68 72C58 66 54 56 54 45C54 32 61 22 72 16Z" fill="${p.accent}" fill-opacity="0.85" stroke="${p.line}" stroke-width="1.4"/><circle cx="78" cy="30" r="2.5" fill="${p.line}"/><circle cx="88" cy="46" r="2" fill="${p.line}"/><circle cx="72" cy="48" r="1.8" fill="${p.line}"/>`,
      eld_monolith: `<path d="M44 74L52 14H68L76 74H44Z" fill="#18102e" stroke="${p.line}" stroke-width="1.8"/><path d="M60 22V64M53 34L67 42M67 34L53 42" stroke="${p.accent}" stroke-width="1.6"/><path d="M22 70C36 62 84 62 98 70" stroke="${p.glow}" stroke-width="2"/>`,
      eld_rlyeh_gate: `<circle cx="60" cy="42" r="27" stroke="${p.glow}" stroke-width="2.2" stroke-dasharray="6 4"/><circle cx="60" cy="42" r="18" stroke="${p.accent}" stroke-width="1.8"/><circle cx="60" cy="42" r="8" fill="${p.glow}" fill-opacity="0.65"/><path d="M30 72L44 58M90 72L76 58" stroke="${p.line}" stroke-width="2"/>`,
      eld_nyarlathotep: `<circle cx="60" cy="42" r="24" fill="#090512" stroke="${p.accent}" stroke-width="2"/><path d="M60 10V20M60 64V74M28 42H38M82 42H92M37 19L44 26M76 58L83 65M83 19L76 26M44 58L37 65" stroke="${p.glow}" stroke-width="2" stroke-linecap="round"/><path d="M52 38L60 44L68 38" stroke="${p.line}" stroke-width="2"/>`,
      eld_cthulhu: `<path d="M60 12C43 12 34 24 34 38C34 48 40 54 47 58C42 64 35 70 30 76C38 74 45 68 50 61C50 68 48 74 46 79C53 74 57 67 59 61C61 67 65 74 72 79C70 74 68 68 68 61C73 68 80 74 88 76C83 70 76 64 71 58C78 54 84 48 84 38C84 24 75 12 60 12Z" fill="#182a34" stroke="${p.accent}" stroke-width="1.8"/><ellipse cx="50" cy="36" rx="5" ry="2.5" fill="#ff6666"/><ellipse cx="70" cy="36" rx="5" ry="2.5" fill="#ff6666"/>`,
    };

    const body = motifs[cardId] || motifs.starter_follower;
    return `
      <svg viewBox="0 0 120 84" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <radialGradient id="g_${cardId}" cx="50%" cy="42%" r="65%">
            <stop offset="0%" stop-color="${p.bg1}" />
            <stop offset="100%" stop-color="${p.bg2}" />
          </radialGradient>
        </defs>
        <rect width="120" height="84" fill="url(#g_${cardId})" />
        <circle cx="60" cy="42" r="36" fill="${p.glow}" fill-opacity="0.14" />
        <path d="M6 6H18M6 6V18M114 6H102M114 6V18M6 78H18M6 78V66M114 78H102M114 78V66" stroke="${p.accent}" stroke-opacity="0.3" stroke-width="1.2" />
        ${body}
      </svg>
    `;
  }

  /* =========================
     Состояние приложения
     ========================= */
  const store = {
    user: null,
    botUsername: "",
    roomCode: null,
    inviteLink: "",
    game: null,
    pollTimer: null,
    trashMode: false,
    selectedHandUid: null,
    busy: false,
    prevSanity: { me: null, opp: null },
  };

  const $ = (id) => document.getElementById(id);

  function esc(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  // Чистим серверный лог от эмодзи, чтобы весь UI был в едином стиле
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

  function injectStaticIcons() {
    $("hero-sigil").innerHTML = ICONS.sigil;
    $("btn-rules").innerHTML = ICONS.book;
    $("btn-back-lobby").innerHTML = ICONS.back;
    $("btn-surrender").innerHTML = ICONS.flag;

    document.querySelectorAll("[data-icon]").forEach((el) => {
      const key = el.getAttribute("data-icon");
      if (ICONS[key]) el.innerHTML = ICONS[key];
    });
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
    if (eff.influence > 0) rows.push({ icon: ICONS.influence, text: `+${eff.influence} Влияние`, full: `Влияние +${eff.influence} (на покупку карт)` });
    if (eff.madness > 0) rows.push({ icon: ICONS.madness, text: `+${eff.madness} Урон`, full: `Безумие +${eff.madness} (урон сопернику)` });
    if (eff.heal > 0) rows.push({ icon: ICONS.heal, text: `+${eff.heal} Рассудок`, full: `Восстановление +${eff.heal} рассудка` });
    if (eff.draw > 0) rows.push({ icon: ICONS.draw, text: `Добор +${eff.draw}`, full: `Взять карт из колоды: ${eff.draw}` });
    if (eff.trash > 0) rows.push({ icon: ICONS.trash, text: `Очистка ${eff.trash}`, full: `Изгнать карт из руки или сброса: ${eff.trash}` });
    if (eff.opp_discard > 0) rows.push({ icon: ICONS.discard, text: `Сброс врагу`, full: `Соперник сбросит карт в начале хода: ${eff.opp_discard}` });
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
    if (store.game.pool.trash <= 0) {
      store.trashMode = false;
    }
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
    if (opts.extraClass) classes.push(opts.extraClass);
    if (opts.selected) classes.push("selected");

    const defBadge =
      card.type === "location"
        ? `<div class="tcg-def-badge">${card.guardian ? ICONS.shield : ICONS.pillar}<span>${card.defense}</span></div>`
        : "";

    const costOrb = opts.showCost ? `<div class="tcg-cost-orb">${card.cost}</div>` : "";
    const factionLabel = card.type === "location" ? (card.guardian ? "Страж" : "Локация") : card.faction_name;
    const isComboLit = opts.comboLit || card.combo_triggered;

    return `
      <div class="${classes.join(" ")}" data-uid="${esc(card.uid)}">
        <div class="tcg-art">
          ${buildCardArt(card.card_id, card.faction)}
          ${costOrb}
          ${defBadge}
          <span class="tcg-faction-gem">${esc(factionLabel)}</span>
        </div>
        <div class="tcg-body">
          <div class="tcg-title">${esc(card.name)}</div>
          <div class="tcg-effects">
            ${effRows
              .map((r) => `<div class="eff-line">${r.icon}<span>${esc(r.text)}</span></div>`)
              .join("")}
          </div>
          ${
            comboRows.length
              ? `
            <div class="tcg-combo ${isComboLit ? "active-combo" : ""}">
              <div class="combo-tag">Комбо фракции</div>
              ${comboRows
                .map((r) => `<div class="eff-line">${r.icon}<span>${esc(r.text)}</span></div>`)
                .join("")}
            </div>`
              : ""
          }
        </div>
      </div>
    `;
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

    $("card-modal-body").innerHTML = `
      <div class="modal-header">
        <h3>${esc(card.name)}</h3>
        <button id="btn-close-card-modal" class="icon-btn icon-btn-sm">✕</button>
      </div>
      <div class="preview-art-wrap">
        ${buildCardArt(card.card_id, card.faction)}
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
      <div class="preview-actions">
        ${actionBtnHtml}
      </div>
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

    // Waiting box
    const isWaiting = st.status === "waiting";
    $("waiting-box").classList.toggle("hidden", !isWaiting);
    if (isWaiting) $("wait-code").textContent = st.code;

    // Opponent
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
                ${canHit ? "Нажмите, чтобы атаковать" : esc(effectShortSummary(loc.effect))}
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

    // Logs (очищены от эмодзи)
    const logs = (st.log || []).map(cleanLogText).filter(Boolean);
    $("log-latest").textContent = logs.length ? logs[logs.length - 1] : "Партия началась";
    $("log-history").innerHTML = logs
      .slice()
      .reverse()
      .map((line) => `<div>— ${esc(line)}</div>`)
      .join("");

    // Market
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

    // Pool & Controls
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

    // My board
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

    // My HUD & Hand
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

    // Selected card quick action bar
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

    // Game Over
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

  /* =========================
     События и управление
     ========================= */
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

  // Рынок: тап всегда открывает крупный просмотр с кнопкой покупки (защита от мискликов при скролле)
  $("market-cards").onclick = (e) => {
    const cardEl = e.target.closest("[data-uid]");
    if (!cardEl) return;
    const card = findCardAnywhere(cardEl.getAttribute("data-uid"));
    if (card) {
      haptic("light");
      openCardModal(card, "market");
    }
  };

  // Рука: первый тап приподнимает карту, второй тап по поднятой карте сразу её разыгрывает/изгоняет
  $("my-hand").onclick = (e) => {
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
