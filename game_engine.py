"""Игровой движок «Миры Безумия»."""
from __future__ import annotations

import random
from typing import Any

from cards_db import (
    FACTIONS,
    MAX_SANITY,
    STAPLE_CARD_ID,
    STARTING_SANITY,
    build_market_deck_ids,
    build_starter_deck_ids,
    get_card,
)

BOT_USER_ID = -1
BOT_DIFFICULTY_NAMES: dict[str, str] = {
    "easy": "Древний (Новичок)",
    "normal": "Древний (Обычный)",
    "hard": "Древний (Мастер)",
}
VALID_BOT_DIFFICULTIES = ("easy", "normal", "hard")
MARKET_SIZE = 5
MAX_LOG_ITEMS = 30
MAX_EVENTS = 45
MAX_EXILE_MARKET_COST = 6
MAX_OPP_DISCARD_PER_TURN = 1


class GameError(Exception):
    pass


def _next_uid(state: dict[str, Any]) -> str:
    state["uid_seq"] += 1
    return f"c{state['uid_seq']}"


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


def _sanities_snapshot(state: dict[str, Any]) -> dict[str, int]:
    return {str(p["user_id"]): int(p["sanity"]) for p in state.get("players", [])}


def _emit_event(
    state: dict[str, Any],
    ev_type: str,
    actor: dict[str, Any],
    card: dict[str, Any] | None = None,
    summary: str = "",
    extra: dict[str, Any] | None = None,
) -> None:
    state["event_seq"] = int(state.get("event_seq", 0)) + 1
    ev: dict[str, Any] = {
        "id": state["event_seq"],
        "type": ev_type,
        "actor_id": actor["user_id"],
        "actor_name": actor["name"],
        "summary": summary,
        "sanities": _sanities_snapshot(state),
    }
    if card is not None:
        f_info = FACTIONS.get(card["faction"], FACTIONS["starter"])
        ev["card_id"] = card["id"]
        ev["card_name"] = card["name"]
        ev["faction"] = card["faction"]
        ev["faction_color"] = f_info["color"]
        ev["cost"] = card.get("cost", 0)
    if extra:
        ev.update(extra)
    events = state.setdefault("events", [])
    events.append(ev)
    if len(events) > MAX_EVENTS:
        state["events"] = events[-MAX_EVENTS:]


def _empty_pool() -> dict[str, int]:
    return {
        "influence": 0,
        "madness": 0,
        "trash": 0,
        "destroy_loc": 0,
        "return_exiled": 0,
    }


def _ensure_state_compat(state: dict[str, Any]) -> None:
    pool = state.setdefault("pool", _empty_pool())
    for k in ("influence", "madness", "trash", "destroy_loc", "return_exiled"):
        pool.setdefault(k, 0)
    flags = state.setdefault("turn_flags", {"exiled": False, "discarded": False})
    flags.setdefault("exiled", False)
    flags.setdefault("discarded", False)
    state.setdefault("exiled_this_turn", [])
    state.setdefault("event_seq", 0)
    state.setdefault("events", [])
    state.setdefault("first_idx", 0)
    if state.get("bot_difficulty") not in VALID_BOT_DIFFICULTIES:
        state["bot_difficulty"] = "normal"
    for p in state.get("players", []):
        p.setdefault("pending_discard", 0)
        p.setdefault("pending_self_discard", 0)
        p.setdefault("exiled_count", 0)


def _reset_turn_trackers(state: dict[str, Any]) -> None:
    state["pool"] = _empty_pool()
    state["turn_flags"] = {"exiled": False, "discarded": False}
    state["exiled_this_turn"] = []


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
        "pending_self_discard": 0,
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


def _check_market_exhausted(state: dict[str, Any]) -> None:
    if state["status"] != "active":
        return
    if not state["market_deck"] and len(state["market"]) < MARKET_SIZE:
        p0, p1 = state["players"][0], state["players"][1]
        if p0["sanity"] > p1["sanity"]:
            winner = p0
        elif p1["sanity"] > p0["sanity"]:
            winner = p1
        else:
            c0 = len(p0["deck"]) + len(p0["hand"]) + len(p0["discard"]) + len(p0["in_play"]) + len(p0["locations"])
            c1 = len(p1["deck"]) + len(p1["hand"]) + len(p1["discard"]) + len(p1["in_play"]) + len(p1["locations"])
            winner = p0 if c0 >= c1 else p1
        state["status"] = "finished"
        state["winner_id"] = winner["user_id"]
        _add_log(state, f"Общая колода рынка иссякла! Побеждает {winner['name']} по рассудку ({winner['sanity']}).")


