"""Игровой движок «Миры Безумия»."""
from __future__ import annotations

import random
from collections import Counter
from typing import Any

from cards_db import (
    DEFAULT_RULESET,
    FACTIONS,
    MAX_SANITY,
    RULESETS,
    STAPLE_CARD_ID,
    STARTING_SANITY,
    build_market_deck_ids,
    build_starter_deck_ids,
    get_card,
    normalize_ruleset,
)

BOT_USER_ID = -1
BOT_DIFFICULTY_NAMES: dict[str, str] = {
    "easy": "Древний (Новичок)",
    "normal": "Древний (Обычный)",
    "hard": "Древний (Мастер)",
}
VALID_BOT_DIFFICULTIES = ("easy", "normal", "hard")
MARKET_SIZE = 5
MAX_LOG_ITEMS = 120
MAX_EVENTS = 60
MAX_EXILE_MARKET_COST = 6
MAX_OPP_DISCARD_PER_TURN = 1


class GameError(Exception):
    pass


def _next_uid(state: dict[str, Any]) -> str:
    state["uid_seq"] += 1
    return f"c{state['uid_seq']}"


def _ruleset(state: dict[str, Any]) -> str:
    return normalize_ruleset(state.get("ruleset"))


def _card(state: dict[str, Any], card_id: str) -> dict[str, Any]:
    return get_card(card_id, _ruleset(state))


def _make_instance(state: dict[str, Any], card_id: str) -> dict[str, Any]:
    card = _card(state, card_id)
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


