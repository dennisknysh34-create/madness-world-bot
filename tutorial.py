"""Интерактивное обучение «Миры Безумия» (3 курса с профессором Стерлингом Блэквудом)."""
from __future__ import annotations

import random
from typing import Any

from cards_db import (
    DEFAULT_RULESET,
    STAPLE_CARD_ID,
    build_market_deck_ids,
    get_card,
)
import game_engine as ge

VALID_TUTORIAL_LESSONS = (1, 2, 3)

TUTORIAL_META: dict[int, dict[str, Any]] = {
    1: {
        "id": 1,
        "slug": "basic",
        "title": "Первый ритуал",
        "subtitle": "Базовый курс · 3 хода",
        "desc": "Влияние, Урон, покупка с Рынка в Сброс, выбор «ИЛИ», Локации, комбо фракций и пробой Стража.",
        "reward": "Ачивка «Первый ритуал»",
    },
    2: {
        "id": 2,
        "slug": "advanced",
        "title": "Тайные приёмы",
        "subtitle": "Продвинутый курс · 3 хода",
        "desc": "Очистка из руки, сброса и с рынка (≤6), пул Добора и Прокрутки, кража карт, все 4 типа комбо и Жертвы.",
        "reward": "Шаг к «Выпускнику Мискатоника»",
    },
    3: {
        "id": 3,
        "slug": "exam",
        "title": "Испытание Аркхэма",
        "subtitle": "Экзамен · 50 HP против ИИ",
        "desc": "Полноценная партия против ИИ «Обычный» с живым тактическим советником и разбором боя.",
        "reward": "Титул «Выпускник Мискатоника» (за все 3 курса)",
    },
}


def normalize_lesson_id(raw: Any) -> int:
    if isinstance(raw, str):
        s = raw.strip().lower()
        if s in ("1", "basic"):
            return 1
        if s in ("2", "advanced"):
            return 2
        if s in ("3", "exam"):
            return 3
    try:
        v = int(raw)
        if v in VALID_TUTORIAL_LESSONS:
            return v
    except Exception:
        pass
    return 1


def _make_inst(state: dict[str, Any], card_id: str) -> dict[str, Any]:
    return ge._make_instance(state, card_id)


def _base_tutorial_state(
    code: str,
    lesson_id: int,
    user_id: int,
    user_name: str,
    opp_name: str,
    me_sanity: int,
    opp_sanity: int,
    bot_difficulty: str = "normal",
) -> dict[str, Any]:
    market_deck = build_market_deck_ids(DEFAULT_RULESET)
    random.shuffle(market_deck)
    state: dict[str, Any] = {
        "code": code.upper(),
        "mode": "tutorial",
        "tutorial_lesson": lesson_id,
        "tutorial_step_ack": False,
        "tutorial_metrics": {
            "combos": 0,
            "trashed": 0,
            "sacrificed": 0,
            "late_cheap_buys": 0,
            "used_loot": 0,
        },
        "ruleset": DEFAULT_RULESET,
        "bot_difficulty": bot_difficulty,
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
    }
    me = {
        "user_id": user_id,
        "name": (user_name or "Игрок").strip()[:30],
        "is_bot": False,
        "sanity": me_sanity,
        "deck": [],
        "hand": [],
        "in_play": [],
        "locations": [],
        "discard": [],
        "pending_discard": 0,
        "pending_self_discard": 0,
        "exiled_count": 0,
    }
    opp = {
        "user_id": ge.BOT_USER_ID,
        "name": opp_name,
        "is_bot": True,
        "sanity": opp_sanity,
        "deck": [],
        "hand": [],
        "in_play": [],
        "locations": [],
        "discard": [],
        "pending_discard": 0,
        "pending_self_discard": 0,
        "exiled_count": 0,
    }
    state["players"] = [me, opp]
    return state


