from __future__ import annotations

import random
from typing import Any

from cards_db import (
    COMBO_REQ_LABELS,
    FACTIONS,
    MAX_EXILE_COST,
    MAX_SANITY,
    STAPLE_CARD_ID,
    STARTING_SANITY,
    build_market_deck_ids,
    build_starter_deck_ids,
    get_card,
)

BOT_USER_ID = -1
BOT_NAME = "Древний (ИИ)"
MARKET_SIZE = 5
MAX_LOG_ITEMS = 30


class GameError(Exception):
    pass


def _next_uid(state: dict[str, Any]) -> str:
    state["uid_seq"] += 1
    return f"c{state['uid_seq']}"


def _has_any_effect(eff: dict[str, int] | None) -> bool:
    if not eff:
        return False
    return any(int(v or 0) > 0 for v in eff.values())


def _make_instance(state: dict[str, Any], card_id: str) -> dict[str, Any]:
    card = get_card(card_id)
    inst: dict[str, Any] = {
        "uid": _next_uid(state),
        "card_id": card["id"],
        "combo_triggered": False,
    }
    if card["type"] == "location":
        inst["hp"] = int(card["defense"])
        inst["max_hp"] = int(card["defense"])
    return inst


def _add_log(state: dict[str, Any], text: str) -> None:
    state["log"].append(text)
    if len(state["log"]) > MAX_LOG_ITEMS:
        state["log"] = state["log"][-MAX_LOG_ITEMS:]


def _empty_pool() -> dict[str, int]:
    return {
        "influence": 0,
        "madness": 0,
        "trash": 0,
        "destroy_loc": 0,
        "return_exiled": 0,
    }


def _ensure_v2_fields(state: dict[str, Any]) -> None:
    """Гарантирует совместимость со старыми сохранёнными партиями в SQLite."""
    pool = state.setdefault("pool", _empty_pool())
    for k in ("influence", "madness", "trash", "destroy_loc", "return_exiled"):
        pool.setdefault(k, 0)
    state.setdefault("pending_choices", [])
    state.setdefault("exiled_this_turn", [])
    flags = state.setdefault("turn_flags", {"discarded": False, "exiled": False})
    flags.setdefault("discarded", False)
    flags.setdefault("exiled", False)
    for p in state.get("players", []):
        p.setdefault("pending_discard", 0)
        p.setdefault("exiled_count", 0)


def _make_player(state: dict[str, Any], user_id: int, name: str, is_bot: bool = False) -> dict[str, Any]:
    deck_ids = build_starter_deck_ids()
    random.shuffle(deck_ids)
    deck = [_make_instance(state, cid) for cid in deck_ids]
    return {
        "user_id": user_id,
        "name": (name or "Игрок").strip()[:30],
        "is_bot": is_bot,
        "sanity": STARTING_SANITY,
        "deck": deck,
        "hand": [],
        "in_play": [],
        "locations": [],
        "discard": [],
        "pending_discard": 0,
        "exiled_count": 0,
    }


def _draw_cards(player: dict[str, Any], count: int) -> list[dict[str, Any]]:
    drawn: list[dict[str, Any]] = []
    for _ in range(count):
        if not player["deck"]:
            if not player["discard"]:
                break
            player["deck"] = player["discard"]
            player["discard"] = []
            random.shuffle(player["deck"])
        card_inst = player["deck"].pop()
        card_inst["combo_triggered"] = False
        player["hand"].append(card_inst)
        drawn.append(card_inst)
    return drawn


def _refill_market(state: dict[str, Any]) -> None:
    while len(state["market"]) < MARKET_SIZE and state["market_deck"]:
        cid = state["market_deck"].pop()
        state["market"].append(_make_instance(state, cid))


def _reset_turn_context(state: dict[str, Any]) -> None:
    state["pool"] = _empty_pool()
    state["pending_choices"] = []
    state["exiled_this_turn"] = []
    state["turn_flags"] = {"discarded": False, "exiled": False}


def create_game_state(code: str, mode: str, host_id: int, host_name: str) -> dict[str, Any]:
    market_deck = build_market_deck_ids()
    random.shuffle(market_deck)

    state: dict[str, Any] = {
        "code": code.upper(),
        "mode": mode,
        "status": "waiting",
        "turn": 1,
        "active_idx": 0,
        "winner_id": None,
        "stats_recorded": False,
        "uid_seq": 0,
        "market_deck": market_deck,
        "market": [],
        "pool": _empty_pool(),
        "pending_choices": [],
        "exiled_this_turn": [],
        "turn_flags": {"discarded": False, "exiled": False},
        "players": [],
        "log": [],
    }
    _refill_market(state)

    host = _make_player(state, host_id, host_name, is_bot=False)
    state["players"].append(host)

    if mode == "solo":
        bot = _make_player(state, BOT_USER_ID, BOT_NAME, is_bot=True)
        state["players"].append(bot)
        state["status"] = "active"
        state["active_idx"] = 0
        _draw_cards(state["players"][0], 3)
        _draw_cards(state["players"][1], 5)
        _add_log(state, f"Партия против ИИ началась. {host['name']} ходит первым (3 карты).")
    else:
        _add_log(state, f"{host['name']} создал комнату {code.upper()}. Ожидание соперника.")

    return state


