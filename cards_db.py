from __future__ import annotations

from typing import Any

STARTING_SANITY = 50
MAX_SANITY = 99
STAPLE_CARD_ID = "staple_initiate"

DEFAULT_RULESET = "classic"
VALID_RULESETS = ("classic", "rebalance")

RULESETS: dict[str, dict[str, Any]] = {
    "classic": {
        "id": "classic",
        "name": "Классика",
        "short": "Классика · 66",
        "desc": "Текущий рабочий пул (40 карт, 66 копий)",
        "market_copies": 66,
    },
    "rebalance": {
        "id": "rebalance",
        "name": "Баланс 2.0",
        "short": "Баланс 2.0 · 78",
        "desc": "Ребаланс + 9 карт оригинала (49 карт, 78 копий)",
        "market_copies": 78,
    },
}

FACTIONS: dict[str, dict[str, str]] = {
    "starter": {"name": "Базовая", "color": "#8b949e", "badge": "⚪"},
    "cult": {"name": "Культисты", "color": "#e04646", "badge": "🔴"},
    "investigator": {"name": "Сыщики", "color": "#4897f7", "badge": "🔵"},
    "elder": {"name": "Древние", "color": "#a86ef7", "badge": "🟣"},
}


def _eff(
    influence: int = 0,
    madness: int = 0,
    heal: int = 0,
    draw: int = 0,
    loot: int = 0,
    trash: int = 0,
    opp_discard: int = 0,
    destroy_loc: int = 0,
    return_exiled: int = 0,
) -> dict[str, int]:
    return {
        "influence": influence,
        "madness": madness,
        "heal": heal,
        "draw": draw,
        "loot": loot,
        "trash": trash,
        "opp_discard": opp_discard,
        "destroy_loc": destroy_loc,
        "return_exiled": return_exiled,
    }


def _card(
    cid: str,
    name: str,
    faction: str,
    ctype: str,
    cost: int,
    copies: int,
    icon: str,
    *,
    defense: int = 0,
    guardian: bool = False,
    effect: dict[str, int] | None = None,
    choices: list[dict[str, int]] | None = None,
    combo: dict[str, int] | None = None,
    combo_req: str = "faction",
    sacrifice: dict[str, int] | None = None,
) -> dict[str, Any]:
    return {
        "id": cid,
        "name": name,
        "faction": faction,
        "type": ctype,
        "cost": cost,
        "copies": copies,
        "defense": defense,
        "guardian": guardian,
        "icon": icon,
        "effect": effect if effect is not None else _eff(),
        "choices": choices if choices is not None else [],
        "combo": combo if combo is not None else _eff(),
        "combo_req": combo_req,
        "sacrifice": sacrifice if sacrifice is not None else _eff(),
    }


# ==============================================================================
# ОБЩИЕ БАЗОВЫЕ / СТАРТОВЫЕ КАРТЫ (3 уникальные)
# ==============================================================================
BASE_CARDS: list[dict[str, Any]] = [
    _card("starter_follower", "Последователь", "starter", "entity", 0, 0, "🕯", effect=_eff(influence=1)),
    _card("starter_whisper", "Шёпот бездны", "starter", "entity", 0, 0, "👁", effect=_eff(madness=1)),
    _card(
        STAPLE_CARD_ID,
        "Послушник",
        "starter",
        "entity",
        2,
        0,
        "📿",
        choices=[_eff(influence=2), _eff(madness=1, heal=1)],
        sacrifice=_eff(madness=1),
    ),
]