def create_tutorial_state(code: str, lesson_id: int, user_id: int, user_name: str) -> dict[str, Any]:
    lid = normalize_lesson_id(lesson_id)

    if lid == 1:
        st = _base_tutorial_state(
            code,
            1,
            user_id,
            user_name,
            opp_name="Учебный манекен",
            me_sanity=30,
            opp_sanity=18,
            bot_difficulty="easy",
        )
        me = st["players"][0]
        # Ход 1: 3 стартовые карты (как при первом ходе)
        me["hand"] = [
            _make_inst(st, "starter_follower"),
            _make_inst(st, "starter_follower"),
            _make_inst(st, "starter_whisper"),
        ]
        # Колода (сверху — конец списка!). На Ход 2 придут 5 карт: Послушник, Алтарь жертв, Последователь, 2 Шёпота.
        # На Ход 3 придут 5 карт: Верховный магистр, Ми-Го, 2 Фанатика, Шёпот (20+ урона с комбо -> гарантированный пробой 4 HP Стража + 14 HP манекена!).
        turn3_cards = [
            "starter_whisper",
            "cult_zealot",
            "cult_zealot",
            "cult_migo",
            "cult_high_priest",
        ]
        turn2_cards = [
            "starter_whisper",
            "starter_whisper",
            "starter_follower",
            "cult_altar",
            STAPLE_CARD_ID,
        ]
        me["deck"] = [_make_inst(st, cid) for cid in (turn3_cards + turn2_cards)]
        st["market"] = [
            _make_inst(st, cid)
            for cid in ("cult_ghoul", "cult_dagger", "inv_archivist", "eld_totem", "inv_detective")
        ]
        ge._add_log(st, "Курс 1 «Первый ритуал» начался. Наставник: профессор Стерлинг Блэквуд.")
        ge._add_turn_header(st, me)
        return st

    if lid == 2:
        st = _base_tutorial_state(
            code,
            2,
            user_id,
            user_name,
            opp_name="Тень Мискатоника",
            me_sanity=35,
            opp_sanity=34,
            bot_difficulty="normal",
        )
        me = st["players"][0]
        # На столе уже стоит Алтарь жертв (1 урон в ход; комбо от изгнания: +2 урона)
        altar = _make_inst(st, "cult_altar")
        me["locations"] = [altar]
        # В сбросе лежит стартовый Шёпот — покажем Очистку из сброса!
        me["discard"] = [_make_inst(st, "starter_whisper")]
        # Ход 1 (рука): Вурдалак (+2 dmg, +1 trash), Кровавый жрец (+2 dmg, +1 trash), Последователь (изгоним из руки!)
        me["hand"] = [
            _make_inst(st, "cult_ghoul"),
            _make_inst(st, "cult_ritualist"),
            _make_inst(st, "starter_follower"),
        ]
        # Ход 1 сразу получил тик от Алтаря (+1 урон)
        st["pool"]["madness"] = 1
        st["turn_totals"]["madness"] = 1

        # Колода (сверху — конец списка!):
        # Конец Хода 1 добирает 5 карт на Ход 2 -> [inv_professor, inv_detective, starter_follower, starter_follower, starter_whisper] —
        # сделаем Ход 2 на 3 чистых картах + 2 карты оставим в колоде (inv_brain_cylinder для Прокрутки и запасная)!
        # Так как _finish_turn_cycle всегда добирает 5 карт, положим в колоду точно:
        # - сверху 5 карт на Ход 2: inv_professor, inv_detective, starter_follower, starter_follower, inv_informant?
        # Нет, чтобы на Ходе 2 не было лишних карт, сделаем:
        # Ход 2 (5 карт в руке): inv_professor, inv_detective, starter_follower, inv_archivist? Нет, проще и чище:
        #   1) inv_professor (+2 inf, +1 draw; inv combo: +1 trash, +1 return_exiled)
        #   2) inv_detective (choice +2 inf/+1 loot; discarded combo: +2 dmg)
        #   3) starter_follower (сбросим через Прокрутку!)
        #   4) starter_follower (даст +1 inf, не мешает)
        #   5) starter_whisper — НЕ кладём, чтобы урон Хода 2 был ровно 12! Кладём 3-го starter_follower? Нет, если игрок сыграет только Professor + Detective, он оставит starter_follower в руке для Прокрутки.
        #   А на Ход 3 (5 карт): после добора inv_brain_cylinder через Прокрутку в Ходе 2, на Ход 3 нужны cult_catacombs, cult_dagger, starter_whisper + 2 starter_follower!
        # Проверим поштучно!
        # В Ходе 1: рука = 3 карты. При _finish_turn_cycle возьмёт 5 верхних из deck.
        # В Ходе 2:
        #   - Возвращаем с рынка eld_younger_whateley на верх deck -> затем use_draw берёт его обратно (deck не расходуется!).
        #   - Затем use_loot берёт 1 верхнюю карту из deck -> берёт inv_brain_cylinder!
        # В Ходе 3: при _finish_turn_cycle берёт 5 следующих карт из deck -> [cult_catacombs, cult_dagger, starter_whisper, starter_follower, starter_follower]!
        # Проверим итоговый урон каждого хода:
        #   Ход 1: Altar(1 + 2 exiled combo) + Ghoul(2 + 1 cult) + Ritualist(2 + 2 cult) = 10 dmg. (34 -> 24 HP)
        #   Ход 2: Altar(1 + 2 exiled combo от кражи с рынка) + Whateley(5) + Detective(2 discarded combo) + Brain Cylinder(2 location combo) = 12 dmg. (24 -> 12 HP)
        #   Ход 3: Оппонент ставит Стража cult_catacombs (5 HP). У игрока на столе Алтарь (тик +1 dmg).
        #          В руке: cult_catacombs (+2+1=3), cult_dagger (+2+1=3), starter_whisper (+1), starter_follower (+0), starter_follower (+0).
        #          Сумма урона ДО жертв = 1 + 3 + 3 + 1 = 8 dmg (мало для 5+12=17!).
        #          Жертвуем свои Тайные катакомбы -> мгновенный снос вражеского Стража + exiled combo Алтаря (+2 -> 10 dmg).
        #          Жертвуем Ритуальный кинжал -> +2 dmg -> 12 dmg! Ровно 12 урона -> точный летал!
        turn3_five = [
            "starter_follower",
            "starter_follower",
            "starter_whisper",
            "cult_dagger",
            "cult_catacombs",
        ]
        turn2_loot_draw = ["inv_brain_cylinder"]
        turn2_five = [
            "starter_follower",
            "starter_follower",
            "starter_follower",
            "inv_detective",
            "inv_professor",
        ]
        me["deck"] = [_make_inst(st, cid) for cid in (turn3_five + turn2_loot_draw + turn2_five)]
        st["market"] = [
            _make_inst(st, cid)
            for cid in ("eld_younger_whateley", "cult_high_priest", "inv_library", "eld_ruins", "cult_preacher")
        ]
        ge._add_log(st, "Курс 2 «Тайные приёмы» начался. Наставник: профессор Стерлинг Блэквуд.")
        ge._add_turn_header(st, me)
        return st

    # Курс 3: полноценная живая партия 50 на 50 HP против ИИ «Обычный»
    st = ge.create_game_state(
        code,
        "solo",
        user_id,
        user_name,
        bot_difficulty="normal",
        ruleset=DEFAULT_RULESET,
    )
    # В экзамене игрок всегда ходит первым (3 карты) для комфортного старта и наглядных ранних советов
    if st["first_idx"] != 0:
        # Пересоздаём детерминированно с первым ходом игрока
        st = _base_tutorial_state(
            code,
            3,
            user_id,
            user_name,
            opp_name="Экзаменатор (Обычный ИИ)",
            me_sanity=50,
            opp_sanity=50,
            bot_difficulty="normal",
        )
        ge._refill_market(st)
        me_p = ge._make_player(st, user_id, user_name, is_bot=False)
        bot_p = ge._make_player(st, ge.BOT_USER_ID, "Экзаменатор (Обычный ИИ)", is_bot=True)
        st["players"] = [me_p, bot_p]
        ge._draw_cards(me_p, 3)
        ge._draw_cards(bot_p, 5)
        ge._add_log(st, "Курс 3 «Испытание Аркхэма» начался! Полноценный бой 50 на 50 против ИИ «Обычный».")
        ge._add_turn_header(st, me_p)
    else:
        st["mode"] = "tutorial"
        st["tutorial_lesson"] = 3
        st["tutorial_step_ack"] = False
        st["tutorial_metrics"] = {
            "combos": 0,
            "trashed": 0,
            "sacrificed": 0,
            "late_cheap_buys": 0,
            "used_loot": 0,
        }
        st["players"][1]["name"] = "Экзаменатор (Обычный ИИ)"
    return st


# ==============================================================================
# ПОШАГОВЫЕ СЦЕНАРИИ ДЛЯ КУРСОВ 1 И 2 (СОСТОЯНИЕ -> ИНСТРУКЦИЯ + ПОДСВЕТКА)
# ==============================================================================

def _has_in(zone_list: list[dict[str, Any]], card_id: str) -> bool:
    return any(c["card_id"] == card_id for c in zone_list)


def _uid_in(zone_list: list[dict[str, Any]], card_id: str) -> str:
    for c in zone_list:
        if c["card_id"] == card_id:
            return str(c["uid"])
    return ""


