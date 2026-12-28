"""PvE-кампания «Миры Безумия»: Глава I «Протокол Седьмой Палаты»."""
from __future__ import annotations

import random
import time
from typing import Any

import cards_db

# На этапе теста все 4 акта открываются последовательно по прохождению без оплаты.
# Когда подключим монетизацию, достаточно переключить флаг в False (Акт I останется бесплатным).
CAMPAIGN_FREE_PREVIEW = True

CHAPTER_ID_1 = "ch1"

_ZERO_EFF: dict[str, int] = {
    "influence": 0,
    "madness": 0,
    "heal": 0,
    "draw": 0,
    "loot": 0,
    "trash": 0,
    "opp_discard": 0,
    "destroy_loc": 0,
    "return_exiled": 0,
}


def _eff(**kw: int) -> dict[str, int]:
    d = dict(_ZERO_EFF)
    d.update(kw)
    return d


# ==============================================================================
# УНИКАЛЬНЫЕ КАРТЫ И ЛОКАЦИИ КАМПАНИИ (НЕ ЗАСОРЯЮТ ОБЫЧНЫЙ РЫНОК И ГАЛЕРЕЮ)
# ==============================================================================

CAMPAIGN_CARDS: dict[str, dict[str, Any]] = {
    "cmp_iron_bars": {
        "id": "cmp_iron_bars",
        "name": "Решётки изолятора",
        "faction": "investigator",
        "type": "location",
        "cost": 5,
        "copies": 0,
        "icon": "⛓️",
        "effect": _eff(madness=1, heal=2),
        "choices": [],
        "combo": dict(_ZERO_EFF),
        "combo_req": "faction",
        "sacrifice": dict(_ZERO_EFF),
        "defense": 5,
        "guardian": True,
        "vanish_on_destroy": True,
        "art_fallback": "inv_asylum_ward",
        "custom_desc": "Страж (5). После разрушения не уходит в сброс, а вновь запирается через 2 хода босса.",
    },
    "cmp_iron_bars_nm": {
        "id": "cmp_iron_bars_nm",
        "name": "Стальные решётки",
        "faction": "investigator",
        "type": "location",
        "cost": 6,
        "copies": 0,
        "icon": "⛓️",
        "effect": _eff(madness=1, heal=1),
        "choices": [],
        "combo": dict(_ZERO_EFF),
        "combo_req": "faction",
        "sacrifice": dict(_ZERO_EFF),
        "defense": 6,
        "guardian": True,
        "vanish_on_destroy": True,
        "art_fallback": "inv_asylum_ward",
        "custom_desc": "Страж (6). После разрушения вновь запирается через 2 хода босса.",
    },
    "cmp_floorboard_whisper": {
        "id": "cmp_floorboard_whisper",
        "name": "Шёпот из-под половиц",
        "faction": "starter",
        "type": "entity",
        "cost": 0,
        "copies": 0,
        "icon": "🕯️",
        "effect": dict(_ZERO_EFF),
        "choices": [],
        "combo": dict(_ZERO_EFF),
        "combo_req": "faction",
        "sacrifice": dict(_ZERO_EFF),
        "defense": 0,
        "guardian": False,
        "unplayable": True,
        "is_curse": True,
        "curse_dmg": 2,
        "art_fallback": "starter_whisper",
        "custom_desc": "Проклятие · Нельзя разыграть. Если остаётся в руке в конце хода — наносит 2 урона по рассудку. Изгоните очисткой или сбросьте прокруткой.",
    },
    "cmp_floorboard_whisper_nm": {
        "id": "cmp_floorboard_whisper_nm",
        "name": "Навязчивый шёпот",
        "faction": "starter",
        "type": "entity",
        "cost": 0,
        "copies": 0,
        "icon": "🕯️",
        "effect": dict(_ZERO_EFF),
        "choices": [],
        "combo": dict(_ZERO_EFF),
        "combo_req": "faction",
        "sacrifice": dict(_ZERO_EFF),
        "defense": 0,
        "guardian": False,
        "unplayable": True,
        "is_curse": True,
        "curse_dmg": 3,
        "art_fallback": "starter_whisper",
        "custom_desc": "Проклятие · Нельзя разыграть. Если остаётся в руке в конце хода — наносит 3 урона по рассудку. Изгоните очисткой или сбросьте прокруткой.",
    },
    "cmp_manuscript_pyre": {
        "id": "cmp_manuscript_pyre",
        "name": "Костёр из рукописей",
        "faction": "investigator",
        "type": "location",
        "cost": 4,
        "copies": 0,
        "icon": "🔥",
        "effect": _eff(madness=1),
        "choices": [],
        "combo": dict(_ZERO_EFF),
        "combo_req": "faction",
        "sacrifice": dict(_ZERO_EFF),
        "defense": 4,
        "guardian": False,
        "pyre_burn_market": True,
        "art_fallback": "inv_library",
        "custom_desc": "Локация (4). В начале хода босса сжигает самую дешёвую карту с Рынка (≤6).",
    },
    "cmp_manuscript_pyre_nm": {
        "id": "cmp_manuscript_pyre_nm",
        "name": "Камин хранилища",
        "faction": "investigator",
        "type": "location",
        "cost": 5,
        "copies": 0,
        "icon": "🔥",
        "effect": _eff(madness=1),
        "choices": [],
        "combo": dict(_ZERO_EFF),
        "combo_req": "faction",
        "sacrifice": dict(_ZERO_EFF),
        "defense": 5,
        "guardian": False,
        "pyre_burn_market": True,
        "art_fallback": "inv_library",
        "custom_desc": "Локация (5). В начале хода босса сжигает самую дешёвую карту с Рынка (≤6).",
    },
    "cmp_catacomb_oath": {
        "id": "cmp_catacomb_oath",
        "name": "Клятва катакомб",
        "faction": "cult",
        "type": "entity",
        "cost": 2,
        "copies": 0,
        "icon": "🩸",
        "effect": _eff(influence=2),
        "choices": [],
        "combo": _eff(madness=1),
        "combo_req": "faction",
        "sacrifice": _eff(madness=2, opp_discard=1),
        "defense": 0,
        "guardian": False,
        "art_fallback": "cult_catacombs",
    },
    "cmp_eclipse_seal": {
        "id": "cmp_eclipse_seal",
        "name": "Печать затмения",
        "faction": "elder",
        "type": "entity",
        "cost": 99,
        "copies": 0,
        "icon": "🌑",
        "effect": dict(_ZERO_EFF),
        "choices": [],
        "combo": dict(_ZERO_EFF),
        "combo_req": "faction",
        "sacrifice": dict(_ZERO_EFF),
        "defense": 0,
        "guardian": False,
        "unbuyable": True,
        "is_seal": True,
        "art_fallback": "eld_mist_house",
        "custom_desc": "Блокирует 5-й слот Рынка и лечит босса каждый ход. Рушится при переходе в Фазу II.",
    },
}