def create_game_state(
    code: str,
    mode: str,
    host_id: int,
    host_name: str,
    bot_difficulty: str = "normal",
) -> dict[str, Any]:
    diff = bot_difficulty if bot_difficulty in VALID_BOT_DIFFICULTIES else "normal"
    market_deck = build_market_deck_ids()
    random.shuffle(market_deck)

    state: dict[str, Any] = {
        "code": code.upper(),
        "mode": mode,
        "bot_difficulty": diff,
        "status": "waiting",
        "turn": 1,
        "first_idx": 0,
        "active_idx": 0,
        "winner_id": None,
        "stats_recorded": False,
        "uid_seq": 0,
        "event_seq": 0,
        "events": [],
        "market_deck": market_deck,
        "market": [],
        "pool": _empty_pool(),
        "turn_flags": {"exiled": False, "discarded": False},
        "exiled_this_turn": [],
        "players": [],
        "log": [],
    }
    _refill_market(state)

    host = _make_player(state, host_id, host_name, is_bot=False)
    state["players"].append(host)

    if mode == "solo":
        bot_name = BOT_DIFFICULTY_NAMES[diff]
        bot = _make_player(state, BOT_USER_ID, bot_name, is_bot=True)
        state["players"].append(bot)
        state["status"] = "active"

        # Честная жеребьёвка первого хода (50/50)
        first_idx = random.choice([0, 1])
        state["first_idx"] = first_idx
        state["active_idx"] = first_idx

        first = state["players"][first_idx]
        second = state["players"][1 - first_idx]
        _draw_cards(first, 3)
        _draw_cards(second, 5)
        _add_log(state, f"Партия против {bot_name} началась! Жеребьёвка: первым ходит {first['name']} (3 карты).")

        # Если жребий выпал на ИИ — он сразу совершает свой первый ход на 3 картах
        if first["is_bot"]:
            _run_bot_turn(state)
    else:
        _add_log(state, f"{host['name']} создал(а) комнату {code.upper()}. Ждём соперника...")

    return state


def join_game_state(state: dict[str, Any], guest_id: int, guest_name: str) -> dict[str, Any]:
    _ensure_state_compat(state)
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
    first_idx = random.choice([0, 1])
    state["first_idx"] = first_idx
    state["active_idx"] = first_idx

    first = state["players"][first_idx]
    second = state["players"][1 - first_idx]
    _draw_cards(first, 3)
    _draw_cards(second, 5)
    _add_log(state, f"{guest['name']} присоединился(ась)! Первым ходит {first['name']} (3 карты).")
    return state


def _get_active_and_opp(
    state: dict[str, Any],
    user_id: int,
    allow_pending_discard: bool = False,
) -> tuple[dict[str, Any], dict[str, Any]]:
    _ensure_state_compat(state)
    if state["status"] != "active":
        raise GameError("Партия сейчас не активна.")
    active = state["players"][state["active_idx"]]
    if active["user_id"] != user_id:
        raise GameError("Сейчас ход соперника.")
    if not allow_pending_discard and active.get("pending_self_discard", 0) > 0 and active["hand"]:
        raise GameError(f"Сначала выберите карту для сброса из руки ({active['pending_self_discard']}).")
    opp = state["players"][1 - state["active_idx"]]
    return active, opp


def _has_any_effect(eff: dict[str, int] | None) -> bool:
    return bool(eff) and any(int(v or 0) > 0 for v in eff.values())


def _apply_effect(
    state: dict[str, Any],
    player: dict[str, Any],
    opp: dict[str, Any],
    eff: dict[str, int],
    source_label: str,
    prefix: str = "",
) -> tuple[list[str], int]:
    parts: list[str] = []
    healed = 0
    if eff.get("influence", 0) > 0:
        state["pool"]["influence"] += eff["influence"]
        parts.append(f"+{eff['influence']} Влияние")
    if eff.get("madness", 0) > 0:
        state["pool"]["madness"] += eff["madness"]
        parts.append(f"+{eff['madness']} Урон")
    if eff.get("heal", 0) > 0:
        old_s = player["sanity"]
        player["sanity"] = min(MAX_SANITY, player["sanity"] + eff["heal"])
        healed = player["sanity"] - old_s
        if healed > 0:
            parts.append(f"+{healed} Рассудок")
    if eff.get("draw", 0) > 0:
        drawn = _draw_cards(player, eff["draw"])
        if drawn:
            parts.append(f"+{len(drawn)} Добор")
    if eff.get("loot", 0) > 0:
        drawn = _draw_cards(player, eff["loot"])
        if drawn:
            need_drop = min(eff["loot"], len(player["hand"]))
            player["pending_self_discard"] += need_drop
            parts.append(f"Прокрутка +{len(drawn)}/-{need_drop}")
    if eff.get("trash", 0) > 0:
        state["pool"]["trash"] += eff["trash"]
        parts.append(f"+{eff['trash']} Очистка")
    if eff.get("opp_discard", 0) > 0:
        opp["pending_discard"] = min(MAX_OPP_DISCARD_PER_TURN, opp["pending_discard"] + eff["opp_discard"])
        parts.append("Сброс врагу (1)")
    if eff.get("destroy_loc", 0) > 0:
        state["pool"]["destroy_loc"] += eff["destroy_loc"]
        parts.append("Разрушение локации")
    if eff.get("return_exiled", 0) > 0:
        state["pool"]["return_exiled"] += eff["return_exiled"]
        parts.append("Возврат изгнанной")

    if parts and prefix:
        _add_log(state, f"{prefix} «{source_label}»: {', '.join(parts)}")
    return parts, healed