def _get_lesson1_step(state: dict[str, Any]) -> dict[str, Any]:
    me = state["players"][0]
    opp = state["players"][1]
    turn = int(state.get("turn", 1))
    pool = state["pool"]

    if state["status"] == "finished":
        return {
            "step_id": "l1_done",
            "pose": "approve",
            "speaker": "Профессор Блэквуд",
            "title": "Ритуал завершён",
            "text": "Безупречно, коллега. Вы освоили базовый цикл: экономику, покупку в Сброс, Локации, комбо фракций и пробой Стражей. Полагаю, вы готовы к более тонким материям на втором курсе.",
            "highlight": None,
            "allowed": None,
            "need_ack": False,
        }

    # --- ХОД 1 ---
    if turn == 1:
        if me["hand"]:
            return {
                "step_id": "l1_t1_play",
                "pose": "welcome",
                "speaker": "Профессор Блэквуд",
                "title": "Ход 1 · Разыграйте руку",
                "text": "Добро пожаловать в подвальный лекторий Мискатоника. Задача прозаична: довести рассудок манекена с 18 до 0. Разыграйте все три стартовые карты внизу — дважды тапните по каждой (или нажмите «Всё»). «Последователи» дадут Влияние, «Шёпот» — Урон.",
                "highlight": {"selector": "#my-hand", "alt_selector": "#btn-play-all"},
                "allowed": {"actions": ("play", "play_all")},
                "hint_wrong": "Сперва разыграйте все стартовые карты из руки (двойной тап по карте или кнопка «Всё»).",
            }
        if _has_in(state["market"], "cult_ghoul") and pool["influence"] >= 2:
            return {
                "step_id": "l1_t1_buy",
                "pose": "explain",
                "speaker": "Профессор Блэквуд",
                "title": "Ход 1 · Покупка с Рынка",
                "text": "В панели ресурсов накопилось 2 Влияния и 1 Урон. За Влияние вы усиливаете колоду: нажмите на «Вурдалака» (цена 2) на Рынке и купите его.",
                "highlight": {"selector": f'#market-cards [data-uid="{_uid_in(state["market"], "cult_ghoul")}"]'},
                "allowed": {"actions": ("buy",), "card_id": "cult_ghoul"},
                "hint_wrong": "Нажмите на подсвеченного «Вурдалака» на Рынке и купите его за 2 Влияния.",
            }
        return {
            "step_id": "l1_t1_end",
            "pose": "explain",
            "speaker": "Профессор Блэквуд",
            "title": "Ход 1 · Куда ушла карта?",
            "text": "Фундаментальное правило колодостроя: купленные карты отправляются в Сброс, а не в руку. Когда колода опустеет, Сброс перемешается и вернётся к вам. Теперь нажмите «Конец хода» — оставшийся 1 Урон сам ударит манекен (или нажмите красную кнопку удара сверху).",
            "highlight": {"selector": "#btn-end-turn"},
            "allowed": {"actions": ("end_turn", "attack_player")},
            "hint_wrong": "На этом ходу дела завершены — нажмите «Конец хода» (или кнопку удара, затем «Конец хода»).",
        }

    # --- ХОД 2 ---
    if turn == 2:
        if _has_in(me["hand"], STAPLE_CARD_ID):
            return {
                "step_id": "l1_t2_choice",
                "pose": "explain",
                "speaker": "Профессор Блэквуд",
                "title": "Ход 2 · Карта с выбором «ИЛИ»",
                "text": "В руке «Послушник» с меткой «ИЛИ» — вы сами решаете, что нужнее в этом ходу. Разыграйте его и выберите +2 Влияния. Кстати, длинное удержание на любой карте откроет её крупный арт и полное описание.",
                "highlight": {"selector": f'#my-hand [data-uid="{_uid_in(me["hand"], STAPLE_CARD_ID)}"]'},
                "allowed": {"actions": ("play",), "card_id": STAPLE_CARD_ID, "choice_idx": 0},
                "hint_wrong": "Разыграйте «Послушника» из руки и выберите первый вариант: +2 Влияния.",
            }
        if _has_in(me["hand"], "cult_altar"):
            return {
                "step_id": "l1_t2_loc",
                "pose": "approve",
                "speaker": "Профессор Блэквуд",
                "title": "Ход 2 · Локация на столе",
                "text": "Теперь разыграйте «Алтарь жертв» — это Локация. В отличие от обычных существ, Локация не уходит в сброс в конце хода, а остаётся на столе и даёт эффект в начале каждого вашего хода, пока враг её не разрушит.",
                "highlight": {"selector": f'#my-hand [data-uid="{_uid_in(me["hand"], "cult_altar")}"]'},
                "allowed": {"actions": ("play",), "card_id": "cult_altar"},
                "hint_wrong": "Выставите на стол подсвеченную локацию «Алтарь жертв».",
            }
        if me["hand"]:
            return {
                "step_id": "l1_t2_rest",
                "pose": "explain",
                "speaker": "Профессор Блэквуд",
                "title": "Ход 2 · Доигрываем руку",
                "text": "Отлично, Алтарь занял место на столе. Разыграйте оставшиеся стартовые карты в руке (можно кнопкой «Всё»), чтобы собрать весь урон и влияние этого хода.",
                "highlight": {"selector": "#my-hand", "alt_selector": "#btn-play-all"},
                "allowed": {"actions": ("play", "play_all")},
                "hint_wrong": "Разыграйте оставшиеся карты в руке (можно кнопкой «Всё»).",
            }
        return {
            "step_id": "l1_t2_end",
            "pose": "think",
            "speaker": "Профессор Блэквуд",
            "title": "Ход 2 · Покупка и передача хода",
            "text": "У вас есть Влияние: при желании купите карту с Рынка (например, «Ритуальный кинжал» или «Детектива»), а затем нажмите «Конец хода». Манекен вот-вот покажет оборону.",
            "highlight": {"selector": "#btn-end-turn"},
            "allowed": {"actions": ("buy", "buy_staple", "attack_player", "end_turn")},
            "hint_wrong": "Купите карту с Рынка (по желанию) и нажмите «Конец хода».",
        }

    # --- ХОД 3 ---
    if me["hand"]:
        return {
            "step_id": "l1_t3_play",
            "pose": "warn",
            "speaker": "Профессор Блэквуд",
            "title": "Ход 3 · Вражеский Страж",
            "text": "Внимание, коллега. Манекен выставил «Руины» со значком щита — это Локация-Страж (прочность 4). Пока она цела, прямой удар по сопернику невозможен. Разыграйте всю руку: заодно увидите, как 2+ карты одной фракции зажигают золотое Комбо.",
            "highlight": {"selector": "#my-hand", "alt_selector": "#btn-play-all"},
            "allowed": {"actions": ("play", "play_all")},
            "hint_wrong": "Сначала разыграйте все карты из руки, чтобы накопить Урон и активировать Комбо.",
        }
    if opp["locations"]:
        return {
            "step_id": "l1_t3_guard",
            "pose": "warn",
            "speaker": "Профессор Блэквуд",
            "title": "Ход 3 · Пробейте Стража",
            "text": "Комбо сработали, урона более чем достаточно. Нажмите прямо на вражеские «Руины» в верхней части стола, чтобы направить туда 4 урона и снести Стража.",
            "highlight": {"selector": "#opp-locations"},
            "allowed": {"actions": ("attack_location",)},
            "hint_wrong": "Нажмите на вражескую локацию «Руины» со щитом, чтобы пробить её уроном.",
        }
    return {
        "step_id": "l1_t3_finish",
        "pose": "approve",
        "speaker": "Профессор Блэквуд",
        "title": "Ход 3 · Финальный удар",
        "text": "Страж повержен, путь к рассудку открыт. Нажмите красную кнопку удара вверху справа — завершите экзамен первого курса.",
        "highlight": {"selector": "#btn-attack-player"},
        "allowed": {"actions": ("attack_player", "end_turn")},
        "hint_wrong": "Нажмите красную кнопку удара справа от рассудка соперника!",
    }