def get_campaign_card(card_id: str) -> dict[str, Any] | None:
    return CAMPAIGN_CARDS.get(card_id)


def get_campaign_art_fallbacks() -> dict[str, str]:
    return {cid: c["art_fallback"] for cid, c in CAMPAIGN_CARDS.items() if c.get("art_fallback")}


# ==============================================================================
# ГЛАВА I: «ПРОТОКОЛ СЕДЬМОЙ ПАЛАТЫ» (4 АКТА · ОБЫЧНАЯ И КОШМАР)
# ==============================================================================

CHAPTER_1: dict[str, Any] = {
    "id": CHAPTER_ID_1,
    "title": "Протокол Седьмой Палаты",
    "subtitle": "Аркхэм · Ночь затмения · 1927",
    "description": (
        "Вы приходите в себя в пустом кабинете наставника с обрывком записки в руке. "
        "За окном — полное затмение, а весь город ведёт себя так, будто бежать нужно именно от вас."
    ),
    "acts": [
        {
            "act_id": 1,
            "code": "act_1",
            "is_free": True,
            "boss_id": "vance",
            "boss_name": "Доктор Артур Вэнс",
            "boss_initials": "АВ",
            "boss_title": "Главврач закрытого крыла",
            "location_name": "Закрытая палата",
            "board_id": "board_arkham",
            "portrait_key": "boss_vance",
            "video_key": "ch1_act1",
            "story_intro": (
                "Седьмая палата разгромлена, окно выбито изнутри. "
                "В коридоре пахнет эфиром и дождём; главврач Вэнс не тянется к тревожной кнопке — "
                "он просто стоит между вами и выходом, сжимая вашу же медицинскую карту."
            ),
            "story_outro": (
                "Связка ключей падает на кафель. На стене палаты вашим почерком выведен архивный шифр "
                "Мискатоникской библиотеки — и одна строчка: «Он не успел сжечь листы»."
            ),
            "normal": {
                "boss_hp": 45,
                "bot_difficulty": "normal",
                "bars_card_id": "cmp_iron_bars",
                "bars_respawn_turns": 2,
                "passive_title": "Запертое крыло",
                "passive_short": "Решётки (5 HP) · возврат 2х",
                "passive_desc": (
                    "Начинает со Стражем «Решётки изолятора» (5 HP, +2 Рассудка и +1 Урон). "
                    "После разрушения решётки снова запираются через 2 хода босса."
                ),
            },
            "nightmare": {
                "boss_hp": 42,
                "bot_difficulty": "madness",
                "bars_card_id": "cmp_iron_bars_nm",
                "bars_respawn_turns": 2,
                "passive_title": "Карантин крыла",
                "passive_short": "Решётки (6 HP) · возврат 2х",
                "passive_desc": (
                    "Начинает со Стражем «Стальные решётки» (6 HP, +1 Рассудок и +1 Урон). "
                    "После разрушения решётки вновь запираются через 2 хода босса."
                ),
            },
            "dialog": {
                "start": "Положи папку на стол и вернись в седьмую. У тебя опять руки ходуном ходят, а за окном ливень.",
                "bars_broken": "Сломал засов? Ну и что дальше — по коридору в одной рубашке? Подождём санитаров.",
                "bars_respawn": "Замок сменили ещё во вторник. Серьёзно думал, я оставлю крыло открытым?",
                "low_hp": "Ты слышишь сам себя? Блэквуда не было здесь год. Посмотри на дату в журнале!",
                "victory": "Ладно… бери ключи. Только не говори потом, что я тебя не предупреждал.",
                "defeat": "Вот так. Сядь на край койки и дыши ровно. Утром всё пройдёт.",
                "easter_eggs": {
                    "inv_asylum_ward": "Ирония у тебя осталась. Это хотя бы хороший знак.",
                    "inv_med_student": "Студента из университета притащил? Он-то хоть понимает, с кем зашёл?",
                },
            },
        },
        {
            "act_id": 2,
            "code": "act_2",
            "is_free": False,
            "boss_id": "crowe",
            "boss_name": "Эзра Кроу",
            "boss_initials": "ЭК",
            "boss_title": "Хранитель закрытого архива",
            "location_name": "Ночная Библиотека",
            "board_id": "board_arkham",
            "portrait_key": "boss_crowe",
            "video_key": "ch1_act2",
            "story_intro": (
                "В читальном зале тянет гарью — старый архивариус Эзра Кроу торопливо швыряет "
                "в камин вырванные страницы. Увидев вас у витража, он роняет кочергу: "
                "на тёмном стекле ваша тень повернула голову раньше вас."
            ),
            "story_outro": (
                "Огонь гаснет, и среди золы остаётся латунный ключ от подвального люка. "
                "Эзра отползает к стеллажам, шепча, что внизу вас уже ждут."
            ),
            "normal": {
                "boss_hp": 46,
                "bot_difficulty": "normal",
                "pyre_card_id": "cmp_manuscript_pyre",
                "curse_card_id": "cmp_floorboard_whisper",
                "curse_every_n_turns": 2,
                "passive_title": "Огонь и шёпот",
                "passive_short": "Проклятие (-2) раз в 2 хода",
                "passive_desc": (
                    "Начинает с локацией «Костёр из рукописей» (сжигает дешёвую карту Рынка). "
                    "В конце каждого чётного хода подкидывает вам «Шёпот из-под половиц» (-2 рассудка, если остался в руке)."
                ),
            },
            "nightmare": {
                "boss_hp": 52,
                "bot_difficulty": "hard",
                "pyre_card_id": "cmp_manuscript_pyre_nm",
                "curse_card_id": "cmp_floorboard_whisper_nm",
                "curse_every_n_turns": 2,
                "passive_title": "Пожар архива",
                "passive_short": "Проклятие (-3) раз в 2 хода",
                "passive_desc": (
                    "Начинает с «Камином хранилища» (5 HP, сжигает карту Рынка). "
                    "В конце каждого чётного хода подкидывает «Навязчивый шёпот» (-3 рассудка, если остался в руке)."
                ),
            },
            "dialog": {
                "start": "Стой там! Не подходи к камину — три листа осталось… Стерлинг клялся, ты не вспомнишь дорогу!",
                "curse_added": "Слышишь скрип? Оно за тобой по лестнице поднялось, а ты даже не обернулся.",
                "pyre_burn": "Пусть горит. Лучше пепел, чем ещё одна такая ночь в Аркхэме.",
                "low_hp": "Не открывай люк! Послушай старика — внизу не профессор, внизу вообще никого живого нет!",
                "victory": "Ключ у камина… Забирай. Глаза бы мои не видели, что ты сейчас наделаешь.",
                "defeat": "Успел… Слава богу, успел. До утра дотянем.",
                "easter_eggs": {
                    "inv_necronomicon": "Откуда у тебя эта копия?! Она же под тремя печатями лежала!",
                    "inv_library": "Ты знаешь здешние полки лучше меня… тем хуже для нас обоих.",
                },
            },
        },
        {
            "act_id": 3,
            "code": "act_3",
            "is_free": False,
            "boss_id": "thorne",
            "boss_name": "Малахия Торн",
            "boss_initials": "МТ",
            "boss_title": "Проповедник катакомб",
            "location_name": "Тайные катакомбы",
            "board_id": "board_cult",
            "portrait_key": "boss_thorne",
            "video_key": "ch1_act3",
            "story_intro": (
                "Под фундаментом университета гудят голоса и пахнет сырым железом. "
                "Когда вы спускаетесь к кругу факелов, люди в капюшонах не хватаются за ножи — "
                "они молча расступаются. Малахия Торн улыбается так, словно ждал старого друга."
            ),
            "story_outro": (
                "Алтарь раскалывается пополам, и тоннель выводит вас прямо на штормовой обрыв. "
                "Над старым домом у утёса уже встаёт узкий фиолетовый столб света."
            ),
            "normal": {
                "boss_hp": 48,
                "bot_difficulty": "normal",
                "oaths_count": 2,
                "blood_heal": 0,
                "passive_title": "Кровь на алтаре",
                "passive_short": "Ваше изгнание → +1 Урон боссу",
                "passive_desc": (
                    "За каждую карту, которую вы изгоняете или приносите в жертву в свой ход, "
                    "босс получает +1 Урон на следующем ходу (прокрутка со сбросом алтарь не питает)."
                ),
            },
            "nightmare": {
                "boss_hp": 45,
                "bot_difficulty": "madness",
                "oaths_count": 1,
                "blood_heal": 1,
                "passive_title": "Жатва алтаря",
                "passive_short": "Ваше изгнание → +1 Урон, +1 HP",
                "passive_desc": (
                    "Каждая ваша изгнанная или принесённая в жертву карта даёт боссу +1 Урон и +1 Рассудок "
                    "в начале его следующего хода. В колоде босса — «Клятва катакомб»."
                ),
            },
            "dialog": {
                "start": "А мы уж решили, заплутал наверху. Проходи, не стой на сквозняке — свечи тянет.",
                "blood_trigger": "Вот, умница. Жги лишнее, не жалей — здесь всё в дело идёт.",
                "low_hp": "Бьёшься, как будто сам ещё веришь, что пришёл нас останавливать. Ну давай, проверь.",
                "victory": "Дверь к утёсу открыта. Иди, он давно на крыльце ждёт — сам всё поймёшь.",
                "defeat": "Вот и славно. Нечего было так долго упираться.",
                "easter_eggs": {
                    "cult_catacombs": "Дома и стены помогают, правда? Ты ведь сам их чертил.",
                    "cult_wilbur_whateley": "Ого, старые знакомые с фермы. Не думал, что вспомнишь.",
                },
            },
        },
        {
            "act_id": 4,
            "code": "act_4",
            "is_free": False,
            "boss_id": "blackwood_shadow",
            "boss_name": "Тень Блэквуда",
            "boss_initials": "СБ",
            "boss_title": "Голос из памяти · Фаза I",
            "phase2_name": "Безликий",
            "phase2_title": "Ползучий Хаос · Фаза II",
            "phase2_portrait_key": "boss_faceless",
            "location_name": "Дом на туманном утёсе",
            "board_id": "board_rlyeh",
            "portrait_key": "boss_blackwood_shadow",
            "video_key": "ch1_act4",
            "story_intro": (
                "Ветер срывает шифер с крыши над обрывом. В центре круга спокойно стоит "
                "профессор Стерлинг Блэквуд — без царапины, без тени на мокром камне. "
                "А у самого порога в траве блестит старая табличка с датой его смерти год назад."
            ),
            "story_outro": (
                "Последний удар полночи захлопывает разлом, и чёрный столб света схлопывается в дождь. "
                "Вы остаётесь один на мокром утёсе — но в голове впервые за всю ночь становится тихо."
            ),
            "normal": {
                "boss_hp": 56,
                "bot_difficulty": "hard",
                "phase2_hp": 25,
                "seal_heal": 1,
                "p2_player_mad": 2,
                "p2_boss_mad": 2,
                "p2_boss_burn_market": False,
                "passive_title": "Две маски затмения",
                "passive_short": "Фаза I: 4 слота Рынка · Фаза II на 25 HP",
                "passive_desc": (
                    "Фаза I: «Печать затмения» занимает 5-й слот Рынка (+1 Рассудок боссу/ход). "
                    "На 25 HP печать и все локации рушатся — начинается Фаза II: оба игрока получают +2 Урона каждый ход."
                ),
            },
            "nightmare": {
                "boss_hp": 64,
                "bot_difficulty": "madness",
                "phase2_hp": 28,
                "seal_heal": 2,
                "p2_player_mad": 2,
                "p2_boss_mad": 3,
                "p2_boss_burn_market": True,
                "passive_title": "Расколотый рассудок",
                "passive_short": "Фаза I: +2 HP/х · Фаза II на 28 HP",
                "passive_desc": (
                    "Фаза I: «Печать затмения» закрывает 5-й слот Рынка (+2 Рассудок боссу/ход). "
                    "На 28 HP все локации рушатся — в Фазе II вы получаете +2 Урона/ход, а Безликий +3 Урона и сжигает карту Рынка."
                ),
            },
            "dialog": {
                "start": "Три замка за два часа — и ни разу не спросил, зачем ты их открываешь. Опусти карты. Хватит на сегодня.",
                "seal_tick": "Рынок сужается? Не переживай, тебе не понадобятся лишние мысли.",
                "phase2": "Жаль. В его голосе тебе было куда спокойнее. Ладно — посмотрим, сколько протянешь без сказок.",
                "low_hp": "Держишься? Надо же… В прошлый раз ты сломался ещё на лестнице.",
                "victory": "Хорошо. Эту ночь ты у меня выиграл. Масок у меня много — увидимся у воды.",
                "defeat": "Ну вот и всё. Отдыхай, ученик. К утру снова забудешь.",
                "easter_eggs": {
                    "eld_nyarlathotep": "Серьёзно? Показываешь мне моё же отражение?",
                    "eld_cthulhu": "Шумный сосед. Но сегодня здесь говорю я.",
                },
            },
        },
    ],
}