def join_game_state(state: dict[str, Any], guest_id: int, guest_name: str) -> dict[str, Any]:
    _ensure_v2_fields(state)
    if state["status"] != "waiting":
        for p in state["players"]:
            if p["user_id"] == guest_id:
                return state
        raise GameError("Комната уже занята или партия завершена.")

    if state["players"][0]["user_id"] == guest_id:
        return state

    guest = _make_player(state, guest_id, guest_name, is_bot=False)
    state["players"].append(guest)
    state["status"] = "active"
    state["active_idx"] = random.choice([0, 1])

    first = state["players"][state["active_idx"]]
    second = state["players"][1 - state["active_idx"]]
    _draw_cards(first, 3)
    _draw_cards(second, 5)
    _add_log(state, f"{guest['name']} вошёл в партию. Первым ходит {first['name']} (3 карты).")
    return state


def _get_active_and_opp(state: dict[str, Any], user_id: int) -> tuple[dict[str, Any], dict[str, Any]]:
    _ensure_v2_fields(state)
    if state["status"] != "active":
        raise GameError("Партия сейчас не активна.")
    active = state["players"][state["active_idx"]]
    if active["user_id"] != user_id:
        raise GameError("Сейчас ход соперника.")
    opp = state["players"][1 - state["active_idx"]]
    return active, opp


def _ensure_no_pending_prompts(state: dict[str, Any], player: dict[str, Any]) -> None:
    if player["pending_discard"] > 0 and player["hand"]:
        raise GameError(f"Сначала сбросьте карту с руки (осталось: {player['pending_discard']}).")
    if player["pending_discard"] > 0 and not player["hand"]:
        player["pending_discard"] = 0
    if state["pending_choices"]:
        raise GameError("Сначала выберите один из вариантов эффекта на экране.")


def _format_effect_log(eff: dict[str, int]) -> str:
    parts: list[str] = []
    if eff.get("influence", 0) > 0:
        parts.append(f"+{eff['influence']} Влияние")
    if eff.get("madness", 0) > 0:
        parts.append(f"+{eff['madness']} Урон")
    if eff.get("heal", 0) > 0:
        parts.append(f"+{eff['heal']} Рассудок")
    if eff.get("draw", 0) > 0:
        parts.append(f"Добор +{eff['draw']}")
    if eff.get("self_discard", 0) > 0:
        parts.append(f"Сброс -{eff['self_discard']}")
    if eff.get("trash", 0) > 0:
        parts.append(f"Отречение {eff['trash']}")
    if eff.get("opp_discard", 0) > 0:
        parts.append(f"Сброс врагу {eff['opp_discard']}")
    if eff.get("destroy_loc", 0) > 0:
        parts.append(f"Разрушить локацию")
    if eff.get("return_exiled", 0) > 0:
        parts.append(f"Вернуть карту")
    return ", ".join(parts)


def _apply_effect(
    state: dict[str, Any],
    player: dict[str, Any],
    opp: dict[str, Any],
    eff: dict[str, int],
    source_label: str,
    prefix: str = "",
) -> None:
    if not _has_any_effect(eff):
        return

    if eff.get("influence", 0) > 0:
        state["pool"]["influence"] += eff["influence"]
    if eff.get("madness", 0) > 0:
        state["pool"]["madness"] += eff["madness"]
    if eff.get("heal", 0) > 0:
        player["sanity"] = min(MAX_SANITY, player["sanity"] + eff["heal"])
    if eff.get("draw", 0) > 0:
        _draw_cards(player, eff["draw"])
    if eff.get("self_discard", 0) > 0 and player["hand"]:
        need = min(eff["self_discard"], len(player["hand"]))
        player["pending_discard"] += need
    if eff.get("trash", 0) > 0:
        state["pool"]["trash"] += eff["trash"]
    if eff.get("opp_discard", 0) > 0:
        opp["pending_discard"] = min(2, opp["pending_discard"] + eff["opp_discard"])
        # В асинхронной партии атака на сброс сразу засчитывает триггер сброса в этом ходу
        state["turn_flags"]["discarded"] = True
    if eff.get("destroy_loc", 0) > 0:
        state["pool"]["destroy_loc"] += eff["destroy_loc"]
    if eff.get("return_exiled", 0) > 0:
        state["pool"]["return_exiled"] += eff["return_exiled"]

    summary = _format_effect_log(eff)
    if summary and prefix:
        _add_log(state, f"{prefix} «{source_label}»: {summary}.")