def _combo_requirement_met(
    state: dict[str, Any],
    player: dict[str, Any],
    inst: dict[str, Any],
    card: dict[str, Any],
    faction_counts: dict[str, int],
) -> bool:
    req = card.get("combo_req", "faction")
    if req == "exiled":
        return bool(state["turn_flags"].get("exiled"))
    if req == "discarded":
        return bool(state["turn_flags"].get("discarded"))
    if req == "location":
        other_locs = [loc for loc in player["locations"] if loc["uid"] != inst["uid"]]
        return len(other_locs) >= 1
    faction = card["faction"]
    return faction != "starter" and faction_counts.get(faction, 0) >= 2


def _check_triggers(state: dict[str, Any], player: dict[str, Any], opp: dict[str, Any]) -> None:
    board_cards = player["in_play"] + player["locations"]
    counts: dict[str, int] = {}
    for inst in board_cards:
        faction = get_card(inst["card_id"])["faction"]
        if faction != "starter":
            counts[faction] = counts.get(faction, 0) + 1

    for inst in board_cards:
        if inst.get("combo_triggered"):
            continue
        card = get_card(inst["card_id"])
        if not _has_any_effect(card.get("combo")):
            continue
        if _combo_requirement_met(state, player, inst, card, counts):
            inst["combo_triggered"] = True
            parts, healed = _apply_effect(state, player, opp, card["combo"], card["name"], prefix="Комбо")
            if parts:
                _emit_event(
                    state,
                    "combo",
                    player,
                    card=card,
                    summary=" · ".join(parts),
                    extra={"healed": healed},
                )


def _record_exile(state: dict[str, Any], player: dict[str, Any], inst: dict[str, Any]) -> None:
    inst["combo_triggered"] = False
    state["turn_flags"]["exiled"] = True
    state["exiled_this_turn"].append({"uid": inst["uid"], "card_id": inst["card_id"]})
    player["exiled_count"] += 1


def play_card(
    state: dict[str, Any],
    user_id: int,
    uid: str,
    choice_idx: int | None = None,
) -> dict[str, Any]:
    player, opp = _get_active_and_opp(state, user_id)
    idx = next((i for i, c in enumerate(player["hand"]) if c["uid"] == uid), None)
    if idx is None:
        raise GameError("Эта карта не найдена в вашей руке.")

    card = get_card(player["hand"][idx]["card_id"])
    choices = card.get("choices") or []
    if choices:
        if choice_idx is None or choice_idx not in range(len(choices)):
            raise GameError("Выберите вариант эффекта этой карты.")

    inst = player["hand"].pop(idx)
    inst["combo_triggered"] = False

    if card["type"] == "location":
        inst["hp"] = int(card["defense"])
        inst["max_hp"] = int(card["defense"])
        player["locations"].append(inst)
        _add_log(state, f"{player['name']} выставляет локацию «{card['name']}» ({card['defense']}).")
    else:
        player["in_play"].append(inst)

    all_parts: list[str] = []
    total_healed = 0
    if _has_any_effect(card.get("effect")):
        p1, h1 = _apply_effect(state, player, opp, card["effect"], card["name"])
        all_parts.extend(p1)
        total_healed += h1
    if choices and choice_idx is not None:
        p2, h2 = _apply_effect(state, player, opp, choices[choice_idx], card["name"], prefix="Выбор")
        all_parts.extend(p2)
        total_healed += h2

    _emit_event(
        state,
        "play",
        player,
        card=card,
        summary=" · ".join(all_parts) or ("Локация на столе" if card["type"] == "location" else "Разыграно"),
        extra={
            "is_location": card["type"] == "location",
            "healed": total_healed,
        },
    )

    _check_triggers(state, player, opp)
    return state


def play_all_cards(state: dict[str, Any], user_id: int) -> dict[str, Any]:
    player, _ = _get_active_and_opp(state, user_id)
    if not player["hand"]:
        raise GameError("В руке нет карт для розыгрыша.")

    played_any = False
    snapshot_uids = [c["uid"] for c in player["hand"]]
    for uid in snapshot_uids:
        if player.get("pending_self_discard", 0) > 0:
            break
        inst = next((c for c in player["hand"] if c["uid"] == uid), None)
        if not inst:
            continue
        card = get_card(inst["card_id"])
        if card.get("choices"):
            continue
        play_card(state, user_id, uid)
        played_any = True

    if not played_any:
        raise GameError("В руке остались только карты с выбором эффекта — разыграйте их вручную.")
    return state