ACTS_BY_ID: dict[int, dict[str, Any]] = {int(a["act_id"]): a for a in CHAPTER_1["acts"]}


def normalize_act_id(raw: Any) -> int:
    try:
        v = int(raw)
        if v in ACTS_BY_ID:
            return v
    except Exception:
        pass
    return 1


def normalize_campaign_diff(raw: Any) -> str:
    s = str(raw or "normal").strip().lower()
    return "nightmare" if s == "nightmare" else "normal"


# ==============================================================================
# СОХРАНЕНИЕ ПРОГРЕССА КАМПАНИИ ЧЕРЕЗ ПРОВЕРЕННУЮ ТАБЛИЦУ rooms (PostgreSQL/SQLite)
# ==============================================================================

def _progress_code(user_id: int) -> str:
    return f"CMP_{int(user_id)}"


def _empty_progress(user_id: int) -> dict[str, Any]:
    return {
        "code": _progress_code(user_id),
        "mode": "campaign_save",
        "status": "progress",
        "players": [{"user_id": int(user_id)}],
        "winner_id": None,
        "chapters": {
            CHAPTER_ID_1: {
                "normal": {"1": False, "2": False, "3": False, "4": False},
                "nightmare": {"1": False, "2": False, "3": False, "4": False},
            }
        },
        "updated_at": time.time(),
    }