def _get_lesson2_step(state: dict[str, Any]) -> dict[str, Any]:
    me = state["players"][0]
    opp = state["players"][1]
    turn = int(state.get("turn", 1))
    pool = state["pool"]

    if state["status"] == "finished":
        return {
            "step_id": "l2_done",
            "pose": "approve",
            "speaker": "Профессор Блэквуд",
            "title": "Второй курс сдан с отличием",
            "text": "Вы отработали все три зоны Очистки (рука, сброс, рынок), накопительный пул Добора и Прокрутки, все 4 типа Комбо и Жертвы со стола. Впереди — настоящий бой против ИИ на третьем курсе.",
            "highlight": None,
            "allowed": None,
            "need_ack": False,
        }

    # --- ХОД 1: Очистка из руки и сброса + exiled-комбо ---
    if turn == 1:
        if _has_in(me["hand"], "cult_ghoul") or _has_in(me["hand"], "cult_ritualist"):
            target_cid = "cult_ghoul" if _has_in(me["hand"], "cult_ghoul") else "cult_ritualist"
            return {
                "step_id": "l2_t1_play",
                "pose": "welcome",
                "speaker": "Профессор Блэквуд",
                "title": "Ход 1 · Три зоны Очистки",
                "text": "Второй курс. Очистка навсегда изгоняет карту из трёх мест: из Руки, из Сброса или с Рынка (ценой ≤6). Разыграйте «Вурдалака» и «Кровавого жреца» — они дадут 2 заряда Очистки. «Последователя» пока оставьте в руке!",
                "highlight": {"selector": f'#my-hand [data-uid="{_uid_in(me["hand"], target_cid)}"]'},
                "allowed": {"actions": ("play",), "card_ids": ("cult_ghoul", "cult_ritualist")},
                "hint_wrong": "Разыграйте «Вурдалака» и «Кровавого жреца», а «Последователя» оставьте в руке для Очистки.",
            }
        if _has_in(me["hand"], "starter_follower") and pool["trash"] > 0:
            return {
                "step_id": "l2_t1_trash_hand",
                "pose": "explain",
                "speaker": "Профессор Блэквуд",
                "title": "Ход 1 · Очистка из Руки",
                "text": "Сперва изгоним слабую карту прямо из Руки, чтобы не тратить на неё будущие доборы. Включите кнопку «Изгнать» в панели ресурсов и нажмите на «Последователя» в руке. Это заодно зажжёт комбо «Алтаря жертв»!",
                "highlight": {
                    "selector": "#btn-mode-trash",
                    "trash_mode_selector": f'#my-hand [data-uid="{_uid_in(me["hand"], "starter_follower")}"]',
                },
                "allowed": {"actions": ("trash",), "zone": "hand", "card_id": "starter_follower"},
                "hint_wrong": "Включите кнопку «Изгнать» и нажмите на «Последователя» в вашей руке.",
            }
        if _has_in(me["discard"], "starter_whisper") and pool["trash"] > 0:
            return {
                "step_id": "l2_t1_trash_disc",
                "pose": "think",
                "speaker": "Профессор Блэквуд",
                "title": "Ход 1 · Очистка из Сброса",
                "text": "Прекрасно: сработали и фракционное комбо, и комбо от изгнания. Второй заряд Очистки применим к Сбросу: нажмите кнопку «Сброс» справа в командной полосе и изгоните «Шёпот бездны». Очистку с Рынка разберём на следующем ходу.",
                "highlight": {"selector": "#btn-trash-discard"},
                "allowed": {"actions": ("trash",), "zone": "discard", "card_id": "starter_whisper"},
                "hint_wrong": "Нажмите золотую кнопку «Сброс» в командной полосе и изгоните «Шёпот бездны».",
            }
        return {
            "step_id": "l2_t1_end",
            "pose": "approve",
            "speaker": "Профессор Блэквуд",
            "title": "Ход 1 · Передача хода",
            "text": "Колода стала стройнее на две слабые карты, а 10 урона готовы к удару. Нажмите «Конец хода».",
            "highlight": {"selector": "#btn-end-turn"},
            "allowed": {"actions": ("end_turn", "attack_player")},
            "hint_wrong": "Нажмите «Конец хода» (или атакуйте кнопкой удара и завершите ход).",
        }

    # --- ХОД 2: Пул Добора и Прокрутки + Кража с Рынка + 4 типа комбо ---
    if turn == 2:
        if _has_in(me["hand"], "inv_professor"):
            return {
                "step_id": "l2_t2_prof",
                "pose": "explain",
                "speaker": "Профессор Блэквуд",
                "title": "Ход 2 · Накопительный пул",
                "text": "Обратите внимание: эффекты Добора и Прокрутки теперь не срабатывают насильно, а копятся кнопками в панели ресурсов — вы сами решаете, когда их применить. Разыграйте «Профессора оккультизма».",
                "highlight": {"selector": f'#my-hand [data-uid="{_uid_in(me["hand"], "inv_professor")}"]'},
                "allowed": {"actions": ("play",), "card_id": "inv_professor"},
                "hint_wrong": "Сначала разыграйте «Профессора оккультизма» из руки.",
            }
        if _has_in(me["hand"], "inv_detective"):
            return {
                "step_id": "l2_t2_det",
                "pose": "explain",
                "speaker": "Профессор Блэквуд",
                "title": "Ход 2 · Активация связки",
                "text": "Теперь разыграйте «Детектива Аркхэма» и выберите первый вариант (+2 Влияния и +1 Прокрутка). Это зажжёт комбо Профессора и даст Очистку + Возврат изгнанной.",
                "highlight": {"selector": f'#my-hand [data-uid="{_uid_in(me["hand"], "inv_detective")}"]'},
                "allowed": {"actions": ("play",), "card_id": "inv_detective", "choice_idx": 0},
                "hint_wrong": "Разыграйте «Детектива Аркхэма» и выберите +2 Влияния и +1 Прокрутку.",
            }
        if _has_in(state["market"], "eld_younger_whateley") and pool["trash"] > 0:
            return {
                "step_id": "l2_t2_steal_trash",
                "pose": "approve",
                "speaker": "Профессор Блэквуд",
                "title": "Ход 2 · Очистка с Рынка (≤6)",
                "text": "Третья зона Очистки — Рынок. С него можно сжигать карты ценой ≤6: чтобы не отдать их врагу, обновить витрину или украсть себе. Включите «Изгнать» и изгоните «Младшего Уэйтли» (цена 6) с Рынка — не нажимайте «Добор» раньше времени!",
                "highlight": {
                    "selector": "#btn-mode-trash",
                    "trash_mode_selector": f'#market-cards [data-uid="{_uid_in(state["market"], "eld_younger_whateley")}"]',
                },
                "allowed": {"actions": ("trash",), "zone": "market", "card_id": "eld_younger_whateley"},
                "hint_wrong": "Включите «Изгнать» и изгоните с Рынка «Младшего Уэйтли» (цена 6).",
            }
        if pool["return_exiled"] > 0 and _has_in(state["exiled_this_turn"], "eld_younger_whateley"):
            return {
                "step_id": "l2_t2_return",
                "pose": "explain",
                "speaker": "Профессор Блэквуд",
                "title": "Ход 2 · Возврат на верх колоды",
                "text": "Уэйтли изгнан в этом ходу. Нажмите зелёную кнопку «Вернуть» в панели ресурсов и положите «Младшего Уэйтли» на самый верх своей колоды.",
                "highlight": {"selector": "#btn-mode-return"},
                "allowed": {"actions": ("return_exiled",), "card_id": "eld_younger_whateley"},
                "hint_wrong": "Нажмите кнопку «Вернуть» в панели ресурсов и выберите «Младшего Уэйтли».",
            }
        if pool["draw"] > 0:
            return {
                "step_id": "l2_t2_draw",
                "pose": "approve",
                "speaker": "Профессор Блэквуд",
                "title": "Ход 2 · Точный Добор из пула",
                "text": "Вот ради чего мы придержали Добор: нажмите кнопку «Добор» в панели ресурсов — «Младший Уэйтли» тут же окажется у вас в руке, бесплатно и без похода через Сброс.",
                "highlight": {"selector": "#btn-use-draw"},
                "allowed": {"actions": ("use_draw",)},
                "hint_wrong": "Нажмите кнопку «Добор» в панели ресурсов, чтобы забрать Уэйтли с верха колоды.",
            }
        if _has_in(me["hand"], "eld_younger_whateley"):
            return {
                "step_id": "l2_t2_play_whateley",
                "pose": "approve",
                "speaker": "Профессор Блэквуд",
                "title": "Ход 2 · Разыграйте украденную карту",
                "text": "Изящно, не правда ли? Разыграйте «Младшего Уэйтли» прямо сейчас — он принесёт +5 Урона, +1 Влияние и ещё одну Очистку.",
                "highlight": {"selector": f'#my-hand [data-uid="{_uid_in(me["hand"], "eld_younger_whateley")}"]'},
                "allowed": {"actions": ("play",), "card_id": "eld_younger_whateley"},
                "hint_wrong": "Разыграйте «Младшего Уэйтли» из вашей руки.",
            }
        if me.get("pending_self_discard", 0) > 0:
            return {
                "step_id": "l2_t2_discard",
                "pose": "think",
                "speaker": "Профессор Блэквуд",
                "title": "Ход 2 · Выбор сброса",
                "text": "Теперь выберите слабого «Последователя» для сброса. Сброс зажжёт комбо «Детектива Аркхэма» (+2 Урона)!",
                "highlight": {"selector": f'#my-hand [data-uid="{_uid_in(me["hand"], "starter_follower")}"]'},
                "allowed": {"actions": ("discard_hand",), "card_id": "starter_follower"},
                "hint_wrong": "Сбросьте «Последователя» из руки, чтобы сохранить «Мозговой цилиндр».",
            }
        if pool["loot"] > 0:
            return {
                "step_id": "l2_t2_loot",
                "pose": "explain",
                "speaker": "Профессор Блэквуд",
                "title": "Ход 2 · Прокрутка из пула",
                "text": "В руке ещё есть стартовые «Последователи», поэтому Прокрутка выгодна: нажмите кнопку «Прокрутка» в панели ресурсов (добор 1 карты, затем сброс 1 на выбор). Важно: если в руке только сильные карты, Прокрутку можно просто НЕ нажимать.",
                "highlight": {"selector": "#btn-use-loot"},
                "allowed": {"actions": ("use_loot",)},
                "hint_wrong": "Нажмите кнопку «Прокрутка» в панели ресурсов.",
            }
        if _has_in(me["hand"], "inv_brain_cylinder"):
            return {
                "step_id": "l2_t2_cylinder",
                "pose": "approve",
                "speaker": "Профессор Блэквуд",
                "title": "Ход 2 · Комбо от Локации",
                "text": "Пришёл «Мозговой цилиндр». Разыграйте его — поскольку на столе уже стоит ваш «Алтарь жертв», сработает четвёртый тип комбо (от наличия своей Локации) на +2 Урона!",
                "highlight": {"selector": f'#my-hand [data-uid="{_uid_in(me["hand"], "inv_brain_cylinder")}"]'},
                "allowed": {"actions": ("play",), "card_id": "inv_brain_cylinder"},
                "hint_wrong": "Разыграйте «Мозговой цилиндр» из руки.",
            }
        return {
            "step_id": "l2_t2_end",
            "pose": "think",
            "speaker": "Профессор Блэквуд",
            "title": "Ход 2 · Завершение хода",
            "text": "Все четыре типа комбо изучены на практике. Можете доиграть оставшихся «Последователей» или сразу нажать «Конец хода» — перейдём к финальному этюду с Жертвами.",
            "highlight": {"selector": "#btn-end-turn"},
            "allowed": {"actions": ("play", "play_all", "buy", "buy_staple", "trash", "attack_player", "end_turn")},
            "hint_wrong": "Нажмите «Конец хода», чтобы перейти к финальному этюду с Жертвами.",
        }

    # --- ХОД 3: Жертва Локации (мгновенный снос Стража) + Жертва Существа (точный летал) ---
    if _has_in(me["hand"], "cult_catacombs") or _has_in(me["hand"], "cult_dagger") or _has_in(me["hand"], "starter_whisper"):
        return {
            "step_id": "l2_t3_play",
            "pose": "warn",
            "speaker": "Профессор Блэквуд",
            "title": "Ход 3 · Головоломка с Жертвами",
            "text": "Финальный этюд. У Тени 12 рассудка и Страж прочностью 5 — в лоб нужно 17 урона. Сначала разыграйте все карты из руки (можно кнопкой «Всё»), и мы посчитаем.",
            "highlight": {"selector": "#my-hand", "alt_selector": "#btn-play-all"},
            "allowed": {"actions": ("play", "play_all")},
            "hint_wrong": "Разыграйте карты из руки (можно кнопкой «Всё»).",
        }
    if opp["locations"] and pool["destroy_loc"] == 0 and _has_in(me["locations"], "cult_catacombs"):
        return {
            "step_id": "l2_t3_sac_loc",
            "pose": "explain",
            "speaker": "Профессор Блэквуд",
            "title": "Ход 3 · Жертва Локации",
            "text": "В пуле лишь 8 урона — Стража не пробить. Но карты с оранжевой меткой «Жертва» можно изгнать со стола ради сильного эффекта, причём и разыгранные карты, и ваши Локации! Нажмите на свои «Тайные катакомбы» и принесите их в жертву.",
            "highlight": {"selector": f'#my-locations [data-my-loc="{_uid_in(me["locations"], "cult_catacombs")}"]'},
            "allowed": {"actions": ("sacrifice",), "zone": "locations", "card_id": "cult_catacombs"},
            "hint_wrong": "Нажмите на свою локацию «Тайные катакомбы» (с меткой «Жертва») и принесите её в жертву.",
        }
    if opp["locations"] and pool["destroy_loc"] > 0:
        return {
            "step_id": "l2_t3_destroy",
            "pose": "approve",
            "speaker": "Профессор Блэквуд",
            "title": "Ход 3 · Мгновенный снос Стража",
            "text": "Жертва дала эффект «Снести» (он разрушает любую локацию врага, игнорируя её прочность!) и заодно зажгла комбо «Алтаря» на +2 урона. Включите кнопку «Снести» и нажмите на вражеские «Тайные катакомбы».",
            "highlight": {
                "selector": "#btn-mode-destroy",
                "destroy_mode_selector": "#opp-locations",
            },
            "allowed": {"actions": ("destroy_location",)},
            "hint_wrong": "Нажмите кнопку «Снести» в панели ресурсов, а затем — на вражеского Стража.",
        }
    if pool["madness"] < opp["sanity"] and _has_in(me["in_play"], "cult_dagger"):
        return {
            "step_id": "l2_t3_sac_dagger",
            "pose": "approve",
            "speaker": "Профессор Блэквуд",
            "title": "Ход 3 · Жертва ради летала",
            "text": "Страж стёрт в пыль! У вас 10 урона, а у врага 12 рассудка — не хватает ровно 2. Нажмите на «Ритуальный кинжал» среди разыгранных карт и принесите его в жертву (+2 урона).",
            "highlight": {"selector": f'#my-inplay [data-my-inplay="{_uid_in(me["in_play"], "cult_dagger")}"]'},
            "allowed": {"actions": ("sacrifice",), "zone": "in_play", "card_id": "cult_dagger"},
            "hint_wrong": "Нажмите на «Ритуальный кинжал» (метка «Жертва») среди ваших разыгранных карт.",
        }
    return {
        "step_id": "l2_t3_finish",
        "pose": "approve",
        "speaker": "Профессор Блэквуд",
        "title": "Ход 3 · Точный летал",
        "text": "Ровно 12 урона при 12 рассудка у соперника. Нажмите кнопку удара — достойное завершение второго курса.",
        "highlight": {"selector": "#btn-attack-player"},
        "allowed": {"actions": ("attack_player", "end_turn")},
        "hint_wrong": "Нажмите красную кнопку удара, чтобы завершить второй курс!",
    }