def _check_combos(state: dict[str, Any], player: dict[str, Any], opp: dict[str, Any]) -> None:
    board_cards = player["in_play"] + player["locations"]
    if not board_cards:
        return

    changed = True
    safety = 0
    while changed and safety < 6:
        changed = False
        safety += 1
        board_cards = player["in_play"] + player["locations"]

        for inst in board_cards:
            if inst.get("combo_triggered"):
                continue
            card = get_card(inst["card_id"])
            if not _has_any_effect(card.get("combo")):
                continue

            req = card.get("combo_req", "faction")
            others = [x for x in board_cards if x["uid"] != inst["uid"]]
            met = False

            if req == "faction":
                f = card["faction"]
                if f != "starter":
                    met = any(get_card(x["card_id"])["faction"] == f for x in others)
            elif req == "location":
                met = any(get_card(x["card_id"])["type"] == "location" for x in others)
            elif req == "discarded":
                met = bool(state["turn_flags"].get("discarded"))
            elif req == "exiled":
                met = bool(state["turn_flags"].get("exiled"))

            if met:
                inst["combo_triggered"] = True
                _apply_effect(state, player, opp, card["combo"], card["name"], prefix="Комбо")
                changed = True


def _queue_choice_if_needed(state: dict[str, Any], inst: dict[str, Any], card: dict[str, Any]) -> None:
    opts = card.get("choice") or []
    if len(opts) >= 2:
        state["pending_choices"].append(
            {
                "uid": inst["uid"],
                "card_id": card["id"],
                "name": card["name"],
                "faction": card["faction"],
                "options": opts,
            }
        )


def play_card(state: dict[str, Any], user_id: int, uid: str) -> dict[str, Any]:
    player, opp = _get_active_and_opp(state, user_id)
    _ensure_no_pending_prompts(state, player)

    idx = next((i for i, c in enumerate(player["hand"]) if c["uid"] == uid), None)
    if idx is None:
        raise GameError("Эта карта не найдена в вашей руке.")

    inst = player["hand"].pop(idx)
    card = get_card(inst["card_id"])
    inst["combo_triggered"] = False

    if card["type"] == "location":
        inst["hp"] = int(card["defense"])
        inst["max_hp"] = int(card["defense"])
        player["locations"].append(inst)
        _add_log(state, f"{player['name']} выставляет локацию «{card['name']}» ({card['defense']}).")
    else:
        player["in_play"].append(inst)

    _apply_effect(state, player, opp, card["effect"], card["name"])
    _queue_choice_if_needed(state, inst, card)
    _check_combos(state, player, opp)
    return state


def play_all_cards(state: dict[str, Any], user_id: int) -> dict[str, Any]:
    """Разыгрывает все простые карты с руки без развилок «ИЛИ» и обязательного сброса."""
    player, _ = _get_active_and_opp(state, user_id)
    _ensure_no_pending_prompts(state, player)

    if not player["hand"]:
        raise GameError("В руке нет карт для розыгрыша.")

    played_count = 0
    snapshot_uids = [c["uid"] for c in player["hand"]]
    for uid in snapshot_uids:
        inst = next((c for c in player["hand"] if c["uid"] == uid), None)
        if not inst:
            continue
        card = get_card(inst["card_id"])
        if card.get("choice"):
            continue
        if card["effect"].get("self_discard", 0) > 0:
            continue
        play_card(state, user_id, uid)
        played_count += 1
        # Если комбо вызвало сброс или выбор — прерываем авто-розыгрыш
        if (player["pending_discard"] > 0 and player["hand"]) or state["pending_choices"]:
            break

    if played_count == 0:
        raise GameError("В руке остались только карты с выбором эффекта — сыграйте их вручную.")
    return state


def resolve_choice(state: dict[str, Any], user_id: int, option_idx: int) -> dict[str, Any]:
    player, opp = _get_active_and_opp(state, user_id)
    if not state["pending_choices"]:
        raise GameError("Сейчас нет активного выбора эффекта.")

    item = state["pending_choices"][0]
    options = item.get("options") or []
    if option_idx < 0 or option_idx >= len(options):
        raise GameError("Некорректный вариант выбора.")

    state["pending_choices"].pop(0)
    chosen = options[option_idx]
    _apply_effect(state, player, opp, chosen, item["name"], prefix="Выбор")
    _check_combos(state, player, opp)
    return state


