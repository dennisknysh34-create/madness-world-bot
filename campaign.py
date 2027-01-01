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
        "effect": _eff(madness=1, heal=1),
        "choices": [],
        "combo": dict(_ZERO_EFF),
        "combo_req": "faction",
        "sacrifice": dict(_ZERO_EFF),
        "defense": 4,
        "guardian": True,
        "vanish_on_destroy": True,
        "art_fallback": "inv_asylum_ward",
        "custom_desc": "Страж (4). После разрушения не уходит в сброс, а вновь запирается через 3 хода босса.",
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
        "defense": 5,
        "guardian": True,
        "vanish_on_destroy": True,
        "art_fallback": "cmp_iron_bars",
        "custom_desc": "Страж (5). После разрушения вновь запирается через 2 хода босса.",
    },
    "cmp_ether_dose": {
        "id": "cmp_ether_dose",
        "name": "Доза эфира",
        "faction": "investigator",
        "type": "entity",
        "cost": 2,
        "copies": 0,
        "icon": "🧪",
        "effect": _eff(influence=1, heal=1),
        "choices": [],
        "combo": dict(_ZERO_EFF),
        "combo_req": "faction",
        "sacrifice": _eff(madness=1),
        "defense": 0,
        "guardian": False,
        "art_fallback": "inv_med_student",
        "custom_desc": "Особая карта Доктора Вэнса. Восстанавливает рассудок и даёт влияние.",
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
        "curse_oneshot": True,
        "art_fallback": "starter_whisper",
        "custom_desc": "Одноразовое проклятие · Если остаётся в руке в конце хода — наносит 2 урона и сгорает в изгнание. Можно сбросить прокруткой или изгнать без урона.",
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
        "curse_oneshot": True,
        "art_fallback": "cmp_floorboard_whisper",
        "custom_desc": "Одноразовое проклятие · Если остаётся в руке в конце хода — наносит 3 урона и сгорает в изгнание. Можно сбросить прокруткой или изгнать без урона.",
    },
    "cmp_manuscript_pyre": {
        "id": "cmp_manuscript_pyre",
        "name": "Костёр из рукописей",
        "faction": "investigator",
        "type": "location",
        "cost": 4,
        "copies": 0,
        "icon": "🔥",
        "effect": dict(_ZERO_EFF),
        "choices": [],
        "combo": dict(_ZERO_EFF),
        "combo_req": "faction",
        "sacrifice": dict(_ZERO_EFF),
        "defense": 3,
        "guardian": False,
        "pyre_curse_source": True,
        "art_fallback": "inv_library",
        "custom_desc": "Локация (3). Пока горит на столе, в конце хода босса замешивает вам в сброс одноразовый «Шёпот из-под половиц» (-2).",
    },
    "cmp_manuscript_pyre_nm": {
        "id": "cmp_manuscript_pyre_nm",
        "name": "Камин хранилища",
        "faction": "investigator",
        "type": "location",
        "cost": 5,
        "copies": 0,
        "icon": "🔥",
        "effect": dict(_ZERO_EFF),
        "choices": [],
        "combo": dict(_ZERO_EFF),
        "combo_req": "faction",
        "sacrifice": dict(_ZERO_EFF),
        "defense": 4,
        "guardian": False,
        "pyre_curse_source": True,
        "art_fallback": "cmp_manuscript_pyre",
        "custom_desc": "Локация (4). Пока горит на столе, в конце хода босса замешивает вам в сброс одноразовый «Навязчивый шёпот» (-3).",
    },
    "cmp_charred_page": {
        "id": "cmp_charred_page",
        "name": "Обугленный лист",
        "faction": "investigator",
        "type": "entity",
        "cost": 2,
        "copies": 0,
        "icon": "📜",
        "effect": _eff(madness=1, loot=1),
        "choices": [],
        "combo": _eff(madness=1),
        "combo_req": "discarded",
        "sacrifice": dict(_ZERO_EFF),
        "defense": 0,
        "guardian": False,
        "art_fallback": "inv_pnakotic",
        "custom_desc": "Особая карта Эзры Кроу. Помогает перебирать архив и усиливается при сбросе.",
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
    "cmp_blood_chalice": {
        "id": "cmp_blood_chalice",
        "name": "Кровавая чаша",
        "faction": "cult",
        "type": "entity",
        "cost": 2,
        "copies": 0,
        "icon": "🍷",
        "effect": _eff(madness=1),
        "choices": [],
        "combo": _eff(madness=1, heal=1),
        "combo_req": "faction",
        "sacrifice": _eff(madness=2),
        "defense": 0,
        "guardian": False,
        "art_fallback": "cult_ritualist",
        "custom_desc": "Особая карта Малахии Торна. Питает культ уроном и восстановлением рассудка.",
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
        "custom_desc": "Блокирует 5-й слот Рынка и усиливает босса каждый ход. Рушится при переходе в Фазу II.",
    },
    "cmp_blackwood_notes": {
        "id": "cmp_blackwood_notes",
        "name": "Записки наставника",
        "faction": "investigator",
        "type": "entity",
        "cost": 2,
        "copies": 0,
        "icon": "📓",
        "effect": _eff(influence=1),
        "choices": [],
        "combo": _eff(loot=1),
        "combo_req": "faction",
        "sacrifice": dict(_ZERO_EFF),
        "defense": 0,
        "guardian": False,
        "art_fallback": "inv_book_of_eibon",
        "custom_desc": "Особая карта Тени Блэквуда. Аккуратная экономика и прокрутка в стиле наставника.",
    },
    "cmp_faceless_gaze": {
        "id": "cmp_faceless_gaze",
        "name": "Лик Безликого",
        "faction": "elder",
        "type": "entity",
        "cost": 6,
        "copies": 0,
        "icon": "👁️",
        "effect": _eff(madness=3, opp_discard=1),
        "choices": [],
        "combo": _eff(madness=2),
        "combo_req": "faction",
        "sacrifice": dict(_ZERO_EFF),
        "defense": 0,
        "guardian": False,
        "art_fallback": "eld_nyarlathotep",
        "custom_desc": "Пробуждается в колоде Безликого при переходе в Фазу II.",
    },
}