def discard_hand_card(state: dict[str, Any], user_id: int, uid: str) -> dict[str, Any]:
    player, opp = _get_active_and_opp(state, user_id, allow_pending_discard=True)
    if player.get("pending_self_discard", 0) <= 0:
        raise GameError("Сейчас не требуется сбрасывать карты.")

    idx = next((i for i, c in enumerate(player["hand"]) if c["uid"] == uid), None)
    if idx is None:
        raise GameError("Карта в руке не найдена.")

    dropped = player["hand"].pop(idx)
    dropped["combo_triggered"] = False
    card = get_card(dropped["card_id"])
    player["discard"].append(dropped)
    player["pending_self_discard"] = max(0, player["pending_self_discard"] - 1)
    state["turn_flags"]["discarded"] = True
    _add_log(state, f"{player['name']} сбрасывает «{card['name']}».")
    _emit_event(state, "discard", player, card=card, summary="Сброс из руки")
    _check_triggers(state, player, opp)
    return state


def sacrifice_card(state: dict[str, Any], user_id: int, zone: str, uid: str) -> dict[str, Any]:
    player, opp = _get_active_and_opp(state, user_id)
    if zone not in ("in_play", "locations"):
        raise GameError("Отречься можно только от разыгранной карты или своей локации.")

    pile = player[zone]
    idx = next((i for i, c in enumerate(pile) if c["uid"] == uid), None)
    if idx is None:
        raise GameError("Карта на столе не найдена.")

    inst = pile[idx]
    card = get_card(inst["card_id"])
    sac = card.get("sacrifice")
    if not _has_any_effect(sac):
        raise GameError("У этой карты нет свойства жертвы.")

    removed = pile.pop(idx)
    _record_exile(state, player, removed)
    parts, healed = _apply_effect(state, player, opp, sac, card["name"], prefix="Жертва")
    _emit_event(
        state,
        "sacrifice",
        player,
        card=card,
        summary=" · ".join(parts) or "Жертва",
        extra={"healed": healed},
    )
    _check_triggers(state, player, opp)
    return state


def buy_market_card(state: dict[str, Any], user_id: int, uid: str) -> dict[str, Any]:
    player, _ = _get_active_and_opp(state, user_id)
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
    _emit_event(state, "buy", player, card=card, summary=f"Покупка за {card['cost']} Влияния")
    _check_market_exhausted(state)
    return state


def buy_staple_card(state: dict[str, Any], user_id: int) -> dict[str, Any]:
    player, _ = _get_active_and_opp(state, user_id)
    card = get_card(STAPLE_CARD_ID)
    if state["pool"]["influence"] < card["cost"]:
        raise GameError(f"Не хватает влияния: нужно {card['cost']}, есть {state['pool']['influence']}.")

    state["pool"]["influence"] -= card["cost"]
    player["discard"].append(_make_instance(state, STAPLE_CARD_ID))
    _add_log(state, f"{player['name']} нанимает «{card['name']}» за {card['cost']} Влияния.")
    _emit_event(state, "buy", player, card=card, summary=f"Найм за {card['cost']} Влияния")
    return state


def trash_card(state: dict[str, Any], user_id: int, zone: str, uid: str) -> dict[str, Any]:
    player, opp = _get_active_and_opp(state, user_id)
    if state["pool"]["trash"] <= 0:
        raise GameError("Нет доступных зарядов очистки в этом ходу.")
    if zone not in ("hand", "discard", "market"):
        raise GameError("Очищать можно карты из руки, сброса или рынка.")

    if zone == "market":
        idx = next((i for i, c in enumerate(state["market"]) if c["uid"] == uid), None)
        if idx is None:
            raise GameError("Карта на рынке не найдена.")
        card = get_card(state["market"][idx]["card_id"])
        if card["cost"] > MAX_EXILE_MARKET_COST:
            raise GameError(f"С рынка можно изгонять карты ценой {MAX_EXILE_MARKET_COST} или меньше.")
        removed = state["market"].pop(idx)
        state["pool"]["trash"] -= 1
        _record_exile(state, player, removed)
        _refill_market(state)
        _add_log(state, f"{player['name']} изгоняет с рынка «{card['name']}».")
        _emit_event(state, "trash", player, card=card, summary="Изгнано с рынка", extra={"zone": "market"})
        _check_triggers(state, player, opp)
        _check_market_exhausted(state)
        return state

    pile = player[zone]
    idx = next((i for i, c in enumerate(pile) if c["uid"] == uid), None)
    if idx is None:
        raise GameError("Карта для очистки не найдена.")

    removed = pile.pop(idx)
    card = get_card(removed["card_id"])
    state["pool"]["trash"] -= 1
    _record_exile(state, player, removed)
    zone_ru = "руки" if zone == "hand" else "сброса"
    _add_log(state, f"{player['name']} изгоняет «{card['name']}» из {zone_ru}.")
    _emit_event(state, "trash", player, card=card, summary=f"Изгнано из {zone_ru}", extra={"zone": zone})
    _check_triggers(state, player, opp)
    return state