def discard_from_hand(state: dict[str, Any], user_id: int, uid: str) -> dict[str, Any]:
    player, opp = _get_active_and_opp(state, user_id)
    if player["pending_discard"] <= 0:
        raise GameError("Сейчас не требуется сбрасывать карту.")

    idx = next((i for i, c in enumerate(player["hand"]) if c["uid"] == uid), None)
    if idx is None:
        raise GameError("Карта для сброса не найдена в руке.")

    dropped = player["hand"].pop(idx)
    dropped["combo_triggered"] = False
    player["discard"].append(dropped)
    player["pending_discard"] = max(0, player["pending_discard"] - 1)
    if not player["hand"]:
        player["pending_discard"] = 0

    state["turn_flags"]["discarded"] = True
    card = get_card(dropped["card_id"])
    _add_log(state, f"{player['name']} сбрасывает «{card['name']}».")
    _check_combos(state, player, opp)
    return state


def sacrifice_card(state: dict[str, Any], user_id: int, uid: str) -> dict[str, Any]:
    player, opp = _get_active_and_opp(state, user_id)
    _ensure_no_pending_prompts(state, player)

    zone_name = ""
    idx = next((i for i, c in enumerate(player["in_play"]) if c["uid"] == uid), None)
    if idx is not None:
        zone_name = "in_play"
    else:
        idx = next((i for i, c in enumerate(player["locations"]) if c["uid"] == uid), None)
        if idx is not None:
            zone_name = "locations"

    if idx is None or not zone_name:
        raise GameError("Карта на столе не найдена.")

    inst = player[zone_name][idx]
    card = get_card(inst["card_id"])
    sac_eff = card.get("sacrifice") or {}
    if not _has_any_effect(sac_eff):
        raise GameError("У этой карты нет свойства Жертвы.")

    removed = player[zone_name].pop(idx)
    removed["combo_triggered"] = False
    player["exiled_count"] += 1
    state["exiled_this_turn"].append({"uid": removed["uid"], "card_id": removed["card_id"]})
    state["turn_flags"]["exiled"] = True

    _apply_effect(state, player, opp, sac_eff, card["name"], prefix="Жертва")
    _check_combos(state, player, opp)
    return state


def buy_market_card(state: dict[str, Any], user_id: int, uid: str) -> dict[str, Any]:
    player, _ = _get_active_and_opp(state, user_id)
    _ensure_no_pending_prompts(state, player)

    idx = next((i for i, c in enumerate(state["market"]) if c["uid"] == uid), None)
    if idx is None:
        raise GameError("Карта на рынке не найдена.")

    inst = state["market"][idx]
    card = get_card(inst["card_id"])
    if state["pool"]["influence"] < card["cost"]:
        raise GameError(f"Не хватает влияния: нужно {card['cost']}, есть {state['pool']['influence']}.")

    state["pool"]["influence"] -= card["cost"]
    bought = state["market"].pop(idx)
    bought["combo_triggered"] = False
    player["discard"].append(bought)
    _refill_market(state)
    _add_log(state, f"{player['name']} покупает «{card['name']}» за {card['cost']} Влияния.")
    return state


def buy_staple_card(state: dict[str, Any], user_id: int) -> dict[str, Any]:
    player, _ = _get_active_and_opp(state, user_id)
    _ensure_no_pending_prompts(state, player)

    card = get_card(STAPLE_CARD_ID)
    if state["pool"]["influence"] < card["cost"]:
        raise GameError(f"Не хватает влияния: нужно {card['cost']}, есть {state['pool']['influence']}.")

    state["pool"]["influence"] -= card["cost"]
    player["discard"].append(_make_instance(state, STAPLE_CARD_ID))
    _add_log(state, f"{player['name']} нанимает «{card['name']}» за {card['cost']} Влияния.")
    return state


def trash_card(state: dict[str, Any], user_id: int, zone: str, uid: str) -> dict[str, Any]:
    player, opp = _get_active_and_opp(state, user_id)
    _ensure_no_pending_prompts(state, player)

    if state["pool"]["trash"] <= 0:
        raise GameError("Нет доступных зарядов отречения в этом ходу.")
    if zone not in ("hand", "discard", "market"):
        raise GameError("Отречься можно от карты из руки, сброса или с Рынка.")

    pile = state["market"] if zone == "market" else player[zone]
    idx = next((i for i, c in enumerate(pile) if c["uid"] == uid), None)
    if idx is None:
        raise GameError("Карта для отречения не найдена.")

    target = pile[idx]
    card = get_card(target["card_id"])
    if int(card["cost"]) > MAX_EXILE_COST:
        raise GameError(f"Отречься можно только от карты ценой {MAX_EXILE_COST} или меньше.")

    removed = pile.pop(idx)
    state["pool"]["trash"] -= 1
    state["exiled_this_turn"].append({"uid": removed["uid"], "card_id": removed["card_id"]})
    state["turn_flags"]["exiled"] = True

    if zone == "market":
        _refill_market(state)
        zone_ru = "Рынка"
    else:
        player["exiled_count"] += 1
        zone_ru = "руки" if zone == "hand" else "сброса"

    _add_log(state, f"{player['name']} отрекается от «{card['name']}» ({zone_ru}).")
    _check_combos(state, player, opp)
    return state