def _check_sac_lethal_for_player(state: dict[str, Any], me: dict[str, Any], opp: dict[str, Any]) -> bool:
    """Проверяет, есть ли у игрока на столе жертвы, открывающие немедленный летал."""
    if state["status"] != "active" or state["active_idx"] != 0:
        return False
    cur_mad = int(state["pool"].get("madness", 0))
    guards = [l for l in opp["locations"] if ge._card(state, l["card_id"]).get("guardian")]
    req_base = sum(int(l["hp"]) for l in guards) + int(opp["sanity"])
    if cur_mad >= req_base:
        return False  # И так хватает без жертв!

    extra_mad = 0
    extra_destroy = int(state["pool"].get("destroy_loc", 0))
    has_any_sac = False
    for z in ("in_play", "locations"):
        for inst in me[z]:
            sac = ge._card(state, inst["card_id"]).get("sacrifice") or {}
            if ge._has_any_effect(sac):
                has_any_sac = True
                extra_mad += int(sac.get("madness", 0))
                extra_destroy += int(sac.get("destroy_loc", 0))
    if not has_any_sac:
        return False

    rem_guards = sorted((int(l["hp"]) for l in guards), reverse=True)[extra_destroy:]
    req_after = sum(rem_guards) + int(opp["sanity"])
    return (cur_mad + extra_mad) >= req_after