def return_exiled_card(state: dict[str, Any], user_id: int, uid: str) -> dict[str, Any]:
    player, _ = _get_active_and_opp(state, user_id)
    if state["pool"]["return_exiled"] <= 0:
        raise GameError("Нет доступного возврата изгнанных карт.")

    idx = next((i for i, c in enumerate(state["exiled_this_turn"]) if c["uid"] == uid), None)
    if idx is None:
        raise GameError("Эта карта не была изгнана в текущем ходу.")

    rec = state["exiled_this_turn"].pop(idx)
    card = get_card(rec["card_id"])
    restored = _make_instance(state, rec["card_id"])
    player["deck"].append(restored)
    state["pool"]["return_exiled"] -= 1
    player["exiled_count"] = max(0, player["exiled_count"] - 1)
    _add_log(state, f"{player['name']} возвращает «{card['name']}» на верх своей колоды.")
    _emit_event(state, "return_exiled", player, card=card, summary="Возврат на верх колоды")
    return state


def destroy_opponent_location(state: dict[str, Any], user_id: int, uid: str) -> dict[str, Any]:
    player, opp = _get_active_and_opp(state, user_id)
    if state["pool"]["destroy_loc"] <= 0:
        raise GameError("Нет эффекта мгновенного разрушения локации.")

    idx = next((i for i, loc in enumerate(opp["locations"]) if loc["uid"] == uid), None)
    if idx is None:
        raise GameError("Локация соперника не найдена.")

    destroyed = opp["locations"].pop(idx)
    card = get_card(destroyed["card_id"])
    destroyed["hp"] = destroyed["max_hp"]
    destroyed["combo_triggered"] = False
    opp["discard"].append(destroyed)
    state["pool"]["destroy_loc"] -= 1
    _add_log(state, f"{player['name']} мгновенно разрушает локацию «{card['name']}»!")
    _emit_event(state, "destroy_loc", player, card=card, summary="Локация разрушена!", extra={"target_id": opp["user_id"]})
    return state


def _has_guardian(opp: dict[str, Any]) -> bool:
    return any(get_card(loc["card_id"]).get("guardian") for loc in opp["locations"])


def attack_location(state: dict[str, Any], user_id: int, uid: str) -> dict[str, Any]:
    player, opp = _get_active_and_opp(state, user_id)
    if state["pool"]["madness"] <= 0:
        raise GameError("Нет очков Урона для атаки.")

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

    destroyed_flag = loc["hp"] <= 0
    if destroyed_flag:
        destroyed = opp["locations"].pop(idx)
        destroyed["hp"] = destroyed["max_hp"]
        destroyed["combo_triggered"] = False
        opp["discard"].append(destroyed)
        _add_log(state, f"{player['name']} разрушает локацию «{card['name']}» ({dmg} урона).")
        summary = f"Разрушено (-{dmg} урона)"
    else:
        _add_log(
            state,
            f"{player['name']} наносит {dmg} урона по «{card['name']}» (осталось {loc['hp']}/{loc['max_hp']}).",
        )
        summary = f"Удар по локации -{dmg} ({loc['hp']}/{loc['max_hp']})"

    _emit_event(
        state,
        "attack_loc",
        player,
        card=card,
        summary=summary,
        extra={"dmg": dmg, "destroyed": destroyed_flag, "target_id": opp["user_id"]},
    )
    return state


def attack_player(state: dict[str, Any], user_id: int) -> dict[str, Any]:
    player, opp = _get_active_and_opp(state, user_id)
    if state["pool"]["madness"] <= 0:
        raise GameError("Нет очков Урона для атаки.")
    if _has_guardian(opp):
        raise GameError("Путь перекрыт! Сначала разрушьте локацию со Стражем.")

    dmg = state["pool"]["madness"]
    state["pool"]["madness"] = 0
    opp["sanity"] = max(0, opp["sanity"] - dmg)
    _add_log(state, f"{player['name']} наносит {dmg} урона! Рассудок {opp['name']}: {opp['sanity']}.")
    _emit_event(
        state,
        "attack_player",
        player,
        card=None,
        summary=f"Прямая атака -{dmg} рассудка",
        extra={"dmg": dmg, "target_id": opp["user_id"], "target_name": opp["name"]},
    )

    if opp["sanity"] <= 0:
        state["status"] = "finished"
        state["winner_id"] = player["user_id"]
        _add_log(state, f"{player['name']} сводит соперника с ума и побеждает!")

    return state


