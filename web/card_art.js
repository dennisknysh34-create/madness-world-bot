(() => {
  let artUidSeq = 0;
  let artManifest = {};

  function setManifest(map) {
    if (map && typeof map === "object") {
      artManifest = { ...map };
    }
  }

  function hasRaster(cardId) {
    return Boolean(artManifest && artManifest[String(cardId || "").toLowerCase()]);
  }

  /* =========================
     Оптические световые слои поверх растровых артов (НОЛЬ векторных кружочков и фейковых линий)
     ========================= */
  function buildOpticalLayer(cardId, faction) {
    if (cardId === "cult_ritualist") {
      // Мягкое живое мерцание огня от чаши без каких-либо точек и кружков
      return `<div class="opt-fx opt-firelight"></div>`;
    }
    if (cardId === "cult_preacher") {
      // Пульсирующая корона кровавого затмения в верхней части неба
      return `<div class="opt-fx opt-eclipse"></div>`;
    }
    if (cardId === "eld_cthulhu") {
      // Реалистичные световые вспышки поверх нарисованных молний + морская дымка
      return `
        <div class="opt-fx opt-storm-left"></div>
        <div class="opt-fx opt-storm-right"></div>
        <div class="opt-fx opt-cthulhu-glow"></div>
      `;
    }

    // Деликатное атмосферное свечение по цвету фракции для всех будущих артов
    if (faction === "cult") return `<div class="opt-fx opt-aura-cult"></div>`;
    if (faction === "investigator") return `<div class="opt-fx opt-aura-inv"></div>`;
    if (faction === "elder") return `<div class="opt-fx opt-aura-elder"></div>`;
    return `<div class="opt-fx opt-aura-neutral"></div>`;
  }

  /* =========================
     Векторный фоллбэк (2:3) для карт, пока не загружен растровый арт
     ========================= */
  const PALETTES = {
    cult: { mid: "#4a0f18", bot: "#090305", glow: "#ff3b3b", rim: "#ff998a", gold: "#f0be6e" },
    investigator: { mid: "#133159", bot: "#050a14", glow: "#4da3ff", rim: "#9fd0ff", gold: "#f2c879" },
    elder: { mid: "#2d1454", bot: "#06040d", glow: "#a86ef7", rim: "#4be3a2", gold: "#d9b4ff" },
    starter: { mid: "#212b36", bot: "#070a0e", glow: "#d6ae63", rim: "#c5d4e3", gold: "#f0cc84" },
  };

  function buildFallbackSvg(cardId, faction, u) {
    const p = PALETTES[faction] || PALETTES.starter;

    const scenes = {
      cult_zealot: `
        <path d="M18 156C64 96 116 56 184 36C134 72 88 112 46 164Z" fill="#ff3636" fill-opacity="0.24" class="svg-pulse"/>
        <path d="M36 220L52 132L100 112L148 132L164 220Z" fill="#170508" stroke="#9e2632" stroke-width="1.4"/>
        <path d="M100 32C78 40 66 64 66 96L100 112L134 96C134 64 122 40 100 32Z" fill="#24080d" stroke="${p.rim}" stroke-opacity="0.6" stroke-width="1.4"/>
        <path d="M100 48L82 62L86 96L100 108L114 96L118 62Z" fill="#2a2d34" stroke="${p.gold}" stroke-width="1.5"/>
        <g class="svg-pulse"><path d="M87 68L97 71L89 75Z" fill="#ff3d3d"/><path d="M113 68L103 71L111 75Z" fill="#ff3d3d"/></g>
      `,
      starter_follower: `
        <ellipse cx="144" cy="112" rx="92" ry="76" fill="${p.gold}" fill-opacity="0.22" class="svg-pulse"/>
        <path d="M34 220L52 130C58 112 72 104 86 102L106 108L118 134L126 220Z" fill="#131a22" stroke="${p.rim}" stroke-opacity="0.45" stroke-width="1.3"/>
        <path d="M86 52C70 58 62 76 64 102C74 108 96 108 104 100C104 74 98 56 86 52Z" fill="#1a232d" stroke="${p.gold}" stroke-opacity="0.6" stroke-width="1.4"/>
        <path d="M102 114L142 98L144 104L106 124Z" fill="#18212b"/>
        <g class="svg-sway" style="transform-origin:144px 102px">
          <path d="M144 102V112" stroke="${p.gold}" stroke-width="2"/>
          <path d="M134 112H154L150 144H138Z" fill="#ffd97d" fill-opacity="0.28" stroke="${p.gold}" stroke-width="1.4"/>
          <path d="M144 118C139 124 139 134 144 140C149 134 149 124 144 118Z" fill="#fff3c4"/>
        </g>
      `,
      starter_whisper: `
        <path d="M16 108C48 64 76 52 100 52C124 52 152 64 184 108C152 152 124 164 100 164C76 164 48 152 16 108Z" fill="#0f0a17" stroke="${p.rim}" stroke-opacity="0.7" stroke-width="2"/>
        <circle cx="100" cy="108" r="34" fill="#c4475a" fill-opacity="0.55" class="svg-pulse"/>
        <path d="M100 76C107 92 107 124 100 140C93 124 93 92 100 76Z" fill="#050208" stroke="#ffe5a3" stroke-width="1.2"/>
      `,
      inv_detective: `
        <polygon points="164,46 106,220 200,220" fill="#ffe7a8" fill-opacity="0.16" class="svg-pulse"/>
        <path d="M168 220V44H156" fill="none" stroke="#0d1726" stroke-width="4.5"/>
        <path d="M154 44H168L165 58H157Z" fill="#fff0bd" stroke="${p.gold}" stroke-width="1.2"/>
        <path d="M26 220L42 132L68 118L102 118L124 136L132 220Z" fill="#091321" stroke="${p.glow}" stroke-opacity="0.55" stroke-width="1.4"/>
        <path d="M52 84H116L104 78L98 60L84 64L72 60L66 78Z" fill="#112138" stroke="${p.rim}" stroke-width="1.4"/>
        <circle cx="132" cy="130" r="18" fill="rgba(120,195,255,0.22)" stroke="${p.gold}" stroke-width="2.4"/>
        <path d="M144 143L160 160" stroke="${p.gold}" stroke-width="4" stroke-linecap="round"/>
      `,
      inv_necronomicon: `
        <g class="svg-spin-slow" style="transform-origin:100px 96px">
          <circle cx="100" cy="96" r="56" fill="none" stroke="#68c5ff" stroke-opacity="0.35" stroke-width="1.2" stroke-dasharray="5 4"/>
          <polygon points="100,44 144,122 56,122" fill="none" stroke="${p.gold}" stroke-opacity="0.4" stroke-width="1.2"/>
        </g>
        <g class="svg-float">
          <path d="M36 96L100 112L164 96L154 156L100 168L46 156Z" fill="#21161d" stroke="${p.gold}" stroke-width="1.8"/>
          <path d="M44 90C64 86 84 92 100 106V160C84 148 64 142 48 146Z" fill="#e8dcc0"/>
          <path d="M156 90C136 86 116 92 100 106V160C116 148 136 142 152 146Z" fill="#dfd0b0"/>
        </g>
      `,
    };

    const emblem =
      scenes[cardId] ||
      `
        <g class="svg-spin-slow" style="transform-origin:100px 98px">
          <circle cx="100" cy="98" r="46" fill="none" stroke="${p.gold}" stroke-opacity="0.35" stroke-width="1.3" stroke-dasharray="5 5"/>
          <polygon points="100,56 136,120 64,120" fill="none" stroke="${p.rim}" stroke-opacity="0.4" stroke-width="1.3"/>
        </g>
        <circle cx="100" cy="98" r="18" fill="${p.glow}" fill-opacity="0.32" stroke="${p.gold}" stroke-width="1.5" class="svg-pulse"/>
      `;

    return `
      <svg class="art-svg-fallback" viewBox="0 0 200 300" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <radialGradient id="${u}_bg" cx="50%" cy="34%" r="68%">
            <stop offset="0%" stop-color="${p.mid}"/>
            <stop offset="72%" stop-color="${p.bot}"/>
            <stop offset="100%" stop-color="#05070a"/>
          </radialGradient>
        </defs>
        <rect width="200" height="300" fill="url(#${u}_bg)"/>
        <circle cx="100" cy="96" r="74" fill="${p.glow}" fill-opacity="0.14" class="svg-pulse"/>
        ${emblem}
      </svg>
    `;
  }

  function render(cardId, faction) {
    const u = `a${++artUidSeq}`;
    const key = String(cardId || "").toLowerCase();
    const imgUrl = artManifest[key];

    if (imgUrl) {
      return `
        <div class="full-art-stage">
          <img class="full-art-img art-breathe" src="${imgUrl}" alt="" loading="lazy" decoding="async" />
          ${buildOpticalLayer(key, faction)}
        </div>
      `;
    }

    return `
      <div class="full-art-stage">
        ${buildFallbackSvg(key, faction, u)}
      </div>
    `;
  }

  const SHOWCASE_CARDS = [
    {
      uid: "sc_1",
      card_id: "cult_ritualist",
      name: "Кровавый жрец",
      faction: "cult",
      faction_name: "Культисты",
      faction_color: "#e04646",
      type: "entity",
      cost: 3,
      defense: 0,
      guardian: false,
      effect: { madness: 3, trash: 1 },
      combo: { madness: 2 },
    },
    {
      uid: "sc_2",
      card_id: "cult_preacher",
      name: "Вестник рока",
      faction: "cult",
      faction_name: "Культисты",
      faction_color: "#e04646",
      type: "entity",
      cost: 4,
      defense: 0,
      guardian: false,
      effect: { influence: 2, madness: 3 },
      combo: { draw: 1 },
    },
    {
      uid: "sc_3",
      card_id: "eld_cthulhu",
      name: "Зов Ктулху",
      faction: "elder",
      faction_name: "Древние",
      faction_color: "#a86ef7",
      type: "entity",
      cost: 8,
      defense: 0,
      guardian: false,
      effect: { madness: 8, heal: 5 },
      combo: { opp_discard: 1, draw: 1 },
    },
    {
      uid: "sc_4",
      card_id: "cult_zealot",
      name: "Фанатик культа",
      faction: "cult",
      faction_name: "Культисты",
      faction_color: "#e04646",
      type: "entity",
      cost: 1,
      defense: 0,
      guardian: false,
      effect: { madness: 2 },
      combo: { madness: 2 },
    },
    {
      uid: "sc_5",
      card_id: "inv_detective",
      name: "Детектив Аркхэма",
      faction: "investigator",
      faction_name: "Сыщики",
      faction_color: "#4897f7",
      type: "entity",
      cost: 3,
      defense: 0,
      guardian: false,
      effect: { influence: 2, draw: 1 },
      combo: { madness: 2 },
    },
    {
      uid: "sc_6",
      card_id: "inv_necronomicon",
      name: "Некрономикон",
      faction: "investigator",
      faction_name: "Сыщики",
      faction_color: "#4897f7",
      type: "entity",
      cost: 7,
      defense: 0,
      guardian: false,
      effect: { madness: 4, draw: 2, trash: 1 },
      combo: { madness: 3 },
    },
  ];

  window.CardArt = { render, setManifest, hasRaster, SHOWCASE_CARDS };
})();
