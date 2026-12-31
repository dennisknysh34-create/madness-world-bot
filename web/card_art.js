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

  /* Чистые оптические световые слои поверх растровых артов (без плоских векторных фигур) */
  function buildOpticalLayer(cardId, faction) {
    const customMap = {
      cult_ritualist: `<div class="opt-fx opt-firelight"></div>`,
      cult_preacher: `<div class="opt-fx opt-eclipse"></div>`,
      cult_altar: `<div class="opt-fx opt-altar-fire"></div>`,
      cult_shoggoth: `<div class="opt-fx opt-shoggoth"></div>`,
      cult_ghast: `<div class="opt-fx opt-altar-fire"></div>`,
      cult_hunting_horror: `<div class="opt-fx opt-altar-fire"></div>`,
      cult_migo: `<div class="opt-fx opt-shoggoth"></div>`,
      cult_whateley_farm: `<div class="opt-fx opt-altar-fire"></div>`,
      cult_keziah_mason: `<div class="opt-fx opt-firelight"></div>`,
      cult_wilbur_whateley: `<div class="opt-fx opt-eclipse"></div>`,
      inv_necronomicon: `<div class="opt-fx opt-necro"></div>`,
      inv_exorcist: `<div class="opt-fx opt-exorcist"></div>`,
      inv_brain_cylinder: `<div class="opt-fx opt-necro"></div>`,
      inv_pnakotic: `<div class="opt-fx opt-necro"></div>`,
      inv_med_student: `<div class="opt-fx opt-exorcist"></div>`,
      inv_university: `<div class="opt-fx opt-university"></div>`,
      inv_arkham_city: `<div class="opt-fx opt-university"></div>`,
      inv_book_of_eibon: `<div class="opt-fx opt-necro"></div>`,
      inv_dean_halsey: `<div class="opt-fx opt-exorcist"></div>`,
      eld_rlyeh_gate: `<div class="opt-fx opt-rlyeh-portal"></div>`,
      eld_yithian: `<div class="opt-fx opt-rlyeh-portal"></div>`,
      eld_yellow_king: `<div class="opt-fx opt-yellow-king"></div>`,
      eld_nyarlathotep: `<div class="opt-fx opt-nyarla"></div>`,
      eld_totem: `<div class="opt-fx opt-totem"></div>`,
      eld_occultist: `<div class="opt-fx opt-totem"></div>`,
      eld_ruins: `<div class="opt-fx opt-totem"></div>`,
      eld_kingsport: `<div class="opt-fx opt-kingsport"></div>`,
      eld_dagon: `<div class="opt-fx opt-dagon"></div>`,
      eld_yellow_sign: `<div class="opt-fx opt-yellow-king"></div>`,
      eld_mist_house: `<div class="opt-fx opt-kingsport"></div>`,
      eld_younger_whateley: `<div class="opt-fx opt-rlyeh-portal"></div>`,
      eld_cthulhu: `
        <div class="opt-fx opt-storm-left"></div>
        <div class="opt-fx opt-storm-right"></div>
        <div class="opt-fx opt-cthulhu-glow"></div>
      `,
      cmp_iron_bars: `<div class="opt-fx opt-cmp-lantern"></div>`,
      cmp_iron_bars_nm: `<div class="opt-fx opt-cmp-lantern"></div>`,
      cmp_ether_dose: `<div class="opt-fx opt-cmp-ether"></div>`,
      cmp_manuscript_pyre: `
        <div class="opt-fx opt-cmp-pyre"></div>
        <div class="opt-fx opt-cmp-pyre-core"></div>
      `,
      cmp_manuscript_pyre_nm: `
        <div class="opt-fx opt-cmp-pyre"></div>
        <div class="opt-fx opt-cmp-pyre-core"></div>
      `,
      cmp_charred_page: `<div class="opt-fx opt-cmp-embers"></div>`,
      cmp_floorboard_whisper: `<div class="opt-fx opt-cmp-whisper"></div>`,
      cmp_floorboard_whisper_nm: `<div class="opt-fx opt-cmp-whisper"></div>`,
      cmp_blood_chalice: `<div class="opt-fx opt-cmp-crimson"></div>`,
      cmp_catacomb_oath: `<div class="opt-fx opt-cmp-crimson"></div>`,
      cmp_blackwood_notes: `<div class="opt-fx opt-cmp-lamp"></div>`,
      cmp_eclipse_seal: `
        <div class="opt-fx opt-cmp-eclipse-ring"></div>
        <div class="opt-fx opt-cmp-eclipse-halo"></div>
      `,
      cmp_faceless_gaze: `
        <div class="opt-fx opt-cmp-faceless-eclipse"></div>
        <div class="opt-fx opt-cmp-faceless-eyes"></div>
      `,
    };

    if (customMap[cardId]) return customMap[cardId];
    if (faction === "cult") return `<div class="opt-fx opt-aura-cult"></div>`;
    if (faction === "investigator") return `<div class="opt-fx opt-aura-inv"></div>`;
    if (faction === "elder") return `<div class="opt-fx opt-aura-elder"></div>`;
    return `<div class="opt-fx opt-aura-neutral"></div>`;
  }

  const PALETTES = {
    cult: { mid: "#4a0f18", bot: "#090305", glow: "#ff3b3b", rim: "#ff998a", gold: "#f0be6e" },
    investigator: { mid: "#133159", bot: "#050a14", glow: "#4da3ff", rim: "#9fd0ff", gold: "#f2c879" },
    elder: { mid: "#2d1454", bot: "#06040d", glow: "#a86ef7", rim: "#4be3a2", gold: "#d9b4ff" },
    starter: { mid: "#212b36", bot: "#070a0e", glow: "#d6ae63", rim: "#c5d4e3", gold: "#f0cc84" },
  };

  function buildFallbackSvg(faction, u) {
    const p = PALETTES[faction] || PALETTES.starter;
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
        <g class="svg-spin-slow" style="transform-origin:100px 98px">
          <circle cx="100" cy="98" r="46" fill="none" stroke="${p.gold}" stroke-opacity="0.35" stroke-width="1.3" stroke-dasharray="5 5"/>
          <polygon points="100,56 136,120 64,120" fill="none" stroke="${p.rim}" stroke-opacity="0.4" stroke-width="1.3"/>
        </g>
        <circle cx="100" cy="98" r="18" fill="${p.glow}" fill-opacity="0.32" stroke="${p.gold}" stroke-width="1.5" class="svg-pulse"/>
      </svg>
    `;
  }

  function render(cardId, faction, opts = {}) {
    const u = `a${++artUidSeq}`;
    const key = String(cardId || "").toLowerCase();
    const imgUrl = artManifest[key];

    if (imgUrl) {
      const lazyAttr = opts && opts.lazy ? ` loading="lazy"` : "";
      return `
        <div class="full-art-stage">
          <img class="full-art-img art-breathe" src="${imgUrl}" alt="" decoding="async"${lazyAttr} />
          ${buildOpticalLayer(key, faction)}
        </div>
      `;
    }

    return `
      <div class="full-art-stage">
        ${buildFallbackSvg(faction, u)}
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
      effect: {},
      choices: [{ influence: 3 }, { madness: 5 }],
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
      effect: { madness: 9, heal: 6, draw: 1 },
      combo: { madness: 3, opp_discard: 1 },
    },
  ];

  window.CardArt = { render, setManifest, hasRaster, SHOWCASE_CARDS };
})();