def return_exiled_card(state: dict[str, Any], user_id: int, uid: str) -> dict[str, Any]:
    player, _ = _get_active_and_opp(state, user_id)
    _ensure_no_pending_prompts(state, player)

    if state["pool"]["return_exiled"] <= 0:
        raise GameError("Нет доступных эффектов возврата карты.")

    idx = next((i for i, c in enumerate(state["exiled_this_turn"]) if c["uid"] == uid), None)
    if idx is None:
        raise GameError("Эта карта не найдена среди изгнанных в текущем ходу.")

    item = state["exiled_this_turn"].pop(idx)
    card = get_card(item["card_id"])
    restored = _make_instance(state, card["id"])
    # Верх личной колоды — конец списка deck (так как _draw_cards берёт через pop())
    player["deck"].append(restored)
    state["pool"]["return_exiled"] -= 1
    _add_log(state, f"{player['name']} возвращает «{card['name']}» на верх колоды.")
    return state


def destroy_location(state: dict[str, Any], user_id: int, uid: str) -> dict[str, Any]:
    player, opp = _get_active_and_opp(state, user_id)
    _ensure_no_pending_prompts(state, player)

    if state["pool"]["destroy_loc"] <= 0:
        raise GameError("Нет доступного эффекта разрушения локации.")

    idx = next((i for i, loc in enumerate(opp["locations"]) if loc["uid"] == uid), None)
    if idx is None:
        raise GameError("Локация соперника не найдена.")

    destroyed = opp["locations"].pop(idx)
    card = get_card(destroyed["card_id"])
    destroyed["hp"] = destroyed["max_hp"]
    destroyed["combo_triggered"] = False
    opp["discard"].append(destroyed)
    state["pool"]["destroy_loc"] -= 1
    _add_log(state, f"{player['name']} мгновенно разрушает локацию «{card['name']}».")
    return state


def _has_guardian(opp: dict[str, Any]) -> bool:
    return any(get_card(loc["card_id"]).get("guardian") for loc in opp["locations"])


def attack_location(state: dict[str, Any], user_id: int, uid: str) -> dict[str, Any]:
    player, opp = _get_active_and_opp(state, user_id)
    _ensure_no_pending_prompts(state, player)

    if state["pool"]["madness"] <= 0:
        raise GameError("Нет очков урона для атаки.")

    idx = next((i for i, loc in enumerate(opp["locations"]) if loc["uid"] == uid), None)
    if idx is None:
        raise GameError("Локация соперника не найдена.")

    loc = opp["locations"][idx]
    card = get_card(loc["card_id"])
    if _has_guardian(opp) and not card.get("guardian"):
        raise GameError("Сначала нужно уничтожить локацию со Стражем.")

    dmg = min(state["pool"]["madness"], loc["hp"])
    state["pool"]["madness"] -= dmg
    loc["hp"] -= dmg

    if loc["hp"] <= 0:
        destroyed = opp["locations"].pop(idx)
        destroyed["hp"] = destroyed["max_hp"]
        destroyed["combo_triggered"] = False
        opp["discard"].append(destroyed)
        _add_log(state, f"{player['name']} разрушает локацию «{card['name']}» ({dmg} урона).")
    else:
        _add_log(
            state,
            f"{player['name']} наносит {dmg} урона по «{card['name']}» ({loc['hp']}/{loc['max_hp']}).",
        )
    return state


def attack_player(state: dict[str, Any], user_id: int) -> dict[str, Any]:
    player, opp = _get_active_and_opp(state, user_id)
    _ensure_no_pending_prompts(state, player)

    if state["pool"]["madness"] <= 0:
        raise GameError("Нет очков урона для атаки.")
    if _has_guardian(opp):
        raise GameError("Путь перекрыт Стражем. Сначала разрушьте локацию-Страж.")

    dmg = state["pool"]["madness"]
    state["pool"]["madness"] = 0
    opp["sanity"] = max(0, opp["sanity"] - dmg)
    _add_log(state, f"{player['name']} наносит {dmg} урона. Рассудок {opp['name']}: {opp['sanity']}.")

    if opp["sanity"] <= 0:
        state["status"] = "finished"
        state["winner_id"] = player["user_id"]
        _add_log(state, f"{player['name']} сокрушает рассудок соперника и побеждает.")

    return state


