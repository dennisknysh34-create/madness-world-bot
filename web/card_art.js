(() => {
  let artUidSeq = 0;

  const PALETTES = {
    cult: {
      skyTop: "#1a060a",
      skyMid: "#470e17",
      skyBot: "#0c0406",
      glow: "#ff3b3b",
      rim: "#ff8c7a",
      gold: "#f0be6e",
      smoke: "#6e1824",
    },
    investigator: {
      skyTop: "#06101f",
      skyMid: "#133159",
      skyBot: "#050a14",
      glow: "#4da3ff",
      rim: "#9fd0ff",
      gold: "#f2c879",
      smoke: "#1e4b82",
    },
    elder: {
      skyTop: "#0e061c",
      skyMid: "#2d1454",
      skyBot: "#06040d",
      glow: "#a86ef7",
      rim: "#4be3a2",
      gold: "#d9b4ff",
      smoke: "#45207a",
    },
    starter: {
      skyTop: "#0c1117",
      skyMid: "#212b36",
      skyBot: "#070a0e",
      glow: "#d6ae63",
      rim: "#c5d4e3",
      gold: "#f0cc84",
      smoke: "#334150",
    },
  };

  /* Детализированные многослойные анимированные сцены (240x160) */
  const DETAILED_ART = {
    // 1. Кровавый жрец: капюшон, ритуальная чаша, пульсирующее пламя крови, вращающаяся печать, искры
    cult_ritualist(u, p) {
      return `
        <defs>
          <radialGradient id="${u}_halo" cx="50%" cy="46%" r="54%">
            <stop offset="0%" stop-color="#ff3b3b" stop-opacity="0.72"/>
            <stop offset="45%" stop-color="#8a101b" stop-opacity="0.35"/>
            <stop offset="100%" stop-color="#0b0305" stop-opacity="0"/>
          </radialGradient>
          <linearGradient id="${u}_robe" x1="50%" y1="15%" x2="50%" y2="100%">
            <stop offset="0%" stop-color="#380c12"/>
            <stop offset="55%" stop-color="#170508"/>
            <stop offset="100%" stop-color="#080203"/>
          </linearGradient>
          <linearGradient id="${u}_blood" x1="50%" y1="0%" x2="50%" y2="100%">
            <stop offset="0%" stop-color="#fff0c2"/>
            <stop offset="35%" stop-color="#ff4d4d"/>
            <stop offset="100%" stop-color="#9c0c19"/>
          </linearGradient>
        </defs>

        <!-- Мрачный зал и кровавое свечение -->
        <rect width="240" height="160" fill="${p.skyBot}"/>
        <ellipse cx="120" cy="72" rx="115" ry="75" fill="url(#${u}_halo)" class="svg-pulse"/>

        <!-- Вращающийся оккультный круг за спиной жреца -->
        <g class="svg-spin-slow" style="transform-origin: 120px 68px">
          <circle cx="120" cy="68" r="52" fill="none" stroke="#ff5e5e" stroke-opacity="0.32" stroke-width="1.2" stroke-dasharray="6 5"/>
          <circle cx="120" cy="68" r="44" fill="none" stroke="#f0be6e" stroke-opacity="0.28" stroke-width="1"/>
          <polygon points="120,22 158,90 82,90" fill="none" stroke="#ff4d4d" stroke-opacity="0.32" stroke-width="1.1"/>
          <polygon points="120,114 158,46 82,46" fill="none" stroke="#f0be6e" stroke-opacity="0.22" stroke-width="1"/>
        </g>

        <!-- Каменные колонны на фоне -->
        <path d="M16 160V24L34 18V160ZM206 160V18L224 24V160Z" fill="#0d0406" stroke="#47131b" stroke-width="1"/>

        <!-- Силуэт Кровавого жреца: широкие плечи и рваный плащ -->
        <path d="M44 160L62 96C68 78 86 68 102 64L120 72L138 64C154 68 172 78 178 96L196 160Z" fill="url(#${u}_robe)" stroke="#a82835" stroke-width="1.3"/>
        <!-- Складки мантии и золотой орарь -->
        <path d="M98 76L88 160M142 76L152 160" stroke="#f0be6e" stroke-opacity="0.45" stroke-width="2"/>
        <path d="M74 102L62 160M166 102L178 160" stroke="#060102" stroke-width="3"/>
        <path d="M104 72L120 88L136 72" fill="none" stroke="#f0be6e" stroke-width="1.8"/>

        <!-- Глубокий остроконечный капюшон -->
        <path d="M120 14C102 22 90 40 88 64C98 74 110 78 120 78C130 78 142 74 152 64C150 40 138 22 120 14Z" fill="#23070b" stroke="#ff7d73" stroke-opacity="0.65" stroke-width="1.4"/>
        <!-- Тьма внутри капюшона -->
        <path d="M120 26C108 32 100 46 100 62C107 69 114 72 120 72C126 72 133 69 140 62C140 46 132 32 120 26Z" fill="#050102"/>
        <!-- Светящиеся глаза в тени капюшона -->
        <g class="svg-pulse">
          <ellipse cx="111" cy="51" rx="4.2" ry="1.8" fill="#ff4747"/>
          <ellipse cx="129" cy="51" rx="4.2" ry="1.8" fill="#ff4747"/>
          <circle cx="111" cy="51" r="1.2" fill="#fff2cc"/>
          <circle cx="129" cy="51" r="1.2" fill="#fff2cc"/>
        </g>

        <!-- Руки жреца, держащие ритуальную чашу -->
        <path d="M76 112L101 118L104 128L72 126Z" fill="#1c0609" stroke="#992832" stroke-width="1.1"/>
        <path d="M164 112L139 118L136 128L168 126Z" fill="#1c0609" stroke="#992832" stroke-width="1.1"/>

        <!-- Обсидиановая чаша с золотой отделкой -->
        <path d="M100 112H140L132 128H108L100 112Z" fill="#160a0c" stroke="#f0be6e" stroke-width="1.5"/>
        <path d="M116 128H124L126 144H114L116 128Z" fill="#211013" stroke="#f0be6e" stroke-width="1.2"/>
        <ellipse cx="120" cy="145" rx="14" ry="3.5" fill="#2b1417" stroke="#f0be6e" stroke-width="1.2"/>

        <!-- Живое кровавое пламя над чашей -->
        <g class="svg-flame" style="transform-origin: 120px 112px">
          <path d="M120 74C108 88 105 100 111 111H129C135 100 132 88 120 74Z" fill="url(#${u}_blood)"/>
          <path d="M120 86C114 95 113 103 116 111H124C127 103 126 95 120 86Z" fill="#fff3cc" fill-opacity="0.88"/>
        </g>

        <!-- Поднимающиеся искры -->
        <g class="svg-embers">
          <circle cx="96" cy="106" r="1.8" fill="#ffb86c"/>
          <circle cx="144" cy="98" r="1.5" fill="#ff5e5e"/>
          <circle cx="112" cy="84" r="1.3" fill="#ffe6a3"/>
          <circle cx="132" cy="80" r="1.7" fill="#ff6b6b"/>
          <circle cx="82" cy="126" r="1.4" fill="#ff8f6b"/>
          <circle cx="158" cy="122" r="1.6" fill="#ffd28a"/>
        </g>
      `;
    },

    // 2. Вестник рока: мрачный глашатай на готическом шпиле под кровавым затмением, развевающийся плащ, звуковые волны рока
    cult_preacher(u, p) {
      return `
        <defs>
          <linearGradient id="${u}_sky" x1="50%" y1="0%" x2="50%" y2="100%">
            <stop offset="0%" stop-color="#19050a"/>
            <stop offset="55%" stop-color="#4d111a"/>
            <stop offset="100%" stop-color="#120407"/>
          </linearGradient>
          <radialGradient id="${u}_eclipse" cx="50%" cy="50%" r="50%">
            <stop offset="68%" stop-color="#090204"/>
            <stop offset="78%" stop-color="#ff3838"/>
            <stop offset="90%" stop-color="#ff9966" stop-opacity="0.45"/>
            <stop offset="100%" stop-color="#ff3838" stop-opacity="0"/>
          </radialGradient>
        </defs>

        <rect width="240" height="160" fill="url(#${u}_sky)"/>

        <!-- Кровавое затмение в небе -->
        <circle cx="156" cy="52" r="44" fill="url(#${u}_eclipse)" class="svg-pulse"/>
        <circle cx="156" cy="52" r="28" fill="#080203" stroke="#ff5c5c" stroke-width="1.3"/>

        <!-- Расходящиеся волны рока от посоха-колокола -->
        <g style="transform-origin: 154px 54px">
          <circle cx="154" cy="54" r="18" fill="none" stroke="#ff7a6b" stroke-width="1.5" class="svg-ripple"/>
          <circle cx="154" cy="54" r="18" fill="none" stroke="#f0be6e" stroke-width="1.2" class="svg-ripple svg-ripple-delay"/>
        </g>

        <!-- Мрачные облака и далёкие шпили -->
        <path d="M0 132L24 106L42 132L66 94L84 138L188 128L212 96L240 130V160H0Z" fill="#140508"/>

        <!-- Развевающийся рваный плащ Вестника -->
        <path class="svg-sway" style="transform-origin: 96px 76px" d="M98 72C72 74 44 82 22 72C34 90 50 96 68 96C50 104 34 114 18 112C44 124 72 122 96 112Z" fill="#5c121d" stroke="#ff7d73" stroke-opacity="0.45" stroke-width="1.1"/>

        <!-- Треугольный каменный утёс/башня -->
        <path d="M58 160L84 118H126L146 160Z" fill="#0d0406" stroke="#591c24" stroke-width="1.2"/>
        <path d="M90 124L104 160M116 124L108 160" stroke="#2e0d12" stroke-width="1.2"/>

        <!-- Фигура Вестника рока -->
        <path d="M84 124L92 78C95 68 103 64 110 64C117 64 123 70 124 80L128 124Z" fill="#170508" stroke="#d94e58" stroke-width="1.2"/>
        <!-- Голова в короне-капюшоне -->
        <path d="M107 40L97 58L108 66L119 58L107 40Z" fill="#120406" stroke="#f0be6e" stroke-width="1.3"/>
        <circle cx="111" cy="54" r="1.8" fill="#ff5252" class="svg-pulse"/>

        <!-- Вытянутая рука с посохом и оккультным колоколом -->
        <path d="M116 74L148 56L150 61L119 82Z" fill="#1f070b" stroke="#d94e58" stroke-width="1"/>
        <path d="M138 148L158 34" stroke="#d6ae63" stroke-width="2.4" stroke-linecap="round"/>
        <!-- Навершие-колокол / рог на посохе -->
        <path d="M158 32L144 46L154 58L168 48Z" fill="#2b0c11" stroke="#f0be6e" stroke-width="1.5"/>
        <circle cx="155" cy="48" r="4" fill="#ff4d4d" class="svg-pulse"/>

        <!-- Летающие силуэты воронов и пепел -->
        <g class="svg-float">
          <path d="M40 34Q46 28 52 34Q58 28 64 34" fill="none" stroke="#140407" stroke-width="2.2"/>
          <path d="M68 22Q72 18 76 22Q80 18 84 22" fill="none" stroke="#1f060b" stroke-width="1.8"/>
          <path d="M196 30Q201 25 206 30Q211 25 216 30" fill="none" stroke="#140407" stroke-width="2"/>
        </g>
        <g class="svg-embers">
          <circle cx="136" cy="96" r="1.6" fill="#ff8f6b"/>
          <circle cx="174" cy="84" r="1.4" fill="#ffd28a"/>
          <circle cx="66" cy="108" r="1.5" fill="#ff5e5e"/>
        </g>
      `;
    },

    // 3. Фанатик культа: ритуальная железная маска и зазубренный кинжал с багровым росчерком
    cult_zealot(u, p) {
      return `
        <defs>
          <radialGradient id="${u}_bg" cx="55%" cy="40%" r="65%">
            <stop offset="0%" stop-color="#57111a"/>
            <stop offset="100%" stop-color="#0b0305"/>
          </radialGradient>
          <linearGradient id="${u}_blade" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#fff4e0"/>
            <stop offset="50%" stop-color="#c4ced9"/>
            <stop offset="100%" stop-color="#5d6978"/>
          </linearGradient>
        </defs>
        <rect width="240" height="160" fill="url(#${u}_bg)"/>

        <!-- Багровый росчерк клинка на фоне -->
        <path d="M26 138C74 78 134 38 214 20C156 54 104 94 58 148Z" fill="#ff3636" fill-opacity="0.24" class="svg-pulse"/>

        <!-- Капюшон и плечи фанатика -->
        <path d="M36 160L54 92L108 76L154 94L168 160Z" fill="#170508" stroke="#9e2632" stroke-width="1.3"/>
        <path d="M104 20C82 28 70 50 70 80L104 94L138 80C138 50 126 28 104 20Z" fill="#24080d" stroke="#ff7a70" stroke-opacity="0.6" stroke-width="1.4"/>

        <!-- Железная оккультная маска -->
        <path d="M104 34L84 48L88 82L104 94L120 82L124 48Z" fill="#2a2d34" stroke="#f0be6e" stroke-width="1.5"/>
        <path d="M104 34V94M84 56H124" stroke="#111318" stroke-width="1.4"/>
        <!-- Прорези глаз -->
        <g class="svg-pulse">
          <path d="M90 54L100 57L92 61Z" fill="#ff3d3d"/>
          <path d="M118 54L108 57L116 61Z" fill="#ff3d3d"/>
        </g>

        <!-- Зазубренный ритуальный кинжал на переднем плане -->
        <g class="svg-sway" style="transform-origin: 162px 116px">
          <path d="M198 22L178 68L186 72L166 106L156 100L170 64L162 60L198 22Z" fill="url(#${u}_blade)" stroke="#ff6666" stroke-width="1.2"/>
          <path d="M150 96L176 110L172 116L146 102Z" fill="#f0be6e"/>
          <path d="M158 108L146 134L154 138L166 112Z" fill="#3a1217" stroke="#f0be6e" stroke-width="1.2"/>
        </g>

        <g class="svg-embers">
          <circle cx="176" cy="54" r="1.8" fill="#ff5959"/>
          <circle cx="194" cy="78" r="1.5" fill="#ffd28a"/>
          <circle cx="64" cy="48" r="1.4" fill="#ff6b6b"/>
        </g>
      `;
    },

    // 4. Последователь: фигура в плаще с качающимся латунным фонарём и тёплым светом
    starter_follower(u, p) {
      return `
        <defs>
          <radialGradient id="${u}_lamp" cx="67%" cy="56%" r="52%">
            <stop offset="0%" stop-color="#ffe7a8" stop-opacity="0.88"/>
            <stop offset="30%" stop-color="#d69e47" stop-opacity="0.4"/>
            <stop offset="100%" stop-color="#080c10" stop-opacity="0"/>
          </radialGradient>
        </defs>
        <rect width="240" height="160" fill="#090e13"/>
        <ellipse cx="160" cy="88" rx="115" ry="80" fill="url(#${u}_lamp)" class="svg-pulse"/>

        <!-- Силуэты крыш и туманного переулка -->
        <path d="M0 160V84L38 66V160ZM194 160V56L240 76V160Z" fill="#0e141b"/>

        <!-- Фигура последователя в капюшоне -->
        <path d="M46 160L62 94C68 78 82 70 96 68L116 74L130 98L138 160Z" fill="#131a22" stroke="#859bb0" stroke-opacity="0.45" stroke-width="1.3"/>
        <path d="M96 28C80 34 72 50 74 72C84 78 106 78 114 70C114 48 108 32 96 28Z" fill="#1a232d" stroke="#d6ae63" stroke-opacity="0.6" stroke-width="1.4"/>
        <path d="M98 38C88 42 84 54 86 68C94 72 104 70 108 64C108 50 105 40 98 38Z" fill="#070a0d"/>

        <!-- Вытянутая рука держит фонарь -->
        <path d="M114 82L158 68L160 74L118 92Z" fill="#18212b" stroke="#a6b9cc" stroke-opacity="0.4" stroke-width="1"/>

        <!-- Качающийся латунный фонарь -->
        <g class="svg-sway" style="transform-origin: 160px 72px">
          <path d="M160 72V82" stroke="#d6ae63" stroke-width="2"/>
          <path d="M148 82H172L168 88H152Z" fill="#3a2f1e" stroke="#f0cc84" stroke-width="1.2"/>
          <path d="M150 88H170L166 116H154Z" fill="#ffd97d" fill-opacity="0.28" stroke="#f0cc84" stroke-width="1.4"/>
          <path d="M160 92C155 98 155 106 160 112C165 106 165 98 160 92Z" fill="#fff3c4" class="svg-flame" style="transform-origin: 160px 110px"/>
          <path d="M150 116H170L166 122H154Z" fill="#3a2f1e" stroke="#f0cc84" stroke-width="1.2"/>
        </g>

        <g class="svg-embers">
          <circle cx="144" cy="64" r="1.3" fill="#ffe7a8"/>
          <circle cx="178" cy="76" r="1.5" fill="#f0cc84"/>
          <circle cx="154" cy="48" r="1.2" fill="#ffe7a8"/>
        </g>
      `;
    },

    // 5. Шёпот бездны: разлом реальности с живым бездонным оком и шевелящимися теневыми щупальцами
    starter_whisper(u, p) {
      return `
        <defs>
          <radialGradient id="${u}_iris" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stop-color="#ffd580"/>
            <stop offset="45%" stop-color="#c4475a"/>
            <stop offset="85%" stop-color="#401233"/>
            <stop offset="100%" stop-color="#0b0510"/>
          </radialGradient>
        </defs>
        <rect width="240" height="160" fill="#07080d"/>

        <!-- Теневые щупальца по краям -->
        <g class="svg-sway" style="transform-origin: 120px 80px" opacity="0.72">
          <path d="M-8 14C34 22 46 44 64 56M-6 146C32 132 48 112 68 100M248 18C204 28 192 48 174 58M246 144C206 132 188 110 170 98" fill="none" stroke="#533b6e" stroke-width="4.5" stroke-linecap="round"/>
          <path d="M120 -6C116 14 126 26 120 38M120 166C124 146 114 132 120 122" fill="none" stroke="#3c2b52" stroke-width="3.5"/>
        </g>

        <!-- Внешний разлом ока -->
        <path d="M24 80C56 38 88 26 120 26C152 26 184 38 216 80C184 122 152 134 120 134C88 134 56 122 24 80Z" fill="#0f0a17" stroke="#c8d6e5" stroke-opacity="0.7" stroke-width="2"/>
        <path d="M36 80C64 46 92 36 120 36C148 36 176 46 204 80C176 114 148 124 120 124C92 124 64 114 36 80Z" fill="#180d24"/>

        <!-- Радужка и живой вертикальный зрачок -->
        <circle cx="120" cy="80" r="36" fill="url(#${u}_iris)" class="svg-pulse"/>
        <circle cx="120" cy="80" r="36" fill="none" stroke="#f0cc84" stroke-opacity="0.45" stroke-width="1.2" stroke-dasharray="3 4"/>
        <g class="svg-eye-look">
          <path d="M120 50C127 64 127 96 120 110C113 96 113 64 120 50Z" fill="#050208" stroke="#ffe5a3" stroke-width="1.1"/>
          <circle cx="110" cy="68" r="4" fill="#ffffff" fill-opacity="0.72"/>
          <circle cx="130" cy="90" r="2" fill="#ffd580" fill-opacity="0.5"/>
        </g>
      `;
    },

    // 6. Детектив Аркхэма: нуарный силуэт в плаще под газовым фонарём, падающий дождь
    inv_detective(u, p) {
      return `
        <defs>
          <linearGradient id="${u}_sky" x1="50%" y1="0%" x2="50%" y2="100%">
            <stop offset="0%" stop-color="#071122"/>
            <stop offset="60%" stop-color="#14325c"/>
            <stop offset="100%" stop-color="#060c17"/>
          </linearGradient>
          <linearGradient id="${u}_cone" x1="50%" y1="0%" x2="50%" y2="100%">
            <stop offset="0%" stop-color="#ffe7a8" stop-opacity="0.55"/>
            <stop offset="65%" stop-color="#6bb4ff" stop-opacity="0.16"/>
            <stop offset="100%" stop-color="#6bb4ff" stop-opacity="0"/>
          </linearGradient>
        </defs>
        <rect width="240" height="160" fill="url(#${u}_sky)"/>

        <!-- Конус света от уличного фонаря -->
        <polygon points="184,36 120,160 240,160" fill="url(#${u}_cone)" class="svg-pulse"/>

        <!-- Фонарный столб Аркхэма -->
        <path d="M188 160V34H176" fill="none" stroke="#0d1726" stroke-width="4.5"/>
        <path d="M174 34H188L185 48H177Z" fill="#fff0bd" stroke="#f2c879" stroke-width="1.2"/>

        <!-- Силуэт детектива в шляпе и плаще с поднятым воротником -->
        <path d="M36 160L52 94L76 82L108 82L134 98L142 160Z" fill="#091321" stroke="#6bb4ff" stroke-opacity="0.55" stroke-width="1.4"/>
        <!-- Воротник тренча -->
        <path d="M74 82L84 68L104 68L114 82L94 98Z" fill="#10223b" stroke="#9fd0ff" stroke-width="1.2"/>
        <!-- Лицо в тени -->
        <path d="M84 54H106L104 72L94 78L84 72Z" fill="#060b14"/>
        <!-- Шляпа-федора -->
        <path d="M62 54H126L114 48L108 32L94 36L82 32L76 48Z" fill="#112138" stroke="#9fd0ff" stroke-width="1.3"/>
        <path d="M76 48H114" stroke="#f2c879" stroke-width="2"/>

        <!-- Поднятая лупа с бликом -->
        <circle cx="144" cy="96" r="18" fill="rgba(120, 195, 255, 0.22)" stroke="#f2c879" stroke-width="2.5"/>
        <path d="M156 109L172 126" stroke="#f2c879" stroke-width="4" stroke-linecap="round"/>
        <path d="M136 88C140 84 147 84 151 87" fill="none" stroke="#ffffff" stroke-opacity="0.7" stroke-width="1.8" stroke-linecap="round"/>

        <!-- Косой анимированный дождь -->
        <g class="svg-rain" stroke="#a6d4ff" stroke-opacity="0.38" stroke-width="1.1">
          <line x1="28" y1="10" x2="18" y2="38"/>
          <line x1="68" y1="18" x2="58" y2="46"/>
          <line x1="128" y1="6" x2="118" y2="34"/>
          <line x1="162" y1="26" x2="152" y2="54"/>
          <line x1="214" y1="14" x2="204" y2="42"/>
          <line x1="42" y1="74" x2="32" y2="102"/>
          <line x1="202" y1="78" x2="192" y2="106"/>
          <line x1="138" y1="54" x2="128" y2="82"/>
        </g>
      `;
    },

    // 7. Некрономикон: парящий раскрытый фолиант, вращающаяся печать знаний, восходящие руны
    inv_necronomicon(u, p) {
      return `
        <defs>
          <radialGradient id="${u}_aura" cx="50%" cy="46%" r="55%">
            <stop offset="0%" stop-color="#4be3a2" stop-opacity="0.48"/>
            <stop offset="45%" stop-color="#4897f7" stop-opacity="0.28"/>
            <stop offset="100%" stop-color="#050b16" stop-opacity="0"/>
          </radialGradient>
        </defs>
        <rect width="240" height="160" fill="#060c18"/>
        <ellipse cx="120" cy="76" rx="112" ry="74" fill="url(#${u}_aura)" class="svg-pulse"/>

        <!-- Вращающаяся алхимическая печать -->
        <g class="svg-spin-slow" style="transform-origin: 120px 66px">
          <circle cx="120" cy="66" r="54" fill="none" stroke="#68c5ff" stroke-opacity="0.36" stroke-width="1.2" stroke-dasharray="5 4"/>
          <circle cx="120" cy="66" r="42" fill="none" stroke="#4be3a2" stroke-opacity="0.4" stroke-width="1"/>
          <polygon points="120,18 162,90 78,90" fill="none" stroke="#f2c879" stroke-opacity="0.38" stroke-width="1.2"/>
          <polygon points="120,114 162,42 78,42" fill="none" stroke="#68c5ff" stroke-opacity="0.32" stroke-width="1.1"/>
        </g>

        <!-- Левитирующий раскрытый гримуар -->
        <g class="svg-float">
          <!-- Кожаная обложка с латунными углами -->
          <path d="M52 72L120 88L188 72L178 134L120 146L62 134Z" fill="#21161d" stroke="#f2c879" stroke-width="1.8"/>
          <!-- Левая и правая страницы -->
          <path d="M60 66C80 62 102 68 120 82V138C102 126 80 120 64 124Z" fill="#e8dcc0" stroke="#9c8760" stroke-width="1.1"/>
          <path d="M180 66C160 62 138 68 120 82V138C138 126 160 120 176 124Z" fill="#dfd0b0" stroke="#9c8760" stroke-width="1.1"/>
          <!-- Строки запретных текстов и схема на страницах -->
          <path d="M72 80L106 88M72 90L104 98M72 100L106 108M74 110L98 116" stroke="#36282e" stroke-width="1.5" stroke-linecap="round"/>
          <circle cx="148" cy="96" r="14" fill="none" stroke="#2c639e" stroke-width="1.5"/>
          <polygon points="148,84 158,104 138,104" fill="none" stroke="#2c639e" stroke-width="1.2"/>
        </g>

        <!-- Восходящий поток спектральной энергии -->
        <g class="svg-embers">
          <circle cx="104" cy="68" r="2" fill="#4be3a2"/>
          <circle cx="136" cy="56" r="1.8" fill="#7cc0ff"/>
          <circle cx="120" cy="42" r="2.2" fill="#f2c879"/>
          <circle cx="90" cy="54" r="1.4" fill="#7cc0ff"/>
          <circle cx="152" cy="66" r="1.6" fill="#4be3a2"/>
        </g>
      `;
    },

    // 8. Зов Ктулху: титанический силуэт над волнами, раскрытые крылья, молния в тучах, светящиеся глаза и шевелящиеся щупальца
    eld_cthulhu(u, p) {
      return `
        <defs>
          <linearGradient id="${u}_storm" x1="50%" y1="0%" x2="50%" y2="100%">
            <stop offset="0%" stop-color="#0b0518"/>
            <stop offset="48%" stop-color="#221345"/>
            <stop offset="100%" stop-color="#071821"/>
          </linearGradient>
          <radialGradient id="${u}_moon" cx="50%" cy="38%" r="52%">
            <stop offset="0%" stop-color="#4be3a2" stop-opacity="0.5"/>
            <stop offset="55%" stop-color="#7c4dff" stop-opacity="0.22"/>
            <stop offset="100%" stop-color="#071821" stop-opacity="0"/>
          </radialGradient>
        </defs>
        <rect width="240" height="160" fill="url(#${u}_storm)"/>
        <ellipse cx="120" cy="62" rx="110" ry="70" fill="url(#${u}_moon)" class="svg-pulse"/>

        <!-- Вспышка молнии в грозовом небе -->
        <path d="M52 0L40 34L54 36L34 78L62 32L48 30L64 0Z" fill="#b8ffea" class="svg-lightning"/>
        <path d="M192 4L182 32L194 34L178 68L200 30L188 28L200 4Z" fill="#d5b8ff" class="svg-lightning svg-lightning-delay"/>

        <!-- Огромные перепончатые крылья за спиной -->
        <path d="M120 74L28 24C16 48 16 76 28 104C48 92 68 90 88 100Z" fill="#101c26" stroke="#4be3a2" stroke-opacity="0.45" stroke-width="1.3"/>
        <path d="M120 74L212 24C224 48 224 76 212 104C192 92 172 90 152 100Z" fill="#101c26" stroke="#4be3a2" stroke-opacity="0.45" stroke-width="1.3"/>

        <!-- Могучие плечи и голова Древнего -->
        <path d="M62 154L80 96L120 82L160 96L178 154Z" fill="#0d1e26" stroke="#4be3a2" stroke-opacity="0.5" stroke-width="1.3"/>
        <path d="M120 26C98 26 86 42 86 64C86 80 96 92 108 98H132C144 92 154 80 154 64C154 42 142 26 120 26Z" fill="#122b36" stroke="#5bf0b3" stroke-width="1.5"/>

        <!-- Шевелящиеся щупальца бороды -->
        <g class="svg-sway" style="transform-origin: 120px 88px">
          <path d="M98 86C88 104 76 116 68 134C82 126 94 114 102 98Z" fill="#163642" stroke="#4be3a2" stroke-width="1.1"/>
          <path d="M142 86C152 104 164 116 172 134C158 126 146 114 138 98Z" fill="#163642" stroke="#4be3a2" stroke-width="1.1"/>
          <path d="M108 92C104 112 98 128 94 144C106 132 112 114 115 96Z" fill="#193d4a" stroke="#5bf0b3" stroke-width="1.1"/>
          <path d="M132 92C136 112 142 128 146 144C134 132 128 114 125 96Z" fill="#193d4a" stroke="#5bf0b3" stroke-width="1.1"/>
          <path d="M117 94C116 116 118 134 120 148C124 134 125 116 123 94Z" fill="#1d4756" stroke="#75ffd0" stroke-width="1.1"/>
        </g>

        <!-- Шесть пронзительных глаз Ктулху -->
        <g class="svg-pulse">
          <ellipse cx="104" cy="64" rx="7" ry="3" fill="#ff5454"/>
          <ellipse cx="136" cy="64" rx="7" ry="3" fill="#ff5454"/>
          <circle cx="104" cy="64" r="1.8" fill="#fff0c2"/>
          <circle cx="136" cy="64" r="1.8" fill="#fff0c2"/>
          <ellipse cx="97" cy="56" rx="3.5" ry="1.6" fill="#4be3a2"/>
          <ellipse cx="143" cy="56" rx="3.5" ry="1.6" fill="#4be3a2"/>
        </g>

        <!-- Бурные океанские волны у основания -->
        <path d="M0 138C30 126 56 146 86 134C116 122 144 146 176 134C202 124 222 138 240 132V160H0Z" fill="#07131a" stroke="#4be3a2" stroke-opacity="0.45" stroke-width="1.4"/>
      `;
    },
  };

  /* Улучшенный атмосферный рендер для остальных 19 карт (до их детальной перерисовки в Батче 2) */
  const LEGACY_MOTIFS = {
    staple_initiate: (p) => `<circle cx="120" cy="78" r="42" fill="none" stroke="${p.gold}" stroke-width="1.5" stroke-dasharray="4 4" class="svg-spin-slow" style="transform-origin:120px 78px"/><path d="M120 32L148 78L120 124L92 78Z" fill="#152230" stroke="${p.rim}" stroke-width="1.8"/><circle cx="120" cy="78" r="11" fill="${p.gold}" class="svg-pulse"/>`,
    cult_dagger: (p) => `<path d="M168 24L104 88L90 74L80 84L94 98L68 124L78 134L104 108L118 122L128 112L114 98L178 34Z" fill="#d9e2ec" stroke="${p.glow}" stroke-width="1.6"/><circle cx="148" cy="48" r="9" fill="${p.glow}" class="svg-pulse"/>`,
    cult_altar: (p) => `<path d="M44 136H196L178 102H62Z" fill="#1d090d" stroke="${p.rim}" stroke-width="1.6"/><path d="M72 102V66H168V102" fill="#140609" stroke="${p.rim}" stroke-width="1.5"/><path d="M120 26C106 44 106 58 120 68C134 58 134 44 120 26Z" fill="${p.glow}" stroke="${p.gold}" stroke-width="1.5" class="svg-flame" style="transform-origin:120px 66px"/>`,
    cult_catacombs: (p) => `<path d="M36 146V74C36 40 72 22 120 22C168 22 204 40 204 74V146H168V82C168 58 148 44 120 44C92 44 72 58 72 82V146Z" fill="#1a080c" stroke="${p.rim}" stroke-width="1.8"/><path d="M96 146V92C96 76 106 66 120 66C134 66 144 76 144 92V146" fill="#070203" stroke="${p.gold}" stroke-width="1.5"/>`,
    cult_high_priest: (p) => `<path d="M120 20L88 48L96 108L120 138L144 108L152 48Z" fill="#21080d" stroke="${p.gold}" stroke-width="2"/><path d="M96 64L112 72L96 80M144 64L128 72L144 80" stroke="${p.glow}" stroke-width="2.5" class="svg-pulse"/><path d="M108 102H132" stroke="${p.rim}" stroke-width="2"/>`,
    cult_shoggoth: (p) => `<path d="M42 126C36 86 60 38 120 34C180 30 204 78 196 126C168 142 72 142 42 126Z" fill="#1d0912" stroke="${p.glow}" stroke-width="2" class="svg-sway" style="transform-origin:120px 90px"/><g class="svg-pulse"><circle cx="88" cy="74" r="9" fill="${p.gold}"/><circle cx="124" cy="64" r="13" fill="${p.gold}"/><circle cx="156" cy="82" r="9" fill="${p.gold}"/><circle cx="108" cy="102" r="7" fill="${p.gold}"/><circle cx="124" cy="64" r="4.5" fill="#120408"/><circle cx="88" cy="74" r="3.5" fill="#120408"/><circle cx="156" cy="82" r="3.5" fill="#120408"/></g>`,
    inv_informant: (p) => `<path d="M52 78H188L156 42H84Z" fill="#0c192b" stroke="${p.rim}" stroke-width="1.8"/><path d="M72 82L88 142H152L168 82" fill="#091321" stroke="${p.rim}" stroke-width="1.6"/><circle cx="104" cy="98" r="4" fill="${p.gold}" class="svg-pulse"/><circle cx="136" cy="98" r="4" fill="${p.gold}" class="svg-pulse"/>`,
    inv_archivist: (p) => `<rect x="72" y="26" width="96" height="106" rx="6" fill="#102036" stroke="${p.gold}" stroke-width="1.8"/><path d="M90 50H150M90 70H150M90 90H136M90 110H124" stroke="${p.rim}" stroke-width="2" stroke-linecap="round"/><circle cx="150" cy="110" r="11" fill="${p.glow}" fill-opacity="0.55" stroke="${p.gold}" class="svg-pulse"/>`,
    inv_exorcist: (p) => `<circle cx="120" cy="60" r="30" fill="none" stroke="${p.rim}" stroke-width="1.6" stroke-dasharray="4 4" class="svg-spin-slow" style="transform-origin:120px 60px"/><path d="M120 20V140M72 60H168" stroke="${p.gold}" stroke-width="7" stroke-linecap="round"/>`,
    inv_library: (p) => `<path d="M40 60L120 20L200 60Z" fill="#10243d" stroke="${p.gold}" stroke-width="1.8"/><path d="M56 60V132M88 60V132M152 60V132M184 60V132M40 132H200" stroke="${p.rim}" stroke-width="3.5"/><path d="M108 132V84C108 76 114 72 120 72C126 72 132 76 132 84V132" fill="#060d18" stroke="${p.gold}" stroke-width="1.8"/>`,
    inv_asylum_ward: (p) => `<rect x="52" y="26" width="136" height="108" rx="6" fill="#0b1729" stroke="${p.rim}" stroke-width="2"/><path d="M80 26V134M106 26V134M134 26V134M160 26V134M52 80H188" stroke="${p.rim}" stroke-opacity="0.6" stroke-width="2"/><circle cx="120" cy="80" r="18" fill="${p.glow}" fill-opacity="0.4" stroke="${p.gold}" class="svg-pulse"/>`,
    inv_professor: (p) => `<path d="M120 26L46 62L120 98L194 62Z" fill="#132947" stroke="${p.gold}" stroke-width="2"/><path d="M72 78V114C72 126 94 134 120 134C146 134 168 126 168 114V78" fill="#0b182b" stroke="${p.rim}" stroke-width="1.8"/><path d="M184 66V110" stroke="${p.gold}" stroke-width="2.5"/>`,
    eld_totem: (p) => `<path d="M92 22H148L156 138H84Z" fill="#1c1133" stroke="${p.rim}" stroke-width="2"/><path d="M98 52H142M100 84H140M100 112H140" stroke="${p.gold}" stroke-width="2"/><circle cx="110" cy="68" r="4.5" fill="${p.rim}" class="svg-pulse"/><circle cx="130" cy="68" r="4.5" fill="${p.rim}" class="svg-pulse"/>`,
    eld_deep_one: (p) => `<path d="M120 26C88 38 76 70 88 104H152C164 70 152 38 120 26Z" fill="#1b1236" stroke="${p.rim}" stroke-width="1.8"/><circle cx="104" cy="68" r="6" fill="${p.rim}" class="svg-pulse"/><circle cx="136" cy="68" r="6" fill="${p.rim}" class="svg-pulse"/><path d="M36 112C60 94 84 124 112 104C140 84 164 124 204 100" fill="none" stroke="${p.rim}" stroke-width="2.5" stroke-linecap="round"/>`,
    eld_star_spawn: (p) => `<path d="M120 16L136 62L188 64L146 92L160 138L120 110L80 138L94 92L52 64L104 62Z" fill="rgba(168,110,247,0.32)" stroke="${p.rim}" stroke-width="2" class="svg-float"/><circle cx="120" cy="82" r="12" fill="${p.gold}" class="svg-pulse"/>`,
    eld_dreamer: (p) => `<path d="M144 26C108 26 80 54 80 86C80 114 104 138 136 138C116 126 108 106 108 84C108 58 122 38 144 26Z" fill="${p.rim}" fill-opacity="0.85" stroke="${p.gold}" stroke-width="1.8" class="svg-float"/><circle cx="156" cy="54" r="4" fill="${p.gold}" class="svg-pulse"/><circle cx="176" cy="86" r="3" fill="${p.gold}"/><circle cx="144" cy="92" r="2.5" fill="${p.gold}"/>`,
    eld_monolith: (p) => `<path d="M88 142L104 22H136L152 142Z" fill="#18102e" stroke="${p.rim}" stroke-width="2"/><path d="M120 38V122M106 62L134 78M134 62L106 78" stroke="${p.rim}" stroke-width="2" class="svg-pulse"/><path d="M44 134C72 118 168 118 196 134" fill="none" stroke="${p.glow}" stroke-width="2.5"/>`,
    eld_rlyeh_gate: (p) => `<g class="svg-spin-slow" style="transform-origin:120px 78px"><circle cx="120" cy="78" r="52" fill="none" stroke="${p.glow}" stroke-width="3" stroke-dasharray="10 6"/><circle cx="120" cy="78" r="34" fill="none" stroke="${p.rim}" stroke-width="2.2"/></g><circle cx="120" cy="78" r="16" fill="${p.glow}" fill-opacity="0.7" class="svg-pulse"/>`,
    eld_nyarlathotep: (p) => `<circle cx="120" cy="78" r="44" fill="#090512" stroke="${p.rim}" stroke-width="2.2"/><g class="svg-spin-slow" style="transform-origin:120px 78px"><path d="M120 14V34M120 122V142M56 78H76M164 78H184M74 32L88 46M152 110L166 124M166 32L152 46M88 110L74 124" stroke="${p.glow}" stroke-width="3" stroke-linecap="round"/></g><path d="M104 72L120 84L136 72" fill="none" stroke="${p.gold}" stroke-width="2.8" class="svg-pulse"/>`,
  };

  function render(cardId, faction) {
    const u = `a${++artUidSeq}`;
    const p = PALETTES[faction] || PALETTES.starter;

    let inner = "";
    if (DETAILED_ART[cardId]) {
      inner = DETAILED_ART[cardId](u, p);
    } else {
      const motifFn = LEGACY_MOTIFS[cardId];
      const motif = motifFn ? motifFn(p) : "";
      inner = `
        <defs>
          <radialGradient id="${u}_g" cx="50%" cy="44%" r="65%">
            <stop offset="0%" stop-color="${p.skyMid}"/>
            <stop offset="100%" stop-color="${p.skyBot}"/>
          </radialGradient>
        </defs>
        <rect width="240" height="160" fill="url(#${u}_g)"/>
        <circle cx="120" cy="78" r="64" fill="${p.glow}" fill-opacity="0.16" class="svg-pulse"/>
        ${motif}
        <g class="svg-embers">
          <circle cx="72" cy="118" r="1.6" fill="${p.gold}"/>
          <circle cx="168" cy="108" r="1.5" fill="${p.rim}"/>
        </g>
      `;
    }

    return `
      <svg viewBox="0 0 240 160" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">
        ${inner}
      </svg>
    `;
  }

  // Витрина перерисованных карт для быстрого просмотра прямо из лобби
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
      uid: "sc_4",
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
      uid: "sc_5",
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
    {
      uid: "sc_6",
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
      uid: "sc_7",
      card_id: "starter_follower",
      name: "Последователь",
      faction: "starter",
      faction_name: "Базовая",
      faction_color: "#8b949e",
      type: "entity",
      cost: 0,
      defense: 0,
      guardian: false,
      effect: { influence: 1 },
      combo: {},
    },
    {
      uid: "sc_8",
      card_id: "starter_whisper",
      name: "Шёпот бездны",
      faction: "starter",
      faction_name: "Базовая",
      faction_color: "#8b949e",
      type: "entity",
      cost: 0,
      defense: 0,
      guardian: false,
      effect: { madness: 1 },
      combo: {},
    },
  ];

  window.CardArt = { render, SHOWCASE_CARDS };
})();