# ==============================================================================
# РЕЖИМ 1: КЛАССИКА (40 уникальных карт / 37 рыночных / 66 копий: 22/22/22)
# ==============================================================================
ALL_CARDS: list[dict[str, Any]] = [
    *BASE_CARDS,
    # --- Фракция: Культисты (12 уникальных, 22 копии на рынке) ---
    _card("cult_zealot", "Фанатик культа", "cult", "entity", 1, 3, "🗡", effect=_eff(madness=3), combo=_eff(madness=2), combo_req="faction", sacrifice=_eff(trash=1)),
    _card("cult_dagger", "Ритуальный кинжал", "cult", "entity", 2, 3, "🩸", effect=_eff(influence=1, madness=3), combo=_eff(opp_discard=1), combo_req="faction", sacrifice=_eff(madness=3)),
    _card("cult_ghoul", "Вурдалак", "cult", "entity", 2, 2, "🧟", effect=_eff(madness=2, trash=1), combo=_eff(madness=1), combo_req="faction"),
    _card("cult_ritualist", "Кровавый жрец", "cult", "entity", 3, 2, "🔥", effect=_eff(madness=3, trash=1), combo=_eff(madness=2), combo_req="faction"),
    _card("cult_migo", "Ми-Го", "cult", "entity", 3, 2, "🦟", effect=_eff(madness=4), combo=_eff(madness=2), combo_req="faction", sacrifice=_eff(influence=3)),
    _card("cult_altar", "Алтарь жертв", "cult", "location", 3, 2, "⛩", defense=4, effect=_eff(madness=2), combo=_eff(madness=2), combo_req="exiled", sacrifice=_eff(influence=3)),
    _card("cult_preacher", "Вестник рока", "cult", "entity", 4, 2, "📣", choices=[_eff(influence=3), _eff(madness=5)], combo=_eff(draw=1), combo_req="faction", sacrifice=_eff(opp_discard=1)),
    _card("cult_ghast", "Упырь", "cult", "entity", 4, 1, "👹", effect=_eff(madness=5), combo=_eff(destroy_loc=1, madness=1), combo_req="faction"),
    _card("cult_hunting_horror", "Охотящийся ужас", "cult", "entity", 5, 1, "🐉", effect=_eff(madness=5, trash=1), combo=_eff(influence=2, madness=2), combo_req="faction", sacrifice=_eff(madness=3)),
    _card("cult_catacombs", "Тайные катакомбы", "cult", "location", 5, 2, "🏚", defense=5, guardian=True, effect=_eff(madness=3), combo=_eff(opp_discard=1), combo_req="faction", sacrifice=_eff(destroy_loc=1)),
    _card("cult_high_priest", "Верховный магистр", "cult", "entity", 6, 1, "🎭", effect=_eff(madness=7, opp_discard=1), combo=_eff(madness=3, draw=1), combo_req="faction", sacrifice=_eff(draw=1)),
    _card("cult_shoggoth", "Шоггот", "cult", "entity", 7, 1, "👾", effect=_eff(madness=7, destroy_loc=1), combo=_eff(madness=2, draw=1), combo_req="faction"),
    # --- Фракция: Сыщики (12 уникальных, 22 копии на рынке) ---
    _card("inv_informant", "Информатор", "investigator", "entity", 1, 3, "🕵️", effect=_eff(influence=2), combo=_eff(madness=1, loot=1), combo_req="faction", sacrifice=_eff(draw=1)),
    _card("inv_archivist", "Архивариус", "investigator", "entity", 2, 3, "📜", effect=_eff(influence=1, trash=1), combo=_eff(loot=1, madness=1), combo_req="faction"),
    _card("inv_brain_cylinder", "Мозговой цилиндр", "investigator", "entity", 2, 2, "🧪", effect=_eff(influence=3), combo=_eff(madness=3), combo_req="location", sacrifice=_eff(madness=2)),
    _card("inv_pnakotic", "Пнакотский манускрипт", "investigator", "entity", 2, 2, "📄", effect=_eff(madness=3), combo=_eff(madness=1, loot=1), combo_req="faction"),
    _card("inv_detective", "Детектив Аркхэма", "investigator", "entity", 3, 2, "🔎", choices=[_eff(influence=2, loot=1), _eff(madness=4)], combo=_eff(madness=2), combo_req="faction"),
    _card("inv_med_student", "Студент-медик", "investigator", "entity", 3, 1, "🩺", effect=_eff(influence=2, heal=3), combo=_eff(madness=2), combo_req="faction"),
    _card("inv_library", "Библиотека Мискатоника", "investigator", "location", 4, 2, "🏛", defense=3, effect=_eff(influence=1, loot=1), combo=_eff(trash=1), combo_req="faction"),
    _card("inv_exorcist", "Экзорцист", "investigator", "entity", 4, 2, "✝️", effect=_eff(madness=3, trash=1), combo=_eff(destroy_loc=1, madness=2), combo_req="faction"),
    _card("inv_asylum_ward", "Закрытая палата", "investigator", "location", 5, 2, "🏥", defense=5, guardian=True, effect=_eff(influence=1, heal=2), combo=_eff(heal=1, loot=1), combo_req="discarded", sacrifice=_eff(madness=4)),
    _card("inv_professor", "Профессор оккультизма", "investigator", "entity", 6, 1, "🎓", effect=_eff(influence=2, draw=1, loot=1), combo=_eff(trash=1, return_exiled=1), combo_req="faction"),
    _card("inv_necronomicon", "Некрономикон", "investigator", "entity", 7, 1, "📖", effect=_eff(madness=4, draw=1, trash=1), combo=_eff(madness=2, loot=1), combo_req="faction", sacrifice=_eff(madness=4)),
    _card("inv_university", "Мискатоникский университет", "investigator", "location", 7, 1, "🏫", defense=6, effect=_eff(influence=2, madness=3, loot=1), combo=_eff(madness=3), combo_req="faction"),
    # --- Фракция: Древние (13 уникальных, 22 копии на рынке) ---
    _card("eld_totem", "Тотем глубин", "elder", "entity", 1, 3, "🗿", effect=_eff(influence=2, heal=2), combo=_eff(madness=2), combo_req="exiled", sacrifice=_eff(influence=2)),
    _card("eld_deep_one", "Глубоководный", "elder", "entity", 2, 3, "🐟", choices=[_eff(influence=3), _eff(madness=4)], combo=_eff(trash=1), combo_req="faction"),
    _card("eld_occultist", "Оккультист", "elder", "entity", 2, 2, "🔮", effect=_eff(influence=2, heal=1), combo=_eff(draw=1), combo_req="exiled"),
    _card("eld_star_spawn", "Звёздное отродье", "elder", "entity", 3, 2, "✨", choices=[_eff(influence=3, heal=2), _eff(madness=5)], combo=_eff(madness=2), combo_req="faction"),
    _card("eld_yithian", "Йитианин", "elder", "entity", 3, 2, "👁️", effect=_eff(influence=2, madness=1, trash=1), combo=_eff(madness=2, loot=1), combo_req="faction"),
    _card("eld_ruins", "Руины", "elder", "location", 3, 1, "🏚️", defense=4, guardian=True, effect=_eff(heal=1), combo=_eff(trash=1), combo_req="faction"),
    _card("eld_yellow_king", "Король в Жёлтом", "elder", "entity", 4, 2, "👑", effect=_eff(influence=2, madness=3, opp_discard=1), combo=_eff(madness=4), combo_req="location", sacrifice=_eff(draw=1)),
    _card("eld_kingsport", "Гавань Кингспорта", "elder", "location", 4, 1, "⚓", defense=4, effect=_eff(influence=2, heal=1), combo=_eff(heal=2, loot=1), combo_req="exiled", sacrifice=_eff(influence=3)),
    _card("eld_monolith", "Затонувший монолит", "elder", "location", 5, 2, "🪨", defense=5, guardian=True, effect=_eff(influence=1, heal=2), combo=_eff(loot=1), combo_req="exiled"),
    _card("eld_dagon", "Дагон", "elder", "entity", 5, 1, "🐋", effect=_eff(madness=4, trash=1), combo=_eff(draw=1), combo_req="exiled"),
    _card("eld_rlyeh_gate", "Врата Р'льеха", "elder", "location", 6, 1, "🌀", defense=5, effect=_eff(influence=2, madness=3), combo=_eff(heal=4, return_exiled=1), combo_req="faction"),
    _card("eld_nyarlathotep", "Ньярлатхотеп", "elder", "entity", 7, 1, "🌘", effect=_eff(madness=5, heal=2, loot=1, trash=1), combo=_eff(madness=1, return_exiled=1), combo_req="faction", sacrifice=_eff(madness=4)),
    _card("eld_cthulhu", "Зов Ктулху", "elder", "entity", 8, 1, "🐙", effect=_eff(madness=9, heal=6, draw=1), combo=_eff(madness=3, opp_discard=1), combo_req="faction", sacrifice=_eff(madness=5, destroy_loc=1)),
]


