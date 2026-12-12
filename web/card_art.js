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
     Тематические живые VFX-слои поверх Full-Art картинок (2:3, viewBox 200x300)
     ========================= */
  function buildVfxOverlay(cardId, faction, u) {
    // Индивидуальные эффекты под конкретные карты
    if (cardId === "cult_ritualist") {
      return `
        <svg class="art-vfx" viewBox="0 0 200 300" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">
          <defs>
            <radialGradient id="${u}_fire" cx="58%" cy="40%" r="36%">
              <stop offset="0%" stop-color="#ff9a52" stop-opacity="0.58"/>
              <stop offset="45%" stop-color="#ff2e2e" stop-opacity="0.28"/>
              <stop offset="100%" stop-color="#ff2e2e" stop-opacity="0"/>
            </radialGradient>
            <radialGradient id="${u}_eyes" cx="50%" cy="22%" r="16%">
              <stop offset="0%" stop-color="#ff3d3d" stop-opacity="0.55"/>
              <stop offset="100%" stop-color="#ff3d3d" stop-opacity="0"/>
            </radialGradient>
          </defs>
          <!-- Мерцающий отсвет огня из чаши -->
          <ellipse cx="122" cy="118" rx="68" ry="62" fill="url(#${u}_fire)" class="svg-flame" style="transform-origin:122px 136px"/>
          <!-- Пульсация красных глаз в капюшоне -->
          <ellipse cx="101" cy="68" rx="28" ry="16" fill="url(#${u}_eyes)" class="svg-pulse"/>
          <!-- Две волны восходящих раскалённых искр -->
          <g class="svg-embers-fast">
            <circle cx="116" cy="126" r="1.9" fill="#ffe7a8"/>
            <circle cx="132" cy="112" r="1.6" fill="#ff7442"/>
            <circle cx="108" cy="96" r="1.4" fill="#ffd280"/>
            <circle cx="142" cy="90" r="1.8" fill="#ff5442"/>
            <circle cx="124" cy="76" r="1.3" fill="#fff0c4"/>
            <circle cx="96" cy="118" r="1.5" fill="#ff6642"/>
          </g>
          <g class="svg-embers-slow">
            <circle cx="126" cy="134" r="2.1" fill="#ffb86c"/>
            <circle cx="138" cy="102" r="1.5" fill="#ffe09e"/>
            <circle cx="112" cy="84" r="1.7" fill="#ff4747"/>
            <circle cx="150" cy="70" r="1.3" fill="#ffd280"/>
            <circle cx="84" cy="144" r="1.4" fill="#ff704d"/>
          </g>
        </svg>
      `;
    }

    if (cardId === "cult_preacher") {
      return `
        <svg class="art-vfx" viewBox="0 0 200 300" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">
          <defs>
            <radialGradient id="${u}_ec" cx="62%" cy="22%" r="36%">
              <stop offset="0%" stop-color="#ff6b4a" stop-opacity="0.5"/>
              <stop offset="60%" stop-color="#d91e2a" stop-opacity="0.22"/>
              <stop offset="100%" stop-color="#d91e2a" stop-opacity="0"/>
            </radialGradient>
          </defs>
          <!-- Пульсация багрового затмения -->
          <circle cx="124" cy="66" r="64" fill="url(#${u}_ec)" class="svg-pulse"/>
          <!-- Расходящиеся ударные волны колокола рока -->
          <g style="transform-origin: 127px 64px">
            <circle cx="127" cy="64" r="20" fill="none" stroke="#ff7e66" stroke-width="1.8" class="svg-ripple"/>
            <circle cx="127" cy="64" r="20" fill="none" stroke="#ffd280" stroke-width="1.3" class="svg-ripple svg-ripple-delay"/>
          </g>
          <!-- Косой штормовой дождь -->
          <g class="svg-rain" stroke="#ffd6cc" stroke-opacity="0.32" stroke-width="1">
            <line x1="28" y1="10" x2="14" y2="54"/>
            <line x1="76" y1="24" x2="62" y2="68"/>
            <line x1="158" y1="12" x2="144" y2="56"/>
            <line x1="186" y1="74" x2="172" y2="118"/>
            <line x1="48" y1="110" x2="34" y2="154"/>
            <line x1="116" y1="128" x2="102" y2="172"/>
          </g>
          <!-- Пепел и искры -->
          <g class="svg-embers-slow">
            <circle cx="92" cy="96" r="1.6" fill="#ff8f6b"/>
            <circle cx="152" cy="84" r="1.8" fill="#ffd280"/>
            <circle cx="64" cy="126" r="1.4" fill="#ff5442"/>
            <circle cx="136" cy="124" r="1.5" fill="#ff8f6b"/>
          </g>
        </svg>
      `;
    }

    if (cardId === "eld_cthulhu") {
      return `
        <svg class="art-vfx" viewBox="0 0 200 300" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">
          <defs>
            <radialGradient id="${u}_glow" cx="50%" cy="32%" r="44%">
              <stop offset="0%" stop-color="#4be3a2" stop-opacity="0.45"/>
              <stop offset="55%" stop-color="#7c4dff" stop-opacity="0.22"/>
              <stop offset="100%" stop-color="#000000" stop-opacity="0"/>
            </radialGradient>
            <linearGradient id="${u}_mist" x1="0%" y1="50%" x2="100%" y2="50%">
              <stop offset="0%" stop-color="#4be3a2" stop-opacity="0"/>
              <stop offset="50%" stop-color="#7bf5c7" stop-opacity="0.22"/>
              <stop offset="100%" stop-color="#4be3a2" stop-opacity="0"/>
            </linearGradient>
          </defs>
          <!-- Вспышки грозовых молний в небе -->
          <path d="M58 2L46 44L62 46L40 98L72 42L56 40L72 2Z" fill="#b8ffea" class="svg-lightning"/>
          <path d="M144 6L134 42L148 44L130 84L154 40L142 38L154 6Z" fill="#d9b8ff" class="svg-lightning svg-lightning-delay"/>
          <!-- Биолюминесцентная аура -->
          <ellipse cx="100" cy="94" rx="84" ry="74" fill="url(#${u}_glow)" class="svg-pulse"/>
          <!-- Плывущая штормовая дымка над волнами -->
          <ellipse cx="100" cy="176" rx="125" ry="26" fill="url(#${u}_mist)" class="svg-mist"/>
          <!-- Штормовой ливень -->
          <g class="svg-rain" stroke="#9ef7dd" stroke-opacity="0.28" stroke-width="1">
            <line x1="26" y1="18" x2="14" y2="58"/>
            <line x1="88" y1="8" x2="76" y2="48"/>
            <line x1="168" y1="22" x2="156" y2="62"/>
            <line x1="126" y1="86" x2="114" y2="126"/>
            <line x1="44" y1="112" x2="32" y2="152"/>
          </g>
        </svg>
      `;
    }

    // Универсальные фракционные VFX для всех будущих загруженных артов
    if (faction === "cult") {
      return `
        <svg class="art-vfx" viewBox="0 0 200 300" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">
          <g class="svg-embers-fast">
            <circle cx="52" cy="150" r="1.7" fill="#ff7442"/>
            <circle cx="114" cy="130" r="2" fill="#ffd280"/>
            <circle cx="154" cy="144" r="1.5" fill="#ff4d4d"/>
            <circle cx="84" cy="96" r="1.4" fill="#ffe7a8"/>
          </g>
        </svg>
      `;
    }

    if (faction === "investigator") {
      return `
        <svg class="art-vfx" viewBox="0 0 200 300" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">
          <g class="svg-rain" stroke="#a6d4ff" stroke-opacity="0.3" stroke-width="1">
            <line x1="34" y1="16" x2="22" y2="56"/>
            <line x1="96" y1="10" x2="84" y2="50"/>
            <line x1="164" y1="24" x2="152" y2="64"/>
            <line x1="64" y1="104" x2="52" y2="144"/>
            <line x1="142" y1="92" x2="130" y2="132"/>
          </g>
        </svg>
      `;
    }

    if (faction === "elder") {
      return `
        <svg class="art-vfx" viewBox="0 0 200 300" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">
          <g class="svg-embers-slow">
            <circle cx="64" cy="140" r="1.8" fill="#4be3a2"/>
            <circle cx="132" cy="122" r="2.1" fill="#c792ff"/>
            <circle cx="96" cy="92" r="1.5" fill="#7bf5c7"/>
            <circle cx="152" cy="148" r="1.6" fill="#a86ef7"/>
          </g>
        </svg>
      `;
    }

    return `
      <svg class="art-vfx" viewBox="0 0 200 300" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">
        <g class="svg-embers-slow">
          <circle cx="72" cy="134" r="1.4" fill="#f0cc84"/>
          <circle cx="136" cy="116" r="1.6" fill="#ffe7a8"/>
          <circle cx="104" cy="92" r="1.2" fill="#f0cc84"/>
        </g>
      </svg>
    `;
  }

  /* =========================
     Векторный фоллбэк (2:3, viewBox 200x300) для карт, пока не загружен растровый арт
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
        <g class="svg-eye-look">
          <path d="M100 76C107 92 107 124 100 140C93 124 93 92 100 76Z" fill="#050208" stroke="#ffe5a3" stroke-width="1.2"/>
          <circle cx="91" cy="96" r="3.5" fill="#fff" fill-opacity="0.7"/>
        </g>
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
      cult_ritualist: `
        <circle cx="100" cy="96" r="54" fill="none" stroke="#ff5e5e" stroke-opacity="0.35" stroke-width="1.2" stroke-dasharray="6 5" class="svg-spin-slow" style="transform-origin:100px 96px"/>
        <path d="M40 220L58 132L100 112L142 132L160 220Z" fill="#23070b" stroke="#a82835" stroke-width="1.4"/>
        <path d="M100 32C80 42 70 62 68 88C78 98 122 98 132 88C130 62 120 42 100 32Z" fill="#2b080e" stroke="${p.rim}" stroke-width="1.4"/>
        <circle cx="91" cy="74" r="3" fill="#ff4747" class="svg-pulse"/><circle cx="109" cy="74" r="3" fill="#ff4747" class="svg-pulse"/>
        <path d="M82 144H118L111 160H89Z" fill="#160a0c" stroke="${p.gold}" stroke-width="1.5"/>
        <path d="M100 106C88 122 86 134 92 144H108C114 134 112 122 100 106Z" fill="#ff4d4d" class="svg-flame" style="transform-origin:100px 144px"/>
      `,
      cult_preacher: `
        <circle cx="132" cy="74" r="36" fill="#080203" stroke="#ff5c5c" stroke-width="2" class="svg-pulse"/>
        <circle cx="132" cy="74" r="20" fill="none" stroke="#ff7a6b" stroke-width="1.4" class="svg-ripple" style="transform-origin:132px 74px"/>
        <path d="M70 166L80 110L104 102L114 166Z" fill="#170508" stroke="#d94e58" stroke-width="1.3"/>
        <path d="M122 184L138 56" stroke="${p.gold}" stroke-width="2.4"/>
        <path d="M138 54L126 68L136 80L148 68Z" fill="#2b0c11" stroke="${p.gold}" stroke-width="1.4"/>
      `,
      eld_cthulhu: `
        <path d="M100 102L22 48C10 74 10 106 24 134C44 122 64 120 82 128Z" fill="#101c26" stroke="#4be3a2" stroke-opacity="0.45"/>
        <path d="M100 102L178 48C190 74 190 106 176 134C156 122 136 120 118 128Z" fill="#101c26" stroke="#4be3a2" stroke-opacity="0.45"/>
        <path d="M100 44C78 44 66 60 66 84C66 102 76 114 88 120H112C124 114 134 102 134 84C134 60 122 44 100 44Z" fill="#122b36" stroke="#5bf0b3" stroke-width="1.6"/>
        <g class="svg-pulse"><ellipse cx="86" cy="84" rx="6" ry="2.6" fill="#ff5454"/><ellipse cx="114" cy="84" rx="6" ry="2.6" fill="#ff5454"/></g>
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
        <g class="svg-embers-slow">
          <circle cx="62" cy="146" r="1.6" fill="${p.gold}"/>
          <circle cx="138" cy="128" r="1.5" fill="${p.rim}"/>
          <circle cx="102" cy="88" r="1.3" fill="${p.gold}"/>
        </g>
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
          ${buildVfxOverlay(key, faction, u)}
        </div>
      `;
    }

    return `
      <div class="full-art-stage">
        ${buildFallbackSvg(key, faction, u)}
      </div>
    `;
  }

  // Первыми в галерее идут 3 карты с новыми вертикальными Full-Art иллюстрациями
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