def _normalize_progress(user_id: int, raw: dict[str, Any] | None) -> dict[str, Any]:
    base = _empty_progress(user_id)
    if not isinstance(raw, dict):
        return base
    ch_in = (raw.get("chapters") or {}).get(CHAPTER_ID_1) or {}
    for diff in ("normal", "nightmare"):
        d_in = ch_in.get(diff) or {}
        for aid in ("1", "2", "3", "4"):
            base["chapters"][CHAPTER_ID_1][diff][aid] = bool(d_in.get(aid, False))
    return base


def load_campaign_progress(db: Any, user_id: int) -> dict[str, Any]:
    if int(user_id) <= 0:
        return _empty_progress(user_id)
    try:
        row = db.get_room(_progress_code(user_id))
        if row and isinstance(row.get("state"), dict):
            return _normalize_progress(user_id, row["state"])
    except Exception:
        pass
    return _empty_progress(user_id)


def record_campaign_victory(db: Any, user_id: int, act_id: int, difficulty: str) -> tuple[dict[str, Any], bool]:
    """Отмечает прохождение акта и возвращает (прогресс, впервые_ли_пройден_этот_акт)."""
    uid = int(user_id)
    aid = str(normalize_act_id(act_id))
    diff = normalize_campaign_diff(difficulty)
    code = _progress_code(uid)

    existing = db.get_room(code)
    prog = _normalize_progress(uid, existing["state"] if existing else None)
    was_done = bool(prog["chapters"][CHAPTER_ID_1][diff].get(aid, False))
    prog["chapters"][CHAPTER_ID_1][diff][aid] = True
    prog["updated_at"] = time.time()

    if existing is None:
        db.create_room(code, "campaign_save", uid, prog)
    else:
        db.update_room(code, prog)
    return prog, (not was_done)


def is_act_unlocked(progress: dict[str, Any], act_id: int, difficulty: str) -> tuple[bool, str]:
    aid = normalize_act_id(act_id)
    diff = normalize_campaign_diff(difficulty)
    ch = progress["chapters"][CHAPTER_ID_1]
    act = ACTS_BY_ID[aid]

    if not CAMPAIGN_FREE_PREVIEW and not act.get("is_free", False):
        return False, "Доступно в полной версии Главы I"

    if diff == "nightmare":
        if not ch["normal"].get(str(aid), False):
            return False, "Сначала пройдите этот акт на Обычной сложности"
        return True, ""

    if aid == 1:
        return True, ""
    if not ch["normal"].get(str(aid - 1), False):
        prev_name = ACTS_BY_ID[aid - 1]["location_name"]
        return False, f"Сначала пройдите Акт {aid - 1} («{prev_name}»)"
    return True, ""