# ==============================================================================
# РЕЖИМ 2: БАЛАНС 2.0 (49 уникальных карт / 46 рыночных / 78 копий: 26/26/26)
# Дефляционный ребаланс V6.3 + 9 знаковых карт из оригинальной настолки
# ==============================================================================
REBALANCE_CARDS: list[dict[str, Any]] = [
    *BASE_CARDS,
    # --- Фракция: Культисты (15 уникальных, 26 копий на рынке) ---
    _card("cult_zealot", "Фанатик культа", "cult", "entity", 1, 3, "🗡", effect=_eff(madness=2), combo=_eff(madness=1), combo_req="faction", sacrifice=_eff(trash=1)),
    _card("cult_dagger", "Ритуальный кинжал", "cult", "entity", 2, 3, "🩸", effect=_eff(influence=1, madness=2), combo=_eff(madness=1, opp_discard=1), combo_req="faction", sacrifice=_eff(madness=2)),
    _card("cult_ghoul", "Вурдалак", "cult", "entity", 2, 2, "🧟", effect=_eff(madness=2, trash=1), combo=_eff(madness=1), combo_req="faction"),
    _card("cult_ritualist", "Кровавый жрец", "cult", "entity", 3, 2, "🔥", effect=_eff(madness=2, trash=1), combo=_eff(madness=2), combo_req="faction"),
    _card("cult_migo", "Ми-Го", "cult", "entity", 3, 2, "🦟", effect=_eff(madness=3), combo=_eff(madness=2), combo_req="faction", sacrifice=_eff(influence=3)),
    _card("cult_altar", "Алтарь жертв", "cult", "location", 3, 2, "⛩", defense=4, effect=_eff(madness=1), combo=_eff(madness=2), combo_req="exiled", sacrifice=_eff(influence=3)),
    _card("cult_preacher", "Вестник рока", "cult", "entity", 4, 2, "📣", choices=[_eff(influence=3), _eff(madness=4)], combo=_eff(draw=1), combo_req="faction", sacrifice=_eff(opp_discard=1)),
    _card("cult_ghast", "Упырь", "cult", "entity", 4, 1, "👹", effect=_eff(madness=5), combo=_eff(madness=1, destroy_loc=1), combo_req="faction"),
    _card("cult_hunting_horror", "Охотящийся ужас", "cult", "entity", 5, 1, "🐉", effect=_eff(madness=4, trash=1), combo=_eff(influence=2, madness=1), combo_req="faction", sacrifice=_eff(madness=2)),
    _card("cult_catacombs", "Тайные катакомбы", "cult", "location", 5, 2, "🏚", defense=5, guardian=True, effect=_eff(madness=2), combo=_eff(madness=1, opp_discard=1), combo_req="faction", sacrifice=_eff(destroy_loc=1)),
    _card("cult_whateley_farm", "Ферма Уэйтли", "cult", "location", 5, 2, "🏚️", defense=5, guardian=True, effect=_eff(madness=1), combo=_eff(madness=2, loot=1), combo_req="exiled"),
    _card("cult_high_priest", "Верховный магистр", "cult", "entity", 6, 1, "🎭", effect=_eff(madness=6, opp_discard=1), combo=_eff(madness=2), combo_req="faction", sacrifice=_eff(draw=1)),
    _card("cult_keziah_mason", "Кеция Мэйсон", "cult", "entity", 6, 1, "🧙‍♀️", effect=_eff(madness=5, heal=3), combo=_eff(madness=1, return_exiled=1), combo_req="faction"),
    _card("cult_shoggoth", "Шоггот", "cult", "entity", 7, 1, "👾", effect=_eff(madness=6, destroy_loc=1), combo=_eff(madness=2, opp_discard=1), combo_req="faction"),
    _card("cult_wilbur_whateley", "Уилбур Уэйтли", "cult", "entity", 8, 1, "🕯️", effect=_eff(madness=6, trash=1), combo=_eff(madness=2, heal=2), combo_req="exiled", sacrifice=_eff(madness=3)),
    # --- Фракция: Сыщики (15 уникальных, 26 копий на рынке) ---
    _card("inv_informant", "Информатор", "investigator", "entity", 1, 3, "🕵️", effect=_eff(influence=2), combo=_eff(loot=1), combo_req="faction", sacrifice=_eff(madness=1)),
    _card("inv_archivist", "Архивариус", "investigator", "entity", 2, 3, "📜", effect=_eff(influence=1, trash=1), combo=_eff(loot=1), combo_req="faction"),
    _card("inv_brain_cylinder", "Мозговой цилиндр", "investigator", "entity", 2, 2, "🧪", effect=_eff(influence=3), combo=_eff(madness=2), combo_req="location"),
    _card("inv_pnakotic", "Пнакотский манускрипт", "investigator", "entity", 2, 2, "📄", effect=_eff(madness=3), combo=_eff(loot=1), combo_req="discarded"),
    _card("inv_detective", "Детектив Аркхэма", "investigator", "entity", 3, 2, "🔎", choices=[_eff(influence=2, loot=1), _eff(madness=4)], combo=_eff(madness=2), combo_req="discarded"),
    _card("inv_med_student", "Студент-медик", "investigator", "entity", 3, 1, "🩺", effect=_eff(influence=2, heal=4), combo=_eff(madness=2), combo_req="faction"),
    _card("inv_arkham_city", "Аркхэм", "investigator", "location", 3, 2, "🏙️", defense=4, effect=_eff(madness=1), combo=_eff(influence=2), combo_req="discarded", sacrifice=_eff(influence=2)),
    _card("inv_library", "Библиотека Мискатоника", "investigator", "location", 4, 2, "🏛", defense=4, effect=_eff(loot=1), combo=_eff(influence=1, madness=1), combo_req="faction"),
    _card("inv_exorcist", "Экзорцист", "investigator", "entity", 4, 2, "✝️", effect=_eff(madness=3, trash=1), combo=_eff(destroy_loc=1), combo_req="faction"),
    _card("inv_book_of_eibon", "Книга Эйбона", "investigator", "entity", 4, 1, "📕", effect=_eff(madness=3, loot=1), combo=_eff(draw=1), combo_req="location"),
    _card("inv_asylum_ward", "Закрытая палата", "investigator", "location", 5, 2, "🏥", defense=5, guardian=True, effect=_eff(influence=1, heal=2), combo=_eff(heal=2), combo_req="discarded", sacrifice=_eff(madness=3)),
    _card("inv_professor", "Профессор оккультизма", "investigator", "entity", 6, 1, "🎓", effect=_eff(influence=2, draw=1), combo=_eff(trash=1, return_exiled=1), combo_req="faction"),
    _card("inv_necronomicon", "Некрономикон", "investigator", "entity", 7, 1, "📖", effect=_eff(madness=4, draw=1), combo=_eff(madness=2, loot=1), combo_req="faction"),
    _card("inv_university", "Мискатоникский университет", "investigator", "location", 7, 1, "🏫", defense=6, effect=_eff(madness=2, loot=1), combo=_eff(madness=2), combo_req="location"),
    _card("inv_dean_halsey", "Дин Хэлси", "investigator", "entity", 8, 1, "🎩", effect=_eff(madness=2, heal=4, return_exiled=1), combo=_eff(draw=1, madness=2), combo_req="faction"),
    # --- Фракция: Древние (16 уникальных, 26 копий на рынке) ---
    _card("eld_totem", "Тотем глубин", "elder", "entity", 1, 3, "🗿", effect=_eff(influence=1, heal=2), combo=_eff(madness=1), combo_req="exiled", sacrifice=_eff(influence=1)),
    _card("eld_occultist", "Оккультист", "elder", "entity", 2, 2, "🔮", effect=_eff(influence=1, heal=1), combo=_eff(draw=1), combo_req="exiled"),
    _card("eld_deep_one", "Глубоководный", "elder", "entity", 3, 3, "🐟", choices=[_eff(influence=3), _eff(madness=4)], combo=_eff(trash=1), combo_req="faction"),
    _card("eld_star_spawn", "Звёздное отродье", "elder", "entity", 3, 2, "✨", choices=[_eff(influence=2, heal=3), _eff(madness=4)], combo=_eff(madness=2), combo_req="faction"),
    _card("eld_yithian", "Йитианин", "elder", "entity", 3, 2, "👁️", effect=_eff(influence=2, trash=1), combo=_eff(madness=2), combo_req="location"),
    _card("eld_ruins", "Руины", "elder", "location", 3, 1, "🏚️", defense=4, guardian=True, effect=_eff(heal=2), combo=_eff(trash=1), combo_req="discarded"),
    _card("eld_yellow_sign", "Жёлтый знак", "elder", "entity", 3, 2, "✴️", effect=_eff(influence=2, madness=1), combo=_eff(draw=1), combo_req="location", sacrifice=_eff(opp_discard=1)),
    _card("eld_yellow_king", "Король в Жёлтом", "elder", "entity", 4, 2, "👑", effect=_eff(influence=1, madness=3, opp_discard=1), combo=_eff(madness=3), combo_req="location", sacrifice=_eff(draw=1)),
    _card("eld_kingsport", "Гавань Кингспорта", "elder", "location", 4, 1, "⚓", defense=4, effect=_eff(influence=2, heal=1), combo=_eff(madness=2, heal=2), combo_req="exiled", sacrifice=_eff(influence=2)),
    _card("eld_monolith", "Затонувший монолит", "elder", "location", 5, 2, "🪨", defense=5, guardian=True, effect=_eff(influence=1, heal=2), combo=_eff(madness=2), combo_req="exiled"),
    _card("eld_dagon", "Дагон", "elder", "entity", 5, 1, "🐋", effect=_eff(madness=3, trash=1), combo=_eff(draw=1), combo_req="faction"),
    _card("eld_rlyeh_gate", "Врата Р'льеха", "elder", "location", 6, 1, "🌀", defense=5, effect=_eff(influence=1, madness=2), combo=_eff(heal=2, return_exiled=1), combo_req="exiled"),
    _card("eld_mist_house", "Дом на туманном утёсе", "elder", "location", 6, 1, "🏚️", defense=5, effect=_eff(influence=1, madness=2, opp_discard=1), combo=_eff(trash=1), combo_req="exiled"),
    _card("eld_younger_whateley", "Младший Уэйтли", "elder", "entity", 6, 1, "👁️‍🗨️", effect=_eff(influence=1, madness=5, trash=1), combo=_eff(madness=1, return_exiled=1), combo_req="faction"),
    _card("eld_nyarlathotep", "Ньярлатхотеп", "elder", "entity", 7, 1, "🌘", effect=_eff(madness=6, trash=1), combo=_eff(madness=2, return_exiled=1), combo_req="faction", sacrifice=_eff(madness=2)),
    _card("eld_cthulhu", "Зов Ктулху", "elder", "entity", 8, 1, "🐙", effect=_eff(madness=6, heal=3), combo=_eff(madness=2, opp_discard=1), combo_req="faction", sacrifice=_eff(madness=2, destroy_loc=1)),
]