def get_campaign_card(card_id: str) -> dict[str, Any] | None:
    return CAMPAIGN_CARDS.get(card_id)


CAMPAIGN_REWARD_CARDS: dict[int, list[str]] = {
    1: ["cmp_iron_bars", "cmp_ether_dose"],
    2: ["cmp_manuscript_pyre", "cmp_charred_page", "cmp_floorboard_whisper"],
    3: ["cmp_catacomb_oath", "cmp_blood_chalice"],
    4: ["cmp_eclipse_seal", "cmp_blackwood_notes", "cmp_faceless_gaze"],
}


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
            "board_id": "board_cmp_ward",
            "board_fallback": "board_arkham",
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
                "boss_hp": 40,
                "bot_difficulty": "normal",
                "player_start_hand": 5,
                "bars_card_id": "cmp_iron_bars",
                "bars_respawn_turns": 3,
                "sig_cards": [("starter_follower", "cmp_ether_dose", 2)],
                "passive_title": "Запертое крыло",
                "passive_short": "Решётки (4 HP) · возврат 3х",
                "passive_desc": (
                    "Начинает со Стражем «Решётки изолятора» (4 HP, +1 Урон и +1 Рассудок). "
                    "После разрушения решётки снова запираются через 3 хода босса. В колоде босса — 2× «Доза эфира»."
                ),
            },
            "nightmare": {
                "boss_hp": 44,
                "bot_difficulty": "hard",
                "player_start_hand": 3,
                "bars_card_id": "cmp_iron_bars_nm",
                "bars_respawn_turns": 2,
                "sig_cards": [("starter_follower", "cmp_ether_dose", 2)],
                "passive_title": "Карантин крыла",
                "passive_short": "Решётки (5 HP) · возврат 2х",
                "passive_desc": (
                    "Начинает со Стражем «Стальные решётки» (5 HP, +1 Урон и +1 Рассудок), возврат через 2 хода босса. "
                    "В колоде босса — 2× «Доза эфира». Ваш 1-й ход — с 3 карт."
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
            "board_id": "board_cmp_archive",
            "board_fallback": "board_arkham",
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
                "boss_hp": 42,
                "bot_difficulty": "normal",
                "player_start_hand": 5,
                "pyre_card_id": "cmp_manuscript_pyre",
                "pyre_start_in_deck": False,
                "curse_card_id": "cmp_floorboard_whisper",
                "sig_cards": [("starter_whisper", "cmp_charred_page", 1)],
                "passive_title": "Костёр и шёпот",
                "passive_short": "Костёр (3 HP) → Шёпот (-2)",
                "passive_desc": (
                    "Пока на столе горит «Костёр из рукописей» (3 HP), в конце хода Кроу замешивает вам в сброс "
                    "одноразовый «Шёпот из-под половиц» (-2 рассудка в руке, затем сгорает). Разбейте Костёр — поток остановится."
                ),
            },
            "nightmare": {
                "boss_hp": 42,
                "bot_difficulty": "hard",
                "player_start_hand": 3,
                "pyre_card_id": "cmp_manuscript_pyre_nm",
                "pyre_start_in_deck": True,
                "curse_card_id": "cmp_floorboard_whisper_nm",
                "sig_cards": [("starter_whisper", "cmp_charred_page", 1)],
                "passive_title": "Пожар архива",
                "passive_short": "Камин (4 HP) → Шёпот (-3)",
                "passive_desc": (
                    "В стартовой колоде Кроу лежит «Камин хранилища» (4 HP) и «Обугленный лист». "
                    "Пока Камин горит на столе, в конце хода босс подкидывает одноразовый «Навязчивый шёпот» (-3 рассудка, затем сгорает). Ваш 1-й ход — с 3 карт."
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
            "board_id": "board_cmp_catacombs",
            "board_fallback": "board_cult",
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
                "boss_hp": 46,
                "bot_difficulty": "normal",
                "player_start_hand": 5,
                "oaths_count": 1,
                "blood_heal": 0,
                "sig_cards": [("starter_whisper", "cmp_blood_chalice", 2)],
                "passive_title": "Кровь на алтаре",
                "passive_short": "Ваше изгнание → +1 Урон боссу",
                "passive_desc": (
                    "За каждую карту, которую вы изгоняете или приносите в жертву в свой ход, "
                    "босс получает +1 Урон на следующем ходу. В колоде Торна — «Клятва катакомб» и 2× «Кровавая чаша»."
                ),
            },
            "nightmare": {
                "boss_hp": 44,
                "bot_difficulty": "madness",
                "player_start_hand": 3,
                "oaths_count": 1,
                "blood_heal": 1,
                "sig_cards": [("starter_whisper", "cmp_blood_chalice", 2)],
                "passive_title": "Жатва алтаря",
                "passive_short": "Ваше изгнание → +1 Урон, +1 HP",
                "passive_desc": (
                    "Каждая ваша изгнанная или принесённая в жертву карта даёт боссу +1 Урон и +1 Рассудок "
                    "в начале его хода. В колоде Торна — «Клятва катакомб» и 2× «Кровавая чаша». Ваш 1-й ход — с 3 карт."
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
            "board_id": "board_cmp_cliff",
            "board_fallback": "board_rlyeh",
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
                "boss_hp": 48,
                "bot_difficulty": "normal",
                "player_start_hand": 5,
                "phase2_hp": 24,
                "seal_heal": 1,
                "seal_mad": 1,
                "p2_player_mad": 0,
                "p2_boss_mad": 3,
                "p2_gaze_count": 1,
                "p2_boss_burn_market": False,
                "sig_cards": [("starter_follower", "cmp_blackwood_notes", 2)],
                "passive_title": "Две маски затмения",
                "passive_short": "Фаза I: Печать (+1/+1) · Фаза II на 24 HP",
                "passive_desc": (
                    "Фаза I: «Печать затмения» занимает 5-й слот Рынка (+1 Урон и +1 Рассудок боссу/ход). "
                    "На 24 HP все локации и печать рушатся — в Фазе II Безликий получает +3 Урона каждый ход и «Лик Безликого» на верх колоды."
                ),
            },
            "nightmare": {
                "boss_hp": 52,
                "bot_difficulty": "madness",
                "player_start_hand": 3,
                "phase2_hp": 26,
                "seal_heal": 2,
                "seal_mad": 1,
                "p2_player_mad": 0,
                "p2_boss_mad": 4,
                "p2_gaze_count": 2,
                "p2_boss_burn_market": False,
                "sig_cards": [("starter_follower", "cmp_blackwood_notes", 2)],
                "passive_title": "Расколотый рассудок",
                "passive_short": "Фаза I: Печать (+1/+2) · Фаза II на 26 HP",
                "passive_desc": (
                    "Фаза I: «Печать затмения» закрывает 5-й слот Рынка (+1 Урон и +2 Рассудка боссу/ход). "
                    "На 26 HP все локации рушатся — Безликий получает +4 Урона/ход и 2× «Лик Безликого» на верх колоды. Ваш 1-й ход — с 3 карт."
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
        return False, f"Сначала пройдите Акт {aid - 1}"
    return True, ""


def build_campaign_collection_cards(progress: dict[str, Any]) -> tuple[list[dict[str, Any]], int, int]:
    """Возвращает коллекционные карты кампании (открываются за прохождение акта на Обычной; закрытые замаскированы)."""
    ch = progress["chapters"][CHAPTER_ID_1]
    out: list[dict[str, Any]] = []
    unlocked_cnt = 0
    total_cnt = 0

    for a in CHAPTER_1["acts"]:
        aid = int(a["act_id"])
        act_done = bool(ch["normal"].get(str(aid)) or ch["nightmare"].get(str(aid)))
        cids = CAMPAIGN_REWARD_CARDS.get(aid, [])
        for idx, cid in enumerate(cids):
            total_cnt += 1
            if not act_done:
                out.append(
                    {
                        "uid": f"cat_cmp_locked_{aid}_{idx}",
                        "card_id": "",
                        "unlocked": False,
                        "campaign_act": aid,
                        "is_campaign_card": True,
                    }
                )
                continue

            card = CAMPAIGN_CARDS.get(cid)
            if not card:
                continue
            unlocked_cnt += 1
            f_key = str(card.get("faction") or "starter")
            f_info = cards_db.FACTIONS.get(f_key, cards_db.FACTIONS["starter"])
            sac = dict(card.get("sacrifice") or {})
            out.append(
                {
                    "uid": f"cat_cmp_{cid}",
                    "card_id": cid,
                    "unlocked": True,
                    "campaign_act": aid,
                    "campaign_boss": a["boss_name"],
                    "is_campaign_card": True,
                    "name": str(card.get("name") or cid),
                    "faction": f_key,
                    "faction_name": f_info["name"],
                    "faction_color": f_info["color"],
                    "type": str(card.get("type") or "entity"),
                    "cost": int(card.get("cost") or 0),
                    "defense": int(card.get("defense") or 0),
                    "guardian": bool(card.get("guardian", False)),
                    "effect": dict(card.get("effect") or {}),
                    "choices": list(card.get("choices") or []),
                    "combo": dict(card.get("combo") or {}),
                    "combo_req": str(card.get("combo_req") or "faction"),
                    "sacrifice": sac,
                    "has_sacrifice": any(int(v or 0) > 0 for v in sac.values()),
                    "is_curse": bool(card.get("is_curse", False)),
                    "is_seal": bool(card.get("is_seal", False)),
                    "unbuyable": bool(card.get("unbuyable", False)),
                    "unplayable": bool(card.get("unplayable", False)),
                    "custom_desc": str(card.get("custom_desc") or ""),
                }
            )
    return out, unlocked_cnt, total_cnt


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

    # Трофейные поля боя кампании открываются строго за прохождение соответствующего акта на Кошмаре
    unlocked_boards: list[str] = []
    acts_out: list[dict[str, Any]] = []
    for a in CHAPTER_1["acts"]:
        aid = int(a["act_id"])
        u_norm, lock_norm = is_act_unlocked(progress, aid, "normal")
        u_nm, lock_nm = is_act_unlocked(progress, aid, "nightmare")
        norm_completed = bool(ch["normal"].get(str(aid)))
        nm_completed = bool(ch["nightmare"].get(str(aid)))
        if nm_completed:
            unlocked_boards.append(a["board_id"])
        # Анти-спойлер: пока акт не открыт на Обычной (и не пройден), скрываем босса, портрет, локацию и пассивку
        revealed = bool(u_norm or norm_completed)
        vid = videos.get(a["video_key"], {}) if revealed else {}
        if revealed:
            acts_out.append(
                {
                    "act_id": aid,
                    "is_free": bool(a.get("is_free", False)),
                    "revealed": True,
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
                        "completed": norm_completed,
                    },
                    "nightmare": {
                        "boss_hp": a["nightmare"]["boss_hp"],
                        "passive_title": a["nightmare"]["passive_title"],
                        "passive_short": a["nightmare"]["passive_short"],
                        "passive_desc": a["nightmare"]["passive_desc"],
                        "unlocked": u_nm,
                        "lock_reason": lock_nm,
                        "completed": nm_completed,
                    },
                }
            )
        else:
            acts_out.append(
                {
                    "act_id": aid,
                    "is_free": bool(a.get("is_free", False)),
                    "revealed": False,
                    "boss_id": f"locked_act_{aid}",
                    "boss_name": "Неизвестный противник",
                    "boss_initials": "?",
                    "boss_title": "",
                    "location_name": "Скрытая глава",
                    "board_id": a["board_id"],
                    "portrait_url": "",
                    "video_url": "",
                    "video_poster": "",
                    "story_intro": "",
                    "story_outro": "",
                    "normal": {
                        "boss_hp": 0,
                        "passive_title": "",
                        "passive_short": "",
                        "passive_desc": "",
                        "unlocked": False,
                        "lock_reason": lock_norm,
                        "completed": False,
                    },
                    "nightmare": {
                        "boss_hp": 0,
                        "passive_title": "",
                        "passive_short": "",
                        "passive_desc": "",
                        "unlocked": False,
                        "lock_reason": lock_nm,
                        "completed": False,
                    },
                }
            )

    col_cards, col_unlocked, col_total = build_campaign_collection_cards(progress)
    return {
        "chapter_id": CHAPTER_ID_1,
        "title": CHAPTER_1["title"],
        "subtitle": CHAPTER_1["subtitle"],
        "description": CHAPTER_1["description"],
        "free_preview": CAMPAIGN_FREE_PREVIEW,
        "normal_done": norm_done,
        "nightmare_done": nm_done,
        "total_acts": len(CHAPTER_1["acts"]),
        "unlocked_boards": unlocked_boards,
        "collection_cards": col_cards,
        "unlocked_cards_count": col_unlocked,
        "total_cards_count": col_total,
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
            "board_fallback": act.get("board_fallback", "board_arkham"),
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
        if cfg.get("pyre_start_in_deck"):
            boss["deck"].append(pyre)
        else:
            boss["locations"].append(pyre)
    elif aid == 3:
        replaced = 0
        for inst in boss["deck"]:
            if inst["card_id"] == "starter_follower" and replaced < int(cfg.get("oaths_count", 1)):
                inst["card_id"] = "cmp_catacomb_oath"
                replaced += 1
    elif aid == 4:
        # В Фазе I 5-й слот Рынка занят «Печатью затмения»
        if len(state["market"]) >= ge.MARKET_SIZE:
            removed_m = state["market"].pop()
            state["market_deck"].insert(0, removed_m["card_id"])
        state["market"].append(ge._make_instance(state, "cmp_eclipse_seal"))

    # Вставляем фирменные карты босса в его стартовую колоду
    for old_cid, new_cid, count in cfg.get("sig_cards") or ():
        done = 0
        for inst in boss["deck"]:
            if inst["card_id"] == old_cid and done < int(count):
                inst["card_id"] = new_cid
                done += 1
    random.shuffle(boss["deck"])

    # Обычная: игрок стартует с 5 карт (мягкая фора); Кошмар: стандартные 3 карты на 1-й ход!
    p_start = int(cfg.get("player_start_hand", 3 if diff == "nightmare" else 5))
    ge._draw_cards(human, p_start)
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
        p2_bmad = int(cfg.get("p2_boss_mad", 3))
        cmp["passive_short"] = f"Фаза II: Безликий +{p2_bmad} Урон/ход"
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

        # Пробуждаем «Лик Безликого» на верху колоды босса
        gaze_cnt = int(cfg.get("p2_gaze_count", 1))
        for _ in range(gaze_cnt):
            target["deck"].append(ge._make_instance(state, "cmp_faceless_gaze"))

        ge._add_log(
            state,
            f"ФАЗА II: Маска Блэквуда стекает! Все локации и Печать разрушены — Безликий пробуждает «Лик Безликого» (×{gaze_cnt})!",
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
            # Одноразовые проклятия, оставшиеся в руке игрока в конце хода, бьют по рассудку и сгорают в изгнание!
            total_curse_dmg = 0
            curse_card_obj = None
            burned_curses = []
            for inst in list(ending_player["hand"]):
                c = get_campaign_card(inst["card_id"])
                if c and c.get("is_curse"):
                    total_curse_dmg += int(c.get("curse_dmg", 2))
                    curse_card_obj = c
                    if c.get("curse_oneshot", True):
                        burned_curses.append(inst)
            for inst in burned_curses:
                ending_player["hand"].remove(inst)
                ge._record_exile(state, ending_player, inst)
            if total_curse_dmg > 0:
                ending_player["sanity"] = max(0, ending_player["sanity"] - total_curse_dmg)
                ge._add_log(
                    state,
                    f"Проклятие «{curse_card_obj['name']}» в руке наносит {total_curse_dmg} урона и сгорает! Рассудок {ending_player['name']}: {ending_player['sanity']}.",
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
            # Единая механика Акта II: пока «Костёр / Камин» горит на столе, босс подкидывает 1 одноразовый Шёпот в сброс игрока
            has_pyre = any(loc["card_id"] == cfg["pyre_card_id"] for loc in ending_player["locations"])
            if has_pyre:
                curse_inst = ge._make_instance(state, cfg["curse_card_id"])
                opp["discard"].append(curse_inst)
                c_obj = CAMPAIGN_CARDS[cfg["curse_card_id"]]
                pyre_obj = CAMPAIGN_CARDS[cfg["pyre_card_id"]]
                ge._add_log(state, f"«{pyre_obj['name']}» замешивает вам в сброс «{c_obj['name']}»!")
                ge._emit_event(
                    state,
                    "discard",
                    ending_player,
                    card=c_obj,
                    summary="Шёпот в ваш сброс",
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

    # Акт II: единая механика Костра работает в on_turn_end (без сжигания Рынка)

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
                heal_amt = int(cfg.get("seal_heal", 1))
                mad_amt = int(cfg.get("seal_mad", 0))
                parts, healed = ge._apply_effect(
                    state,
                    active_player,
                    opp,
                    _eff(madness=mad_amt, heal=heal_amt),
                    "Печать затмения",
                    prefix="Печать",
                )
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
            bonus_mad = int(cfg.get("p2_boss_mad", 3) if is_boss else cfg.get("p2_player_mad", 0))
            if bonus_mad > 0:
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


def get_campaign_public_payload(
    state: dict[str, Any],
    boss_portraits: dict[str, str] | None = None,
    act_videos: dict[str, dict[str, str]] | None = None,
) -> dict[str, Any] | None:
    cmp = state.get("campaign")
    if not cmp:
        return None
    aid = int(cmp["act_id"])
    act = ACTS_BY_ID[aid]
    portraits = boss_portraits or {}
    videos = act_videos or {}
    vid = videos.get(act.get("video_key", ""), {})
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
        "board_fallback": cmp.get("board_fallback", act.get("board_fallback", "board_arkham")),
        "portrait_key": cmp["portrait_key"],
        "portrait_url": portraits.get(cmp["portrait_key"], ""),
        "phase": int(cmp.get("phase", 1)),
        "passive_title": cmp["passive_title"],
        "passive_short": status_pill,
        "passive_desc": cmp["passive_desc"],
        "story_outro": act["story_outro"],
        "has_next_act": aid < len(CHAPTER_1["acts"]),
        "board_unlocked_now": bool(cmp.get("board_unlocked_now", False)),
        "cards_unlocked_now": int(cmp.get("cards_unlocked_now", 0)),
        "video_url": vid.get("url", ""),
        "video_poster": vid.get("poster", ""),
        "dialog": dlg_out,
    }