def _finish_by_market_empty(state: dict[str, Any]) -> None:
    p0, p1 = state["players"][0], state["players"][1]
    if p0["sanity"] > p1["sanity"]:
        winner = p0
    elif p1["sanity"] > p0["sanity"]:
        winner = p1
    else:
        c0 = len(p0["deck"]) + len(p0["hand"]) + len(p0["discard"]) + len(p0["locations"])
        c1 = len(p1["deck"]) + len(p1["hand"]) + len(p1["discard"]) + len(p1["locations"])
        winner = p0 if c0 >= c1 else p1

    state["status"] = "finished"
    state["winner_id"] = winner["user_id"]
    _add_log(
        state,
        f"Общая колода Рынка иссякла. По уровню рассудка побеждает {winner['name']} ({winner['sanity']}).",
    )


def _begin_next_turn(state: dict[str, Any]) -> None:
    player = state["players"][state["active_idx"]]
    opp = state["players"][1 - state["active_idx"]]

    _reset_turn_context(state)

    if player["pending_discard"] > 0:
        player["pending_discard"] = min(player["pending_discard"], len(player["hand"]))

    # Активируем все локации активного игрока в начале его хода
    for loc in player["locations"]:
        loc["combo_triggered"] = False
        card = get_card(loc["card_id"])
        _apply_effect(state, player, opp, card["effect"], card["name"])
        _queue_choice_if_needed(state, loc, card)

    _check_combos(state, player, opp)


def _finish_turn_cycle(state: dict[str, Any]) -> None:
    player = state["players"][state["active_idx"]]
    opp = state["players"][1 - state["active_idx"]]

    if not state["market_deck"] and state["status"] == "active":
        _finish_by_market_empty(state)
        return

    # Недобитые локации соперника восстанавливают прочность в конце хода
    for loc in opp["locations"]:
        loc["hp"] = loc["max_hp"]

    # Сбрасываем разыгранные карты и остаток руки активного игрока
    for inst in player["in_play"] + player["hand"]:
        inst["combo_triggered"] = False
        player["discard"].append(inst)
    player["in_play"] = []
    player["hand"] = []
    player["pending_discard"] = 0

    _draw_cards(player, 5)

    state["active_idx"] = 1 - state["active_idx"]
    if state["active_idx"] == 0:
        state["turn"] += 1

    _begin_next_turn(state)


def end_turn(state: dict[str, Any], user_id: int) -> dict[str, Any]:
    player, _ = _get_active_and_opp(state, user_id)
    _ensure_no_pending_prompts(state, player)

    _finish_turn_cycle(state)

    if state["status"] == "active" and state["players"][state["active_idx"]]["is_bot"]:
        _run_bot_turn(state)

    return state


def _bot_faction_counts(bot: dict[str, Any]) -> dict[str, int]:
    counts: dict[str, int] = {}
    all_owned = bot["deck"] + bot["hand"] + bot["in_play"] + bot["locations"] + bot["discard"]
    for inst in all_owned:
        f = get_card(inst["card_id"])["faction"]
        if f != "starter":
            counts[f] = counts.get(f, 0) + 1
    return counts


def _bot_resolve_prompts(state: dict[str, Any], bot: dict[str, Any], human: dict[str, Any]) -> None:
    uid = bot["user_id"]
    guard = 0
    while guard < 20 and state["status"] == "active":
        guard += 1
        if bot["pending_discard"] > 0 and bot["hand"]:
            # Сбрасываем самую дешёвую / стартовую карту
            weakest = min(
                bot["hand"],
                key=lambda inst: (
                    0 if inst["card_id"] in ("starter_follower", "starter_whisper") else 1,
                    get_card(inst["card_id"])["cost"],
                ),
            )
            discard_from_hand(state, uid, weakest["uid"])
            continue

        if state["pending_choices"]:
            opts = state["pending_choices"][0]["options"]
            best_idx = 0
            best_score = -1e9
            for idx, opt in enumerate(opts):
                s = 0.0
                if opt.get("influence", 0):
                    # В начале партии и при наличии доступных покупок влияние ценнее
                    s += opt["influence"] * (2.6 if state["turn"] <= 5 else 1.5)
                if opt.get("madness", 0):
                    s += opt["madness"] * (2.4 if human["sanity"] <= 20 else 1.8)
                if opt.get("heal", 0):
                    missing = max(0, MAX_SANITY - bot["sanity"])
                    s += min(opt["heal"], missing) * (2.2 if bot["sanity"] < 30 else 1.1)
                if s > best_score:
                    best_score = s
                    best_idx = idx
            resolve_choice(state, uid, best_idx)
            continue

        break