def build_campaign_overview(
    progress: dict[str, Any],
    boss_portraits: dict[str, str] | None = None,
    act_videos: dict[str, dict[str, str]] | None = None,
) -> dict[str, Any]:
    ch = progress["chapters"][CHAPTER_ID_1]
    portraits = boss_portraits or {}
    videos = act_videos or {}
    norm_done = sum(1 for k in ("1", "2", "3", "4") if ch["normal"].get(k))
    nm_done = sum(1 for k in ("1", "2", "3", "4") if ch["nightmare"].get(k))

    acts_out: list[dict[str, Any]] = []
    for a in CHAPTER_1["acts"]:
        aid = int(a["act_id"])
        u_norm, lock_norm = is_act_unlocked(progress, aid, "normal")
        u_nm, lock_nm = is_act_unlocked(progress, aid, "nightmare")
        vid = videos.get(a["video_key"], {})
        acts_out.append(
            {
                "act_id": aid,
                "is_free": bool(a.get("is_free", False)),
                "boss_id": a["boss_id"],
                "boss_name": a["boss_name"],
                "boss_initials": a["boss_initials"],
                "boss_title": a["boss_title"],
                "location_name": a["location_name"],
                "board_id": a["board_id"],
                "portrait_url": portraits.get(a["portrait_key"], ""),
                "video_url": vid.get("url", ""),
                "video_poster": vid.get("poster", ""),
                "story_intro": a["story_intro"],
                "story_outro": a["story_outro"],
                "normal": {
                    "boss_hp": a["normal"]["boss_hp"],
                    "passive_title": a["normal"]["passive_title"],
                    "passive_short": a["normal"]["passive_short"],
                    "passive_desc": a["normal"]["passive_desc"],
                    "unlocked": u_norm,
                    "lock_reason": lock_norm,
                    "completed": bool(ch["normal"].get(str(aid))),
                },
                "nightmare": {
                    "boss_hp": a["nightmare"]["boss_hp"],
                    "passive_title": a["nightmare"]["passive_title"],
                    "passive_short": a["nightmare"]["passive_short"],
                    "passive_desc": a["nightmare"]["passive_desc"],
                    "unlocked": u_nm,
                    "lock_reason": lock_nm,
                    "completed": bool(ch["nightmare"].get(str(aid))),
                },
            }
        )

    return {
        "chapter_id": CHAPTER_ID_1,
        "title": CHAPTER_1["title"],
        "subtitle": CHAPTER_1["subtitle"],
        "description": CHAPTER_1["description"],
        "free_preview": CAMPAIGN_FREE_PREVIEW,
        "normal_done": norm_done,
        "nightmare_done": nm_done,
        "total_acts": len(CHAPTER_1["acts"]),
        "acts": acts_out,
    }


# ==============================================================================
# СОЗДАНИЕ ПАРТИИ КАМПАНИИ И ХУКИ ИГРОВОГО ДВИЖКА
# ==============================================================================

def _set_dialog(
    state: dict[str, Any],
    key: str,
    text: str,
    *,
    speaker: str | None = None,
    portrait_key: str | None = None,
    title: str | None = None,
    tone: str = "boss",
    once: bool = True,
) -> None:
    if state.get("_sim"):
        return
    cmp = state.get("campaign")
    if not cmp or not text:
        return
    triggered = cmp.setdefault("triggered_lines", [])
    if once and key in triggered:
        return
    if key not in triggered:
        triggered.append(key)
    prev_seq = int((cmp.get("dialog") or {}).get("seq", 0))
    cmp["dialog"] = {
        "seq": prev_seq + 1,
        "key": key,
        "speaker": speaker or cmp["boss_name"],
        "initials": cmp.get("boss_initials", "??"),
        "portrait_key": portrait_key or cmp["portrait_key"],
        "title": title or cmp["location_name"],
        "text": text,
        "tone": tone,
    }


def create_campaign_state(
    code: str,
    act_id: int,
    difficulty: str,
    user_id: int,
    user_name: str,
    ruleset: str = cards_db.DEFAULT_RULESET,
) -> dict[str, Any]:
    import game_engine as ge

    aid = normalize_act_id(act_id)
    diff = normalize_campaign_diff(difficulty)
    act = ACTS_BY_ID[aid]
    cfg = act[diff]
    rs = cards_db.normalize_ruleset(ruleset)

    market_deck = cards_db.build_market_deck_ids(rs)
    random.shuffle(market_deck)

    state: dict[str, Any] = {
        "code": code.upper(),
        "mode": "campaign",
        "ruleset": rs,
        "bot_difficulty": cfg["bot_difficulty"],
        "status": "active",
        "turn": 1,
        "first_idx": 0,
        "active_idx": 0,
        "winner_id": None,
        "win_reason": "",
        "stats_recorded": False,
        "match_stats": {},
        "unseen_achievements": {},
        "uid_seq": 0,
        "event_seq": 0,
        "events": [],
        "market_deck": market_deck,
        "market": [],
        "pool": ge._empty_pool(),
        "turn_totals": ge._empty_turn_totals(),
        "turn_flags": {"exiled": False, "discarded": False},
        "exiled_this_turn": [],
        "players": [],
        "log": [],
        "campaign": {
            "chapter_id": CHAPTER_ID_1,
            "act_id": aid,
            "difficulty": diff,
            "boss_id": act["boss_id"],
            "boss_name": act["boss_name"],
            "boss_initials": act["boss_initials"],
            "boss_title": act["boss_title"],
            "location_name": act["location_name"],
            "board_id": act["board_id"],
            "portrait_key": act["portrait_key"],
            "phase": 1,
            "phase2_triggered": False,
            "passive_title": cfg["passive_title"],
            "passive_short": cfg["passive_short"],
            "passive_desc": cfg["passive_desc"],
            "bars_respawn_in": 0,
            "blood_stacks": 0,
            "blood_heal_stacks": 0,
            "triggered_lines": [],
            "dialog": None,
        },
    }

    ge._refill_market(state)

    human = ge._make_player(state, user_id, user_name, is_bot=False)
    human["max_sanity"] = cards_db.STARTING_SANITY
    boss = ge._make_player(state, ge.BOT_USER_ID, act["boss_name"], is_bot=True)
    boss["sanity"] = int(cfg["boss_hp"])
    boss["max_sanity"] = int(cfg["boss_hp"])
    state["players"].extend([human, boss])

    # Настройка стартового стола / колоды каждого босса
    if aid == 1:
        bars = ge._make_instance(state, cfg["bars_card_id"])
        boss["locations"].append(bars)
    elif aid == 2:
        pyre = ge._make_instance(state, cfg["pyre_card_id"])
        boss["locations"].append(pyre)
    elif aid == 3:
        # Заменяем 2 Последователей в колоде Торна на «Клятву катакомб»
        replaced = 0
        for inst in boss["deck"]:
            if inst["card_id"] == "starter_follower" and replaced < int(cfg.get("oaths_count", 2)):
                inst["card_id"] = "cmp_catacomb_oath"
                replaced += 1
        random.shuffle(boss["deck"])
    elif aid == 4:
        # В Фазе I 5-й слот Рынка занят «Печатью затмения»
        if len(state["market"]) >= ge.MARKET_SIZE:
            removed_m = state["market"].pop()
            state["market_deck"].insert(0, removed_m["card_id"])
        state["market"].append(ge._make_instance(state, "cmp_eclipse_seal"))

    # В PvE-кампании игрок всегда начинает первым с полной рукой из 5 карт (честно против асимметричных боссов)
    ge._draw_cards(human, 5)
    ge._draw_cards(boss, 5)

    diff_ru = "Кошмар" if diff == "nightmare" else "Обычная"
    ge._add_log(
        state,
        f"Кампания · Акт {aid} «{act['location_name']}» ({diff_ru}). Противник: {act['boss_name']} ({boss['sanity']} HP).",
    )
    ge._add_turn_header(state, human)
    _set_dialog(state, "start", act["dialog"]["start"], once=True)
    return state