def _begin_next_turn(state: dict[str, Any]) -> None:
    player = state["players"][state["active_idx"]]
    opp = state["players"][1 - state["active_idx"]]

    _reset_turn_trackers(state)

    if player.get("pending_discard", 0) > 0 and player["hand"]:
        to_drop = min(player["pending_discard"], MAX_OPP_DISCARD_PER_TURN, len(player["hand"]))
        if player["is_bot"]:
            dropped_names: list[str] = []
            for _ in range(to_drop):
                worst = min(player["hand"], key=lambda c: get_card(c["card_id"])["cost"])
                player["hand"].remove(worst)
                player["discard"].append(worst)
                c_obj = get_card(worst["card_id"])
                dropped_names.append(c_obj["name"])
                _emit_event(state, "discard", player, card=c_obj, summary="Сброс из-за безумия")
            state["turn_flags"]["discarded"] = True
            _add_log(state, f"{player['name']} сбрасывает: {', '.join(dropped_names)}.")
        else:
            player["pending_self_discard"] += to_drop
            _add_log(state, f"{player['name']} должен сбросить карт: {to_drop}.")
    player["pending_discard"] = 0

    for loc in player["locations"]:
        loc["combo_triggered"] = False
        card = get_card(loc["card_id"])
        if _has_any_effect(card.get("effect")):
            parts, healed = _apply_effect(state, player, opp, card["effect"], card["name"])
            if parts:
                _emit_event(
                    state,
                    "location_tick",
                    player,
                    card=card,
                    summary=" · ".join(parts),
                    extra={"healed": healed},
                )
    _check_triggers(state, player, opp)


def _finish_turn_cycle(state: dict[str, Any]) -> None:
    player = state["players"][state["active_idx"]]
    opp = state["players"][1 - state["active_idx"]]

    for loc in opp["locations"]:
        loc["hp"] = loc["max_hp"]

    for inst in player["in_play"] + player["hand"]:
        inst["combo_triggered"] = False
        player["discard"].append(inst)
    player["in_play"] = []
    player["hand"] = []
    player["pending_self_discard"] = 0

    _draw_cards(player, 5)

    state["active_idx"] = 1 - state["active_idx"]
    first_idx = int(state.get("first_idx", 0))
    if state["active_idx"] == first_idx:
        state["turn"] += 1

    _begin_next_turn(state)


def _auto_spend_remaining_madness(state: dict[str, Any], user_id: int) -> None:
    """Перед завершением хода автоматически наносит оставшийся урон (пробивая добиваемых Стражей, затем соперника)."""
    _, opp = _get_active_and_opp(state, user_id)
    while state["status"] == "active" and state["pool"]["madness"] > 0:
        guardians = [loc for loc in opp["locations"] if get_card(loc["card_id"]).get("guardian")]
        if guardians:
            killable = [loc for loc in guardians if loc["hp"] <= state["pool"]["madness"]]
            if killable:
                target = max(killable, key=lambda l: l["hp"])
                attack_location(state, user_id, target["uid"])
                continue
            break
        attack_player(state, user_id)
        break


def end_turn(state: dict[str, Any], user_id: int) -> dict[str, Any]:
    _get_active_and_opp(state, user_id)

    # Автоматически наносим неиспользованный урон перед передачей хода
    if state["pool"]["madness"] > 0:
        _auto_spend_remaining_madness(state, user_id)

    if state["status"] != "active":
        return state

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


def _bot_resolve_self_discards(state: dict[str, Any], bot: dict[str, Any], diff: str) -> None:
    while state["status"] == "active" and bot.get("pending_self_discard", 0) > 0 and bot["hand"]:
        if diff == "easy":
            target = random.choice(bot["hand"])
        else:
            target = min(
                bot["hand"],
                key=lambda c: (get_card(c["card_id"])["cost"], c["card_id"] != "starter_whisper"),
            )
        discard_hand_card(state, bot["user_id"], target["uid"])