def _get_lesson3_advisor(state: dict[str, Any]) -> dict[str, Any]:
    """Живой тактический советник профессора Блэквуда для Курса 3 (50 HP против ИИ «Обычный»)."""
    me = state["players"][0]
    opp = state["players"][1]
    turn = int(state.get("turn", 1))
    pool = state["pool"]
    metrics = state.setdefault("tutorial_metrics", {})

    if state["status"] == "finished":
        won = int(state.get("winner_id") or 0) == int(me["user_id"])
        all_c = me["deck"] + me["hand"] + me["in_play"] + me["locations"] + me["discard"]
        starters_left = sum(1 for c in all_c if c["card_id"] in ("starter_follower", "starter_whisper"))
        debrief_lines = [
            f"Ходов сыграно: {turn} · Осталось стартовых карт: {starters_left}",
            f"Активировано комбо: {metrics.get('combos', 0)} · Изгнаний: {metrics.get('trashed', 0)} · Жертв: {metrics.get('sacrificed', 0)}",
        ]
        advice = ""
        if won:
            advice = "Вы уверенно выдержали темп обычного ИИ — теперь смело выходите в реальные партии и дуэли 1 на 1."
        else:
            if starters_left >= 7:
                advice = "Вывод: в колоде осталось слишком много стартовых карт. В первых ходах старайтесь чаще брать карты с Очисткой."
            elif metrics.get("late_cheap_buys", 0) >= 2:
                advice = "Вывод: в поздней игре вы докупали дешёвые карты за 1–2 Влияния — они разбавляют колоду и мешают добирать сильные."
            elif metrics.get("combos", 0) <= 2:
                advice = "Вывод: сработало мало комбо. Старайтесь собирать 1–2 основные фракции, чтобы карты усиливали друг друга."
            else:
                advice = "Вывод: партия была плотной. Следите за моментом перехода от покупок Влияния к давлению Уроном и не забывайте про Жертвы в концовке."
        return {
            "step_id": "l3_done",
            "pose": "approve" if won else "think",
            "speaker": "Профессор Блэквуд",
            "title": "Экзамен сдан!" if won else "Разбор экзамена",
            "text": (
                "Поздравляю, коллега — экзамен принят. Достойная партия, кафедра Мискатоника вами гордится."
                if won
                else "Не расстраивайтесь, коллега — даже лучшие исследователи Аркхэма не с первого раза переживают практикум. Взгляните на разбор и попробуйте снова."
            ),
            "debrief": debrief_lines,
            "debrief_advice": advice,
            "highlight": None,
            "allowed": None,
            "advisor_mode": True,
        }

    # 1. Обязательный сброс из руки
    if me.get("pending_self_discard", 0) > 0:
        return {
            "step_id": "l3_discard",
            "pose": "think",
            "speaker": "Профессор Блэквуд",
            "title": "Выбор сброса",
            "text": "Выберите карту для сброса. Как правило, выгоднее расстаться со стартовым «Последователем» или «Шёпотом», сохранив карты с добором, локации и связки комбо.",
            "highlight": None,
            "allowed": None,
            "advisor_mode": True,
        }

    # 2. Немедленный летал через жертвы со стола
    if _check_sac_lethal_for_player(state, me, opp):
        return {
            "step_id": "l3_sac_lethal",
            "pose": "approve",
            "speaker": "Профессор Блэквуд",
            "title": "Проверьте расчёт летала",
            "text": "Любопытная позиция, коллега. Посчитайте свойства «Жертва» на ваших картах на столе — похоже, их хватит, чтобы завершить партию прямо в этот ход.",
            "highlight": None,
            "allowed": None,
            "advisor_mode": True,
        }

    # 3. Комбо кражи с рынка доступно прямо сейчас
    if pool["trash"] > 0 and pool["return_exiled"] > 0 and any(ge._card(state, m["card_id"])["cost"] <= 6 for m in state["market"]):
        return {
            "step_id": "l3_market_steal",
            "pose": "approve",
            "speaker": "Профессор Блэквуд",
            "title": "Возможность кражи с Рынка",
            "text": "У вас одновременно есть Очистка и Возврат. Изгоните с Рынка лучшую карту ценой ≤6 и верните её на верх своей колоды — а если есть Добор, сразу заберёте её в руку.",
            "highlight": None,
            "allowed": None,
            "advisor_mode": True,
        }

    # 4. Порядок пула: Добор до Прокрутки
    if pool.get("draw", 0) > 0 and pool.get("loot", 0) > 0:
        return {
            "step_id": "l3_draw_before_loot",
            "pose": "explain",
            "speaker": "Профессор Блэквуд",
            "title": "Порядок пула",
            "text": "Совет кафедры: сперва нажмите «Добор», чтобы увидеть больше вариантов в руке, и лишь затем решайте, стоит ли тратить «Прокрутку».",
            "highlight": None,
            "allowed": None,
            "advisor_mode": True,
        }

    # 5. Добровольность Прокрутки, когда рука и так сильна
    if pool.get("loot", 0) > 0 and pool.get("draw", 0) == 0 and me["hand"]:
        has_weak = any(
            c["card_id"] in ("starter_follower", "starter_whisper", STAPLE_CARD_ID) or ge._card(state, c["card_id"])["cost"] <= 2
            for c in me["hand"]
        )
        has_disc_combo = (not state["turn_flags"].get("discarded")) and any(
            (not x.get("combo_triggered")) and ge._card(state, x["card_id"]).get("combo_req") == "discarded"
            for x in (me["in_play"] + me["locations"] + me["hand"])
        )
        if not has_weak and not has_disc_combo:
            return {
                "step_id": "l3_skip_loot",
                "pose": "think",
                "speaker": "Профессор Блэквуд",
                "title": "Прокрутка не обязательна",
                "text": "В пуле ждёт Прокрутка, но в руке сейчас нет слабых карт и несработавших комбо от сброса. Её разумно пропустить, чтобы не расставаться с ценной картой.",
                "highlight": None,
                "allowed": None,
                "advisor_mode": True,
            }

    # 6. Связка Прокрутка -> Очистка при пустом сбросе
    if pool.get("trash", 0) > 0 and pool.get("loot", 0) > 0:
        disc_has_starter = any(c["card_id"] in ("starter_follower", "starter_whisper") for c in me["discard"])
        hand_has_starter = any(c["card_id"] in ("starter_follower", "starter_whisper") for c in me["hand"])
        if not disc_has_starter and hand_has_starter:
            return {
                "step_id": "l3_loot_to_trash",
                "pose": "explain",
                "speaker": "Профессор Блэквуд",
                "title": "Прокрутка под Очистку",
                "text": "В сбросе пока нет стартовых карт. Можно прокрутить лишнюю стартовую карту в сброс (взяв новую взамен), а затем изгнать её Очисткой из сброса.",
                "highlight": None,
                "allowed": None,
                "advisor_mode": True,
            }

    # 7. Страж блокирует урон
    if ge._has_guardian(state, opp) and pool["madness"] > 0:
        guards = [l for l in opp["locations"] if ge._card(state, l["card_id"]).get("guardian")]
        min_hp = min((int(l["hp"]) for l in guards), default=0)
        if pool["madness"] >= min_hp:
            return {
                "step_id": "l3_break_guard",
                "pose": "warn",
                "speaker": "Профессор Блэквуд",
                "title": "Пробейте Стража",
                "text": f"Урона ({pool['madness']}) хватает, чтобы снести вражеского Стража ({min_hp} прочности). Тапните по его локации — иначе весь неиспользованный урон сгорит в конце хода.",
                "highlight": None,
                "allowed": None,
                "advisor_mode": True,
            }

    # 8. Критически низкий рассудок
    if me["sanity"] <= 22:
        return {
            "step_id": "l3_low_hp",
            "pose": "shock",
            "speaker": "Профессор Блэквуд",
            "title": "Рассудок на исходе",
            "text": "Положение тревожное, коллега. Сейчас восстановление рассудка, Локации-Стражи и разрушение опасных локаций врага важнее долгосрочных покупок на Влияние.",
            "highlight": None,
            "allowed": None,
            "advisor_mode": True,
        }

    # 9. Поздняя игра — защита от захламления колоды
    if turn >= 7:
        return {
            "step_id": "l3_late",
            "pose": "think",
            "speaker": "Профессор Блэквуд",
            "title": "Поздняя стадия партии",
            "text": "На поздних ходах не скупайте слабые карты за 1–2 Влияния без сильного урона или добора — они лишь разбавят колоду. Фокусируйтесь на дорогих финишерах, уроне и жертвах.",
            "highlight": None,
            "allowed": None,
            "advisor_mode": True,
        }

    # 10. Ранняя экономика (ходы 1-3)
    if turn <= 3:
        return {
            "step_id": f"l3_early_{turn}",
            "pose": "welcome" if turn == 1 else "explain",
            "speaker": "Профессор Блэквуд",
            "title": "Экзамен · Ранняя фаза" if turn == 1 else "Инвестиции в колоду",
            "text": (
                "Полноценный бой 50 на 50 против ИИ «Обычный». На первых ходах закладывайте экономику: берите Влияние в картах «ИЛИ», ищите Очистку, Добор и 1–2 основные фракции ради комбо."
                if turn == 1
                else "Не бойтесь оставлять стартовый мусор под Очистку (из руки или сброса) и присматривайтесь к Рынку — иногда выгоднее сжечь чужую дорогую карту, чем отдать её боту."
            ),
            "highlight": None,
            "allowed": None,
            "advisor_mode": True,
        }

    # 11. Мидгейм (ходы 4-6)
    return {
        "step_id": "l3_mid",
        "pose": "think",
        "speaker": "Профессор Блэквуд",
        "title": "Середина партии",
        "text": "Колода набирает обороты. Следите за вражескими локациями (опасную локацию лучше снести, пока она не дала выгоду 3–4 раза) и помните о картах с «Жертвой» для разгона на 6–8⚡ бомбы.",
        "highlight": None,
        "allowed": None,
        "advisor_mode": True,
    }