def on_location_destroyed(
    state: dict[str, Any],
    owner: dict[str, Any],
    destroyed_inst: dict[str, Any],
) -> bool:
    """Возвращает True, если локация НЕ должна уходить в сброс (исчезает по правилу босса)."""
    cmp = state.get("campaign")
    if not cmp or not owner.get("is_bot"):
        return False
    card = get_campaign_card(destroyed_inst["card_id"])
    if not card or not card.get("vanish_on_destroy"):
        return False
    if cmp["act_id"] == 1:
        act = ACTS_BY_ID[1]
        cfg = act[cmp["difficulty"]]
        cmp["bars_respawn_in"] = int(cfg["bars_respawn_turns"])
        _set_dialog(state, "bars_broken", act["dialog"]["bars_broken"], once=True)
        return True
    return False


def on_card_exiled(state: dict[str, Any], actor: dict[str, Any]) -> None:
    """Акт III: каждое изгнание или жертва игрока заряжает «Кровь на алтаре» босса."""
    cmp = state.get("campaign")
    if not cmp or cmp["act_id"] != 3 or actor.get("is_bot"):
        return
    act = ACTS_BY_ID[3]
    cfg = act[cmp["difficulty"]]
    cmp["blood_stacks"] = min(6, int(cmp.get("blood_stacks", 0)) + 1)
    if int(cfg.get("blood_heal", 0)) > 0:
        cmp["blood_heal_stacks"] = min(6, int(cmp.get("blood_heal_stacks", 0)) + int(cfg["blood_heal"]))
    _set_dialog(state, "blood_trigger", act["dialog"]["blood_trigger"], once=True)


def on_card_played(state: dict[str, Any], actor: dict[str, Any], card: dict[str, Any]) -> None:
    """Пасхалки-реплики босса на знаковые карты игрока."""
    cmp = state.get("campaign")
    if not cmp or actor.get("is_bot") or state.get("_sim"):
        return
    act = ACTS_BY_ID.get(int(cmp["act_id"]))
    if not act:
        return
    eggs = act.get("dialog", {}).get("easter_eggs") or {}
    cid = card.get("id", "")
    if cid in eggs:
        _set_dialog(state, f"egg_{cid}", eggs[cid], once=True)


def on_before_player_damage(
    state: dict[str, Any],
    attacker: dict[str, Any],
    target: dict[str, Any],
    dmg: int,
) -> int:
    """Акт IV: урон не может перепрыгнуть порог перехода в Фазу II за один удар."""
    cmp = state.get("campaign")
    if not cmp or cmp["act_id"] != 4 or not target.get("is_bot") or cmp.get("phase2_triggered"):
        return dmg
    cfg = ACTS_BY_ID[4][cmp["difficulty"]]
    p2_hp = int(cfg["phase2_hp"])
    if target["sanity"] > p2_hp and (target["sanity"] - dmg) < p2_hp:
        return max(0, target["sanity"] - p2_hp)
    return dmg


def on_after_player_damage(state: dict[str, Any], target: dict[str, Any]) -> None:
    """Реакция босса на низкое HP и перелом Фазы II в Акте IV."""
    import game_engine as ge

    cmp = state.get("campaign")
    if not cmp or not target.get("is_bot"):
        return
    aid = int(cmp["act_id"])
    act = ACTS_BY_ID[aid]
    cfg = act[cmp["difficulty"]]

    # Акт IV: переход во 2-ю фазу!
    if aid == 4 and not cmp.get("phase2_triggered") and target["sanity"] <= int(cfg["phase2_hp"]) and target["sanity"] > 0:
        cmp["phase2_triggered"] = True
        cmp["phase"] = 2
        cmp["boss_name"] = act["phase2_name"]
        cmp["boss_title"] = act["phase2_title"]
        cmp["portrait_key"] = act["phase2_portrait_key"]
        cmp["passive_title"] = "Дыхание затмения"
        cmp["passive_short"] = (
            "Фаза II: Вы +2 / Босс +3 Урон"
            if cmp["difficulty"] == "nightmare"
            else "Фаза II: оба +2 Урон/ход"
        )
        target["name"] = act["phase2_name"]

        # Сносим все локации на обоих столах
        for pl in state["players"]:
            for loc in pl["locations"]:
                loc["hp"] = loc["max_hp"]
                loc["combo_triggered"] = False
                pl["discard"].append(loc)
            pl["locations"] = []

        # Разбиваем «Печать затмения» и открываем 5-й слот Рынка
        state["market"] = [m for m in state["market"] if m["card_id"] != "cmp_eclipse_seal"]
        ge._refill_market(state)

        ge._add_log(
            state,
            "ФАЗА II: Маска Блэквуда стекает! Все локации разрушены, Печать затмения разбита — 5-й слот Рынка открыт!",
        )
        ge._emit_event(
            state,
            "destroy_loc",
            target,
            card=CAMPAIGN_CARDS["cmp_eclipse_seal"],
            summary="Фаза II · Пробуждение Безликого!",
        )
        _set_dialog(
            state,
            "phase2",
            act["dialog"]["phase2"],
            speaker=act["phase2_name"],
            portrait_key=act["phase2_portrait_key"],
            title="Фаза II · Пробуждение",
            tone="twist",
            once=True,
        )
        return

    # Обычная реакция босса на низкий рассудок
    if 0 < target["sanity"] <= 16:
        low_txt = act["dialog"].get("low_hp")
        if low_txt:
            _set_dialog(state, "low_hp", low_txt, once=True)