def _bot_play_and_utilities(state: dict[str, Any], bot: dict[str, Any], human: dict[str, Any], diff: str) -> None:
    """Циклически разыгрывает руку, применяет очистку/возврат/снос локаций и доигрывает добранные комбо-карты."""
    uid = bot["user_id"]
    normal_trashed_once = False

    for _cycle in range(8):
        if state["status"] != "active":
            break
        progress = False

        # 1. Разыгрываем все карты в руке
        safety = 0
        while bot["hand"] and safety < 25 and state["status"] == "active":
            safety += 1
            _bot_resolve_self_discards(state, bot, diff)
            if not bot["hand"] or state["status"] != "active":
                break

            if diff in ("easy", "normal"):
                inst = bot["hand"][0]
            else:
                def play_priority(item: dict[str, Any]) -> int:
                    c = get_card(item["card_id"])
                    if c["type"] == "location":
                        return 0
                    if c.get("effect", {}).get("trash", 0) > 0 or c.get("effect", {}).get("loot", 0) > 0:
                        return 1
                    if c.get("choices"):
                        return 2
                    return 3

                inst = min(bot["hand"], key=play_priority)

            card = get_card(inst["card_id"])
            choices = card.get("choices") or []
            choice_idx = None
            if choices:
                if diff == "easy":
                    if random.random() < 0.45:
                        choice_idx = random.randrange(len(choices))
                    else:
                        prefer_dmg = (state["turn"] >= 8) or (human["sanity"] <= 12)
                        if prefer_dmg:
                            choice_idx = max(range(len(choices)), key=lambda i: choices[i].get("madness", 0))
                        else:
                            choice_idx = max(range(len(choices)), key=lambda i: choices[i].get("influence", 0))
                elif diff == "normal":
                    if random.random() < 0.2:
                        choice_idx = random.randrange(len(choices))
                    else:
                        prefer_dmg = (state["turn"] >= 7) or (human["sanity"] <= 16) or _has_guardian(human)
                        if prefer_dmg:
                            choice_idx = max(range(len(choices)), key=lambda i: choices[i].get("madness", 0) * 2 + choices[i].get("heal", 0))
                        else:
                            choice_idx = max(range(len(choices)), key=lambda i: choices[i].get("influence", 0) * 2 + choices[i].get("draw", 0) * 2)
                else:
                    prefer_dmg = (state["turn"] >= 6) or (human["sanity"] <= 18) or _has_guardian(human)
                    if prefer_dmg:
                        choice_idx = max(
                            range(len(choices)),
                            key=lambda i: choices[i].get("madness", 0) * 2.2 + choices[i].get("heal", 0) * 0.8 + choices[i].get("loot", 0) * 1.5,
                        )
                    else:
                        choice_idx = max(
                            range(len(choices)),
                            key=lambda i: choices[i].get("influence", 0) * 2.2 + choices[i].get("draw", 0) * 3.0 + choices[i].get("heal", 0) * 0.7,
                        )
            play_card(state, uid, inst["uid"], choice_idx=choice_idx)
            _bot_resolve_self_discards(state, bot, diff)
            progress = True

        # 2. Очистка колоды и рынка (зависит от сложности)
        if diff == "normal" and not normal_trashed_once:
            if state["pool"]["trash"] > 0 and state["status"] == "active":
                normal_trashed_once = True
                if random.random() < 0.45:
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
                        _bot_resolve_self_discards(state, bot, diff)
                        progress = True
        elif diff == "hard":
            while state["pool"]["trash"] > 0 and state["status"] == "active":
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
                if not target_uid:
                    exilable_market = [
                        inst for inst in state["market"] if get_card(inst["card_id"])["cost"] <= MAX_EXILE_MARKET_COST
                    ]
                    if exilable_market:
                        best_deny = max(exilable_market, key=lambda c: get_card(c["card_id"])["cost"])
                        target_zone = "market"
                        target_uid = best_deny["uid"]
                if not target_uid or not target_zone:
                    break
                trash_card(state, uid, target_zone, target_uid)
                _bot_resolve_self_discards(state, bot, diff)
                progress = True

        # 3. Возврат лучшей изгнанной карты (Обычный и Мастер)
        if diff in ("normal", "hard"):
            while state["pool"]["return_exiled"] > 0 and state["exiled_this_turn"] and state["status"] == "active":
                best_ex = max(state["exiled_this_turn"], key=lambda c: get_card(c["card_id"])["cost"])
                if get_card(best_ex["card_id"])["cost"] >= 2:
                    return_exiled_card(state, uid, best_ex["uid"])
                    progress = True
                else:
                    break

        # 4. Мгновенное разрушение локаций игрока
        while state["pool"]["destroy_loc"] > 0 and human["locations"] and state["status"] == "active":
            if diff == "easy":
                target = random.choice(human["locations"])
            else:
                target = max(
                    human["locations"],
                    key=lambda l: (1 if get_card(l["card_id"]).get("guardian") else 0, l["max_hp"]),
                )
            destroy_opponent_location(state, uid, target["uid"])
            progress = True

        # Если очистка/возврат активировали комбо с добором — повторяем цикл, чтобы бот разыграл новые карты!
        if not bot["hand"] or not progress:
            break