def _run_bot_turn(state: dict[str, Any]) -> None:
    bot = state["players"][state["active_idx"]]
    human = state["players"][1 - state["active_idx"]]
    uid = bot["user_id"]

    _bot_resolve_prompts(state, bot, human)

    # 1. Разыгрываем все карты с руки, сразу закрывая выборы и сбросы
    safety = 0
    while bot["hand"] and safety < 24 and state["status"] == "active":
        safety += 1
        play_card(state, uid, bot["hand"][0]["uid"])
        _bot_resolve_prompts(state, bot, human)

    # 2. Мгновенно разрушаем самую опасную локацию соперника
    while state["pool"]["destroy_loc"] > 0 and human["locations"]:
        target = max(
            human["locations"],
            key=lambda l: (1 if get_card(l["card_id"]).get("guardian") else 0, l["max_hp"]),
        )
        destroy_location(state, uid, target["uid"])

    # 3. Отречение: если есть «Возврат карты», изгоняем топ-карту <=6 с Рынка и забираем на верх колоды
    while state["pool"]["trash"] > 0:
        if state["pool"]["return_exiled"] > 0:
            market_targets = [
                c for c in state["market"] if get_card(c["card_id"])["cost"] <= MAX_EXILE_COST
            ]
            if market_targets:
                best_m = max(market_targets, key=lambda c: get_card(c["card_id"])["cost"])
                trash_card(state, uid, "market", best_m["uid"])
                _bot_resolve_prompts(state, bot, human)
                continue

        target_zone = None
        target_uid = None
        for zone in ("discard", "hand"):
            for inst in bot[zone]:
                if inst["card_id"] in ("starter_follower", "starter_whisper"):
                    target_zone = zone
                    target_uid = inst["uid"]
                    break
            if target_uid:
                break
        if target_uid and target_zone:
            trash_card(state, uid, target_zone, target_uid)
            _bot_resolve_prompts(state, bot, human)
            continue
        break

    # 4. Возврат из отречения на верх колоды
    while state["pool"]["return_exiled"] > 0 and state["exiled_this_turn"]:
        valuable = [
            c for c in state["exiled_this_turn"] if get_card(c["card_id"])["cost"] >= 2
        ]
        if not valuable:
            break
        best_ret = max(valuable, key=lambda c: get_card(c["card_id"])["cost"])
        return_exiled_card(state, uid, best_ret["uid"])

    # 5. Покупаем лучшие доступные карты с учётом синергии
    buy_safety = 0
    while state["pool"]["influence"] > 0 and buy_safety < 6:
        buy_safety += 1
        factions = _bot_faction_counts(bot)
        affordable = [
            inst
            for inst in state["market"]
            if get_card(inst["card_id"])["cost"] <= state["pool"]["influence"]
        ]
        if affordable:
            def score(inst: dict[str, Any]) -> float:
                c = get_card(inst["card_id"])
                synergy = min(factions.get(c["faction"], 0), 4) * 0.75
                loc_bonus = 1.1 if c["type"] == "location" else 0.0
                return c["cost"] * 2.0 + synergy + loc_bonus

            best = max(affordable, key=score)
            buy_market_card(state, uid, best["uid"])
        elif state["pool"]["influence"] >= get_card(STAPLE_CARD_ID)["cost"]:
            buy_staple_card(state, uid)
        else:
            break

    # 6. Жертвуем стартовых Послушников в поздней игре или ради добивания / сноса Стража
    for inst in list(bot["in_play"]):
        card = get_card(inst["card_id"])
        sac = card.get("sacrifice") or {}
        if not _has_any_effect(sac):
            continue
        if inst["card_id"] == STAPLE_CARD_ID and state["turn"] >= 6:
            sacrifice_card(state, uid, inst["uid"])
            _bot_resolve_prompts(state, bot, human)
        elif sac.get("madness", 0) > 0 and not _has_guardian(human):
            if state["pool"]["madness"] + sac["madness"] >= human["sanity"]:
                sacrifice_card(state, uid, inst["uid"])
                _bot_resolve_prompts(state, bot, human)

    # 7. Атакуем локации-Стражи, затем обычные локации, затем игрока
    while state["pool"]["madness"] > 0 and state["status"] == "active":
        guardians = [loc for loc in human["locations"] if get_card(loc["card_id"]).get("guardian")]
        if guardians:
            killable = [loc for loc in guardians if loc["hp"] <= state["pool"]["madness"]]
            if killable:
                target = max(killable, key=lambda l: l["hp"])
                attack_location(state, uid, target["uid"])
                continue
            break

        non_guardians = [loc for loc in human["locations"] if not get_card(loc["card_id"]).get("guardian")]
        killable_ng = [loc for loc in non_guardians if loc["hp"] <= state["pool"]["madness"]]
        if killable_ng and human["sanity"] > state["pool"]["madness"]:
            target = max(killable_ng, key=lambda l: l["hp"])
            attack_location(state, uid, target["uid"])
            continue

        attack_player(state, uid)
        break

    if state["status"] == "active":
        _finish_turn_cycle(state)