def on_turn_end(state: dict[str, Any], ending_player: dict[str, Any], opp: dict[str, Any]) -> None:
    """Эффекты конца хода: проклятия в руке игрока (Акт II) и подкидывание проклятия боссом (Акт II)."""
    import game_engine as ge

    cmp = state.get("campaign")
    if not cmp or state["status"] != "active":
        return
    aid = int(cmp["act_id"])
    act = ACTS_BY_ID[aid]
    cfg = act[cmp["difficulty"]]

    if aid == 2:
        if not ending_player.get("is_bot"):
            # Проклятия, оставшиеся в руке игрока в конце хода, бьют по рассудку!
            total_curse_dmg = 0
            curse_card_obj = None
            for inst in ending_player["hand"]:
                c = get_campaign_card(inst["card_id"])
                if c and c.get("is_curse"):
                    total_curse_dmg += int(c.get("curse_dmg", 2))
                    curse_card_obj = c
            if total_curse_dmg > 0:
                ending_player["sanity"] = max(0, ending_player["sanity"] - total_curse_dmg)
                ge._add_log(
                    state,
                    f"Проклятие «{curse_card_obj['name']}» в руке наносит {total_curse_dmg} урона! Рассудок {ending_player['name']}: {ending_player['sanity']}.",
                )
                ge._emit_event(
                    state,
                    "attack_player",
                    opp,
                    card=curse_card_obj,
                    summary=f"Шёпот из руки: -{total_curse_dmg} рассудка",
                    extra={"dmg": total_curse_dmg, "target_id": ending_player["user_id"], "target_name": ending_player["name"]},
                )
                if ending_player["sanity"] <= 0:
                    state["status"] = "finished"
                    state["winner_id"] = opp["user_id"]
                    state["win_reason"] = "sanity"
                    ge._add_log(state, f"{opp['name']} сводит соперника с ума шёпотом!")
                    on_match_finished(state)
        else:
            # В конце хода босса Эзра Кроу подкидывает проклятие в сброс игрока
            every_n = int(cfg["curse_every_n_turns"])
            turn = int(state.get("turn", 1))
            if turn >= 2 and (turn % every_n == 0):
                curse_inst = ge._make_instance(state, cfg["curse_card_id"])
                opp["discard"].append(curse_inst)
                c_obj = CAMPAIGN_CARDS[cfg["curse_card_id"]]
                ge._add_log(state, f"{ending_player['name']} замешивает вам в сброс проклятие «{c_obj['name']}»!")
                ge._emit_event(
                    state,
                    "discard",
                    ending_player,
                    card=c_obj,
                    summary="Проклятие в ваш сброс",
                )
                _set_dialog(state, "curse_added", act["dialog"]["curse_added"], once=True)