def _add_turn_header(state: dict[str, Any], player: dict[str, Any]) -> None:
    _add_log(state, f"=== Ход {state.get('turn', 1)} · {player['name']} ===")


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
    pool = state.get("pool") or {}
    totals = state.get("turn_totals") or {}
    ev: dict[str, Any] = {
        "id": state["event_seq"],
        "turn": int(state.get("turn", 1)),
        "type": ev_type,
        "actor_id": actor["user_id"],
        "actor_name": actor["name"],
        "summary": summary,
        "sanities": _sanities_snapshot(state),
        "pool": {
            "influence": int(pool.get("influence", 0)),
            "madness": int(pool.get("madness", 0)),
        },
        "turn_totals": {
            "influence": int(totals.get("influence", 0)),
            "madness": int(totals.get("madness", 0)),
            "heal": int(totals.get("heal", 0)),
        },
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


def _empty_turn_totals() -> dict[str, int]:
    return {
        "influence": 0,
        "madness": 0,
        "heal": 0,
    }


def _ensure_state_compat(state: dict[str, Any]) -> None:
    pool = state.setdefault("pool", _empty_pool())
    for k in ("influence", "madness", "trash", "destroy_loc", "return_exiled"):
        pool.setdefault(k, 0)
    totals = state.setdefault("turn_totals", _empty_turn_totals())
    for k in ("influence", "madness", "heal"):
        totals.setdefault(k, 0)
    flags = state.setdefault("turn_flags", {"exiled": False, "discarded": False})
    flags.setdefault("exiled", False)
    flags.setdefault("discarded", False)
    state.setdefault("exiled_this_turn", [])
    state.setdefault("event_seq", 0)
    state.setdefault("events", [])
    state.setdefault("first_idx", 0)
    state["ruleset"] = normalize_ruleset(state.get("ruleset"))
    if state.get("bot_difficulty") not in VALID_BOT_DIFFICULTIES:
        state["bot_difficulty"] = "normal"
    for p in state.get("players", []):
        p.setdefault("pending_discard", 0)
        p.setdefault("pending_self_discard", 0)
        p.setdefault("exiled_count", 0)


def _reset_turn_trackers(state: dict[str, Any]) -> None:
    state["pool"] = _empty_pool()
    state["turn_totals"] = _empty_turn_totals()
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
    ruleset: str = DEFAULT_RULESET,
) -> dict[str, Any]:
    diff = bot_difficulty if bot_difficulty in VALID_BOT_DIFFICULTIES else "normal"
    rs = normalize_ruleset(ruleset)
    market_deck = build_market_deck_ids(rs)
    random.shuffle(market_deck)

    state: dict[str, Any] = {
        "code": code.upper(),
        "mode": mode,
        "ruleset": rs,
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
        "turn_totals": _empty_turn_totals(),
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
        rs_label = RULESETS[rs]["name"]
        _add_log(state, f"Партия [{rs_label}] против {bot_name} началась! Жеребьёвка: первым ходит {first['name']} (3 карты).")
        _add_turn_header(state, first)

        # Если жребий выпал на ИИ — он сразу совершает свой первый ход на 3 картах
        if first["is_bot"]:
            _run_bot_turn(state)
    else:
        rs_label = RULESETS[rs]["name"]
        _add_log(state, f"{host['name']} создал(а) комнату {code.upper()} [{rs_label}]. Ждём соперника...")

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
    _add_turn_header(state, first)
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
    totals = state.setdefault("turn_totals", _empty_turn_totals())
    if eff.get("influence", 0) > 0:
        state["pool"]["influence"] += eff["influence"]
        totals["influence"] = int(totals.get("influence", 0)) + eff["influence"]
        parts.append(f"+{eff['influence']} Влияние")
    if eff.get("madness", 0) > 0:
        state["pool"]["madness"] += eff["madness"]
        totals["madness"] = int(totals.get("madness", 0)) + eff["madness"]
        parts.append(f"+{eff['madness']} Урон")
    if eff.get("heal", 0) > 0:
        old_s = player["sanity"]
        player["sanity"] = min(MAX_SANITY, player["sanity"] + eff["heal"])
        healed = player["sanity"] - old_s
        if healed > 0:
            totals["heal"] = int(totals.get("heal", 0)) + healed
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
        faction = _card(state, inst["card_id"])["faction"]
        if faction != "starter":
            counts[faction] = counts.get(faction, 0) + 1

    for inst in board_cards:
        if inst.get("combo_triggered"):
            continue
        card = _card(state, inst["card_id"])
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

    card = _card(state, player["hand"][idx]["card_id"])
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
    else:
        player["in_play"].append(inst)

    all_parts: list[str] = []
    total_healed = 0
    if _has_any_effect(card.get("effect")):
        p1, h1 = _apply_effect(state, player, opp, card["effect"], card["name"])
        all_parts.extend(p1)
        total_healed += h1
    if choices and choice_idx is not None:
        p2, h2 = _apply_effect(state, player, opp, choices[choice_idx], card["name"])
        all_parts.extend(p2)
        total_healed += h2

    if card["type"] == "location":
        eff_suffix = f": {', '.join(all_parts)}" if all_parts else "."
        _add_log(state, f"{player['name']} выставляет локацию «{card['name']}» ({card['defense']}){eff_suffix}")
    elif choices and choice_idx is not None:
        eff_suffix = f": {', '.join(all_parts)}" if all_parts else "."
        _add_log(state, f"{player['name']} разыгрывает «{card['name']}» (выбор){eff_suffix}")
    elif all_parts:
        _add_log(state, f"{player['name']} разыгрывает «{card['name']}»: {', '.join(all_parts)}")
    else:
        _add_log(state, f"{player['name']} разыгрывает «{card['name']}».")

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
        card = _card(state, inst["card_id"])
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
    card = _card(state, dropped["card_id"])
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
    card = _card(state, inst["card_id"])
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
    card = _card(state, inst["card_id"])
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
    card = _card(state, STAPLE_CARD_ID)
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
        card = _card(state, state["market"][idx]["card_id"])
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
    card = _card(state, removed["card_id"])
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
    card = _card(state, rec["card_id"])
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
    card = _card(state, destroyed["card_id"])
    destroyed["hp"] = destroyed["max_hp"]
    destroyed["combo_triggered"] = False
    opp["discard"].append(destroyed)
    state["pool"]["destroy_loc"] -= 1
    _add_log(state, f"{player['name']} мгновенно разрушает локацию «{card['name']}»!")
    _emit_event(state, "destroy_loc", player, card=card, summary="Локация разрушена!", extra={"target_id": opp["user_id"]})
    return state


def _has_guardian(state: dict[str, Any], opp: dict[str, Any]) -> bool:
    return any(_card(state, loc["card_id"]).get("guardian") for loc in opp["locations"])


def attack_location(state: dict[str, Any], user_id: int, uid: str) -> dict[str, Any]:
    player, opp = _get_active_and_opp(state, user_id)
    if state["pool"]["madness"] <= 0:
        raise GameError("Нет очков Урона для атаки.")

    idx = next((i for i, loc in enumerate(opp["locations"]) if loc["uid"] == uid), None)
    if idx is None:
        raise GameError("Локация соперника не найдена.")

    loc = opp["locations"][idx]
    card = _card(state, loc["card_id"])
    if _has_guardian(state, opp) and not card.get("guardian"):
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
    if _has_guardian(state, opp):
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
    _add_turn_header(state, player)

    if player.get("pending_discard", 0) > 0 and player["hand"]:
        to_drop = min(player["pending_discard"], MAX_OPP_DISCARD_PER_TURN, len(player["hand"]))
        if player["is_bot"]:
            dropped_names: list[str] = []
            diff = state.get("bot_difficulty", "normal")
            for _ in range(to_drop):
                if diff in ("normal", "hard"):
                    worst = _master_pick_discard_target(state, player, opp)
                else:
                    worst = min(player["hand"], key=lambda c: _card(state, c["card_id"])["cost"] + random.uniform(0.0, 2.5))
                player["hand"].remove(worst)
                player["discard"].append(worst)
                c_obj = _card(state, worst["card_id"])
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
        card = _card(state, loc["card_id"])
        if _has_any_effect(card.get("effect")):
            parts, healed = _apply_effect(state, player, opp, card["effect"], card["name"], prefix="Локация")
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
        guardians = [loc for loc in opp["locations"] if _card(state, loc["card_id"]).get("guardian")]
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


# ==============================================================================
# ИСКУССТВЕННЫЙ ИНТЕЛЛЕКТ (НОВИЧОК / ОБЫЧНЫЙ / ТАКТИЧЕСКИЙ МАСТЕР)
# ==============================================================================


def _all_player_cards(player: dict[str, Any]) -> list[dict[str, Any]]:
    return player["deck"] + player["hand"] + player["in_play"] + player["locations"] + player["discard"]


def _bot_faction_counts(state: dict[str, Any], player: dict[str, Any]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for inst in _all_player_cards(player):
        f = _card(state, inst["card_id"])["faction"]
        if f != "starter":
            counts[f] = counts.get(f, 0) + 1
    return counts


def _estimate_aggro_pressure(state: dict[str, Any], opp: dict[str, Any]) -> float:
    """Оценка средней плотности урона в колоде соперника (выявляет агрессивный раш)."""
    all_c = _all_player_cards(opp)
    if not all_c:
        return 0.0
    dmg_sum = 0.0
    for inst in all_c:
        c = _card(state, inst["card_id"])
        d = float(c.get("effect", {}).get("madness", 0))
        ch = c.get("choices") or []
        if ch:
            d += max(x.get("madness", 0) for x in ch) * 0.7
        d += c.get("combo", {}).get("madness", 0) * 0.5
        dmg_sum += d
    return (dmg_sum / len(all_c)) * 5.0


def _location_threat(state: dict[str, Any], loc: dict[str, Any]) -> float:
    """Оценивает тактическую угрозу локации на столе соперника."""
    c = _card(state, loc["card_id"])
    e = c.get("effect", {})
    cb = c.get("combo", {})
    return (
        e.get("madness", 0) * 2.4
        + e.get("influence", 0) * 1.1
        + e.get("heal", 0) * 1.2
        + e.get("loot", 0) * 2.1
        + e.get("draw", 0) * 3.8
        + cb.get("madness", 0) * 1.3
        + cb.get("trash", 0) * 1.6
        + cb.get("draw", 0) * 2.2
        + (2.5 if c.get("guardian") else 0.0)
    )


def _master_card_score(
    card: dict[str, Any],
    state: dict[str, Any],
    me: dict[str, Any],
    opp: dict[str, Any],
    my_fac: dict[str, int],
    opp_fac: dict[str, int],
) -> float:
    """Адаптивная оценка ценности карты для Мастера (фаза, HP-гонка, анти-раш, синергии, контр-пик)."""
    turn = state["turn"]
    my_san = me["sanity"]
    opp_san = opp["sanity"]
    opp_dps = _estimate_aggro_pressure(state, opp)
    under_aggro = (my_san <= 34 and opp_dps >= 6.2) or (my_san <= 26) or (my_san + 8 <= opp_san)
    late = (turn >= 7) or (opp_san <= 22) or (my_san <= 22)

    # Суперлинейная база по цене сохраняет высокую плотность колоды
    base = (card["cost"] ** 1.24) * 1.95

    e = card.get("effect", {})
    cb = card.get("combo", {})
    ch = card.get("choices") or []
    sac = card.get("sacrifice", {})

    dmg = e.get("madness", 0) + max((x.get("madness", 0) for x in ch), default=0)
    inf = e.get("influence", 0) + max((x.get("influence", 0) for x in ch), default=0)
    heal = e.get("heal", 0) + max((x.get("heal", 0) for x in ch), default=0)
    draw = e.get("draw", 0) + cb.get("draw", 0) * 0.55
    loot = e.get("loot", 0) + cb.get("loot", 0) * 0.5
    trash = e.get("trash", 0) + cb.get("trash", 0) * 0.45

    adj = draw * 2.7 + loot * 1.05
    starters = sum(1 for x in _all_player_cards(me) if x["card_id"] in ("starter_follower", "starter_whisper"))
    if starters >= 3 and turn <= 7:
        adj += trash * 1.35
    elif starters >= 1:
        adj += trash * 0.55

    if turn <= 4 and not under_aggro:
        adj += inf * 0.6
    if late or under_aggro:
        adj += dmg * 0.55 - inf * 0.45

    if under_aggro:
        adj += heal * 0.95
        if card.get("guardian"):
            adj += 4.2
    elif card.get("guardian"):
        adj += 1.6

    if card["type"] == "location":
        adj += 1.8 if turn <= 7 else 0.5

    if e.get("destroy_loc", 0) or cb.get("destroy_loc", 0) or sac.get("destroy_loc", 0):
        if opp["locations"]:
            adj += 1.6

    if sac.get("madness", 0) >= 3:
        adj += 0.6
    if sac.get("draw", 0) > 0:
        adj += 0.7

    f = card["faction"]
    syn = min(my_fac.get(f, 0), 5) * 0.95

    # Контр-пик (hate-draft): перехватываем сильные карты основной фракции соперника и угрозы при агрессии
    hate = 0.0
    if card["cost"] >= 5 and opp_fac.get(f, 0) >= 2:
        hate += 1.1
    if under_aggro and dmg >= 4:
        hate += 0.8

    return base + adj + syn + hate


def _master_eval_multi_buy(
    state: dict[str, Any],
    me: dict[str, Any],
    opp: dict[str, Any],
    budget: int,
    my_fac: dict[str, int],
    opp_fac: dict[str, int],
) -> float:
    """Симулирует ценность доступных покупок с рынка при заданном бюджете Влияния."""
    rem = budget
    used: set[str] = set()
    total = 0.0
    turn = state["turn"]
    slot_cost = 4.2 if turn <= 6 else 5.8

    for _ in range(3):
        aff = [m for m in state["market"] if m["uid"] not in used and _card(state, m["card_id"])["cost"] <= rem]
        if not aff:
            break
        best = max(aff, key=lambda it: _master_card_score(_card(state, it["card_id"]), state, me, opp, my_fac, opp_fac))
        sc = _master_card_score(_card(state, best["card_id"]), state, me, opp, my_fac, opp_fac)
        if sc <= slot_cost and turn >= 7:
            break
        total += max(0.0, sc - slot_cost * 0.5)
        rem -= _card(state, best["card_id"])["cost"]
        used.add(best["uid"])
    if rem >= 2 and turn <= 5:
        total += 1.2
    return total


def _master_pick_discard_target(state: dict[str, Any], bot: dict[str, Any], human: dict[str, Any]) -> dict[str, Any]:
    """Выбирает наименее полезную карту в руке для сброса, сохраняя комбо и нужные на этом ходу ресурсы."""
    turn = state["turn"]
    opp_dps = _estimate_aggro_pressure(state, human)
    under_aggro = (bot["sanity"] <= 34 and opp_dps >= 6.2) or (bot["sanity"] <= 26) or (bot["sanity"] + 8 <= human["sanity"])
    bf = Counter(_card(state, x["card_id"])["faction"] for x in (bot["in_play"] + bot["locations"]))
    hf = Counter(_card(state, x["card_id"])["faction"] for x in bot["hand"])

    def keep_val(inst: dict[str, Any]) -> float:
        c = _card(state, inst["card_id"])
        e = c.get("effect", {})
        v = (
            c["cost"] * 1.75
            + e.get("madness", 0) * (1.7 if turn >= 5 else 0.8)
            + e.get("influence", 0) * (1.45 if turn <= 5 else 0.25)
            + e.get("heal", 0) * (1.6 if under_aggro else 0.6)
            + e.get("draw", 0) * 4.0
            + e.get("trash", 0) * 1.8
            + (3.0 if c["type"] == "location" else 0.0)
        )
        ch = c.get("choices") or []
        if ch:
            v += max(x.get("madness", 0) * 1.5 + x.get("influence", 0) * (1.35 if turn <= 5 else 0.25) for x in ch)
        if c["faction"] != "starter" and (bf[c["faction"]] + hf[c["faction"]] >= 2):
            v += 2.3
        return v

    return min(bot["hand"], key=keep_val)


def _bot_resolve_self_discards(state: dict[str, Any], bot: dict[str, Any], human: dict[str, Any], diff: str) -> None:
    while state["status"] == "active" and bot.get("pending_self_discard", 0) > 0 and bot["hand"]:
        if diff == "easy":
            target = min(bot["hand"], key=lambda c: _card(state, c["card_id"])["cost"] + random.uniform(0.0, 2.5))
        else:
            target = _master_pick_discard_target(state, bot, human)
        discard_hand_card(state, bot["user_id"], target["uid"])


def _run_master_bot_turn(state: dict[str, Any]) -> None:
    """Тактический ИИ уровня Мастер: адаптация к рашу, рыночный просчёт выборов, кража с рынка и умные жертвы."""
    bot = state["players"][state["active_idx"]]
    human = state["players"][1 - state["active_idx"]]
    uid = bot["user_id"]
    turn = state["turn"]
    opp_dps = _estimate_aggro_pressure(state, human)
    under_aggro = (bot["sanity"] <= 34 and opp_dps >= 6.2) or (bot["sanity"] <= 26) or (bot["sanity"] + 8 <= human["sanity"])

    def play_and_utils() -> None:
        for _ in range(10):
            if state["status"] != "active":
                break
            prog = False

            # 1. Тактический порядок розыгрыша руки (локации -> утилиты -> обычные -> выборы «ИЛИ»)
            safety = 0
            while bot["hand"] and safety < 25 and state["status"] == "active":
                safety += 1
                _bot_resolve_self_discards(state, bot, human, "hard")
                if not bot["hand"] or state["status"] != "active":
                    break

                # Про-комбо: при наличии очистки + возврата + добора в руке сначала крадём карту с рынка на верх колоды!
                if state["pool"]["trash"] > 0 and state["pool"]["return_exiled"] > 0:
                    if any(_card(state, x["card_id"]).get("effect", {}).get("draw", 0) > 0 for x in bot["hand"]):
                        break

                def prio(item: dict[str, Any]) -> int:
                    c = _card(state, item["card_id"])
                    if c["type"] == "location":
                        return 0
                    if c.get("effect", {}).get("trash", 0) > 0 or c.get("effect", {}).get("loot", 0) > 0:
                        return 1
                    if c.get("choices"):
                        return 3
                    return 2

                inst = min(bot["hand"], key=prio)
                card = _card(state, inst["card_id"])
                choices = card.get("choices") or []
                cidx = None
                if choices:
                    cur_inf = state["pool"]["influence"]
                    other_ch_inf = sum(
                        max(x.get("influence", 0) for x in (_card(state, h["card_id"]).get("choices") or [{"influence": 0}]))
                        for h in bot["hand"]
                        if h["uid"] != inst["uid"] and _card(state, h["card_id"]).get("choices")
                    )
                    my_fac = _bot_faction_counts(state, bot)
                    opp_fac = _bot_faction_counts(state, human)
                    base_mb = _master_eval_multi_buy(state, bot, human, cur_inf, my_fac, opp_fac)
                    base_mb_pot = _master_eval_multi_buy(state, bot, human, cur_inf + other_ch_inf, my_fac, opp_fac)

                    def ch_score(ch: dict[str, int]) -> float:
                        sc = 0.0
                        ai = ch.get("influence", 0)
                        if ai > 0:
                            gain_now = _master_eval_multi_buy(state, bot, human, cur_inf + ai, my_fac, opp_fac) - base_mb
                            gain_pot = _master_eval_multi_buy(state, bot, human, cur_inf + other_ch_inf + ai, my_fac, opp_fac) - base_mb_pot
                            eff_gain = max(gain_now, gain_pot * 0.78)
                            inf_mult = 0.90 if turn <= 5 else (0.58 if turn <= 7 else 0.32)
                            sc += eff_gain * inf_mult
                        dm = ch.get("madness", 0)
                        if dm > 0:
                            if not _has_guardian(state, human) and state["pool"]["madness"] + dm >= human["sanity"]:
                                sc += 100.0
                            elif _has_guardian(state, human):
                                mg = min(l["hp"] for l in human["locations"] if _card(state, l["card_id"]).get("guardian"))
                                if state["pool"]["madness"] < mg <= state["pool"]["madness"] + dm:
                                    sc += 7.5
                            dmg_w = 1.05 if (turn <= 4 and not under_aggro) else (1.70 if turn <= 6 else 2.25)
                            sc += dm * dmg_w
                        hl = ch.get("heal", 0)
                        if hl > 0:
                            sc += hl * (2.1 if under_aggro else (0.45 if bot["sanity"] >= 55 else 0.9))
                        sc += ch.get("draw", 0) * 3.6 + ch.get("loot", 0) * 1.55
                        return sc

                    cidx = max(range(len(choices)), key=lambda i: ch_score(choices[i]))

                play_card(state, uid, inst["uid"], choice_idx=cidx)
                _bot_resolve_self_discards(state, bot, human, "hard")
                prog = True

            # 2. Умная очистка (кража с рынка -> чистка стартовых -> чистка Послушника в лейте -> контр-снос рынка)
            while state["pool"]["trash"] > 0 and state["status"] == "active":
                tz: str | None = None
                tu: str | None = None

                # Про-комбо: если доступен возврат изгнанной — крадём лучшую карту <=6⚡ с рынка!
                if state["pool"]["return_exiled"] > 0:
                    exm = [i for i in state["market"] if _card(state, i["card_id"])["cost"] <= MAX_EXILE_MARKET_COST]
                    if exm:
                        my_fac = _bot_faction_counts(state, bot)
                        opp_fac = _bot_faction_counts(state, human)
                        best_st = max(exm, key=lambda it: _master_card_score(_card(state, it["card_id"]), state, bot, human, my_fac, opp_fac))
                        if _card(state, best_st["card_id"])["cost"] >= 3:
                            tz, tu = "market", best_st["uid"]

                if not tu:
                    thin_seq = ("starter_follower", "starter_whisper") if turn >= 5 else ("starter_whisper", "starter_follower")
                    for cid_t in thin_seq:
                        for z in ("discard", "hand"):
                            for inst in bot[z]:
                                if inst["card_id"] == cid_t:
                                    tz, tu = z, inst["uid"]
                                    break
                            if tu:
                                break
                        if tu:
                            break

                if not tu and turn >= 8:
                    for inst in bot["discard"]:
                        if inst["card_id"] == STAPLE_CARD_ID:
                            tz, tu = "discard", inst["uid"]
                            break

                if not tu:
                    exm = [i for i in state["market"] if _card(state, i["card_id"])["cost"] <= MAX_EXILE_MARKET_COST]
                    if exm:
                        my_fac = _bot_faction_counts(state, bot)
                        opp_fac = _bot_faction_counts(state, human)
                        aff = [i for i in state["market"] if _card(state, i["card_id"])["cost"] <= state["pool"]["influence"]]
                        my_top = (
                            max(aff, key=lambda it: _master_card_score(_card(state, it["card_id"]), state, bot, human, my_fac, opp_fac))["uid"]
                            if aff
                            else None
                        )
                        cands = [i for i in exm if i["uid"] != my_top] or exm
                        best_d = max(cands, key=lambda it: _master_card_score(_card(state, it["card_id"]), state, human, bot, opp_fac, my_fac))
                        tz, tu = "market", best_d["uid"]

                if not tu or not tz:
                    break
                trash_card(state, uid, tz, tu)
                _bot_resolve_self_discards(state, bot, human, "hard")
                prog = True

            # 3. Возврат лучшей изгнанной карты на верх колоды
            while state["pool"]["return_exiled"] > 0 and state["exiled_this_turn"] and state["status"] == "active":
                my_fac = _bot_faction_counts(state, bot)
                opp_fac = _bot_faction_counts(state, human)
                best_ex = max(
                    state["exiled_this_turn"],
                    key=lambda c: _master_card_score(_card(state, c["card_id"]), state, bot, human, my_fac, opp_fac),
                )
                if _card(state, best_ex["card_id"])["cost"] >= 2:
                    return_exiled_card(state, uid, best_ex["uid"])
                    prog = True
                else:
                    break

            # 4. Мгновенное разрушение самой опасной локации соперника
            while state["pool"]["destroy_loc"] > 0 and human["locations"] and state["status"] == "active":
                tgt = max(
                    human["locations"],
                    key=lambda l: (1 if _card(state, l["card_id"]).get("guardian") else 0, _location_threat(state, l)),
                )
                destroy_opponent_location(state, uid, tgt["uid"])
                prog = True

            if not bot["hand"] or not prog:
                break

    play_and_utils()

    # 4.5. Тактические жертвы ДО покупок (чистка, разгон влияния ради 6-8⚡ бомбы, добор)
    if state["status"] == "active":
        starters = sum(1 for x in _all_player_cards(bot) if x["card_id"] in ("starter_follower", "starter_whisper"))
        if turn <= 7 and starters >= 2 and any(x["card_id"] in ("starter_follower", "starter_whisper") for x in bot["discard"]):
            for inst in list(bot["in_play"]):
                if state["status"] != "active":
                    break
                if inst["card_id"] == "cult_zealot" and any(x["uid"] == inst["uid"] for x in bot["in_play"]):
                    sacrifice_card(state, uid, "in_play", inst["uid"])
                    _bot_resolve_self_discards(state, bot, human, "hard")
                    play_and_utils()
                    break

        if state["status"] == "active" and state["pool"]["influence"] >= 3:
            cur_i = state["pool"]["influence"]
            can_buy_6plus = any(6 <= _card(state, m["card_id"])["cost"] <= cur_i for m in state["market"])
            if not can_buy_6plus:
                sac_done = False
                for inst in list(bot["in_play"]):
                    if state["status"] != "active":
                        break
                    if not any(x["uid"] == inst["uid"] for x in bot["in_play"]):
                        continue
                    c = _card(state, inst["card_id"])
                    ai = c.get("sacrifice", {}).get("influence", 0)
                    if ai > 0 and c["cost"] <= 3:
                        if any(6 <= _card(state, m["card_id"])["cost"] <= cur_i + ai for m in state["market"]):
                            sacrifice_card(state, uid, "in_play", inst["uid"])
                            _bot_resolve_self_discards(state, bot, human, "hard")
                            play_and_utils()
                            sac_done = True
                            break
                if not sac_done and state["status"] == "active":
                    cur_i = state["pool"]["influence"]
                    for inst in list(bot["locations"]):
                        if state["status"] != "active":
                            break
                        if not any(x["uid"] == inst["uid"] for x in bot["locations"]):
                            continue
                        c = _card(state, inst["card_id"])
                        ai = c.get("sacrifice", {}).get("influence", 0)
                        if ai > 0 and any(7 <= _card(state, m["card_id"])["cost"] <= cur_i + ai for m in state["market"]):
                            sacrifice_card(state, uid, "locations", inst["uid"])
                            _bot_resolve_self_discards(state, bot, human, "hard")
                            play_and_utils()
                            break

        if state["status"] == "active" and (turn >= 6 or human["sanity"] <= 20):
            for inst in list(bot["in_play"]):
                if state["status"] != "active":
                    break
                if not any(x["uid"] == inst["uid"] for x in bot["in_play"]):
                    continue
                c = _card(state, inst["card_id"])
                if c.get("sacrifice", {}).get("draw", 0) > 0:
                    if (c["cost"] <= 2 and turn >= 6) or turn >= 9 or human["sanity"] <= 18:
                        sacrifice_card(state, uid, "in_play", inst["uid"])
                        _bot_resolve_self_discards(state, bot, human, "hard")
                        play_and_utils()

    # 5. Осознанные покупки (с анти-захламлением колоды в лейте)
    buy_safety = 0
    while state["pool"]["influence"] > 0 and buy_safety < 6 and state["status"] == "active":
        buy_safety += 1
        my_fac = _bot_faction_counts(state, bot)
        opp_fac = _bot_faction_counts(state, human)
        aff = [i for i in state["market"] if _card(state, i["card_id"])["cost"] <= state["pool"]["influence"]]
        if aff:
            best = max(aff, key=lambda it: _master_card_score(_card(state, it["card_id"]), state, bot, human, my_fac, opp_fac))
            bc = _card(state, best["card_id"])
            if turn >= 8 and bc["cost"] <= 2 and bc["type"] != "location":
                dmg = bc.get("effect", {}).get("madness", 0) + max((x.get("madness", 0) for x in (bc.get("choices") or [])), default=0)
                has_draw = bc.get("effect", {}).get("draw", 0) > 0 or bc.get("combo", {}).get("draw", 0) > 0
                if dmg < 3 and not has_draw:
                    break
            buy_market_card(state, uid, best["uid"])
        elif state["pool"]["influence"] >= _card(state, STAPLE_CARD_ID)["cost"] and turn <= 5 and not under_aggro:
            buy_staple_card(state, uid)
        else:
            break

    # 6. Тактические жертвы ПОСЛЕ покупок (сжатие Послушника, снос Стража, добивание и давление сбросом)
    if state["status"] == "active":
        sac_happened = False

        if (turn >= 5 and len(_all_player_cards(bot)) >= 13) or turn >= 6:
            for inst in list(bot["in_play"]):
                if state["status"] != "active":
                    break
                if inst["card_id"] == STAPLE_CARD_ID and any(x["uid"] == inst["uid"] for x in bot["in_play"]):
                    sacrifice_card(state, uid, "in_play", inst["uid"])
                    _bot_resolve_self_discards(state, bot, human, "hard")
                    sac_happened = True

        if state["status"] == "active" and _has_guardian(state, human):
            guards = [l for l in human["locations"] if _card(state, l["card_id"]).get("guardian")]
            if len(guards) == 1:
                g_loc = guards[0]
                for z in ("in_play", "locations"):
                    for inst in list(bot[z]):
                        if state["status"] != "active":
                            break
                        if not any(x["uid"] == inst["uid"] for x in bot[z]):
                            continue
                        c = _card(state, inst["card_id"])
                        sac = c.get("sacrifice", {})
                        if sac.get("destroy_loc", 0) > 0:
                            dmg_after = state["pool"]["madness"] + sac.get("madness", 0)
                            if dmg_after >= human["sanity"] or (
                                state["pool"]["madness"] < g_loc["hp"] and dmg_after >= 8 and c["id"] != "eld_cthulhu"
                            ):
                                sacrifice_card(state, uid, z, inst["uid"])
                                _bot_resolve_self_discards(state, bot, human, "hard")
                                if (
                                    state["status"] == "active"
                                    and state["pool"]["destroy_loc"] > 0
                                    and any(x["uid"] == g_loc["uid"] for x in human["locations"])
                                ):
                                    destroy_opponent_location(state, uid, g_loc["uid"])
                                sac_happened = True
                                break
                    if not _has_guardian(state, human):
                        break

        if state["status"] == "active" and not _has_guardian(state, human):
            sac_dmg = [
                (z, inst, _card(state, inst["card_id"]).get("sacrifice", {}).get("madness", 0))
                for z in ("in_play", "locations")
                for inst in bot[z]
                if _card(state, inst["card_id"]).get("sacrifice", {}).get("madness", 0) > 0
            ]
            pot = sum(sd for _, _, sd in sac_dmg)
            if state["pool"]["madness"] < human["sanity"] <= state["pool"]["madness"] + pot:
                sac_dmg.sort(key=lambda x: _card(state, x[1]["card_id"])["cost"])
                for z, inst, _ in sac_dmg:
                    if state["status"] != "active" or state["pool"]["madness"] >= human["sanity"]:
                        break
                    if any(x["uid"] == inst["uid"] for x in bot[z]):
                        sacrifice_card(state, uid, z, inst["uid"])
                        _bot_resolve_self_discards(state, bot, human, "hard")
                        sac_happened = True
            elif turn >= 7 and human["sanity"] <= 20:
                for z, inst, sd in sac_dmg:
                    if state["status"] != "active":
                        break
                    c = _card(state, inst["card_id"])
                    if c["cost"] <= 2 and sd >= 2 and any(x["uid"] == inst["uid"] for x in bot[z]):
                        sacrifice_card(state, uid, z, inst["uid"])
                        _bot_resolve_self_discards(state, bot, human, "hard")
                        sac_happened = True

        if state["status"] == "active" and turn >= 8 and human["pending_discard"] < MAX_OPP_DISCARD_PER_TURN:
            for inst in list(bot["in_play"]):
                if inst["card_id"] == "cult_preacher" and any(x["uid"] == inst["uid"] for x in bot["in_play"]):
                    if human["sanity"] <= 22 or bot["sanity"] <= 22:
                        sacrifice_card(state, uid, "in_play", inst["uid"])
                        _bot_resolve_self_discards(state, bot, human, "hard")
                        sac_happened = True
                        break

        if sac_happened and bot["hand"] and state["status"] == "active":
            play_and_utils()

    # 7. Умная атака (оптимальный пробой Стражей, угроза/HP для локаций, приоритет летала)
    while state["pool"]["madness"] > 0 and state["status"] == "active":
        guardians = [loc for loc in human["locations"] if _card(state, loc["card_id"]).get("guardian")]
        if guardians:
            killable = [loc for loc in guardians if loc["hp"] <= state["pool"]["madness"]]
            if killable:
                total_g_hp = sum(l["hp"] for l in guardians)
                if state["pool"]["madness"] >= total_g_hp:
                    tgt = max(killable, key=lambda l: l["hp"])
                else:
                    tgt = max(killable, key=lambda l: _location_threat(state, l) / max(1, l["hp"]))
                attack_location(state, uid, tgt["uid"])
                continue
            break

        if state["pool"]["madness"] >= human["sanity"]:
            attack_player(state, uid)
            break

        non_g = [loc for loc in human["locations"] if not _card(state, loc["card_id"]).get("guardian")]
        killable_ng = [loc for loc in non_g if loc["hp"] <= state["pool"]["madness"]]
        if killable_ng and human["sanity"] > 10:
            best_ng = max(killable_ng, key=lambda l: _location_threat(state, l) / max(1, l["hp"]))
            if _location_threat(state, best_ng) >= 4.2 or human["sanity"] > 16:
                attack_location(state, uid, best_ng["uid"])
                continue

        attack_player(state, uid)
        break

    if state["status"] == "active":
        _finish_turn_cycle(state)


def _run_adaptive_easy_or_normal(state: dict[str, Any], diff: str) -> None:
    """Адаптивный ИИ для уровней Новичок и Обычный: реагирует на агрессию, HP и рынок в рамках своей сложности."""
    bot = state["players"][state["active_idx"]]
    human = state["players"][1 - state["active_idx"]]
    uid = bot["user_id"]
    turn = state["turn"]
    opp_dps = _estimate_aggro_pressure(state, human)
    under_aggro = (bot["sanity"] <= 30 and opp_dps >= 6.4) or (bot["sanity"] <= 24) or (bot["sanity"] + 10 <= human["sanity"])
    late = (turn >= 7) or (human["sanity"] <= 22) or (bot["sanity"] <= 22)

    def play_and_utils() -> None:
        normal_trashed = 0
        for _ in range(8):
            if state["status"] != "active":
                break
            prog = False

            # 1. Розыгрыш руки (локации сначала; на Обычном утилиты до выборов «ИЛИ»)
            safety = 0
            while bot["hand"] and safety < 25 and state["status"] == "active":
                safety += 1
                _bot_resolve_self_discards(state, bot, human, diff)
                if not bot["hand"] or state["status"] != "active":
                    break

                def prio(item: dict[str, Any]) -> int:
                    c = _card(state, item["card_id"])
                    if c["type"] == "location":
                        return 0
                    if diff == "normal":
                        if c.get("effect", {}).get("trash", 0) > 0 or c.get("effect", {}).get("loot", 0) > 0:
                            return 1
                        if c.get("choices"):
                            return 3
                    return 2

                inst = min(bot["hand"], key=prio)
                card = _card(state, inst["card_id"])
                choices = card.get("choices") or []
                choice_idx = None
                if choices:
                    cur_inf = state["pool"]["influence"]

                    def ch_score(ch: dict[str, int]) -> float:
                        dm = ch.get("madness", 0)
                        ai = ch.get("influence", 0)
                        hl = ch.get("heal", 0)
                        # И Новичок, и Обычный всегда видят прямой летал!
                        if dm > 0 and not _has_guardian(state, human) and state["pool"]["madness"] + dm >= human["sanity"]:
                            return 100.0
                        if diff == "easy":
                            dmg_w = 1.55 if (late or under_aggro or _has_guardian(state, human)) else 0.70
                            inf_w = 1.35 if (turn <= 6 and not under_aggro) else 0.55
                            heal_w = 1.75 if under_aggro else 0.75
                            return (
                                dm * dmg_w
                                + ai * inf_w
                                + hl * heal_w
                                + ch.get("loot", 0) * 1.0
                                + ch.get("draw", 0) * 2.2
                                + random.uniform(0.0, 3.4)
                            )
                        sc = 0.0
                        if ai > 0:
                            can_up = any(
                                cur_inf < _card(state, m["card_id"])["cost"] <= cur_inf + ai
                                for m in state["market"]
                            )
                            inf_w = (1.55 if can_up else 0.65) if (turn <= 6 and not under_aggro) else (0.95 if can_up else 0.25)
                            sc += ai * inf_w
                        if dm > 0:
                            if _has_guardian(state, human):
                                mg = min(l["hp"] for l in human["locations"] if _card(state, l["card_id"]).get("guardian"))
                                if state["pool"]["madness"] < mg <= state["pool"]["madness"] + dm:
                                    sc += 5.0
                            dmg_w = 1.1 if (turn <= 4 and not under_aggro) else (1.65 if turn <= 6 else 2.05)
                            sc += dm * dmg_w
                        if hl > 0:
                            sc += hl * (1.9 if under_aggro else 0.75)
                        return sc + ch.get("loot", 0) * 1.2 + ch.get("draw", 0) * 2.8 + random.uniform(0.0, 2.0)

                    choice_idx = max(range(len(choices)), key=lambda i: ch_score(choices[i]))

                play_card(state, uid, inst["uid"], choice_idx=choice_idx)
                _bot_resolve_self_discards(state, bot, human, diff)
                prog = True

            # 2. Очистка стартового мусора (Новичок не чистит; Обычный чистит до 1 стартовой с шансом 55%)
            if diff == "normal" and state["pool"]["trash"] > 0 and normal_trashed < 1 and state["status"] == "active":
                normal_trashed = 1
                if random.random() < 0.55:
                    tz: str | None = None
                    tu: str | None = None
                    thin_seq = ("starter_follower", "starter_whisper") if (turn >= 5 or under_aggro) else ("starter_whisper", "starter_follower")
                    for cid_t in thin_seq:
                        for z in ("discard", "hand"):
                            for inst in bot[z]:
                                if inst["card_id"] == cid_t:
                                    tz, tu = z, inst["uid"]
                                    break
                            if tu:
                                break
                        if tu:
                            break
                    if tu and tz:
                        trash_card(state, uid, tz, tu)
                        _bot_resolve_self_discards(state, bot, human, diff)
                        prog = True

            # 3. Возврат лучшей изгнанной карты (Обычный)
            if diff == "normal":
                while state["pool"]["return_exiled"] > 0 and state["exiled_this_turn"] and state["status"] == "active":
                    best_ex = max(state["exiled_this_turn"], key=lambda c: _card(state, c["card_id"])["cost"])
                    if _card(state, best_ex["card_id"])["cost"] >= 2:
                        return_exiled_card(state, uid, best_ex["uid"])
                        prog = True
                    else:
                        break

            # 4. Мгновенное разрушение локаций соперника
            while state["pool"]["destroy_loc"] > 0 and human["locations"] and state["status"] == "active":
                if diff == "easy":
                    tgt = max(human["locations"], key=lambda l: (1 if _card(state, l["card_id"]).get("guardian") else 0, random.random()))
                else:
                    tgt = max(human["locations"], key=lambda l: (1 if _card(state, l["card_id"]).get("guardian") else 0, _location_threat(state, l)))
                destroy_opponent_location(state, uid, tgt["uid"])
                prog = True

            if not bot["hand"] or not prog:
                break

    play_and_utils()

    # 5. Адаптивные покупки с рынка (в рамках своего уровня сложности)
    max_buys = 1 if diff == "easy" else 3
    buy_safety = 0
    while state["pool"]["influence"] > 0 and buy_safety < max_buys and state["status"] == "active":
        buy_safety += 1
        my_fac = _bot_faction_counts(state, bot)
        affordable = [
            inst
            for inst in state["market"]
            if _card(state, inst["card_id"])["cost"] <= state["pool"]["influence"]
        ]
        if affordable:
            def score_buy(item: dict[str, Any]) -> float:
                c = _card(state, item["card_id"])
                e = c.get("effect", {})
                ch = c.get("choices") or []
                dmg = e.get("madness", 0) + max((x.get("madness", 0) for x in ch), default=0)
                heal = e.get("heal", 0) + max((x.get("heal", 0) for x in ch), default=0)
                draw = e.get("draw", 0) + c.get("combo", {}).get("draw", 0) * 0.3
                syn = min(my_fac.get(c["faction"], 0), 3)

                if diff == "easy":
                    sc = c["cost"] * 0.55 + syn * 0.15 + draw * 0.8
                    if under_aggro:
                        sc += heal * 0.85 + (2.4 if c.get("guardian") else 0.0) + dmg * 0.25
                    elif late:
                        sc += dmg * 0.35
                    return sc + random.uniform(0.0, 7.5)

                sc = c["cost"] * 1.45 + syn * 0.45 + draw * 1.6 + e.get("loot", 0) * 0.55
                if c["type"] == "location":
                    sc += 0.9 if turn <= 7 else 0.2
                if under_aggro:
                    sc += heal * 0.95 + (3.4 if c.get("guardian") else 0.0) + dmg * 0.45
                elif late:
                    sc += dmg * 0.45 - e.get("influence", 0) * 0.3
                elif turn <= 4:
                    sc += e.get("influence", 0) * 0.4
                if (e.get("destroy_loc", 0) or c.get("combo", {}).get("destroy_loc", 0)) and human["locations"]:
                    sc += 1.2
                return sc + random.uniform(0.0, 4.4)

            best = max(affordable, key=score_buy)
            buy_market_card(state, uid, best["uid"])
        elif state["pool"]["influence"] >= _card(state, STAPLE_CARD_ID)["cost"]:
            if turn <= 3 and not under_aggro:
                buy_staple_card(state, uid)
            else:
                break
        else:
            break

    # 6. Жертвы ради добивания (Обычный — всегда + снос Стража для летала; Новичок — в 35% случаев)
    if state["status"] == "active":
        sac_happened = False

        if diff == "normal" and _has_guardian(state, human):
            guards = [l for l in human["locations"] if _card(state, l["card_id"]).get("guardian")]
            if len(guards) == 1:
                g_loc = guards[0]
                for z in ("in_play", "locations"):
                    for inst in list(bot[z]):
                        if state["status"] != "active":
                            break
                        if not any(x["uid"] == inst["uid"] for x in bot[z]):
                            continue
                        sac = _card(state, inst["card_id"]).get("sacrifice", {})
                        if sac.get("destroy_loc", 0) > 0 and state["pool"]["madness"] + sac.get("madness", 0) >= human["sanity"]:
                            sacrifice_card(state, uid, z, inst["uid"])
                            _bot_resolve_self_discards(state, bot, human, diff)
                            if (
                                state["status"] == "active"
                                and state["pool"]["destroy_loc"] > 0
                                and any(x["uid"] == g_loc["uid"] for x in human["locations"])
                            ):
                                destroy_opponent_location(state, uid, g_loc["uid"])
                            sac_happened = True
                            break
                    if not _has_guardian(state, human):
                        break

        if state["status"] == "active" and not _has_guardian(state, human):
            sac_dmg_cards = [
                (z, inst, _card(state, inst["card_id"]).get("sacrifice", {}).get("madness", 0))
                for z in ("in_play", "locations")
                for inst in bot[z]
                if _card(state, inst["card_id"]).get("sacrifice", {}).get("madness", 0) > 0
            ]
            potential = sum(sd for _, _, sd in sac_dmg_cards)
            if state["pool"]["madness"] < human["sanity"] <= state["pool"]["madness"] + potential:
                if diff == "normal" or random.random() < 0.35:
                    sac_dmg_cards.sort(key=lambda x: _card(state, x[1]["card_id"])["cost"])
                    for z, inst, _ in sac_dmg_cards:
                        if state["status"] != "active" or state["pool"]["madness"] >= human["sanity"]:
                            break
                        if any(x["uid"] == inst["uid"] for x in bot[z]):
                            sacrifice_card(state, uid, z, inst["uid"])
                            _bot_resolve_self_discards(state, bot, human, diff)
                            sac_happened = True

        if sac_happened and bot["hand"] and state["status"] == "active":
            play_and_utils()

    # 7. Атака Стражей, опасных локаций (на Обычном) и игрока
    while state["pool"]["madness"] > 0 and state["status"] == "active":
        guardians = [loc for loc in human["locations"] if _card(state, loc["card_id"]).get("guardian")]
        if guardians:
            killable = [loc for loc in guardians if loc["hp"] <= state["pool"]["madness"]]
            if killable:
                target = max(killable, key=lambda l: l["hp"])
                attack_location(state, uid, target["uid"])
                continue
            break

        if state["pool"]["madness"] >= human["sanity"]:
            attack_player(state, uid)
            break

        if diff == "normal":
            non_g = [loc for loc in human["locations"] if not _card(state, loc["card_id"]).get("guardian")]
            killable_ng = [loc for loc in non_g if loc["hp"] <= state["pool"]["madness"]]
            if killable_ng and human["sanity"] > 12:
                best_ng = max(killable_ng, key=lambda l: _location_threat(state, l) / max(1, l["hp"]))
                if _location_threat(state, best_ng) >= 5.0:
                    attack_location(state, uid, best_ng["uid"])
                    continue

        attack_player(state, uid)
        break

    if state["status"] == "active":
        _finish_turn_cycle(state)


def _run_bot_turn(state: dict[str, Any]) -> None:
    _ensure_state_compat(state)
    diff = state.get("bot_difficulty", "normal")
    if diff == "hard":
        _run_master_bot_turn(state)
    else:
        _run_adaptive_easy_or_normal(state, diff)


def _serialize_card(state: dict[str, Any], inst: dict[str, Any]) -> dict[str, Any]:
    card = _card(state, inst["card_id"])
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
            f = _card(state, inst["card_id"])["faction"]
            if f != "starter":
                active_factions[f] = active_factions.get(f, 0) + 1

    rs = _ruleset(state)
    rs_meta = RULESETS[rs]
    staple = _card(state, STAPLE_CARD_ID)

    return {
        "code": state["code"],
        "mode": state["mode"],
        "ruleset": rs,
        "ruleset_name": rs_meta["name"],
        "ruleset_short": rs_meta["short"],
        "bot_difficulty": state.get("bot_difficulty", "normal"),
        "status": state["status"],
        "turn": state["turn"],
        "first_player_id": state["players"][int(state.get("first_idx", 0))]["user_id"] if state["players"] else None,
        "is_my_turn": is_my_turn,
        "winner_id": state.get("winner_id"),
        "pool": state["pool"] if is_my_turn else _empty_pool(),
        "turn_flags": state["turn_flags"] if is_my_turn else {"exiled": False, "discarded": False},
        "exiled_this_turn": (
            [_serialize_card(state, c) for c in state["exiled_this_turn"]] if is_my_turn else []
        ),
        "active_factions": active_factions,
        "market_deck_count": len(state["market_deck"]),
        "market": [_serialize_card(state, c) for c in state["market"]],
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
            "hand": [_serialize_card(state, c) for c in me["hand"]],
            "in_play": [_serialize_card(state, c) for c in me["in_play"]],
            "locations": [_serialize_card(state, c) for c in me["locations"]],
            "discard": [_serialize_card(state, c) for c in me["discard"]],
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
                "has_guardian": _has_guardian(state, opp),
                "locations": [_serialize_card(state, c) for c in opp["locations"]],
                "in_play": [_serialize_card(state, c) for c in opp["in_play"]],
            }
            if opp
            else None
        ),
        "events": state.get("events", [])[-45:],
        "log": state["log"][-60:],
    }