def get_tutorial_payload(state: dict[str, Any]) -> dict[str, Any] | None:
    if state.get("mode") != "tutorial":
        return None
    lid = normalize_lesson_id(state.get("tutorial_lesson", 1))
    if lid == 1:
        step = _get_lesson1_step(state)
    elif lid == 2:
        step = _get_lesson2_step(state)
    else:
        step = _get_lesson3_advisor(state)

    meta = TUTORIAL_META[lid]
    return {
        "lesson_id": lid,
        "lesson_title": meta["title"],
        "lesson_subtitle": meta["subtitle"],
        "step_id": step.get("step_id", ""),
        "pose": step.get("pose", "welcome"),
        "speaker": step.get("speaker", "Профессор Блэквуд"),
        "title": step.get("title", ""),
        "text": step.get("text", ""),
        "highlight": step.get("highlight"),
        "advisor_mode": bool(step.get("advisor_mode", False)),
        "debrief": step.get("debrief") or [],
        "debrief_advice": step.get("debrief_advice", ""),
    }


def validate_tutorial_action(
    state: dict[str, Any],
    action: str,
    uid: str = "",
    zone: str = "",
    choice_idx: int | None = None,
) -> None:
    """Мягкая валидация шагов в срежиссированных курсах 1 и 2 (в курсе 3 — свободный бой)."""
    if state.get("mode") != "tutorial" or state.get("status") != "active":
        return
    lid = normalize_lesson_id(state.get("tutorial_lesson", 1))
    if lid == 3:
        return

    step = _get_lesson1_step(state) if lid == 1 else _get_lesson2_step(state)
    allowed = step.get("allowed")
    if not allowed:
        return

    hint = step.get("hint_wrong") or "Следуйте текущему указанию профессора Блэквуда."
    allowed_actions = allowed.get("actions") or ()
    if action not in allowed_actions:
        raise ge.GameError(hint)

    me = state["players"][0]
    req_zone = allowed.get("zone")
    if req_zone and zone != req_zone:
        raise ge.GameError(hint)

    req_cid = allowed.get("card_id")
    req_cids = allowed.get("card_ids")
    if (req_cid or req_cids) and uid:
        # Ищем карту в соответствующей зоне
        pools = (
            state["market"]
            + state.get("exiled_this_turn", [])
            + me["hand"]
            + me["in_play"]
            + me["locations"]
            + me["discard"]
        )
        inst = next((c for c in pools if c["uid"] == uid), None)
        cid = inst["card_id"] if inst else ""
        if req_cid and cid != req_cid:
            raise ge.GameError(hint)
        if req_cids and cid not in req_cids:
            raise ge.GameError(hint)

    if "choice_idx" in allowed and choice_idx != allowed["choice_idx"]:
        raise ge.GameError(hint)