def _serialize_card(inst: dict[str, Any]) -> dict[str, Any]:
    card = get_card(inst["card_id"])
    f_info = FACTIONS[card["faction"]]
    req = card.get("combo_req", "faction")
    data = {
        "uid": inst["uid"],
        "card_id": card["id"],
        "name": card["name"],
        "faction": card["faction"],
        "faction_name": f_info["name"],
        "faction_color": f_info["color"],
        "faction_badge": f_info["badge"],
        "type": card["type"],
        "cost": card["cost"],
        "guardian": card["guardian"],
        "defense": card["defense"],
        "effect": card["effect"],
        "choice": card.get("choice") or [],
        "combo_req": req,
        "combo_req_label": COMBO_REQ_LABELS.get(req, ""),
        "combo": card["combo"],
        "sacrifice": card.get("sacrifice") or {},
        "has_sacrifice": _has_any_effect(card.get("sacrifice")),
        "combo_triggered": bool(inst.get("combo_triggered", False)),
    }
    if card["type"] == "location":
        data["hp"] = inst.get("hp", card["defense"])
        data["max_hp"] = inst.get("max_hp", card["defense"])
    return data


def get_public_state(state: dict[str, Any], viewer_id: int) -> dict[str, Any]:
    _ensure_v2_fields(state)
    me_idx = next((i for i, p in enumerate(state["players"]) if p["user_id"] == viewer_id), None)
    if me_idx is None:
        raise GameError("Вы не участвуете в этой партии.")

    me = state["players"][me_idx]
    opp = state["players"][1 - me_idx] if len(state["players"]) > 1 else None
    is_my_turn = state["status"] == "active" and state["active_idx"] == me_idx

    active_factions: dict[str, int] = {}
    if is_my_turn:
        for inst in me["in_play"] + me["locations"]:
            f = get_card(inst["card_id"])["faction"]
            if f != "starter":
                active_factions[f] = active_factions.get(f, 0) + 1

    staple = get_card(STAPLE_CARD_ID)

    exiled_serialized = []
    if is_my_turn:
        for item in state["exiled_this_turn"]:
            exiled_serialized.append(_serialize_card(item))

    return {
        "code": state["code"],
        "mode": state["mode"],
        "status": state["status"],
        "turn": state["turn"],
        "is_my_turn": is_my_turn,
        "winner_id": state.get("winner_id"),
        "pool": state["pool"] if is_my_turn else _empty_pool(),
        "turn_flags": state["turn_flags"] if is_my_turn else {"discarded": False, "exiled": False},
        "pending_choice": state["pending_choices"][0] if (is_my_turn and state["pending_choices"]) else None,
        "pending_discard": me["pending_discard"] if (is_my_turn and me["hand"]) else 0,
        "exiled_this_turn": exiled_serialized,
        "max_exile_cost": MAX_EXILE_COST,
        "active_factions": active_factions,
        "market_deck_count": len(state["market_deck"]),
        "market": [_serialize_card(c) for c in state["market"]],
        "staple": {
            "card_id": staple["id"],
            "name": staple["name"],
            "cost": staple["cost"],
            "effect": staple["effect"],
            "choice": staple.get("choice") or [],
            "sacrifice": staple.get("sacrifice") or {},
        },
        "me": {
            "user_id": me["user_id"],
            "name": me["name"],
            "sanity": me["sanity"],
            "max_sanity": MAX_SANITY,
            "deck_count": len(me["deck"]),
            "discard_count": len(me["discard"]),
            "exiled_count": me["exiled_count"],
            "hand": [_serialize_card(c) for c in me["hand"]],
            "in_play": [_serialize_card(c) for c in me["in_play"]],
            "locations": [_serialize_card(c) for c in me["locations"]],
            "discard": [_serialize_card(c) for c in me["discard"]],
        },
        "opponent": (
            {
                "user_id": opp["user_id"],
                "name": opp["name"],
                "is_bot": opp["is_bot"],
                "sanity": opp["sanity"],
                "max_sanity": MAX_SANITY,
                "deck_count": len(opp["deck"]),
                "hand_count": len(opp["hand"]),
                "discard_count": len(opp["discard"]),
                "has_guardian": _has_guardian(opp),
                "locations": [_serialize_card(c) for c in opp["locations"]],
                "in_play": [_serialize_card(c) for c in opp["in_play"]],
            }
            if opp
            else None
        ),
        "log": state["log"][-20:],
    }