def _run_bot_turn(state: dict[str, Any]) -> None:
    _ensure_state_compat(state)
    diff = state.get("bot_difficulty", "normal")
    bot = state["players"][state["active_idx"]]
    human = state["players"][1 - state["active_idx"]]
    uid = bot["user_id"]

    # 1–4. Розыгрыш руки + очистка/возврат/разрушение (с доигрыванием добранных комбо-карт)
    _bot_play_and_utilities(state, bot, human, diff)

    # 5. Покупка карт с рынка
    max_buys = 2 if diff == "easy" else (3 if diff == "normal" else 6)
    buy_safety = 0
    while state["pool"]["influence"] > 0 and buy_safety < max_buys and state["status"] == "active":
        buy_safety += 1
        factions = _bot_faction_counts(bot)
        affordable = [
            inst
            for inst in state["market"]
            if get_card(inst["card_id"])["cost"] <= state["pool"]["influence"]
        ]
        if affordable:
            if diff == "easy":
                best = random.choice(affordable)
            elif diff == "normal":
                def score_norm(item: dict[str, Any]) -> float:
                    c = get_card(item["card_id"])
                    synergy = min(factions.get(c["faction"], 0), 3) * 0.35
                    loc_bonus = 0.5 if c["type"] == "location" else 0.0
                    return c["cost"] * 1.4 + synergy + loc_bonus + random.uniform(0.0, 4.2)

                best = max(affordable, key=score_norm)
            else:
                def score_hard(item: dict[str, Any]) -> float:
                    c = get_card(item["card_id"])
                    synergy = min(factions.get(c["faction"], 0), 4) * 0.9
                    loc_bonus = 1.2 if c["type"] == "location" else 0.0
                    return c["cost"] * 2.0 + synergy + loc_bonus

                best = max(affordable, key=score_hard)
            buy_market_card(state, uid, best["uid"])
        elif state["pool"]["influence"] >= get_card(STAPLE_CARD_ID)["cost"]:
            staple_turn_cap = 3 if diff in ("easy", "normal") else 7
            if state["turn"] <= staple_turn_cap:
                buy_staple_card(state, uid)
            else:
                break
        else:
            break

    # 6. Жертвы со стола
    if state["status"] == "active":
        sac_happened = False
        if diff == "hard" and state["turn"] >= 6:
            for inst in list(bot["in_play"]):
                if state["status"] != "active":
                    break
                if inst["card_id"] == STAPLE_CARD_ID and any(x["uid"] == inst["uid"] for x in bot["in_play"]):
                    sacrifice_card(state, uid, "in_play", inst["uid"])
                    _bot_resolve_self_discards(state, bot, diff)
                    sac_happened = True

        if diff in ("normal", "hard") and state["status"] == "active" and not _has_guardian(human):
            sac_dmg_cards = [
                ("in_play", inst) for inst in bot["in_play"]
                if get_card(inst["card_id"]).get("sacrifice", {}).get("madness", 0) > 0
            ] + [
                ("locations", inst) for inst in bot["locations"]
                if get_card(inst["card_id"]).get("sacrifice", {}).get("madness", 0) > 0
            ]
            potential = sum(get_card(i["card_id"])["sacrifice"]["madness"] for _, i in sac_dmg_cards)
            if state["pool"]["madness"] < human["sanity"] <= state["pool"]["madness"] + potential:
                for z, inst in sac_dmg_cards:
                    if state["status"] != "active" or state["pool"]["madness"] >= human["sanity"]:
                        break
                    if any(x["uid"] == inst["uid"] for x in bot[z]):
                        sacrifice_card(state, uid, z, inst["uid"])
                        _bot_resolve_self_discards(state, bot, diff)
                        sac_happened = True

        # Если жертва активировала комбо с добором — доигрываем полученные карты
        if sac_happened and bot["hand"] and state["status"] == "active":
            _bot_play_and_utilities(state, bot, human, diff)

    # 7. Атака Стражей, локаций и игрока
    while state["pool"]["madness"] > 0 and state["status"] == "active":
        guardians = [loc for loc in human["locations"] if get_card(loc["card_id"]).get("guardian")]
        if guardians:
            killable = [loc for loc in guardians if loc["hp"] <= state["pool"]["madness"]]
            if killable:
                target = max(killable, key=lambda l: l["hp"])
                attack_location(state, uid, target["uid"])
                continue
            break

        if diff == "hard":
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
        "icon": card["icon"],
        "guardian": card["guardian"],
        "defense": card["defense"],
        "effect": card.get("effect") or {},
        "choices": card.get("choices") or [],
        "combo": card.get("combo") or {},
        "combo_req": card.get("combo_req", "faction"),
        "sacrifice": card.get("sacrifice") or {},
        "has_sacrifice": _has_any_effect(card.get("sacrifice")),
        "combo_triggered": bool(inst.get("combo_triggered", False)),
    }
    if card["type"] == "location":
        data["hp"] = inst.get("hp", card["defense"])
        data["max_hp"] = inst.get("max_hp", card["defense"])
    return data


def get_public_state(state: dict[str, Any], viewer_id: int) -> dict[str, Any]:
    _ensure_state_compat(state)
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

    return {
        "code": state["code"],
        "mode": state["mode"],
        "bot_difficulty": state.get("bot_difficulty", "normal"),
        "status": state["status"],
        "turn": state["turn"],
        "first_player_id": state["players"][int(state.get("first_idx", 0))]["user_id"] if state["players"] else None,
        "is_my_turn": is_my_turn,
        "winner_id": state.get("winner_id"),
        "pool": state["pool"] if is_my_turn else _empty_pool(),
        "turn_flags": state["turn_flags"] if is_my_turn else {"exiled": False, "discarded": False},
        "exiled_this_turn": (
            [_serialize_card(c) for c in state["exiled_this_turn"]] if is_my_turn else []
        ),
        "active_factions": active_factions,
        "market_deck_count": len(state["market_deck"]),
        "market": [_serialize_card(c) for c in state["market"]],
        "staple": {
            "card_id": staple["id"],
            "name": staple["name"],
            "cost": staple["cost"],
            "icon": staple["icon"],
            "effect": staple.get("effect") or {},
            "choices": staple.get("choices") or [],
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
            "pending_self_discard": me.get("pending_self_discard", 0) if is_my_turn else 0,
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
        "events": state.get("events", [])[-30:],
        "log": state["log"][-15:],
    }