def _run_tutorial_dummy_turn(state: dict[str, Any]) -> None:
    """Скриптовый ход манекена/Тени в курсах 1 и 2 (предсказуемый и без рандома)."""
    lid = normalize_lesson_id(state.get("tutorial_lesson", 1))
    opp = state["players"][1]
    me = state["players"][0]
    completed_turn = int(state.get("turn", 1))

    # На Ходе 2 (перед Ходом 3 игрока) манекен выставляет Стража!
    if completed_turn == 2 and not opp["locations"]:
        guard_cid = "eld_ruins" if lid == 1 else "cult_catacombs"
        guard_inst = _make_inst(state, guard_cid)
        opp["locations"].append(guard_inst)
        g_card = ge._card(state, guard_cid)
        ge._add_log(state, f"{opp['name']} выставляет Локацию-Стража «{g_card['name']}» ({g_card['defense']}).")
        ge._emit_event(
            state,
            "play",
            opp,
            card=g_card,
            summary=f"Страж ({g_card['defense']} прочности)",
            extra={"is_location": True},
        )
    else:
        ge._add_log(state, f"{opp['name']} выжидает и передаёт ход.")

    # Передаём ход обратно игроку (без случайной перетасовки чужой пустой колоды)
    for loc in me["locations"]:
        loc["hp"] = loc["max_hp"]
    state["active_idx"] = 0
    state["turn"] = completed_turn + 1
    ge._begin_next_turn(state)


def execute_tutorial_action(
    state: dict[str, Any],
    user_id: int,
    action: str,
    uid: str = "",
    zone: str = "",
    choice_idx: int | None = None,
    auto_attack: bool = True,
) -> dict[str, Any]:
    """Выполняет действие игрока в учебном режиме с учётом сценария и метрик разбора."""
    validate_tutorial_action(state, action, uid=uid, zone=zone, choice_idx=choice_idx)

    lid = normalize_lesson_id(state.get("tutorial_lesson", 1))
    prev_ev_len = int(state.get("event_seq", 0))
    metrics = state.setdefault(
        "tutorial_metrics",
        {"combos": 0, "trashed": 0, "sacrificed": 0, "late_cheap_buys": 0, "used_loot": 0},
    )

    if action == "play":
        ge.play_card(state, user_id, uid, choice_idx=choice_idx)
    elif action == "play_all":
        ge.play_all_cards(state, user_id)
    elif action == "discard_hand":
        ge.discard_hand_card(state, user_id, uid)
    elif action == "use_draw":
        ge.use_draw(state, user_id)
    elif action == "use_loot":
        ge.use_loot(state, user_id)
        metrics["used_loot"] = int(metrics.get("used_loot", 0)) + 1
    elif action == "sacrifice":
        ge.sacrifice_card(state, user_id, zone, uid)
        metrics["sacrificed"] = int(metrics.get("sacrificed", 0)) + 1
    elif action == "buy":
        if int(state.get("turn", 1)) >= 7:
            inst = next((m for m in state["market"] if m["uid"] == uid), None)
            if inst:
                c = ge._card(state, inst["card_id"])
                if c["cost"] <= 2 and c["type"] != "location" and c.get("effect", {}).get("draw", 0) == 0:
                    metrics["late_cheap_buys"] = int(metrics.get("late_cheap_buys", 0)) + 1
        ge.buy_market_card(state, user_id, uid)
    elif action == "buy_staple":
        if int(state.get("turn", 1)) >= 7:
            metrics["late_cheap_buys"] = int(metrics.get("late_cheap_buys", 0)) + 1
        ge.buy_staple_card(state, user_id)
    elif action == "trash":
        ge.trash_card(state, user_id, zone, uid)
        metrics["trashed"] = int(metrics.get("trashed", 0)) + 1
    elif action == "return_exiled":
        ge.return_exiled_card(state, user_id, uid)
    elif action == "destroy_location":
        ge.destroy_opponent_location(state, user_id, uid)
    elif action == "attack_location":
        ge.attack_location(state, user_id, uid)
    elif action == "attack_player":
        ge.attack_player(state, user_id)
    elif action == "end_turn":
        if lid in (1, 2):
            ge._get_active_and_opp(state, user_id)
            if state["pool"]["madness"] > 0:
                ge._auto_spend_remaining_madness(state, user_id)
            if state["status"] == "active":
                # Завершаем ход игрока без запуска боевого бота — запускаем скриптовый ход манекена
                me = state["players"][0]
                opp = state["players"][1]
                for loc in opp["locations"]:
                    loc["hp"] = loc["max_hp"]
                for inst in me["in_play"] + me["hand"]:
                    inst["combo_triggered"] = False
                    me["discard"].append(inst)
                me["in_play"] = []
                me["hand"] = []
                me["pending_self_discard"] = 0
                ge._draw_cards(me, 5)
                state["active_idx"] = 1
                ge._reset_turn_trackers(state)
                ge._add_turn_header(state, opp)
                _run_tutorial_dummy_turn(state)
        else:
            ge.end_turn(state, user_id, auto_attack=auto_attack)
    else:
        raise ge.GameError(f"Неизвестное действие: {action}")

    # Считаем активированные комбо игрока для разбора в Курсе 3
    for ev in state.get("events", []):
        if int(ev.get("id", 0)) > prev_ev_len and ev.get("type") == "combo" and int(ev.get("actor_id", 0)) == user_id:
            metrics["combos"] = int(metrics.get("combos", 0)) + 1

    return state