CARDS_BY_ID: dict[str, dict[str, Any]] = {c["id"]: c for c in ALL_CARDS}
REBALANCE_CARDS_BY_ID: dict[str, dict[str, Any]] = {c["id"]: c for c in REBALANCE_CARDS}

CARDS_BY_RULESET: dict[str, dict[str, dict[str, Any]]] = {
    "classic": CARDS_BY_ID,
    "rebalance": REBALANCE_CARDS_BY_ID,
}

ALL_CARDS_BY_RULESET: dict[str, list[dict[str, Any]]] = {
    "classic": ALL_CARDS,
    "rebalance": REBALANCE_CARDS,
}


def normalize_ruleset(ruleset: str | None) -> str:
    rs = str(ruleset or DEFAULT_RULESET).strip().lower()
    return rs if rs in VALID_RULESETS else DEFAULT_RULESET


def get_all_cards(ruleset: str = DEFAULT_RULESET) -> list[dict[str, Any]]:
    return ALL_CARDS_BY_RULESET[normalize_ruleset(ruleset)]


def get_card(card_id: str, ruleset: str = DEFAULT_RULESET) -> dict[str, Any]:
    rs = normalize_ruleset(ruleset)
    table = CARDS_BY_RULESET[rs]
    if card_id == "eld_dreamer":
        return table["eld_yellow_king"]
    return table[card_id]


def build_starter_deck_ids() -> list[str]:
    return ["starter_follower"] * 6 + ["starter_whisper"] * 2 + [STAPLE_CARD_ID] * 2


def build_market_deck_ids(ruleset: str = DEFAULT_RULESET) -> list[str]:
    deck: list[str] = []
    for card in get_all_cards(ruleset):
        copies = int(card.get("copies", 0))
        if copies > 0:
            deck.extend([card["id"]] * copies)
    return deck