def on_turn_start(state: dict[str, Any], active_player: dict[str, Any], opp: dict[str, Any]) -> None:
    """Эффекты начала хода босса/игрока (восстановление решёток, костёр, алтарь крови, фазы затмения)."""
    import game_engine as ge

    cmp = state.get("campaign")
    if not cmp or state["status"] != "active":
        return
    aid = int(cmp["act_id"])
    act = ACTS_BY_ID[aid]
    cfg = act[cmp["difficulty"]]
    is_boss = bool(active_player.get("is_bot"))

    # Акт I: восстановление «Решёток изолятора»
    if aid == 1 and is_boss:
        has_bars = any(loc["card_id"] == cfg["bars_card_id"] for loc in active_player["locations"])
        if not has_bars and int(cmp.get("bars_respawn_in", 0)) > 0:
            cmp["bars_respawn_in"] = int(cmp["bars_respawn_in"]) - 1
            if cmp["bars_respawn_in"] <= 0:
                bars = ge._make_instance(state, cfg["bars_card_id"])
                active_player["locations"].append(bars)
                c_obj = CAMPAIGN_CARDS[cfg["bars_card_id"]]
                ge._add_log(state, f"Пассивка «{cfg['passive_title']}»: «{c_obj['name']}» вновь запирают коридор!")
                ge._emit_event(state, "play", active_player, card=c_obj, summary="Решётки восстановлены!", extra={"is_location": True})
                _set_dialog(state, "bars_respawn", act["dialog"]["bars_respawn"], once=True)

    # Акт II: «Костёр из рукописей» сжигает самую дешёвую карту на Рынке (≤6)
    elif aid == 2 and is_boss:
        has_pyre = any(loc["card_id"] == cfg["pyre_card_id"] for loc in active_player["locations"])
        if has_pyre:
            burnable = [
                m for m in state["market"]
                if not ge._card(state, m["card_id"]).get("unbuyable")
                and ge._card(state, m["card_id"])["cost"] <= ge.MAX_EXILE_MARKET_COST
            ]
            if burnable:
                cheapest = min(burnable, key=lambda m: ge._card(state, m["card_id"])["cost"])
                state["market"].remove(cheapest)
                c_burned = ge._card(state, cheapest["card_id"])
                ge._record_exile(state, active_player, cheapest)
                ge._refill_market(state)
                ge._add_log(state, f"Локация «{CAMPAIGN_CARDS[cfg['pyre_card_id']]['name']}» сжигает с Рынка «{c_burned['name']}».")
                ge._emit_event(state, "trash", active_player, card=c_burned, summary="Сожжено в камине", extra={"zone": "market"})
                _set_dialog(state, "pyre_burn", act["dialog"]["pyre_burn"], once=True)
                ge._check_market_exhausted(state)

    # Акт III: «Кровь на алтаре» — накопленные изгнания игрока превращаются в урон/отхил босса
    elif aid == 3 and is_boss:
        stacks = int(cmp.get("blood_stacks", 0))
        h_stacks = int(cmp.get("blood_heal_stacks", 0))
        if stacks > 0 or h_stacks > 0:
            cmp["blood_stacks"] = 0
            cmp["blood_heal_stacks"] = 0
            eff = _eff(madness=stacks, heal=h_stacks)
            parts, healed = ge._apply_effect(state, active_player, opp, eff, cfg["passive_title"], prefix="Алтарь")
            if parts:
                ge._emit_event(
                    state,
                    "combo",
                    active_player,
                    card=CAMPAIGN_CARDS["cmp_catacomb_oath"],
                    summary=" · ".join(parts),
                    extra={"healed": healed},
                )

    # Акт IV: Печать в Фазе I / Дыхание затмения в Фазе II
    elif aid == 4:
        if cmp.get("phase", 1) == 1 and is_boss:
            has_seal = any(m["card_id"] == "cmp_eclipse_seal" for m in state["market"])
            if has_seal:
                heal_amt = int(cfg["seal_heal"])
                parts, healed = ge._apply_effect(state, active_player, opp, _eff(heal=heal_amt), "Печать затмения", prefix="Печать")
                if parts:
                    ge._emit_event(
                        state,
                        "location_tick",
                        active_player,
                        card=CAMPAIGN_CARDS["cmp_eclipse_seal"],
                        summary=" · ".join(parts),
                        extra={"healed": healed},
                    )
                    if int(state.get("turn", 1)) >= 3:
                        _set_dialog(state, "seal_tick", act["dialog"]["seal_tick"], once=True)
        elif cmp.get("phase", 1) == 2:
            bonus_mad = int(cfg["p2_boss_mad"] if is_boss else cfg["p2_player_mad"])
            parts, _ = ge._apply_effect(state, active_player, opp, _eff(madness=bonus_mad), "Дыхание затмения", prefix="Затмение")
            if parts:
                ge._emit_event(
                    state,
                    "combo",
                    active_player,
                    card=None,
                    summary=f"Дыхание затмения: +{bonus_mad} Урон",
                )
            if is_boss and cfg.get("p2_boss_burn_market"):
                burnable = [
                    m for m in state["market"]
                    if not ge._card(state, m["card_id"]).get("unbuyable")
                    and ge._card(state, m["card_id"])["cost"] <= ge.MAX_EXILE_MARKET_COST
                ]
                if burnable:
                    top_m = max(burnable, key=lambda m: ge._card(state, m["card_id"])["cost"])
                    state["market"].remove(top_m)
                    c_b = ge._card(state, top_m["card_id"])
                    ge._record_exile(state, active_player, top_m)
                    ge._refill_market(state)
                    ge._add_log(state, f"Безликий стирает с Рынка «{c_b['name']}».")
                    ge._emit_event(state, "trash", active_player, card=c_b, summary="Стёрто с Рынка", extra={"zone": "market"})
                    ge._check_market_exhausted(state)


def on_match_finished(state: dict[str, Any]) -> None:
    """Финальная реплика босса при победе или поражении."""
    cmp = state.get("campaign")
    if not cmp or state.get("_sim"):
        return
    aid = int(cmp["act_id"])
    act = ACTS_BY_ID[aid]
    human_won = int(state.get("winner_id") or 0) > 0
    key = "victory" if human_won else "defeat"
    txt = act["dialog"].get(key, "")
    if txt:
        _set_dialog(state, key, txt, once=False)


def get_campaign_public_payload(state: dict[str, Any], boss_portraits: dict[str, str] | None = None) -> dict[str, Any] | None:
    cmp = state.get("campaign")
    if not cmp:
        return None
    aid = int(cmp["act_id"])
    act = ACTS_BY_ID[aid]
    portraits = boss_portraits or {}
    dlg = cmp.get("dialog")
    dlg_out = None
    if isinstance(dlg, dict):
        dlg_out = {
            **dlg,
            "portrait_url": portraits.get(dlg.get("portrait_key", ""), ""),
        }

    # Динамический статус пассивки для HUD
    status_pill = cmp["passive_short"]
    if aid == 1 and int(cmp.get("bars_respawn_in", 0)) > 0:
        n = int(cmp["bars_respawn_in"])
        status_pill = f"Решётки через {n} ход{'а' if n in (2, 3, 4) else ''}"
    elif aid == 3 and int(cmp.get("blood_stacks", 0)) > 0:
        status_pill = f"Алтарь заряжен: +{cmp['blood_stacks']} Урон"

    return {
        "chapter_id": cmp["chapter_id"],
        "act_id": aid,
        "difficulty": cmp["difficulty"],
        "boss_id": cmp["boss_id"],
        "boss_name": cmp["boss_name"],
        "boss_initials": cmp.get("boss_initials", "??"),
        "boss_title": cmp["boss_title"],
        "location_name": cmp["location_name"],
        "board_id": cmp["board_id"],
        "portrait_key": cmp["portrait_key"],
        "portrait_url": portraits.get(cmp["portrait_key"], ""),
        "phase": int(cmp.get("phase", 1)),
        "passive_title": cmp["passive_title"],
        "passive_short": status_pill,
        "passive_desc": cmp["passive_desc"],
        "story_outro": act["story_outro"],
        "has_next_act": aid < len(CHAPTER_1["acts"]),
        "dialog": dlg_out,
    }
