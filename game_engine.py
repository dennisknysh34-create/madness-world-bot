"""Игровой движок «Миры Безумия»."""
from __future__ import annotations

import itertools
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
    "madness": "Древний (Безумие)",
}
VALID_BOT_DIFFICULTIES = ("easy", "normal", "hard", "madness")
MARKET_SIZE = 5
MAX_LOG_ITEMS = 2000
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


def _campaign_mod() -> Any:
    import campaign
    return campaign


def _card(state: dict[str, Any], card_id: str) -> dict[str, Any]:
    if card_id.startswith("cmp_"):
        cc = _campaign_mod().get_campaign_card(card_id)
        if cc is not None:
            return cc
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
    if state.get("_sim"):
        return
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
    if state.get("_sim"):
        return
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
        "draw": 0,
        "loot": 0,
    }


def _empty_turn_totals() -> dict[str, int]:
    return {
        "influence": 0,
        "madness": 0,
        "heal": 0,
    }


def _empty_player_match_stats() -> dict[str, Any]:
    return {
        "min_sanity": STARTING_SANITY,
        "hit_exact_one": False,
        "max_turn_played": 0,
        "max_turn_dmg_dealt": 0,
        "max_locs_on_board": 0,
        "steal_from_market": False,
        "max_cost_bought": 0,
        "bought_any_market": False,
        "played_c8": [],
        "exact_zero_lethal": False,
        "turn_played": 0,
        "turn_dmg_dealt": 0,
        "turn_market_exiled": [],
        "pending_counters": {
            "exiled": 0,
            "sacrificed": 0,
            "locs_destroyed": 0,
        },
    }


def _pstat(state: dict[str, Any], user_id: int) -> dict[str, Any]:
    ms = state.setdefault("match_stats", {})
    key = str(user_id)
    ps = ms.get(key)
    if ps is None:
        ps = _empty_player_match_stats()
        ms[key] = ps
    else:
        ps.setdefault("pending_counters", {"exiled": 0, "sacrificed": 0, "locs_destroyed": 0})
        ps.setdefault("played_c8", [])
        ps.setdefault("turn_market_exiled", [])
        ps.setdefault("turn_played", 0)
        ps.setdefault("turn_dmg_dealt", 0)
        ps.setdefault("max_turn_dmg_dealt", 0)
        ps.setdefault("max_turn_played", 0)
        ps.setdefault("max_locs_on_board", 0)
        ps.setdefault("min_sanity", STARTING_SANITY)
        ps.setdefault("hit_exact_one", False)
        ps.setdefault("steal_from_market", False)
        ps.setdefault("max_cost_bought", 0)
        ps.setdefault("bought_any_market", False)
        ps.setdefault("exact_zero_lethal", False)
    return ps


def _ensure_state_compat(state: dict[str, Any]) -> None:
    pool = state.setdefault("pool", _empty_pool())
    for k in ("influence", "madness", "trash", "destroy_loc", "return_exiled", "draw", "loot"):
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
    state.setdefault("match_stats", {})
    state.setdefault("win_reason", "")
    state.setdefault("unseen_achievements", {})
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
    if state.get("players"):
        active = state["players"][state["active_idx"]]
        if int(active.get("user_id", 0)) > 0:
            ps = _pstat(state, active["user_id"])
            ps["turn_played"] = 0
            ps["turn_dmg_dealt"] = 0
            ps["turn_market_exiled"] = []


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
        state["win_reason"] = "market_exhausted"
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
        "win_reason": "",
        "stats_recorded": False,
        "match_stats": {},
        "unseen_achievements": {},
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
        _add_log(state, f"Партия против {bot_name} началась! Жеребьёвка: первым ходит {first['name']} (3 карты).")
        _add_turn_header(state, first)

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
        san_cap = max(MAX_SANITY, int(player.get("max_sanity", MAX_SANITY)))
        player["sanity"] = min(san_cap, player["sanity"] + eff["heal"])
        healed = player["sanity"] - old_s
        if healed > 0:
            totals["heal"] = int(totals.get("heal", 0)) + healed
            parts.append(f"+{healed} Рассудок")
    if eff.get("draw", 0) > 0:
        state["pool"]["draw"] = int(state["pool"].get("draw", 0)) + eff["draw"]
        parts.append(f"+{eff['draw']} Добор")
    if eff.get("loot", 0) > 0:
        state["pool"]["loot"] = int(state["pool"].get("loot", 0)) + eff["loot"]
        parts.append(f"+{eff['loot']} Прокрутка")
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
    if state.get("campaign"):
        _campaign_mod().on_card_exiled(state, player)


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
    if card.get("unplayable"):
        raise GameError("Проклятие нельзя разыграть — изгоните его очисткой или сбросьте прокруткой.")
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

    if player["user_id"] > 0:
        ps = _pstat(state, player["user_id"])
        ps["turn_played"] += 1
        if ps["turn_played"] > ps["max_turn_played"]:
            ps["max_turn_played"] = ps["turn_played"]
        if card["id"] in ("eld_cthulhu", "cult_wilbur_whateley", "inv_dean_halsey") and card["id"] not in ps["played_c8"]:
            ps["played_c8"].append(card["id"])
        if card["type"] == "location" and len(player["locations"]) > ps["max_locs_on_board"]:
            ps["max_locs_on_board"] = len(player["locations"])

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
    if state.get("campaign"):
        _campaign_mod().on_card_played(state, player, card)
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
        if card.get("choices") or card.get("unplayable"):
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


def _can_draw_from_deck(player: dict[str, Any]) -> bool:
    return bool(player.get("deck") or player.get("discard"))


def use_draw(state: dict[str, Any], user_id: int) -> dict[str, Any]:
    player, _ = _get_active_and_opp(state, user_id)
    if player.get("pending_discard", 0) > 0 or player.get("pending_self_discard", 0) > 0:
        raise GameError("Сначала завершите обязательный сброс карты.")
    if int(state["pool"].get("draw", 0)) <= 0:
        raise GameError("Нет доступных зарядов добора в этом ходу.")
    if not _can_draw_from_deck(player):
        raise GameError("В колоде и сбросе не осталось карт для добора.")

    state["pool"]["draw"] = int(state["pool"].get("draw", 0)) - 1
    _draw_cards(player, 1)
    _add_log(state, f"{player['name']} добирает 1 карту из колоды.")
    _emit_event(state, "draw", player, card=None, summary="Добор +1 карта")
    return state


def use_loot(state: dict[str, Any], user_id: int) -> dict[str, Any]:
    player, _ = _get_active_and_opp(state, user_id)
    if player.get("pending_discard", 0) > 0 or player.get("pending_self_discard", 0) > 0:
        raise GameError("Сначала завершите обязательный сброс карты.")
    if int(state["pool"].get("loot", 0)) <= 0:
        raise GameError("Нет доступных зарядов прокрутки в этом ходу.")
    if not _can_draw_from_deck(player):
        raise GameError("В колоде и сбросе не осталось карт для прокрутки.")

    state["pool"]["loot"] = int(state["pool"].get("loot", 0)) - 1
    drawn = _draw_cards(player, 1)
    if drawn and player["hand"]:
        player["pending_self_discard"] += 1
    _add_log(state, f"{player['name']} использует прокрутку (+1/−1).")
    _emit_event(state, "loot", player, card=None, summary="Прокрутка +1/−1")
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
    if player["user_id"] > 0:
        ps = _pstat(state, player["user_id"])
        ps["pending_counters"]["sacrificed"] += 1
        ps["pending_counters"]["exiled"] += 1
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
    if card.get("unbuyable"):
        raise GameError("Эта печать блокирует слот Рынка — её нельзя купить.")
    if state["pool"]["influence"] < card["cost"]:
        raise GameError(f"Не хватает влияния: нужно {card['cost']}, есть {state['pool']['influence']}.")

    state["pool"]["influence"] -= card["cost"]
    bought = state["market"].pop(idx)
    bought["combo_triggered"] = False
    player["discard"].append(bought)
    if player["user_id"] > 0:
        ps = _pstat(state, player["user_id"])
        ps["bought_any_market"] = True
        if int(card["cost"]) > ps["max_cost_bought"]:
            ps["max_cost_bought"] = int(card["cost"])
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
    if player["user_id"] > 0:
        ps = _pstat(state, player["user_id"])
        if int(card["cost"]) > ps["max_cost_bought"]:
            ps["max_cost_bought"] = int(card["cost"])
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
        if card.get("unbuyable"):
            raise GameError("Эту печать нельзя изгнать с Рынка.")
        if card["cost"] > MAX_EXILE_MARKET_COST:
            raise GameError(f"С рынка можно изгонять карты ценой {MAX_EXILE_MARKET_COST} или меньше.")
        removed = state["market"].pop(idx)
        state["pool"]["trash"] -= 1
        _record_exile(state, player, removed)
        if player["user_id"] > 0:
            ps = _pstat(state, player["user_id"])
            ps["pending_counters"]["exiled"] += 1
            ps["turn_market_exiled"].append(card["id"])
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
    if player["user_id"] > 0:
        ps = _pstat(state, player["user_id"])
        ps["pending_counters"]["exiled"] += 1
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
    if player["user_id"] > 0:
        ps = _pstat(state, player["user_id"])
        if card["id"] in ps["turn_market_exiled"]:
            ps["steal_from_market"] = True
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
    vanished = bool(state.get("campaign") and _campaign_mod().on_location_destroyed(state, opp, destroyed))
    if not vanished:
        opp["discard"].append(destroyed)
    state["pool"]["destroy_loc"] -= 1
    if player["user_id"] > 0:
        ps = _pstat(state, player["user_id"])
        ps["pending_counters"]["locs_destroyed"] += 1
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
    if player["user_id"] > 0:
        ps = _pstat(state, player["user_id"])
        ps["turn_dmg_dealt"] += dmg
        if ps["turn_dmg_dealt"] > ps["max_turn_dmg_dealt"]:
            ps["max_turn_dmg_dealt"] = ps["turn_dmg_dealt"]
        if destroyed_flag:
            ps["pending_counters"]["locs_destroyed"] += 1
    if destroyed_flag:
        destroyed = opp["locations"].pop(idx)
        destroyed["hp"] = destroyed["max_hp"]
        destroyed["combo_triggered"] = False
        vanished = bool(state.get("campaign") and _campaign_mod().on_location_destroyed(state, opp, destroyed))
        if not vanished:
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

    opp_san_before = int(opp["sanity"])
    dmg = state["pool"]["madness"]
    state["pool"]["madness"] = 0
    if state.get("campaign"):
        dmg = _campaign_mod().on_before_player_damage(state, player, opp, dmg)
    opp["sanity"] = max(0, opp["sanity"] - dmg)

    if player["user_id"] > 0:
        ps = _pstat(state, player["user_id"])
        ps["turn_dmg_dealt"] += dmg
        if ps["turn_dmg_dealt"] > ps["max_turn_dmg_dealt"]:
            ps["max_turn_dmg_dealt"] = ps["turn_dmg_dealt"]
        if opp["sanity"] <= 0 and dmg == opp_san_before:
            ps["exact_zero_lethal"] = True
    if opp["user_id"] > 0:
        ops = _pstat(state, opp["user_id"])
        if opp["sanity"] < ops["min_sanity"]:
            ops["min_sanity"] = opp["sanity"]
        if opp["sanity"] == 1:
            ops["hit_exact_one"] = True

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
        state["win_reason"] = "sanity"
        _add_log(state, f"{player['name']} сводит соперника с ума и побеждает!")
        if state.get("campaign"):
            _campaign_mod().on_match_finished(state)
    elif state.get("campaign"):
        _campaign_mod().on_after_player_damage(state, opp)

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
                if diff == "madness":
                    worst = _madness_pick_discard_target(state, player, opp)
                elif diff in ("normal", "hard"):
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
    if state.get("campaign") and state["status"] == "active":
        _campaign_mod().on_turn_start(state, player, opp)
        if state["status"] == "active":
            _check_triggers(state, player, opp)


def _finish_turn_cycle(state: dict[str, Any]) -> None:
    player = state["players"][state["active_idx"]]
    opp = state["players"][1 - state["active_idx"]]

    if state.get("campaign") and state["status"] == "active":
        _campaign_mod().on_turn_end(state, player, opp)
        if state["status"] != "active":
            return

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
    """Перед завершением хода автоматически наносит оставшийся урон по сопернику, если путь не перекрыт Стражем."""
    _, opp = _get_active_and_opp(state, user_id)
    if state["status"] != "active" or state["pool"]["madness"] <= 0:
        return
    if _has_guardian(state, opp):
        return
    attack_player(state, user_id)


def end_turn(state: dict[str, Any], user_id: int, auto_attack: bool = True) -> dict[str, Any]:
    _get_active_and_opp(state, user_id)

    # Автоматически наносим неиспользованный урон по сопернику, если включён авто-удар и путь не перекрыт Стражем
    if auto_attack and state["pool"]["madness"] > 0:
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
        + (5.5 if c.get("pyre_curse_source") else 0.0)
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
        if c.get("is_curse") or c.get("unplayable"):
            return -100.0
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

    def _master_has_unfired_disc_combo() -> bool:
        if state["turn_flags"].get("discarded"):
            return False
        for inst in bot["in_play"] + bot["locations"] + bot["hand"]:
            if inst.get("combo_triggered"):
                continue
            c = _card(state, inst["card_id"])
            if c.get("combo_req") == "discarded" and _has_any_effect(c.get("combo")):
                return True
        return False

    def _master_should_use_loot() -> bool:
        if int(state["pool"].get("loot", 0)) <= 0 or not _can_draw_from_deck(bot):
            return False
        if not bot["hand"]:
            return False
        if _master_has_unfired_disc_combo():
            return True
        worst = _master_pick_discard_target(state, bot, human)
        wc = _card(state, worst["card_id"])
        if wc.get("is_curse") or wc.get("unplayable") or wc["id"] in ("starter_follower", "starter_whisper"):
            return True
        if wc["id"] == STAPLE_CARD_ID and turn >= 5:
            return True
        if (
            wc["cost"] <= 2
            and wc["type"] != "location"
            and wc.get("effect", {}).get("draw", 0) == 0
            and wc.get("effect", {}).get("trash", 0) == 0
        ):
            return True
        return False

    def play_and_utils() -> None:
        for _ in range(18):
            if state["status"] != "active":
                break
            prog = False
            _bot_resolve_self_discards(state, bot, human, "hard")

            # 0. Про-комбо: если есть return_exiled и добор, сначала возвращаем лучшую карту на верх колоды (или крадём с рынка), чтобы сразу добрать её!
            if state["pool"]["return_exiled"] > 0 and state["pool"]["trash"] > 0:
                exm = [i for i in state["market"] if _card(state, i["card_id"])["cost"] <= MAX_EXILE_MARKET_COST]
                if exm:
                    my_fac = _bot_faction_counts(state, bot)
                    opp_fac = _bot_faction_counts(state, human)
                    best_st = max(exm, key=lambda it: _master_card_score(_card(state, it["card_id"]), state, bot, human, my_fac, opp_fac))
                    if _card(state, best_st["card_id"])["cost"] >= 3:
                        trash_card(state, uid, "market", best_st["uid"])
                        _bot_resolve_self_discards(state, bot, human, "hard")
                        if state["status"] == "active" and state["pool"]["return_exiled"] > 0 and state["exiled_this_turn"]:
                            ex_cands = [c for c in state["exiled_this_turn"] if c["card_id"] != STAPLE_CARD_ID and _card(state, c["card_id"])["cost"] >= 2]
                            if ex_cands:
                                best_ex = max(
                                    ex_cands,
                                    key=lambda c: _master_card_score(_card(state, c["card_id"]), state, bot, human, my_fac, opp_fac),
                                )
                                return_exiled_card(state, uid, best_ex["uid"])
                        prog = True
                        continue

            if (
                state["pool"]["return_exiled"] > 0
                and state["exiled_this_turn"]
                and (
                    int(state["pool"].get("draw", 0)) > 0
                    or (int(state["pool"].get("loot", 0)) > 0 and _master_should_use_loot())
                )
            ):
                ex_cands = [c for c in state["exiled_this_turn"] if c["card_id"] != STAPLE_CARD_ID and _card(state, c["card_id"])["cost"] >= 2]
                if ex_cands:
                    my_fac = _bot_faction_counts(state, bot)
                    opp_fac = _bot_faction_counts(state, human)
                    best_ex = max(
                        ex_cands,
                        key=lambda c: _master_card_score(_card(state, c["card_id"]), state, bot, human, my_fac, opp_fac),
                    )
                    return_exiled_card(state, uid, best_ex["uid"])
                    prog = True
                    continue

            # 0.5. Всегда тратим pool["draw"] ДО pool["loot"], чтобы расширить выбор в руке
            if int(state["pool"].get("draw", 0)) > 0 and _can_draw_from_deck(bot):
                use_draw(state, uid)
                prog = True
                continue

            # 1. Тактический порядок розыгрыша руки:
            # локации -> генераторы (draw/trash/return/loot) -> сильные карты -> выборы «ИЛИ» -> слабые (чтобы слабые остались под прокрутку!)
            playable_m = [x for x in bot["hand"] if not _card(state, x["card_id"]).get("unplayable")]
            if playable_m and state["status"] == "active":
                def prio(item: dict[str, Any]) -> int:
                    c = _card(state, item["card_id"])
                    e = c.get("effect", {})
                    if c["type"] == "location":
                        return 0
                    if e.get("draw", 0) > 0 or e.get("trash", 0) > 0 or e.get("return_exiled", 0) > 0 or e.get("loot", 0) > 0:
                        return 1
                    if c.get("choices"):
                        return 3
                    if c["id"] in ("starter_follower", "starter_whisper") or c["cost"] <= 2:
                        return 4
                    return 2

                inst = min(playable_m, key=prio)
                if prio(inst) >= 3 and _master_should_use_loot():
                    use_loot(state, uid)
                    _bot_resolve_self_discards(state, bot, human, "hard")
                    prog = True
                    continue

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
                        can_dr = _can_draw_from_deck(bot)
                        dr_u = 3.6 if can_dr else 0.0
                        lt_u = (
                            1.55
                            if (can_dr and (len(bot["hand"]) > 1 or int(state["pool"].get("draw", 0)) > 0))
                            else 0.0
                        )
                        sc += ch.get("draw", 0) * dr_u + ch.get("loot", 0) * lt_u
                        return sc

                    cidx = max(range(len(choices)), key=lambda i: ch_score(choices[i]))

                play_card(state, uid, inst["uid"], choice_idx=cidx)
                _bot_resolve_self_discards(state, bot, human, "hard")
                prog = True
                continue

            # 1.5. Выборочная прокрутка (если осталась с комбо/локации и есть смысл сработать)
            if _master_should_use_loot():
                use_loot(state, uid)
                _bot_resolve_self_discards(state, bot, human, "hard")
                prog = True
                continue

            # 2. Умная очистка (кража с рынка -> чистка стартовых -> чистка Послушника в лейте -> контр-снос рынка)
            if state["pool"]["trash"] > 0 and state["status"] == "active":
                tz: str | None = None
                tu: str | None = None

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

                if tu and tz:
                    trash_card(state, uid, tz, tu)
                    _bot_resolve_self_discards(state, bot, human, "hard")
                    prog = True
                    continue

            # 3. Возврат лучшей изгнанной карты на верх колоды
            if state["pool"]["return_exiled"] > 0 and state["exiled_this_turn"] and state["status"] == "active":
                ex_cands = [c for c in state["exiled_this_turn"] if c["card_id"] != STAPLE_CARD_ID and _card(state, c["card_id"])["cost"] >= 2]
                if ex_cands:
                    my_fac = _bot_faction_counts(state, bot)
                    opp_fac = _bot_faction_counts(state, human)
                    best_ex = max(
                        ex_cands,
                        key=lambda c: _master_card_score(_card(state, c["card_id"]), state, bot, human, my_fac, opp_fac),
                    )
                    return_exiled_card(state, uid, best_ex["uid"])
                    prog = True
                    continue

            # 4. Мгновенное разрушение самой опасной локации соперника
            if state["pool"]["destroy_loc"] > 0 and human["locations"] and state["status"] == "active":
                tgt = max(
                    human["locations"],
                    key=lambda l: (1 if _card(state, l["card_id"]).get("guardian") else 0, _location_threat(state, l)),
                )
                destroy_opponent_location(state, uid, tgt["uid"])
                prog = True
                continue

            if not prog:
                break

    play_and_utils()

    def _master_has_clean_lethal() -> bool:
        if state["status"] != "active":
            return False
        guards = sorted(
            [l for l in human["locations"] if _card(state, l["card_id"]).get("guardian")],
            key=lambda l: l["hp"],
            reverse=True,
        )
        dl = int(state["pool"].get("destroy_loc", 0))
        rem_g = guards[dl:] if dl > 0 else guards
        return int(state["pool"].get("madness", 0)) >= sum(l["hp"] for l in rem_g) + human["sanity"]

    skip_buy_for_lethal = _master_has_clean_lethal()

    # 4.5. Тактические жертвы ДО покупок (чистка, разгон влияния ради 6-8⚡ бомбы, добор)
    if state["status"] == "active" and not skip_buy_for_lethal:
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

    # 5. Осознанные покупки (с анти-захламлением колоды в лейте; на летальном ходу не покупаем)
    buy_safety = 0
    while not skip_buy_for_lethal and state["pool"]["influence"] > 0 and buy_safety < 6 and state["status"] == "active":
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

        if sac_happened and state["status"] == "active" and (bot["hand"] or int(state["pool"].get("draw", 0)) > 0 or int(state["pool"].get("loot", 0)) > 0 or state["pool"]["trash"] > 0):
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

    def _normal_has_weak_hand_card() -> bool:
        return any(
            x["card_id"] in ("starter_follower", "starter_whisper", STAPLE_CARD_ID)
            or _card(state, x["card_id"])["cost"] <= 2
            for x in bot["hand"]
        )

    def play_and_utils() -> None:
        normal_trashed = 0
        for _ in range(18):
            if state["status"] != "active":
                break
            prog = False
            _bot_resolve_self_discards(state, bot, human, diff)

            # 0. Расход пула добора и прокрутки по уровню сложности
            if diff == "easy":
                # Новичок просто тратит draw и loot по мере появления без оптимизации порядка
                if int(state["pool"].get("draw", 0)) > 0 and _can_draw_from_deck(bot):
                    use_draw(state, uid)
                    prog = True
                    continue
                if int(state["pool"].get("loot", 0)) > 0 and _can_draw_from_deck(bot):
                    use_loot(state, uid)
                    _bot_resolve_self_discards(state, bot, human, diff)
                    prog = True
                    continue
            else:
                # Обычный всегда тратит draw до loot; пропускает loot, если в руке нет дешёвых/слабых карт
                if int(state["pool"].get("draw", 0)) > 0 and _can_draw_from_deck(bot):
                    use_draw(state, uid)
                    prog = True
                    continue
                if int(state["pool"].get("loot", 0)) > 0 and _can_draw_from_deck(bot) and _normal_has_weak_hand_card():
                    use_loot(state, uid)
                    _bot_resolve_self_discards(state, bot, human, diff)
                    prog = True
                    continue

            # 1. Розыгрыш 1 карты с руки (на Обычном локации и утилиты до выборов/слабых)
            playable_n = [x for x in bot["hand"] if not _card(state, x["card_id"]).get("unplayable")]
            if playable_n and state["status"] == "active":
                def prio(item: dict[str, Any]) -> int:
                    c = _card(state, item["card_id"])
                    if c["type"] == "location":
                        return 0
                    if diff == "normal":
                        e = c.get("effect", {})
                        if e.get("trash", 0) > 0 or e.get("loot", 0) > 0 or e.get("draw", 0) > 0:
                            return 1
                        if c.get("choices"):
                            return 3
                        if c["id"] in ("starter_follower", "starter_whisper"):
                            return 4
                    return 2

                inst = min(playable_n, key=prio)
                card = _card(state, inst["card_id"])
                choices = card.get("choices") or []
                choice_idx = None
                if choices:
                    cur_inf = state["pool"]["influence"]

                    def ch_score(ch: dict[str, int]) -> float:
                        dm = ch.get("madness", 0)
                        ai = ch.get("influence", 0)
                        hl = ch.get("heal", 0)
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
                continue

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
                        continue

            # 3. Возврат лучшей изгнанной карты (Обычный)
            if diff == "normal" and state["pool"]["return_exiled"] > 0 and state["exiled_this_turn"] and state["status"] == "active":
                ex_cands = [c for c in state["exiled_this_turn"] if c["card_id"] != STAPLE_CARD_ID and _card(state, c["card_id"])["cost"] >= 2]
                if ex_cands:
                    best_ex = max(ex_cands, key=lambda c: _card(state, c["card_id"])["cost"])
                    return_exiled_card(state, uid, best_ex["uid"])
                    prog = True
                    continue

            # 4. Мгновенное разрушение локаций соперника
            if state["pool"]["destroy_loc"] > 0 and human["locations"] and state["status"] == "active":
                if diff == "easy":
                    tgt = max(human["locations"], key=lambda l: (1 if _card(state, l["card_id"]).get("guardian") else 0, random.random()))
                else:
                    tgt = max(human["locations"], key=lambda l: (1 if _card(state, l["card_id"]).get("guardian") else 0, _location_threat(state, l)))
                destroy_opponent_location(state, uid, tgt["uid"])
                prog = True
                continue

            if not prog:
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

        if sac_happened and state["status"] == "active" and (bot["hand"] or int(state["pool"].get("draw", 0)) > 0 or int(state["pool"].get("loot", 0)) > 0 or state["pool"]["trash"] > 0):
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



# ==============================================================================
# ИСКУССТВЕННЫЙ ИНТЕЛЛЕКТ УРОВНЯ «БЕЗУМИЕ» (100% ЧЕСТНЫЙ, БЕЗ ПОДСМАТРИВАНИЯ)
# ==============================================================================


def _fast_clone_player(p: dict[str, Any]) -> dict[str, Any]:
    return {
        "user_id": p["user_id"],
        "name": p["name"],
        "is_bot": p["is_bot"],
        "sanity": p["sanity"],
        "max_sanity": p.get("max_sanity", STARTING_SANITY),
        "deck": [dict(x) for x in p["deck"]],
        "hand": [dict(x) for x in p["hand"]],
        "in_play": [dict(x) for x in p["in_play"]],
        "locations": [dict(x) for x in p["locations"]],
        "discard": [dict(x) for x in p["discard"]],
        "pending_discard": p.get("pending_discard", 0),
        "pending_self_discard": p.get("pending_self_discard", 0),
        "exiled_count": p.get("exiled_count", 0),
    }


def _fast_clone_state(state: dict[str, Any]) -> dict[str, Any]:
    return {
        "code": state["code"],
        "mode": state["mode"],
        "ruleset": state.get("ruleset", DEFAULT_RULESET),
        "bot_difficulty": state.get("bot_difficulty", "madness"),
        "status": state["status"],
        "turn": state["turn"],
        "first_idx": state.get("first_idx", 0),
        "active_idx": state["active_idx"],
        "winner_id": state.get("winner_id"),
        "win_reason": state.get("win_reason", ""),
        "stats_recorded": state.get("stats_recorded", False),
        "match_stats": {},
        "unseen_achievements": {},
        "uid_seq": state["uid_seq"],
        "event_seq": state.get("event_seq", 0),
        "events": [],
        "market_deck": list(state["market_deck"]),
        "market": [dict(x) for x in state["market"]],
        "pool": dict(state["pool"]),
        "turn_totals": dict(state.get("turn_totals", _empty_turn_totals())),
        "turn_flags": dict(state["turn_flags"]),
        "exiled_this_turn": [dict(x) for x in state.get("exiled_this_turn", [])],
        "players": [_fast_clone_player(p) for p in state["players"]],
        "log": [],
        "_sim": True,
        **({"campaign": dict(state["campaign"])} if state.get("campaign") else {}),
    }


def _madness_card_raw_metrics(card: dict[str, Any]) -> dict[str, float]:
    """Базовые числовые метрики карты по её механикам (без перекоса в голую цену)."""
    e = card.get("effect", {})
    ch = card.get("choices") or []
    cb = card.get("combo", {})
    sac = card.get("sacrifice", {})

    ch_dmg = max((x.get("madness", 0) for x in ch), default=0)
    ch_inf = max((x.get("influence", 0) for x in ch), default=0)
    ch_heal = max((x.get("heal", 0) for x in ch), default=0)
    ch_loot = max((x.get("loot", 0) for x in ch), default=0)
    ch_draw = max((x.get("draw", 0) for x in ch), default=0)

    dmg = float(e.get("madness", 0)) + ch_dmg * 0.78 + float(cb.get("madness", 0)) * 0.45
    inf = float(e.get("influence", 0)) + ch_inf * 0.72 + float(cb.get("influence", 0)) * 0.35
    heal = float(e.get("heal", 0)) + ch_heal * 0.68 + float(cb.get("heal", 0)) * 0.40
    draw = float(e.get("draw", 0)) + ch_draw * 0.75 + float(cb.get("draw", 0)) * 0.45
    loot = float(e.get("loot", 0)) + ch_loot * 0.70 + float(cb.get("loot", 0)) * 0.40
    trash = float(e.get("trash", 0)) + float(cb.get("trash", 0)) * 0.40
    opp_disc = float(e.get("opp_discard", 0)) + float(cb.get("opp_discard", 0)) * 0.40
    destroy_loc = float(e.get("destroy_loc", 0)) + float(cb.get("destroy_loc", 0)) * 0.40
    ret_exil = float(e.get("return_exiled", 0)) + float(cb.get("return_exiled", 0)) * 0.40

    quality = (
        dmg * 1.15
        + inf * 0.75
        + heal * 0.55
        + draw * 3.10
        + loot * 1.30
        + trash * 1.35
        + opp_disc * 1.55
        + destroy_loc * 1.75
        + ret_exil * 1.65
        + (float(card.get("defense", 0)) * 0.45 + 1.8 if card["type"] == "location" else 0.0)
        + (1.4 if card.get("guardian") else 0.0)
        + (0.65 if _has_any_effect(sac) else 0.0)
    )
    return {
        "dmg": dmg,
        "inf": inf,
        "heal": heal,
        "draw": draw,
        "loot": loot,
        "trash": trash,
        "opp_disc": opp_disc,
        "destroy_loc": destroy_loc,
        "ret_exil": ret_exil,
        "quality": quality,
    }


def _madness_deck_profile(
    state: dict[str, Any],
    player: dict[str, Any],
    *,
    is_self: bool = True,
) -> dict[str, Any]:
    """Открытый профиль колоды + 100% честный подсчёт карт по открытому сбросу (Card Counting)."""
    all_c = _all_player_cards(player)
    n = max(1, len(all_c))
    fac = {"cult": 0, "investigator": 0, "elder": 0}
    starters = 0
    exile_en = 0
    disc_en = 0
    loc_cnt = 0
    destroy_loc_cnt = 0
    exile_pay = 0
    disc_pay = 0
    loc_pay = 0

    dmg_sum = 0.0
    inf_sum = 0.0
    heal_sum = 0.0
    draw_sum = 0.0
    loot_sum = 0.0
    qual_sum = 0.0

    for inst in all_c:
        cid = inst["card_id"]
        c = _card(state, cid)
        f = c["faction"]
        if f in fac:
            fac[f] += 1
        if cid in ("starter_follower", "starter_whisper"):
            starters += 1
        e = c.get("effect", {})
        ch = c.get("choices") or []
        cb = c.get("combo", {})
        sac = c.get("sacrifice", {})
        if c["type"] == "location":
            loc_cnt += 1
        if e.get("destroy_loc", 0) > 0 or cb.get("destroy_loc", 0) > 0 or sac.get("destroy_loc", 0) > 0:
            destroy_loc_cnt += 1
        if e.get("trash", 0) > 0 or cb.get("trash", 0) > 0 or _has_any_effect(sac):
            exile_en += 1
        if e.get("loot", 0) > 0 or cb.get("loot", 0) > 0 or any(x.get("loot", 0) > 0 for x in ch):
            disc_en += 1
        if _has_any_effect(cb):
            req = c.get("combo_req", "faction")
            if req == "exiled":
                exile_pay += 1
            elif req == "discarded":
                disc_pay += 1
            elif req == "location":
                loc_pay += 1

        m = _madness_card_raw_metrics(c)
        dmg_sum += m["dmg"]
        inf_sum += m["inf"]
        heal_sum += m["heal"]
        draw_sum += m["draw"]
        loot_sum += m["loot"]
        qual_sum += m["quality"]

    # Вклад активных локаций на столе (работают каждый ход, пока не разрушены)
    board_dmg = 0.0
    board_inf = 0.0
    board_heal = 0.0
    board_draw = 0.0
    guard_hp = 0
    for loc in player["locations"]:
        lc = _card(state, loc["card_id"])
        le = lc.get("effect", {})
        board_dmg += float(le.get("madness", 0))
        board_inf += float(le.get("influence", 0))
        board_heal += float(le.get("heal", 0))
        board_draw += float(le.get("draw", 0)) + float(le.get("loot", 0)) * 0.35
        if lc.get("guardian"):
            guard_hp += int(loc.get("hp", lc.get("defense", 0)))

    avg_draw = draw_sum / n
    avg_loot = loot_sum / n
    avg_quality = qual_sum / n
    # Эффективное число карт, видимых за один ход (5 в руке + добор с карт и локаций)
    eff_hand = 5.0 + min(3.5, avg_draw * 5.0 + board_draw)
    dps = (dmg_sum / n) * eff_hand + board_dmg
    ips = (inf_sum / n) * eff_hand + board_inf
    hps = (heal_sum / n) * eff_hand + board_heal

    # Честный Card Counting:
    # - для соперника смотрим ТОЛЬКО объединённый закрытый пул (hand + deck), т.е. всё, что НЕ в открытом сбросе/столе;
    # - для себя смотрим ТОЛЬКО неупорядоченный остаток своей колоды (deck).
    closed_pool = player["deck"] if is_self else (player["hand"] + player["deck"])
    closed_n = len(closed_pool)
    if closed_n > 0:
        c_dmg = 0.0
        c_inf = 0.0
        c_heal = 0.0
        c_qual = 0.0
        for inst in closed_pool:
            m = _madness_card_raw_metrics(_card(state, inst["card_id"]))
            c_dmg += m["dmg"]
            c_inf += m["inf"]
            c_heal += m["heal"]
            c_qual += m["quality"]
        closed_avg_dmg = c_dmg / closed_n
        closed_avg_inf = c_inf / closed_n
        closed_avg_heal = c_heal / closed_n
        closed_avg_qual = c_qual / closed_n
    else:
        closed_avg_dmg = dmg_sum / n
        closed_avg_inf = inf_sum / n
        closed_avg_heal = heal_sum / n
        closed_avg_qual = avg_quality

    # Ожидаемый следующий ход из закрытого пула (если в закрытой стопке < 5 карт, остаток доберётся из сброса)
    if closed_n >= 5:
        next_dmg = closed_avg_dmg * eff_hand + board_dmg
        next_inf = closed_avg_inf * eff_hand + board_inf
        next_heal = closed_avg_heal * eff_hand + board_heal
    else:
        rem_frac = closed_n / 5.0
        next_dmg = (closed_avg_dmg * rem_frac + (dmg_sum / n) * (1.0 - rem_frac)) * eff_hand + board_dmg
        next_inf = (closed_avg_inf * rem_frac + (inf_sum / n) * (1.0 - rem_frac)) * eff_hand + board_inf
        next_heal = (closed_avg_heal * rem_frac + (heal_sum / n) * (1.0 - rem_frac)) * eff_hand + board_heal

    # Универсальный показатель силы колоды на дистанции (плотность, чистота, скорость прокрутки, стол)
    clean_ratio = 1.0 - (starters / n)
    cycle_velocity = (eff_hand + avg_loot * 2.5) / max(5.0, float(n))
    scaling_power = (
        avg_quality * 1.15
        + clean_ratio * 2.6
        + min(2.8, cycle_velocity * 4.2)
        + loc_cnt * 0.45
        + len(player["locations"]) * 0.65
    )

    deck_rem = len(player["deck"])
    return {
        "n": n,
        "fac": fac,
        "starters": starters,
        "exile_en": exile_en,
        "disc_en": disc_en,
        "loc_cnt": loc_cnt,
        "destroy_loc_cnt": destroy_loc_cnt,
        "board_locs": len(player["locations"]),
        "guard_hp": guard_hp,
        "exile_pay": exile_pay,
        "disc_pay": disc_pay,
        "loc_pay": loc_pay,
        "eff_hand": eff_hand,
        "avg_quality": avg_quality,
        "dps": dps,
        "ips": ips,
        "hps": hps,
        "next_dmg": next_dmg,
        "next_inf": next_inf,
        "next_heal": next_heal,
        "deck_draw_quality": closed_avg_qual,
        "scaling_power": scaling_power,
        "deck_rem": deck_rem,
        "turns_to_reshuffle": deck_rem / max(5.0, eff_hand),
        "reshuffle_soon": deck_rem <= 4,
    }


def _madness_expected_buy_uses(my_p: dict[str, Any], horizon: float) -> float:
    """Оценка, сколько раз купленная сейчас карта (летит в сброс) реально придёт в руку до конца партии."""
    eff_h = max(5.0, float(my_p.get("eff_hand", 5.0)))
    deck_rem = float(my_p.get("deck_rem", 0))
    cycle_turns = max(1.0, (float(my_p.get("n", 10)) + 1.0) / eff_h)
    # Через сколько ходов сброс замешается и новая карта сможет прийти (в среднем в середине нового цикла)
    turns_to_shuffle = deck_rem / eff_h
    first_draw_turn = turns_to_shuffle + 0.55 * cycle_turns
    if horizon <= turns_to_shuffle + 0.25:
        return 0.12
    rem_after_shuffle = max(0.0, horizon - turns_to_shuffle)
    expected = rem_after_shuffle / cycle_turns
    # Лёгкая премия, если карта придёт уже на самом ближайшем ходу (перетасовка прямо сейчас)
    if turns_to_shuffle <= 0.85 and first_draw_turn <= horizon:
        expected += 0.18
    return min(3.5, max(0.12, expected))


def _madness_situation(
    state: dict[str, Any],
    me: dict[str, Any],
    opp: dict[str, Any],
    my_p: dict[str, Any],
    opp_p: dict[str, Any],
) -> dict[str, Any]:
    """Универсальная оценка позиции: часы партии, горизонт (сколько ходов осталось) и роль (defend / race / develop)."""
    my_san = max(1, int(me["sanity"]))
    opp_san = max(1, int(opp["sanity"]))

    # Реальные темпы с учётом отхила, Стражей и концентрации урона в закрытой стопке соперника
    eff_opp_dmg = max(3.0, opp_p["dps"] * 0.65 + opp_p["next_dmg"] * 0.35 - my_p["hps"] * 0.55)
    eff_my_dmg = max(3.0, my_p["dps"] - opp_p["hps"] * 0.55)

    opp_clock = (my_san + my_p["guard_hp"] * 0.7) / eff_opp_dmg
    my_clock = (opp_san + opp_p["guard_hp"] * 0.7) / eff_my_dmg
    horizon = max(1.0, min(my_clock, opp_clock))

    scaling_diff = my_p["scaling_power"] - opp_p["scaling_power"]
    spike_danger = (opp_p["next_dmg"] >= my_san * 0.45 and my_san <= 34) or (
        opp_p["next_dmg"] >= my_san - 3
    )

    if opp_clock <= 3.6 or spike_danger or (my_san <= 26) or (scaling_diff >= 0.75 and my_san + 6 <= opp_san):
        role = "defend"
    elif (scaling_diff <= -0.75 and opp_clock > 3.2) or (my_clock + 0.75 < opp_clock and opp_san <= 34) or (
        horizon <= 3.4 and my_clock <= opp_clock
    ):
        role = "race"
    else:
        role = "develop"

    return {
        "role": role,
        "my_clock": my_clock,
        "opp_clock": opp_clock,
        "horizon": horizon,
        "scaling_diff": scaling_diff,
        "spike_danger": spike_danger,
        "endgame": horizon <= 2.8,
        "under_aggro": role == "defend",
    }


def _madness_is_under_aggro(me: dict[str, Any], opp: dict[str, Any], opp_p: dict[str, Any]) -> bool:
    return (
        (me["sanity"] <= 36 and max(opp_p["dps"], opp_p.get("next_dmg", 0.0)) >= 5.8)
        or (me["sanity"] <= 27)
        or (me["sanity"] + 8 <= opp["sanity"])
    )


def _madness_card_score(
    card: dict[str, Any],
    state: dict[str, Any],
    me: dict[str, Any],
    opp: dict[str, Any],
    my_p: dict[str, Any],
    opp_p: dict[str, Any],
    include_hate: bool = True,
) -> float:
    """Оценка карты: проверенная плотностная база + роль (defend/race/develop), горизонт партии, кросс-комбо и Card Counting."""
    sit = _madness_situation(state, me, opp, my_p, opp_p)
    role = sit["role"]
    horizon = sit["horizon"]
    under_aggro = sit["under_aggro"]
    turn = state["turn"]
    my_san = me["sanity"]

    # Суперлинейная плотностная база сохраняет острую колоду (не раздувает её слабыми 1-2⚡ филлерами)
    base = (card["cost"] ** 1.26) * 2.0

    e = card.get("effect", {})
    cb = card.get("combo", {})
    ch = card.get("choices") or []
    sac = card.get("sacrifice", {})
    dmg = e.get("madness", 0) + max((x.get("madness", 0) for x in ch), default=0)
    inf = e.get("influence", 0) + max((x.get("influence", 0) for x in ch), default=0)
    heal = e.get("heal", 0) + max((x.get("heal", 0) for x in ch), default=0)
    loot_base = e.get("loot", 0) + max((x.get("loot", 0) for x in ch), default=0)
    trash_base = e.get("trash", 0)
    draw_base = e.get("draw", 0)

    # Вероятность срабатывания всех 4 типов комбо (с учётом реального размера колоды)
    cb_prob = 0.0
    if _has_any_effect(cb):
        req = card.get("combo_req", "faction")
        if req == "faction":
            cnt = my_p["fac"].get(card["faction"], 0)
            cb_prob = min(0.90, 0.16 + (cnt / max(6.0, float(my_p["n"]))) * 2.1) if cnt > 0 else 0.16
        elif req == "location":
            cb_prob = min(0.92, 0.16 + 0.22 * my_p["loc_cnt"] + (0.26 if my_p["board_locs"] > 0 else 0.0))
        elif req == "exiled":
            cb_prob = min(0.90, 0.16 + 0.16 * my_p["exile_en"])
        elif req == "discarded":
            cb_prob = min(0.88, 0.12 + 0.23 * my_p["disc_en"])

    cb_val = 0.0
    if cb_prob > 0:
        cb_val = (
            cb.get("draw", 0) * (4.1 if horizon >= 3.5 else 2.8)
            + cb.get("madness", 0) * (1.45 if (role == "race" or horizon <= 4.0) else 0.85)
            + cb.get("influence", 0) * (1.05 if (role == "develop" and horizon >= 4.8) else 0.25)
            + cb.get("heal", 0) * (1.65 if sit["spike_danger"] else (1.35 if under_aggro else 0.55))
            + cb.get("trash", 0) * (2.25 if (my_p["starters"] >= 2 and horizon >= 4.0) else 0.75)
            + cb.get("loot", 0) * 1.45
            + cb.get("opp_discard", 0) * (2.0 if role in ("race", "defend") else 1.55)
            + cb.get("destroy_loc", 0) * (2.5 if opp["locations"] else 1.0)
            + cb.get("return_exiled", 0) * (2.6 if my_p["exile_en"] >= 2 else 1.0)
        ) * cb_prob

    # Динамические веса от роли и горизонта (вместо жёстких номеров хода!)
    if role == "develop":
        inf_w = 0.95 if horizon >= 5.0 else (0.35 if horizon >= 3.5 else -0.45)
        dmg_w = 0.35 if horizon >= 5.2 else 0.85
        heal_w = 0.72 if my_san <= 46 else 0.42
    elif role == "race":
        inf_w = 0.45 if horizon >= 4.5 else -0.45
        dmg_w = 1.15 if horizon <= 4.2 else 0.80
        heal_w = 0.40 if my_san >= 30 else 0.85
    else:  # defend
        inf_w = 0.35 if horizon >= 4.5 else -0.45
        dmg_w = 0.75
        heal_w = 1.85 if sit["spike_danger"] else 1.45

    adj = draw_base * (4.2 if horizon >= 3.5 else 3.0) + loot_base * 1.55 + inf * inf_w + dmg * dmg_w + heal * heal_w + cb_val

    eff_trash = trash_base + sac.get("trash", 0) * 0.85
    if my_p["starters"] >= 3 and horizon >= 4.2:
        adj += eff_trash * 2.85
    elif my_p["starters"] >= 1 and horizon >= 3.0:
        adj += eff_trash * 1.45
    if eff_trash > 0 and my_p["starters"] >= 5 and my_p["exile_en"] < 2 and horizon >= 3.2:
        adj += eff_trash * 1.35

    if (trash_base > 0 or _has_any_effect(sac)) and my_p["exile_pay"] > 0:
        adj += min(2.1, 0.52 * my_p["exile_pay"])
    if loot_base > 0 and my_p["disc_pay"] > 0:
        adj += min(2.1, 0.62 * my_p["disc_pay"])
    if card["type"] == "location" and my_p["loc_pay"] > 0:
        adj += min(2.2, 0.65 * my_p["loc_pay"])

    if card.get("guardian"):
        adj += (6.6 if sit["spike_danger"] else 5.5) if under_aggro else 2.5
    if card["type"] == "location":
        adj += (3.1 + card["defense"] * 0.25) if horizon >= 4.0 else 0.9
        if opp_p.get("destroy_loc_cnt", 0) > 0:
            adj -= min(3.0, opp_p["destroy_loc_cnt"] * 1.15)
        if my_p["loc_cnt"] >= 3:
            extra_locs = my_p["loc_cnt"] - 2
            adj -= extra_locs * 2.4 + max(0, extra_locs - 1) * 2.2

    if e.get("destroy_loc", 0) or sac.get("destroy_loc", 0):
        if opp["locations"]:
            adj += 2.2
        elif opp_p["loc_cnt"] >= 2:
            adj += 0.9

    if e.get("return_exiled", 0) > 0 and my_p["exile_en"] >= 2:
        adj += 1.9

    if sac.get("madness", 0) >= 2:
        adj += 0.75
    if sac.get("draw", 0) > 0:
        adj += 0.95

    f = card["faction"]
    syn = min(my_p["fac"].get(f, 0), 5) * 0.80

    # Компактные эмпирические поправки по 9 подтверждённым выбросам Ridge-калибровки (с защитой отхила под агрессией)
    _P9_PRIORS = {
        "eld_younger_whateley": 2.2,
        "inv_necronomicon": 1.6,
        "cult_ritualist": 1.4,
        "inv_detective": 1.4,
        "cult_ghoul": 1.2,
        "inv_med_student": -2.5,
        "inv_brain_cylinder": -2.2,
        "eld_mist_house": -2.0,
        "eld_kingsport": -1.4,
    }
    p_val = _P9_PRIORS.get(card["id"], 0.0)
    if p_val < 0 and card["id"] in ("inv_med_student", "eld_kingsport") and (under_aggro or opp_p["dps"] >= 6.5):
        p_val = 0.0
    adj += p_val

    # Горизонтная поправка с учётом остатка своей колоды (Card Counting цикла)
    exp_uses = _madness_expected_buy_uses(my_p, horizon)
    if horizon <= 2.4 and not my_p["reshuffle_soon"]:
        cycle_mult = 0.42
    elif my_p["reshuffle_soon"] and turn >= 4:
        cycle_mult = 1.09
    elif exp_uses < 0.85:
        cycle_mult = 0.65 + exp_uses * 0.35
    else:
        cycle_mult = 1.0

    sc = (base + adj + syn) * cycle_mult

    # Умный контр-пик с учётом Card Counting: перехватываем опасные карты, на которые у врага хватит next_inf!
    if include_hate:
        opp_val = _madness_card_score(card, state, opp, me, opp_p, my_p, include_hate=False)
        opp_can_buy_next = opp_p.get("next_inf", 0.0) >= (card["cost"] - 0.8)
        if card["cost"] >= 5:
            sc += opp_val * (0.22 if opp_can_buy_next else 0.13)
        elif opp_can_buy_next and under_aggro and dmg >= 4:
            sc += 1.35
        elif opp_can_buy_next and role == "race" and (card.get("guardian") or heal >= 4):
            sc += 1.25

    return sc


def _madness_slot_cost(
    state: dict[str, Any],
    me: dict[str, Any],
    opp: dict[str, Any],
    my_p: dict[str, Any],
    opp_p: dict[str, Any],
) -> float:
    """Адаптивная цена слота (AdaptiveSlot): порог равен реальному среднему качеству собственной колоды с защитой от Aggro."""
    sit = _madness_situation(state, me, opp, my_p, opp_p)
    horizon = sit["horizon"]
    turn = state["turn"]
    all_c = _all_player_cards(me)
    tot_sc = 0.0
    for inst in all_c:
        c = _card(state, inst["card_id"])
        if c["cost"] == 0:
            tot_sc += 1.6
        else:
            tot_sc += _madness_card_score(c, state, me, opp, my_p, opp_p, include_hate=False)
    avg_sc = tot_sc / max(1, len(all_c))
    mult = 0.95 if turn <= 3 else (1.06 if turn <= 6 else 1.18)
    # Защита от раша: при агрессивном давлении снижаем планку, чтобы не голодать без отхила и Стражей
    if sit["under_aggro"] or opp_p["dps"] >= 6.5:
        mult -= 0.14
    slot = avg_sc * mult + (2.4 if horizon <= 2.6 else 0.0)
    if sit["under_aggro"] and turn >= 6:
        slot -= 1.0
    return max(3.6, slot)


def _madness_best_buy_plans(
    state: dict[str, Any],
    bot: dict[str, Any],
    human: dict[str, Any],
    budget: int,
    my_p: dict[str, Any],
    opp_p: dict[str, Any],
    top_k: int = 3,
) -> list[tuple[float, list[str], bool]]:
    """Точный перебор подмножеств покупок с рынка (knapsack) с защитой от захламления колоды."""
    market = state["market"]
    slot_c = _madness_slot_cost(state, bot, human, my_p, opp_p)
    turn = state["turn"]
    under_aggro = _madness_is_under_aggro(bot, human, opp_p)

    m_items = []
    for m in market:
        c = _card(state, m["card_id"])
        if c.get("unbuyable"):
            continue
        sc = _madness_card_score(c, state, bot, human, my_p, opp_p, include_hate=True)
        m_items.append((m, c, sc))

    plans: list[tuple[float, list[str], bool]] = []
    n_m = len(m_items)
    for mask in range(1 << n_m):
        cost = 0
        net = 0.0
        chosen = []
        fac_seen: Counter[str] = Counter()
        for i in range(n_m):
            if mask & (1 << i):
                m, c, sc = m_items[i]
                cost += c["cost"]
                if cost > budget:
                    break
                chosen.append((m, c, sc))
                ce = c.get("effect", {})
                ccb = c.get("combo", {})
                csac = c.get("sacrifice", {})
                is_thinner = (ce.get("trash", 0) > 0 or csac.get("trash", 0) > 0) and my_p["starters"] >= 2
                is_cantrip = ce.get("draw", 0) > 0 or ccb.get("draw", 0) > 0
                eff_slot = slot_c + (1.6 if (len(chosen) >= 2 and c["cost"] <= 2 and not is_thinner and not is_cantrip) else 0.0)
                if is_thinner and my_p["starters"] >= 4 and turn <= 7:
                    eff_slot *= 0.82
                if under_aggro and (c.get("guardian") or ce.get("heal", 0) >= 3):
                    eff_slot *= 0.72
                net += sc - eff_slot
                if c["faction"] != "starter":
                    fac_seen[c["faction"]] += 1
        else:
            for cnt in fac_seen.values():
                if cnt >= 2:
                    net += 0.85 * (cnt - 1)
            chosen.sort(key=lambda x: x[1]["cost"], reverse=True)
            plans.append((net, [m["uid"] for m, _, _ in chosen], False))
            rem = budget - cost
            stp_cost = _card(state, STAPLE_CARD_ID)["cost"]
            if rem >= stp_cost and len(chosen) == 0 and not under_aggro and my_p["ips"] <= 7.5 and turn <= 3:
                stp_sc = _madness_card_score(_card(state, STAPLE_CARD_ID), state, bot, human, my_p, opp_p, include_hate=False)
                stp_net = stp_sc - slot_c * 0.95
                if stp_net > 0:
                    plans.append((net + stp_net, [], True))

    plans.sort(key=lambda x: x[0], reverse=True)
    # На раннем развитии не простаиваем с Влиянием, если доступна карта ощутимо сильнее стартового мусора
    if my_p["starters"] >= 5 and plans and not plans[0][1] and not plans[0][2]:
        aff = [(sc, m["uid"]) for m, c, sc in m_items if c["cost"] <= budget]
        if aff:
            best_sc, best_uid = max(aff)
            if best_sc >= slot_c * 0.85:
                plans.insert(0, (max(0.1, best_sc - slot_c * 0.82), [best_uid], False))

    out: list[tuple[float, list[str], bool]] = []
    seen: set[tuple[frozenset[str], bool]] = set()
    for net, uids, stp in plans:
        key = (frozenset(uids), stp)
        if key not in seen:
            seen.add(key)
            out.append((net, uids, stp))
            if len(out) >= top_k:
                break
    return out


def _madness_pick_discard_target(state: dict[str, Any], bot: dict[str, Any], human: dict[str, Any]) -> dict[str, Any]:
    my_p = _madness_deck_profile(state, bot, is_self=True)
    opp_p = _madness_deck_profile(state, human, is_self=False)
    sit = _madness_situation(state, bot, human, my_p, opp_p)
    role = sit["role"]
    horizon = sit["horizon"]
    bf = Counter(_card(state, x["card_id"])["faction"] for x in (bot["in_play"] + bot["locations"]))
    hf = Counter(_card(state, x["card_id"])["faction"] for x in bot["hand"])

    dmg_w = 1.95 if (role == "race" or horizon <= 4.2) else 1.05
    inf_w = 1.55 if (role == "develop" and horizon >= 4.5) else (0.85 if horizon >= 3.5 else 0.20)
    heal_w = 2.05 if role == "defend" else 0.65

    def keep_val(inst: dict[str, Any]) -> float:
        c = _card(state, inst["card_id"])
        if c.get("is_curse") or c.get("unplayable"):
            return -100.0
        e = c.get("effect", {})
        v = (
            c["cost"] * 1.15
            + e.get("madness", 0) * dmg_w
            + e.get("influence", 0) * inf_w
            + e.get("heal", 0) * heal_w
            + e.get("draw", 0) * (4.4 if my_p["deck_draw_quality"] >= 2.2 else 3.2)
            + e.get("loot", 0) * 1.75
            + e.get("trash", 0) * (2.2 if my_p["starters"] >= 2 else 0.9)
            + e.get("opp_discard", 0) * 2.0
            + e.get("destroy_loc", 0) * (3.2 if human["locations"] else 0.6)
            + (3.2 if c["type"] == "location" else 0.0)
            + (2.4 if (c.get("guardian") and role == "defend") else 0.0)
        )
        ch = c.get("choices") or []
        if ch:
            v += max(
                x.get("madness", 0) * dmg_w
                + x.get("influence", 0) * inf_w
                + x.get("heal", 0) * heal_w
                + x.get("loot", 0) * 1.5
                for x in ch
            )
        req = c.get("combo_req", "faction")
        if _has_any_effect(c.get("combo")):
            if req == "faction" and c["faction"] != "starter" and (bf[c["faction"]] + hf[c["faction"]] >= 2):
                v += 2.8
            elif req == "location" and (
                len(bot["locations"]) > 0 or any(_card(state, h["card_id"])["type"] == "location" for h in bot["hand"])
            ):
                v += 2.6
            elif req == "exiled" and state["turn_flags"].get("exiled"):
                v += 2.8
            elif req == "discarded":
                v += 2.4
        return v

    return min(bot["hand"], key=keep_val)


def _madness_resolve_discards(state: dict[str, Any], bot: dict[str, Any], human: dict[str, Any]) -> None:
    while state["status"] == "active" and bot.get("pending_self_discard", 0) > 0 and bot["hand"]:
        tgt = _madness_pick_discard_target(state, bot, human)
        discard_hand_card(state, bot["user_id"], tgt["uid"])


def _madness_unfired_exiled_gain(
    state: dict[str, Any],
    bot: dict[str, Any],
    human: dict[str, Any],
    my_p: dict[str, Any] | None = None,
    opp_p: dict[str, Any] | None = None,
    sit: dict[str, Any] | None = None,
) -> float:
    """Оценка ценности всех несработавших exiled-комбо на столе с учётом роли и горизонта партии."""
    if state["turn_flags"].get("exiled"):
        return 0.0
    if my_p is None:
        my_p = _madness_deck_profile(state, bot, is_self=True)
    if opp_p is None:
        opp_p = _madness_deck_profile(state, human, is_self=False)
    if sit is None:
        sit = _madness_situation(state, bot, human, my_p, opp_p)
    role = sit["role"]
    horizon = sit["horizon"]

    dmg_w = 2.05 if (role == "race" or horizon <= 3.5) else 1.25
    heal_w = 2.45 if sit["spike_danger"] else (1.85 if role == "defend" else 0.75)
    inf_w = 1.05 if (role == "develop" and horizon >= 4.5) else 0.35
    draw_w = 2.8 + min(2.4, my_p["deck_draw_quality"] * 0.45)

    gain = 0.0
    for inst in bot["in_play"] + bot["locations"]:
        if inst.get("combo_triggered"):
            continue
        c = _card(state, inst["card_id"])
        if c.get("combo_req") == "exiled" and _has_any_effect(c.get("combo")):
            cb = c["combo"]
            gain += (
                cb.get("draw", 0) * draw_w
                + cb.get("madness", 0) * dmg_w
                + cb.get("heal", 0) * heal_w
                + cb.get("influence", 0) * inf_w
                + cb.get("loot", 0) * 1.65
                + cb.get("trash", 0) * (2.3 if my_p["starters"] >= 2 else 1.1)
                + cb.get("opp_discard", 0) * (2.6 if human.get("pending_discard", 0) < MAX_OPP_DISCARD_PER_TURN else 0.0)
                + cb.get("destroy_loc", 0) * (4.2 if human["locations"] else 0.0)
                + cb.get("return_exiled", 0) * 3.4
            )
    return gain


def _madness_choose_market_exile(
    state: dict[str, Any],
    bot: dict[str, Any],
    human: dict[str, Any],
    my_p: dict[str, Any],
    opp_p: dict[str, Any],
    sit: dict[str, Any],
) -> str | None:
    """Умная очистка рынка без «кормления» соперника: сравнивает угрозу на рынке со средним качеством остатка колоды рынка."""
    exm = [m for m in state["market"] if _card(state, m["card_id"])["cost"] <= MAX_EXILE_MARKET_COST]
    if not exm:
        return None

    budget = int(state["pool"].get("influence", 0))
    top_plan = _madness_best_buy_plans(state, bot, human, budget, my_p, opp_p, top_k=1)
    top_net = top_plan[0][0] if top_plan else 0.0
    protected = set(top_plan[0][1]) if (top_plan and top_net > 0.5) else set()
    cands = [m for m in exm if m["uid"] not in protected]
    if not cands:
        # Не сносим единственную карту, которую сами хотим купить, если только это не ради жирного exiled-комбо
        if _madness_unfired_exiled_gain(state, bot, human, my_p, opp_p, sit) >= 4.0:
            cands = exm
        else:
            return None

    opp_next_inf = float(opp_p.get("next_inf", 4.0))

    def _opp_threat(c: dict[str, Any]) -> float:
        raw = _madness_card_score(c, state, human, bot, opp_p, my_p, include_hate=False)
        # Если по подсчёту открытого сброса соперник способен купить карту уже на следующем ходу — угроза выше
        afford_mult = 1.16 if opp_next_inf >= (c["cost"] - 0.9) else 0.78
        return raw * afford_mult

    # 1. Если на столе висит несработавшее exiled-комбо — выгодно изгнать самую опасную для врага карту ради триггера!
    unfired_ex = _madness_unfired_exiled_gain(state, bot, human, my_p, opp_p, sit)
    if unfired_ex >= 2.2:
        return max(cands, key=lambda m: _opp_threat(_card(state, m["card_id"])))["uid"]

    # Считаем честное матожидание угрозы случайной карты из оставшейся колоды рынка (без знания порядка!)
    m_deck = state.get("market_deck") or []
    if not m_deck:
        # Если колода рынка пуста, изгнание ускоряет окончание партии по исчерпанию колоды:
        # выгодно только если мы впереди по рассудку (или против явной угрозы)!
        if bot["sanity"] > human["sanity"] + 3:
            return max(cands, key=lambda m: _opp_threat(_card(state, m["card_id"])))["uid"]
        return None

    deck_counts = Counter(m_deck)
    deck_total = float(len(m_deck))
    avg_deck_opp = 0.0
    avg_deck_my_buy = 0.0
    slot_c = _madness_slot_cost(state, bot, human, my_p, opp_p)
    for cid, cnt in deck_counts.items():
        c = _card(state, cid)
        w = cnt / deck_total
        avg_deck_opp += _opp_threat(c) * w
        if budget >= c["cost"]:
            my_sc = _madness_card_score(c, state, bot, human, my_p, opp_p, include_hate=True)
            avg_deck_my_buy += max(0.0, my_sc - slot_c) * w

    # 2. Если у нас самих много Влияния (>=4), а на текущем рынке нет достойной покупки — прокручиваем рынок ДЛЯ СЕБЯ!
    if budget >= 4 and top_net < max(2.2, avg_deck_my_buy - 0.4):
        best_dig = max(
            cands,
            key=lambda m: (
                _opp_threat(_card(state, m["card_id"]))
                - 0.65 * _madness_card_score(_card(state, m["card_id"]), state, bot, human, my_p, opp_p, include_hate=False)
            ),
        )
        return best_dig["uid"]

    # 3. Контр-изгнание: сносим карту с рынка ТОЛЬКО если она реально опаснее для соперника, чем средняя карта в колоде рынка!
    #    Иначе оставляем «мёртвый»/слабый рынок сопернику и не кормим его бесплатным обновлением.
    best_threat_m = max(cands, key=lambda m: _opp_threat(_card(state, m["card_id"])))
    best_threat_val = _opp_threat(_card(state, best_threat_m["card_id"]))
    margin = 2.0 if opp_next_inf >= (_card(state, best_threat_m["card_id"])["cost"] - 0.8) else 3.6
    if best_threat_val >= avg_deck_opp + margin:
        return best_threat_m["uid"]
    return None


def _madness_sacrifice_net_value(
    state: dict[str, Any],
    bot: dict[str, Any],
    human: dict[str, Any],
    zone: str,
    inst: dict[str, Any],
    my_p: dict[str, Any],
    opp_p: dict[str, Any],
    sit: dict[str, Any],
    *,
    phase: str,
    base_buy_net: float = 0.0,
) -> float:
    """Горизонтная математика жертв с консервативным горизонтом потерь (без преждевременного сжигания 5-8⚡ бомб)."""
    c = _card(state, inst["card_id"])
    sac = c.get("sacrifice") or {}
    if not _has_any_effect(sac):
        return -1e9

    role = sit["role"]
    horizon = sit["horizon"]
    turn = state["turn"]
    cur_mad = int(state["pool"].get("madness", 0))
    m = _madness_card_raw_metrics(c)
    is_loc = zone == "locations"

    # Про-трюк: при return_exiled > 0 и trash == 0 жертва сущности вернёт её прямо на верх нашей колоды!
    free_return = (
        (not is_loc)
        and state["pool"]["return_exiled"] > 0
        and state["pool"]["trash"] == 0
        and c["cost"] >= 3
        and not state["exiled_this_turn"]
    )

    # Настоящий эндшпиль: кто-то из игроков реально в 1 ходу от гибели (<=14 HP после текущего урона)
    true_endgame = (human["sanity"] - cur_mad <= 14) or (bot["sanity"] <= 14)

    # --- 1. Будущая стоимость потери карты (Opportunity Cost с защитой от недооценки длины партии) ---
    if free_return:
        keep_cost = 0.0
    elif is_loc:
        rem_ticks = max(0.5, min(horizon, 2.8))
        guard_keep = 0.0
        if c.get("guardian"):
            guard_keep = (8.5 if sit["spike_danger"] else 6.2) if role == "defend" else 3.4
            if true_endgame and not sit["spike_danger"]:
                guard_keep *= 0.35
        keep_cost = (m["quality"] * 1.55 + float(inst.get("hp", c["defense"])) * 0.50) * rem_ticks + guard_keep
    else:
        # Послушник (staple_initiate) после разгона экономики выгодно сжимается для повышения плотности колоды!
        if c["id"] == STAPLE_CARD_ID and ((turn >= 5 and my_p["n"] >= 13) or turn >= 6):
            keep_cost = -0.35
        elif c["id"] == STAPLE_CARD_ID and turn >= 4 and (not state["turn_flags"].get("exiled")):
            keep_cost = 1.4
        else:
            # Консервативный горизонт (+1.6 хода на хил/блоки/дисперсию), чтобы не жечь 5-8⚡ карты при 25-35 HP!
            cons_horizon = horizon if true_endgame else (horizon + 1.6)
            exp_future = _madness_expected_buy_uses(my_p, cons_horizon)
            if not true_endgame and c["cost"] >= 4:
                exp_future = max(exp_future, 0.95)
            elif not true_endgame and c["cost"] >= 3:
                exp_future = max(exp_future, 0.72)

            # Суперлинейный вес ценности самой карты — 6-8⚡ бомбы стоят дорого, пока есть шанс их снова вытянуть!
            card_power = (c["cost"] ** 1.22) * 1.65 + m["quality"] * 0.95
            # Скидка за сжатие колоды, только если карта слабее среднего качества нашей колоды
            if m["quality"] < my_p["avg_quality"] * 0.85 and c["cost"] <= 2:
                card_power *= 0.55
            keep_cost = card_power * exp_future
            # В настоящем эндшпиле при большой оставшейся колоде карта из in_play физически не придёт снова,
            # НО при низком своём HP скидку на цену потери даём только ради выживания (heal/draw/opp_discard/destroy_loc),
            # а не ради нелетальных +2 урона с 6-8⚡ бомбы!
            helps_survival = (
                int(sac.get("heal", 0)) > 0
                or int(sac.get("draw", 0)) > 0
                or int(sac.get("opp_discard", 0)) > 0
                or (int(sac.get("destroy_loc", 0)) > 0 and bool(human["locations"]))
            )
            opp_near_dead = (human["sanity"] - cur_mad) <= 14
            if true_endgame and my_p["deck_rem"] >= 6:
                if opp_near_dead and (c["cost"] < 6 or helps_survival or (human["sanity"] - (cur_mad + int(sac.get("madness", 0))) <= 8)):
                    keep_cost *= 0.25
                elif bot["sanity"] <= 13 and helps_survival:
                    keep_cost *= 0.25

    # --- 2. Немедленная выгода жертвы прямо сейчас ---
    gain = 0.0

    # A. Запуск несработавших exiled-комбо на столе (для любой карты, а не 4 захардкоженных ID)
    if not state["turn_flags"].get("exiled"):
        gain += _madness_unfired_exiled_gain(state, bot, human, my_p, opp_p, sit)

    # B. Бонус бесплатного возврата 5+⚡ бомбы прямо на верх своей колоды
    if free_return and c["cost"] >= 5:
        gain += 2.5

    # C. Разгон Влияния (только до покупок)
    ai = int(sac.get("influence", 0))
    if ai > 0 and phase == "pre_buy":
        new_plans = _madness_best_buy_plans(state, bot, human, state["pool"]["influence"] + ai, my_p, opp_p, top_k=1)
        new_net = new_plans[0][0] if new_plans else 0.0
        inf_delta = max(0.0, new_net - base_buy_net)
        inf_scale = 1.05 if horizon >= 4.2 else (0.78 if horizon >= 2.8 else 0.35)
        gain += inf_delta * inf_scale

    # D. Очистка (trash) — например, Фанатик чистит стартовый мусор или помогает украсть карту с рынка
    tr = int(sac.get("trash", 0))
    if tr > 0:
        has_own_starter = any(
            x["card_id"] in ("starter_follower", "starter_whisper") for x in (bot["discard"] + bot["hand"])
        )
        if state["pool"]["return_exiled"] > 0 and any(
            3 <= _card(state, mk["card_id"])["cost"] <= MAX_EXILE_MARKET_COST for mk in state["market"]
        ):
            gain += tr * 7.0
        elif has_own_starter and my_p["starters"] >= 2 and horizon >= 3.5:
            gain += tr * (5.2 if horizon >= 4.8 else 3.4)
        elif has_own_starter and horizon >= 4.5:
            gain += tr * 2.8

    # E. Добор (draw)
    dr = int(sac.get("draw", 0))
    if dr > 0 and (len(bot["deck"]) + len(bot["discard"]) > 0):
        draw_u = 2.6 + min(2.6, my_p["deck_draw_quality"] * 0.55)
        if true_endgame or sit["spike_danger"]:
            draw_u *= 1.38
        elif role == "race" and horizon <= 3.6:
            draw_u *= 1.15
        gain += dr * draw_u

    # F. Прямой отхил (heal)
    hl = int(sac.get("heal", 0))
    if hl > 0:
        heal_u = 3.2 if sit["spike_danger"] else (2.1 if role == "defend" else 0.65)
        gain += hl * heal_u

    # G. Мгновенное разрушение локации (destroy_loc)
    dl = int(sac.get("destroy_loc", 0))
    if dl > 0 and human["locations"]:
        guards = [l for l in human["locations"] if _card(state, l["card_id"]).get("guardian")]
        if guards and state["pool"]["destroy_loc"] == 0:
            top_g = max(guards, key=lambda l: (l["hp"], _location_threat(state, l)))
            if len(guards) == 1 and cur_mad < top_g["hp"] and (cur_mad + int(sac.get("madness", 0))) >= 8:
                gain += top_g["hp"] * 1.45 + _location_threat(state, top_g) + 4.8
            elif len(guards) == 1 and cur_mad >= top_g["hp"] and true_endgame:
                gain += top_g["hp"] * 1.9 + 2.5
        elif state["pool"]["destroy_loc"] == 0:
            best_ng = max(human["locations"], key=lambda l: _location_threat(state, l))
            th = _location_threat(state, best_ng)
            if th >= 5.2 and (true_endgame or c["cost"] <= 5):
                gain += th * 1.15 + best_ng["hp"] * 0.40

    # H. Сброс карты сопернику (opp_discard)
    od = int(sac.get("opp_discard", 0))
    if od > 0 and human.get("pending_discard", 0) < MAX_OPP_DISCARD_PER_TURN:
        od_u = 5.2 if (true_endgame or sit["spike_danger"]) else (3.4 if horizon <= 4.2 else 2.2)
        gain += od * od_u

    # I. Урон (madness)
    dm = int(sac.get("madness", 0))
    if dm > 0:
        rem_guards = [l for l in human["locations"] if _card(state, l["card_id"]).get("guardian")]
        avail_dl = state["pool"]["destroy_loc"] + dl
        if avail_dl > 0 and rem_guards:
            rem_guards = sorted(rem_guards, key=lambda l: l["hp"], reverse=True)[avail_dl:]
        if rem_guards:
            min_g = min(l["hp"] for l in rem_guards)
            if cur_mad < min_g <= cur_mad + dm:
                gain += dm * 1.95 + 5.8
            elif cur_mad >= sum(l["hp"] for l in rem_guards):
                dmg_u = 2.65 if true_endgame else (1.75 if role == "race" else 1.05)
                gain += dm * dmg_u
            else:
                gain += dm * 0.10
        else:
            dmg_u = 2.75 if true_endgame else (1.80 if (role == "race" and horizon <= 3.6) else 1.05)
            gain += dm * dmg_u
            rem_opp_hp = human["sanity"] - (cur_mad + dm)
            if 0 < rem_opp_hp <= max(6.0, my_p["dps"] * 0.90) and (human["sanity"] - cur_mad) > max(6.0, my_p["dps"] * 0.90):
                gain += 2.2

    return gain - keep_cost


def _madness_check_exact_lethal(
    state: dict[str, Any],
    bot: dict[str, Any],
    human: dict[str, Any],
) -> list[tuple[Any, ...]] | None:
    """Ищет гарантированный летал через цепочки destroy_loc + жертвы + запуск exiled-комбо."""
    if state["status"] != "active":
        return None
    sim = _fast_clone_state(state)
    s_bot = sim["players"][sim["active_idx"]]
    s_opp = sim["players"][1 - sim["active_idx"]]
    uid = s_bot["user_id"]
    _madness_resolve_discards(sim, s_bot, s_opp)
    actions: list[tuple[Any, ...]] = []

    guards = sorted(
        [l for l in s_opp["locations"] if _card(sim, l["card_id"]).get("guardian")],
        key=lambda l: l["hp"],
        reverse=True,
    )
    for g in list(guards):
        if sim["pool"]["destroy_loc"] > 0:
            destroy_opponent_location(sim, uid, g["uid"])
            actions.append(("destroy", g["uid"]))
            guards.remove(g)
        else:
            sac_dl = next(
                (
                    (z, x)
                    for z in ("in_play", "locations")
                    for x in s_bot[z]
                    if _card(sim, x["card_id"]).get("sacrifice", {}).get("destroy_loc", 0) > 0
                ),
                None,
            )
            if sac_dl:
                z, x = sac_dl
                sacrifice_card(sim, uid, z, x["uid"])
                _madness_resolve_discards(sim, s_bot, s_opp)
                actions.append(("sac", z, x["uid"]))
                if sim["pool"]["destroy_loc"] > 0 and any(y["uid"] == g["uid"] for y in s_opp["locations"]):
                    destroy_opponent_location(sim, uid, g["uid"])
                    actions.append(("destroy", g["uid"]))
                    guards.remove(g)

    req_dmg = sum(l["hp"] for l in s_opp["locations"] if _card(sim, l["card_id"]).get("guardian")) + s_opp["sanity"]
    if sim["pool"]["madness"] < req_dmg:
        sac_cands = []
        for z in ("in_play", "locations"):
            for x in s_bot[z]:
                c = _card(sim, x["card_id"])
                sac = c.get("sacrifice", {})
                if _has_any_effect(sac):
                    dm = sac.get("madness", 0)
                    if dm > 0 or (
                        not sim["turn_flags"].get("exiled") and _madness_unfired_exiled_gain(sim, s_bot, s_opp) > 0
                    ):
                        sac_cands.append((c["cost"], -dm, z, x["uid"]))
        sac_cands.sort()
        for _, _, z, xuid in sac_cands:
            if sim["pool"]["madness"] >= req_dmg:
                break
            if any(y["uid"] == xuid for y in s_bot[z]):
                sacrifice_card(sim, uid, z, xuid)
                _madness_resolve_discards(sim, s_bot, s_opp)
                actions.append(("sac", z, xuid))
                req_dmg = (
                    sum(l["hp"] for l in s_opp["locations"] if _card(sim, l["card_id"]).get("guardian"))
                    + s_opp["sanity"]
                )

    return actions if sim["pool"]["madness"] >= req_dmg else None


def _madness_honest_determinize(state: dict[str, Any], bot_id: int, rng: random.Random) -> dict[str, Any]:
    """100% честная детерминизация: перемешивает (рука + колода) соперника вместе, колоду бота и рынок."""
    sim = _fast_clone_state(state)
    rng.shuffle(sim["market_deck"])
    for p in sim["players"]:
        if p["user_id"] == bot_id:
            rng.shuffle(p["deck"])
        else:
            h_len = len(p["hand"])
            combined = p["hand"] + p["deck"]
            rng.shuffle(combined)
            p["hand"] = combined[:h_len]
            p["deck"] = combined[h_len:]
    return sim


def _madness_fast_rollout_turn(state: dict[str, Any]) -> None:
    """Быстрая честная тактическая политика внутри Monte Carlo репетиций (без логирования и лишних аллокаций)."""
    if state["status"] != "active":
        return
    bot = state["players"][state["active_idx"]]
    human = state["players"][1 - state["active_idx"]]
    uid = bot["user_id"]
    turn = state["turn"]
    my_san = bot["sanity"]
    opp_san = human["sanity"]
    under_aggro = (my_san <= 28) or (my_san + 8 <= opp_san)
    late = (turn >= 7) or (opp_san <= 22) or (my_san <= 22)

    def _fast_discard() -> None:
        while state["status"] == "active" and bot.get("pending_self_discard", 0) > 0 and bot["hand"]:
            worst = min(
                bot["hand"],
                key=lambda inst: (
                    _card(state, inst["card_id"])["cost"] * 1.6
                    + _card(state, inst["card_id"]).get("effect", {}).get("draw", 0) * 3.5
                    + _card(state, inst["card_id"]).get("effect", {}).get("madness", 0) * (1.5 if late else 0.7)
                    + _card(state, inst["card_id"]).get("effect", {}).get("influence", 0) * (1.2 if not late else 0.2)
                    + (2.8 if _card(state, inst["card_id"])["type"] == "location" else 0.0)
                ),
            )
            discard_hand_card(state, uid, worst["uid"])

    # 1. Розыгрыш руки (локации -> очистка -> обычные -> выборы «ИЛИ»)
    for _ in range(28):
        if state["status"] != "active":
            return
        _fast_discard()
        if not bot["hand"]:
            break
        best_inst = min(
            bot["hand"],
            key=lambda x: (
                0 if _card(state, x["card_id"])["type"] == "location"
                else (1 if _card(state, x["card_id"]).get("effect", {}).get("trash", 0) > 0
                      else (3 if _card(state, x["card_id"]).get("choices") else 2))
            ),
        )
        c = _card(state, best_inst["card_id"])
        choices = c.get("choices") or []
        cidx = None
        if choices:
            cur_inf = state["pool"]["influence"]
            cur_mad = state["pool"]["madness"]
            has_g = _has_guardian(state, human)
            min_g = min((l["hp"] for l in human["locations"] if _card(state, l["card_id"]).get("guardian")), default=0)

            def _ch_v(opt: dict[str, int]) -> float:
                dm = opt.get("madness", 0)
                ai = opt.get("influence", 0)
                hl = opt.get("heal", 0)
                if dm > 0 and not has_g and cur_mad + dm >= opp_san:
                    return 100.0
                v = 0.0
                if ai > 0:
                    unlock = any(cur_inf < _card(state, m["card_id"])["cost"] <= cur_inf + ai for m in state["market"])
                    v += ai * ((1.85 if unlock else 0.85) if (turn <= 6 and not under_aggro) else (0.95 if unlock else 0.25))
                if dm > 0:
                    if has_g and cur_mad < min_g <= cur_mad + dm:
                        v += 6.5
                    v += dm * (1.10 if (turn <= 4 and not under_aggro) else (1.75 if turn <= 6 else 2.25))
                if hl > 0:
                    v += hl * (2.2 if under_aggro else 0.85)
                v += opt.get("draw", 0) * 3.8 + opt.get("loot", 0) * 1.6
                return v

            cidx = max(range(len(choices)), key=lambda i: _ch_v(choices[i]))

        play_card(state, uid, best_inst["uid"], choice_idx=cidx)
        _fast_discard()
        while state["status"] == "active" and int(state["pool"].get("draw", 0)) > 0 and _can_draw_from_deck(bot):
            use_draw(state, uid)
        while state["status"] == "active" and int(state["pool"].get("loot", 0)) > 0 and _can_draw_from_deck(bot) and bot["hand"]:
            if any(_card(state, x["card_id"])["cost"] <= 2 for x in bot["hand"]):
                use_loot(state, uid)
                _fast_discard()
            else:
                break

    # 2. Быстрая очистка (кража с рынка при return_exiled -> стартовый мусор)
    while state["status"] == "active" and state["pool"]["trash"] > 0:
        tz: str | None = None
        tu: str | None = None
        if state["pool"]["return_exiled"] > 0:
            exm = [m for m in state["market"] if 3 <= _card(state, m["card_id"])["cost"] <= MAX_EXILE_MARKET_COST]
            if exm:
                best_st = max(exm, key=lambda m: _card(state, m["card_id"])["cost"])
                tz, tu = "market", best_st["uid"]
        if not tu:
            thin_seq = ("starter_follower", "starter_whisper") if (turn >= 5 or under_aggro) else ("starter_whisper", "starter_follower")
            for cid_t in thin_seq:
                found = next((x for x in bot["discard"] if x["card_id"] == cid_t), None)
                if found:
                    tz, tu = "discard", found["uid"]
                    break
        if not tu:
            break
        trash_card(state, uid, tz, tu)
        _fast_discard()

    # 3. Возврат лучшей изгнанной карты
    while state["status"] == "active" and state["pool"]["return_exiled"] > 0 and state["exiled_this_turn"]:
        ex_cands = [x for x in state["exiled_this_turn"] if x["card_id"] != STAPLE_CARD_ID and _card(state, x["card_id"])["cost"] >= 2]
        if ex_cands:
            best_ex = max(ex_cands, key=lambda x: _card(state, x["card_id"])["cost"])
            return_exiled_card(state, uid, best_ex["uid"])
        else:
            break

    # 4. Покупки (быстрый плотностный скоринг с учётом фракций, локаций, чистки, хила и добора)
    fac_cnt = _bot_faction_counts(state, bot)
    slot_c = 4.2 if turn <= 4 else (6.5 if turn <= 7 else 9.5)
    for _ in range(4):
        if state["status"] != "active" or state["pool"]["influence"] <= 0:
            break
        aff = [m for m in state["market"] if _card(state, m["card_id"])["cost"] <= state["pool"]["influence"]]
        if not aff:
            if state["pool"]["influence"] >= _card(state, STAPLE_CARD_ID)["cost"] and turn <= 4 and not under_aggro:
                buy_staple_card(state, uid)
            break

        def _fast_buy_sc(m: dict[str, Any]) -> float:
            c = _card(state, m["card_id"])
            e = c.get("effect", {})
            cb = c.get("combo", {})
            return (
                (c["cost"] ** 1.24) * 1.95
                + e.get("draw", 0) * 3.8 + cb.get("draw", 0) * 1.8
                + e.get("loot", 0) * 1.4
                + e.get("trash", 0) * (2.4 if turn <= 7 else 0.8)
                + e.get("heal", 0) * (1.4 if under_aggro else 0.55)
                + e.get("madness", 0) * (0.95 if (late or under_aggro) else 0.35)
                + e.get("influence", 0) * (0.75 if turn <= 4 else -0.3)
                + (2.8 if c["type"] == "location" else 0.0)
                + (4.5 if (c.get("guardian") and under_aggro) else (1.8 if c.get("guardian") else 0.0))
                + min(fac_cnt.get(c["faction"], 0), 5) * 0.85
            )

        best_m = max(aff, key=_fast_buy_sc)
        if _fast_buy_sc(best_m) < slot_c and turn >= 6:
            break
        buy_market_card(state, uid, best_m["uid"])
        f_b = _card(state, best_m["card_id"])["faction"]
        if f_b != "starter":
            fac_cnt[f_b] = fac_cnt.get(f_b, 0) + 1

    # 5. Жертва Послушника в миде/лейте + добивающие жертвы на урон
    if state["status"] == "active":
        if turn >= 6:
            for x in list(bot["in_play"]):
                if x["card_id"] == STAPLE_CARD_ID and any(y["uid"] == x["uid"] for y in bot["in_play"]):
                    sacrifice_card(state, uid, "in_play", x["uid"])
                    _fast_discard()
        if state["status"] == "active" and not _has_guardian(state, human):
            sac_d = [
                (z, x, _card(state, x["card_id"]).get("sacrifice", {}).get("madness", 0))
                for z in ("in_play", "locations")
                for x in bot[z]
                if _card(state, x["card_id"]).get("sacrifice", {}).get("madness", 0) > 0
            ]
            if state["pool"]["madness"] < human["sanity"] <= state["pool"]["madness"] + sum(d for _, _, d in sac_d):
                sac_d.sort(key=lambda t: _card(state, t[1]["card_id"])["cost"])
                for z, x, _ in sac_d:
                    if state["status"] != "active" or state["pool"]["madness"] >= human["sanity"]:
                        break
                    if any(y["uid"] == x["uid"] for y in bot[z]):
                        sacrifice_card(state, uid, z, x["uid"])
                        _fast_discard()

    # 6. Мгновенный снос локации + атака
    while state["status"] == "active" and state["pool"]["destroy_loc"] > 0 and human["locations"]:
        tgt = max(human["locations"], key=lambda l: (1 if _card(state, l["card_id"]).get("guardian") else 0, _location_threat(state, l)))
        destroy_opponent_location(state, uid, tgt["uid"])

    while state["status"] == "active" and state["pool"]["madness"] > 0:
        guards = [l for l in human["locations"] if _card(state, l["card_id"]).get("guardian")]
        if guards:
            kg = [l for l in guards if l["hp"] <= state["pool"]["madness"]]
            if kg:
                tgt = max(kg, key=lambda l: l["hp"] if state["pool"]["madness"] >= sum(g["hp"] for g in guards) else _location_threat(state, l) / max(1, l["hp"]))
                attack_location(state, uid, tgt["uid"])
                continue
            break
        if state["pool"]["madness"] >= human["sanity"]:
            attack_player(state, uid)
            break
        kng = [l for l in human["locations"] if l["hp"] <= state["pool"]["madness"]]
        if kng and human["sanity"] > 10:
            best_ng = max(kng, key=lambda l: _location_threat(state, l) / max(1, l["hp"]))
            if _location_threat(state, best_ng) >= 4.2 or human["sanity"] > 18:
                attack_location(state, uid, best_ng["uid"])
                continue
        attack_player(state, uid)
        break

    if state["status"] == "active":
        _finish_turn_cycle(state)


def _madness_eval_terminal(state: dict[str, Any], me_id: int, *, include_deck: bool = True) -> float:
    """Листовая оценка позиции после роллаута: победа/поражение + рассудок + стол + реальная сила/чистота колод."""
    if state["status"] == "finished":
        speed_bonus = max(0.0, 40.0 - float(state.get("turn", 1)))
        return (1000.0 + speed_bonus) if state["winner_id"] == me_id else -(1000.0 + speed_bonus)
    me = next(p for p in state["players"] if p["user_id"] == me_id)
    opp = next(p for p in state["players"] if p["user_id"] != me_id)

    san_diff = (me["sanity"] - opp["sanity"]) * 3.4
    if me["sanity"] <= 14:
        san_diff -= (15 - me["sanity"]) * 2.8
    if opp["sanity"] <= 14:
        san_diff += (15 - opp["sanity"]) * 2.8

    my_loc = sum(_location_threat(state, l) + l["hp"] * 0.42 for l in me["locations"])
    opp_loc = sum(_location_threat(state, l) + l["hp"] * 0.42 for l in opp["locations"])
    board_score = (my_loc - opp_loc) * 2.9

    if not include_deck:
        return san_diff + board_score

    my_p = _madness_deck_profile(state, me, is_self=True)
    opp_p = _madness_deck_profile(state, opp, is_self=False)
    sit = _madness_situation(state, me, opp, my_p, opp_p)
    horizon_w = min(2.4, max(0.35, sit["horizon"] * 0.42))

    my_fac_syn = sum(max(0, v - 1) for v in my_p["fac"].values()) * 0.75
    opp_fac_syn = sum(max(0, v - 1) for v in opp_p["fac"].values()) * 0.75

    def _deck_val(p: dict[str, Any], fac_syn: float) -> float:
        return (
            p["scaling_power"] * 5.2
            + p["dps"] * 1.45
            + p["hps"] * 1.15
            + p["ips"] * (0.65 if sit["horizon"] >= 4.0 else 0.15)
            - p["starters"] * 1.35
            + fac_syn
        )

    deck_diff = (_deck_val(my_p, my_fac_syn) - _deck_val(opp_p, opp_fac_syn)) * horizon_w
    return san_diff + board_score + deck_diff


def _madness_pick_combat_plan_rollout(
    base_state: dict[str, Any],
    bot_id: int,
    combat_plans: list[list[str]],
    *,
    n_rollouts: int = 8,
    plies: int = 4,
) -> list[str]:
    """Детерминированный боевой планировщик (C1): приоритет зачистки опасных локаций с защитой от упущенного темпа при HP<=10."""
    if len(combat_plans) <= 1:
        return combat_plans[0]
    opp = base_state["players"][1 - base_state["active_idx"]]
    if opp["sanity"] <= 10:
        return []
    best_p: list[str] = []
    for p in combat_plans:
        if len(p) > len(best_p):
            ok = all(
                (
                    _location_threat(base_state, next(l for l in opp["locations"] if l["uid"] == lu)) >= 4.2
                    or opp["sanity"] > 16
                )
                for lu in p
                if any(l["uid"] == lu for l in opp["locations"])
            )
            if ok:
                best_p = p
    return best_p


def _run_madness_bot_turn(state: dict[str, Any]) -> None:
    """Уровень сложности «Безумие»: кросс-комбо, цикл колоды, перебор выборов «ИЛИ», knapsack-покупки и честные роллауты."""
    bot = state["players"][state["active_idx"]]
    human = state["players"][1 - state["active_idx"]]
    uid = bot["user_id"]
    turn = state["turn"]
    returned_top = [0]  # Стоимость карты, которую бот только что положил на верх колоды через return_exiled

    def _has_zero_sac_lethal() -> bool:
        if state["status"] != "active":
            return False
        guards = sorted(
            [l for l in human["locations"] if _card(state, l["card_id"]).get("guardian")],
            key=lambda l: l["hp"],
            reverse=True,
        )
        dl = int(state["pool"].get("destroy_loc", 0))
        rem_guards = guards[dl:] if dl > 0 else guards
        req = sum(l["hp"] for l in rem_guards) + human["sanity"]
        return int(state["pool"].get("madness", 0)) >= req

    def _execute_madness_lethal(lethal_plan: list[tuple[Any, ...]]) -> None:
        for step in lethal_plan:
            if state["status"] != "active":
                break
            if step[0] == "destroy" and state["pool"]["destroy_loc"] > 0 and any(l["uid"] == step[1] for l in human["locations"]):
                destroy_opponent_location(state, uid, step[1])
            elif step[0] == "sac" and any(x["uid"] == step[2] for x in bot[step[1]]):
                sacrifice_card(state, uid, step[1], step[2])
                _madness_resolve_discards(state, bot, human)
        while state["pool"]["madness"] > 0 and state["status"] == "active":
            guards = [l for l in human["locations"] if _card(state, l["card_id"]).get("guardian")]
            if guards:
                kg = [l for l in guards if l["hp"] <= state["pool"]["madness"]]
                if kg:
                    attack_location(state, uid, max(kg, key=lambda l: l["hp"])["uid"])
                    continue
                break
            attack_player(state, uid)
            break
        if state["status"] == "active":
            _finish_turn_cycle(state)

    def _has_pure_draw_triggering_reshuffle(hand_cards: list[dict[str, Any]]) -> bool:
        """Проверяет, вызовут ли доступные заряды добора/прокрутки (в пуле и в руке без Влияния) перетасовку колоды."""
        pool_draws = int(state["pool"].get("draw", 0)) + int(state["pool"].get("loot", 0))
        hand_draws = sum(
            _card(state, x["card_id"]).get("effect", {}).get("draw", 0)
            + _card(state, x["card_id"]).get("effect", {}).get("loot", 0)
            for x in hand_cards
            if _card(state, x["card_id"]).get("effect", {}).get("influence", 0) == 0
        )
        total_draws = pool_draws + hand_draws
        return total_draws > 0 and total_draws > len(bot["deck"])

    def _should_hold_draws_for_choices() -> bool:
        """Придерживаем трату добора/прокрутки до выборов «ИЛИ», если перетасовка колоды близко, а выборы откроют покупку 4+⚡."""
        non_ch = [x for x in bot["hand"] if not _card(state, x["card_id"]).get("choices") and not _card(state, x["card_id"]).get("unplayable")]
        if not _has_pure_draw_triggering_reshuffle(non_ch):
            return False
        ch_inf_cards = [
            x
            for x in bot["hand"]
            if any(opt.get("influence", 0) > 0 for opt in (_card(state, x["card_id"]).get("choices") or []))
        ]
        if not ch_inf_cards:
            return False
        max_ch_inf = sum(
            max((opt.get("influence", 0) for opt in (_card(state, x["card_id"]).get("choices") or [])), default=0)
            for x in ch_inf_cards
        )
        non_ch_inf = sum(_card(state, x["card_id"]).get("effect", {}).get("influence", 0) for x in non_ch)
        pot_inf = state["pool"]["influence"] + non_ch_inf + max_ch_inf
        return any(4 <= _card(state, m["card_id"])["cost"] <= pot_inf for m in state["market"])

    def _unfired_discarded_combo_value() -> float:
        """Есть ли на столе или в руке несработавшее комбо с условием discarded."""
        if state["turn_flags"].get("discarded"):
            return 0.0
        val = 0.0
        for inst in bot["in_play"] + bot["locations"] + bot["hand"]:
            if inst.get("combo_triggered"):
                continue
            c = _card(state, inst["card_id"])
            if c.get("combo_req") == "discarded" and _has_any_effect(c.get("combo")):
                cb = c["combo"]
                val += (
                    cb.get("madness", 0) * 1.6
                    + cb.get("influence", 0) * 1.1
                    + cb.get("heal", 0) * 1.1
                    + cb.get("trash", 0) * 2.4
                    + cb.get("loot", 0) * 1.3
                    + cb.get("draw", 0) * 3.2
                )
        return val

    def _is_desperate_lethal_dig() -> bool:
        """Не хватает 1-4 урона до летала и в руке есть нелетальная/слабая карта — стоит крутить колоду ради добивания."""
        if not bot["hand"] or not _can_draw_from_deck(bot):
            return False
        req_dmg = sum(l["hp"] for l in human["locations"] if _card(state, l["card_id"]).get("guardian")) + human["sanity"]
        hand_max_dmg = sum(
            _card(state, x["card_id"]).get("effect", {}).get("madness", 0)
            + max((opt.get("madness", 0) for opt in (_card(state, x["card_id"]).get("choices") or [])), default=0)
            for x in bot["hand"]
        )
        deficit = req_dmg - (state["pool"]["madness"] + hand_max_dmg)
        if not (0 < deficit <= 4):
            return False
        return any(
            (
                _card(state, x["card_id"]).get("effect", {}).get("madness", 0)
                + max((opt.get("madness", 0) for opt in (_card(state, x["card_id"]).get("choices") or [])), default=0)
            )
            <= 2
            for x in bot["hand"]
        )

    def _madness_should_use_loot(my_p: dict[str, Any] | None = None) -> bool:
        """Тратим pool["loot"] только при наличии слабой карты в руке, несработавшего discarded-комбо (не на пустой руке!) или копки летала."""
        if int(state["pool"].get("loot", 0)) <= 0 or not _can_draw_from_deck(bot):
            return False
        if not bot["hand"]:
            # На пустой руке прокрутка гарантированно сбросит вытянутую карту — допускаем только ради точного летала или спасения при <=16 HP
            if not state["turn_flags"].get("discarded"):
                cb_mad = 0
                cb_heal = 0
                for inst in bot["in_play"] + bot["locations"]:
                    if inst.get("combo_triggered"):
                        continue
                    c = _card(state, inst["card_id"])
                    if c.get("combo_req") == "discarded" and _has_any_effect(c.get("combo")):
                        cb_mad += int(c["combo"].get("madness", 0))
                        cb_heal += int(c["combo"].get("heal", 0))
                if cb_mad > 0:
                    guards = [l for l in human["locations"] if _card(state, l["card_id"]).get("guardian")]
                    req = sum(l["hp"] for l in guards) + human["sanity"]
                    if state["pool"]["madness"] < req <= state["pool"]["madness"] + cb_mad:
                        return True
                if cb_heal >= 2 and bot["sanity"] <= 16:
                    return True
            return False
        if _unfired_discarded_combo_value() >= 1.5:
            return True
        if _is_desperate_lethal_dig():
            return True
        worst = _madness_pick_discard_target(state, bot, human)
        wc = _card(state, worst["card_id"])
        if returned_top[0] >= 2 and (wc["id"] in ("starter_follower", "starter_whisper", STAPLE_CARD_ID) or wc["cost"] < returned_top[0]):
            return True
        if wc.get("is_curse") or wc.get("unplayable") or wc["id"] in ("starter_follower", "starter_whisper"):
            return True
        if my_p is None:
            my_p = _madness_deck_profile(state, bot, is_self=True)
        if wc["id"] == STAPLE_CARD_ID and (state["turn"] >= 5 or my_p["deck_draw_quality"] >= 2.55):
            return True
        if (
            wc["cost"] <= 2
            and wc["type"] != "location"
            and wc.get("effect", {}).get("draw", 0) == 0
            and wc.get("effect", {}).get("trash", 0) == 0
        ):
            wc_qual = _madness_card_raw_metrics(wc)["quality"]
            if wc_qual + 0.35 < my_p["deck_draw_quality"]:
                return True
        return False

    def _hand_weak_to_hold(non_choice_list: list[dict[str, Any]]) -> tuple[set[str], set[str]]:
        """Расширение X1: придерживает стартовые карты под trash И слабые карты под доступный/будущий loot."""
        fac_all = Counter(
            _card(state, x["card_id"])["faction"]
            for x in (bot["in_play"] + bot["locations"] + bot["hand"])
        )

        # --- Часть 1: стартовые под очистку (trash) ---
        avail_trash = int(state["pool"].get("trash", 0)) + sum(
            _card(state, x["card_id"]).get("effect", {}).get("trash", 0)
            for x in non_choice_list
        )
        # --- Часть 2: доступная/ожидаемая прокрутка (loot) ---
        avail_loot = int(state["pool"].get("loot", 0)) + sum(
            _card(state, x["card_id"]).get("effect", {}).get("loot", 0)
            for x in non_choice_list
        )
        for x in bot["hand"] + bot["in_play"] + bot["locations"]:
            if x.get("combo_triggered"):
                continue
            c = _card(state, x["card_id"])
            req = c.get("combo_req", "faction")
            cb = c.get("combo", {})
            req_ok = (
                (req == "faction" and c["faction"] != "starter" and fac_all[c["faction"]] >= 2)
                or (req == "location" and (len(bot["locations"]) > 0 or any(_card(state, h["card_id"])["type"] == "location" for h in bot["hand"])))
                or (req == "exiled" and (state["turn_flags"].get("exiled") or avail_trash > 0))
                or (req == "discarded" and (state["turn_flags"].get("discarded") or avail_loot > 0))
            )
            if req_ok:
                avail_trash += cb.get("trash", 0)
                avail_loot += cb.get("loot", 0)

        z_cnt = sum(1 for x in (bot["hand"] + bot["in_play"]) if x["card_id"] == "cult_zealot")
        if z_cnt > 0 and state["turn"] <= 7:
            avail_trash += z_cnt

        held_trash: set[str] = set()
        held_loot: set[str] = set()

        my_p = None
        sit = None
        cur_total_inf = state["pool"]["influence"] + sum(
            _card(state, x["card_id"]).get("effect", {}).get("influence", 0) for x in bot["hand"]
        )
        cur_total_mad = state["pool"]["madness"] + sum(
            _card(state, x["card_id"]).get("effect", {}).get("madness", 0) for x in bot["hand"]
        )
        guards = [l for l in human["locations"] if _card(state, l["card_id"]).get("guardian")]
        min_g = min((l["hp"] for l in guards), default=0)

        if avail_trash > 0:
            avail_ret = int(state["pool"].get("return_exiled", 0)) + sum(
                _card(state, x["card_id"]).get("effect", {}).get("return_exiled", 0)
                for x in non_choice_list
            )
            eff_trash = avail_trash - avail_ret
            disc_starters = sum(
                1 for x in bot["discard"] if x["card_id"] in ("starter_follower", "starter_whisper")
            )
            need_from_hand = eff_trash - disc_starters
            if need_from_hand > 0:
                my_p = _madness_deck_profile(state, bot, is_self=True)
                opp_p = _madness_deck_profile(state, human, is_self=False)
                sit = _madness_situation(state, bot, human, my_p, opp_p)
                if sit["horizon"] >= 2.2:
                    order = (
                        ("starter_whisper", "starter_follower")
                        if (sit["role"] == "develop" and sit["horizon"] >= 4.8)
                        else ("starter_follower", "starter_whisper")
                    )
                    has_choice_inf = any(
                        any(opt.get("influence", 0) > 0 for opt in (_card(state, h["card_id"]).get("choices") or []))
                        for h in bot["hand"]
                        if _card(state, h["card_id"]).get("choices")
                    )
                    cands = [x for cid_t in order for x in non_choice_list if x["card_id"] == cid_t]
                    for x in cands:
                        if len(held_trash) >= need_from_hand:
                            break
                        if x["card_id"] == "starter_follower":
                            exact_bomb = any(
                                6 <= _card(state, m["card_id"])["cost"] == cur_total_inf for m in state["market"]
                            )
                            exact_mid = (
                                not has_choice_inf
                                and my_p["starters"] <= 4
                                and any(4 <= _card(state, m["card_id"])["cost"] == cur_total_inf for m in state["market"])
                            )
                            if exact_bomb or exact_mid:
                                continue
                            cur_total_inf -= 1
                        elif x["card_id"] == "starter_whisper":
                            if (not guards and cur_total_mad == human["sanity"]) or (guards and cur_total_mad == min_g):
                                continue
                            cur_total_mad -= 1
                        held_trash.add(x["uid"])

        if avail_loot > 0 and _can_draw_from_deck(bot):
            if my_p is None:
                my_p = _madness_deck_profile(state, bot, is_self=True)
            weak_cands: list[tuple[int, float, dict[str, Any]]] = []
            for x in non_choice_list:
                if x["uid"] in held_trash:
                    continue
                c = _card(state, x["card_id"])
                e = c.get("effect", {})
                if c["type"] == "location" or e.get("draw", 0) > 0 or e.get("loot", 0) > 0 or e.get("trash", 0) > 0:
                    continue
                if c["id"] in ("starter_follower", "starter_whisper"):
                    weak_cands.append((0, float(c["cost"]), x))
                elif c["id"] == STAPLE_CARD_ID and (state["turn"] >= 5 or my_p["deck_draw_quality"] >= 2.55):
                    weak_cands.append((1, 2.0, x))
                elif c["cost"] <= 2 and _madness_card_raw_metrics(c)["quality"] + 0.35 < my_p["deck_draw_quality"]:
                    weak_cands.append((2, _madness_card_raw_metrics(c)["quality"], x))
            weak_cands.sort(key=lambda t: (t[0], t[1]))
            need_loot_hold = avail_loot
            for _, _, x in weak_cands[:need_loot_hold]:
                held_loot.add(x["uid"])

        return held_trash, held_loot

    def play_non_choice_and_utils(*, hold_draws: bool = False) -> None:
        for _ in range(28):
            if state["status"] != "active":
                break
            prog = False
            _madness_resolve_discards(state, bot, human)
            if _has_zero_sac_lethal():
                break

            # A. Про-трюк «покупка до перетасовки»: если на руках уже нет несыгранного Влияния, а добор/прокрутка перетасуют колоду — покупаем 4+⚡ ДО добора!
            if not hold_draws and state["pool"]["influence"] >= 4:
                has_unplayed_inf = any(
                    _card(state, x["card_id"]).get("effect", {}).get("influence", 0) > 0
                    or any(opt.get("influence", 0) > 0 for opt in (_card(state, x["card_id"]).get("choices") or []))
                    for x in bot["hand"]
                )
                if not has_unplayed_inf and _has_pure_draw_triggering_reshuffle(bot["hand"]):
                    my_p = _madness_deck_profile(state, bot)
                    opp_p = _madness_deck_profile(state, human, is_self=False)
                    plans = _madness_best_buy_plans(state, bot, human, state["pool"]["influence"], my_p, opp_p, top_k=1)
                    if plans and plans[0][0] >= 4.2 and plans[0][1]:
                        m_uid = plans[0][1][0]
                        cand_m = next((m for m in state["market"] if m["uid"] == m_uid), None)
                        if cand_m and _card(state, cand_m["card_id"])["cost"] >= 4:
                            buy_market_card(state, uid, m_uid)
                            prog = True
                            continue

            # B1. Комбо «кража с рынка → возврат → добор»: сначала крадём лучшую карту <=6⚡ и кладём на верх колоды!
            if state["pool"]["trash"] > 0 and state["pool"]["return_exiled"] > 0:
                exm = [m for m in state["market"] if _card(state, m["card_id"])["cost"] <= MAX_EXILE_MARKET_COST]
                if exm:
                    my_p = _madness_deck_profile(state, bot)
                    opp_p = _madness_deck_profile(state, human, is_self=False)
                    best_st = max(
                        exm,
                        key=lambda m: _madness_card_score(_card(state, m["card_id"]), state, bot, human, my_p, opp_p),
                    )
                    if _card(state, best_st["card_id"])["cost"] >= 3:
                        trash_card(state, uid, "market", best_st["uid"])
                        _madness_resolve_discards(state, bot, human)
                        if state["status"] == "active" and state["pool"]["return_exiled"] > 0 and state["exiled_this_turn"]:
                            ex_cands = [x for x in state["exiled_this_turn"] if x["card_id"] != STAPLE_CARD_ID and _card(state, x["card_id"])["cost"] >= 2]
                            if ex_cands:
                                best_ex = max(
                                    ex_cands,
                                    key=lambda x: _madness_card_score(_card(state, x["card_id"]), state, bot, human, my_p, opp_p),
                                )
                                return_exiled_card(state, uid, best_ex["uid"])
                                returned_top[0] = _card(state, best_ex["card_id"])["cost"]
                        prog = True
                        continue

            # B2. Комбо «возврат изгнанной → добор/прокрутка»: сначала возвращаем лучшую изгнанную карту на верх колоды, чтобы тут же забрать её в руку!
            if (
                state["pool"]["return_exiled"] > 0
                and state["exiled_this_turn"]
                and (
                    int(state["pool"].get("draw", 0)) > 0
                    or (int(state["pool"].get("loot", 0)) > 0 and bool(bot["hand"]))
                )
            ):
                ex_cands = [x for x in state["exiled_this_turn"] if x["card_id"] != STAPLE_CARD_ID and _card(state, x["card_id"])["cost"] >= 2]
                if ex_cands:
                    my_p = _madness_deck_profile(state, bot)
                    opp_p = _madness_deck_profile(state, human, is_self=False)
                    best_ex = max(
                        ex_cands,
                        key=lambda x: _madness_card_score(_card(state, x["card_id"]), state, bot, human, my_p, opp_p),
                    )
                    ex_cost = _card(state, best_ex["card_id"])["cost"]
                    return_exiled_card(state, uid, best_ex["uid"])
                    returned_top[0] = ex_cost
                    prog = True
                    continue

            non_ch_hand = [x for x in bot["hand"] if not _card(state, x["card_id"]).get("choices")]
            has_hand_return = any(
                _card(state, x["card_id"]).get("effect", {}).get("return_exiled", 0) > 0
                for x in non_ch_hand
            )
            if not has_hand_return and non_ch_hand:
                # Также придерживаем добор, если на столе/в руке есть несработавшее combo.return_exiled (например, Профессор),
                # которое прямо сейчас активируется невыборной картой с руки!
                board_f = Counter(_card(state, y["card_id"])["faction"] for y in (bot["in_play"] + bot["locations"]))
                hand_f = Counter(_card(state, y["card_id"])["faction"] for y in non_ch_hand)
                hand_has_trash = any(_card(state, y["card_id"]).get("effect", {}).get("trash", 0) > 0 for y in non_ch_hand)
                for y in bot["in_play"] + bot["locations"] + non_ch_hand:
                    if y.get("combo_triggered"):
                        continue
                    cy = _card(state, y["card_id"])
                    if cy.get("combo", {}).get("return_exiled", 0) > 0:
                        req_y = cy.get("combo_req", "faction")
                        if req_y == "faction" and cy["faction"] != "starter" and (board_f[cy["faction"]] + hand_f[cy["faction"]] >= 2):
                            has_hand_return = True
                            break
                        if req_y == "exiled" and (state["turn_flags"].get("exiled") or state["pool"]["trash"] > 0 or hand_has_trash):
                            has_hand_return = True
                            break

            # B3. Всегда тратим pool["draw"] ДО pool["loot"] (если не придерживаем добор до выборов «ИЛИ»/покупки)
            if not hold_draws and int(state["pool"].get("draw", 0)) > 0 and _can_draw_from_deck(bot):
                # Если в руке есть несыгранный return_exiled — сначала сыграем его до добора
                if not has_hand_return:
                    use_draw(state, uid)
                    returned_top[0] = 0
                    prog = True
                    continue

            # C. Динамический розыгрыш карт без выбора «ИЛИ» с придерживанием слабых карт под trash и loot
            non_choice = [x for x in bot["hand"] if not _card(state, x["card_id"]).get("choices") and not _card(state, x["card_id"]).get("unplayable")]
            held_trash, held_loot = _hand_weak_to_hold(non_choice)
            held_all = held_trash | held_loot
            playable_now = [x for x in non_choice if x["uid"] not in held_all]

            # Координация loot + trash: если есть pool["trash"] > 0, в сбросе НЕТ стартовых, а в руке есть стартовые И доступен pool["loot"] —
            # сначала крутим стартовую в сброс (получая новую карту!), а затем сжигаем её из сброса через trash!
            disc_has_starter = any(
                x["card_id"] in ("starter_follower", "starter_whisper") for x in bot["discard"]
            )
            hand_has_starter = any(
                x["card_id"] in ("starter_follower", "starter_whisper") for x in bot["hand"]
            )
            if (
                not hold_draws
                and not has_hand_return
                and int(state["pool"].get("draw", 0)) == 0
                and int(state["pool"].get("loot", 0)) > 0
                and state["pool"]["trash"] > 0
                and not disc_has_starter
                and hand_has_starter
                and _can_draw_from_deck(bot)
            ):
                use_loot(state, uid)
                returned_top[0] = 0
                _madness_resolve_discards(state, bot, human)
                prog = True
                continue

            if playable_now:
                def prio(item: dict[str, Any]) -> int:
                    c = _card(state, item["card_id"])
                    e = c.get("effect", {})
                    if c["type"] == "location":
                        return 0
                    if e.get("trash", 0) > 0 or e.get("return_exiled", 0) > 0:
                        return 1
                    if e.get("draw", 0) > 0 or e.get("loot", 0) > 0:
                        return 1
                    return 2

                inst = min(playable_now, key=prio)
                play_card(state, uid, inst["uid"])
                _madness_resolve_discards(state, bot, human)
                prog = True
                continue

            # C2. Выполняем pool["loot"] пока слабые карты ещё придержаны в руке (и только если это выгодно!)
            if (
                not hold_draws
                and not has_hand_return
                and int(state["pool"].get("draw", 0)) == 0
                and int(state["pool"].get("loot", 0)) > 0
                and _madness_should_use_loot()
            ):
                use_loot(state, uid)
                returned_top[0] = 0
                _madness_resolve_discards(state, bot, human)
                prog = True
                continue

            # D. Умная очистка (стартовый мусор в сбросе -> в руке -> Послушник из сброса -> анти-кормление рынка)
            # Если hold_draws=True и в пуле ждёт прокрутка при пустом сбросе — не сжигаем стартовую с руки раньше времени:
            # после разблокировки прокрутки мы сначала прокрутим её в сброс (добрав карту!), а потом сожжём оттуда.
            defer_hand_trash_for_loot = (
                hold_draws
                and int(state["pool"].get("loot", 0)) > 0
                and _can_draw_from_deck(bot)
                and not disc_has_starter
                and hand_has_starter
            )
            if state["pool"]["trash"] > 0 and not defer_hand_trash_for_loot:
                my_p = _madness_deck_profile(state, bot)
                opp_p = _madness_deck_profile(state, human, is_self=False)
                sit = _madness_situation(state, bot, human, my_p, opp_p)
                tz: str | None = None
                tu: str | None = None
                for z in ("hand", "discard"):
                    found_curse = next((x for x in bot[z] if _card(state, x["card_id"]).get("is_curse")), None)
                    if found_curse:
                        tz, tu = z, found_curse["uid"]
                        break
                thin_seq = () if tu else (
                    ("starter_whisper", "starter_follower")
                    if (sit["role"] == "develop" and sit["horizon"] >= 4.8)
                    else ("starter_follower", "starter_whisper")
                )
                for cid_t in thin_seq:
                    for z in ("discard", "hand"):
                        found = next((x for x in bot[z] if x["card_id"] == cid_t), None)
                        if found:
                            tz, tu = z, found["uid"]
                            break
                    if tu:
                        break
                if not tu and (my_p["starters"] <= 2 and (my_p["avg_quality"] >= 2.2 or sit["horizon"] <= 4.5)):
                    found = next((x for x in bot["discard"] if x["card_id"] == STAPLE_CARD_ID), None)
                    if found:
                        tz, tu = "discard", found["uid"]
                if not tu:
                    m_ex_uid = _madness_choose_market_exile(state, bot, human, my_p, opp_p, sit)
                    if m_ex_uid:
                        tz, tu = "market", m_ex_uid
                if tu and tz:
                    trash_card(state, uid, tz, tu)
                    _madness_resolve_discards(state, bot, human)
                    prog = True
                    continue

            # X1: Если Фанатик культа уже на столе и мы придерживали стартовую в руке под его жертву — сжигаем Фанатика сейчас
            if held_trash and state["pool"]["trash"] == 0 and state["turn"] <= 7:
                zealot = next((x for x in bot["in_play"] if x["card_id"] == "cult_zealot"), None)
                if zealot:
                    sacrifice_card(state, uid, "in_play", zealot["uid"])
                    _madness_resolve_discards(state, bot, human)
                    prog = True
                    continue

            # E. Возврат лучшей изгнанной карты на верх колоды
            if state["pool"]["return_exiled"] > 0 and state["exiled_this_turn"]:
                ex_cands = [x for x in state["exiled_this_turn"] if x["card_id"] != STAPLE_CARD_ID and _card(state, x["card_id"])["cost"] >= 2]
                if ex_cands:
                    my_p = _madness_deck_profile(state, bot)
                    opp_p = _madness_deck_profile(state, human, is_self=False)
                    best_ex = max(
                        ex_cands,
                        key=lambda x: _madness_card_score(_card(state, x["card_id"]), state, bot, human, my_p, opp_p),
                    )
                    ex_cost = _card(state, best_ex["card_id"])["cost"]
                    return_exiled_card(state, uid, best_ex["uid"])
                    returned_top[0] = ex_cost
                    prog = True
                    continue

            # F. Освобождаем придержанные карты, если заряды trash/loot уже потрачены (или loot осознанно пропущен)
            if held_all:
                # Если прокрутка/очистка ещё отложены из-за hold_draws — НЕ сливаем придержанные слабые карты раньше времени!
                if hold_draws and int(state["pool"].get("loot", 0)) > 0 and _can_draw_from_deck(bot):
                    break
                # Если в руке есть выбор «ИЛИ» с combo.trash или с loot (например, Глубоководный / Детектив) — даём выборам сработать до слива придержанных
                if any(
                    _card(state, x["card_id"]).get("combo", {}).get("trash", 0) > 0
                    or any(opt.get("loot", 0) > 0 for opt in (_card(state, x["card_id"]).get("choices") or []))
                    for x in bot["hand"]
                    if _card(state, x["card_id"]).get("choices")
                ):
                    break
                rem_h = [x for x in bot["hand"] if x["uid"] in held_all]
                if rem_h:
                    play_card(state, uid, rem_h[0]["uid"])
                    _madness_resolve_discards(state, bot, human)
                    prog = True
                    continue

            if not prog:
                break

    def resolve_choice_cards_exact(*, has_held_draws: bool = False) -> None:
        """Точный перебор комбинаций карт с выбором «ИЛИ» (до 4 карт = 16 веток) с учётом роли, горизонта и всех эффектов пула."""
        for _ in range(4):
            if state["status"] != "active":
                break
            _madness_resolve_discards(state, bot, human)
            if _has_zero_sac_lethal():
                break
            ch_cards = [x for x in bot["hand"] if _card(state, x["card_id"]).get("choices")]
            if not ch_cards:
                break
            batch = ch_cards[:4]
            option_lists = [range(len(_card(state, x["card_id"])["choices"])) for x in batch]
            best_combo = None
            best_score = -1e9

            base_opp_disc = int(human.get("pending_discard", 0))
            base_destroy = int(state["pool"].get("destroy_loc", 0))
            base_return = int(state["pool"].get("return_exiled", 0))
            base_trash = int(state["pool"].get("trash", 0))
            base_draw = int(state["pool"].get("draw", 0))
            base_loot = int(state["pool"].get("loot", 0))
            has_weak_for_loot = any(
                x["card_id"] in ("starter_follower", "starter_whisper", STAPLE_CARD_ID)
                or _card(state, x["card_id"])["cost"] <= 2
                for x in bot["hand"]
                if x not in batch
            )

            for combo in itertools.product(*option_lists):
                sim = _fast_clone_state(state)
                s_bot = sim["players"][sim["active_idx"]]
                s_opp = sim["players"][1 - sim["active_idx"]]
                ok = True
                for inst_orig, cidx in zip(batch, combo):
                    if sim["status"] != "active":
                        break
                    if not any(y["uid"] == inst_orig["uid"] for y in s_bot["hand"]):
                        ok = False
                        break
                    play_card(sim, uid, inst_orig["uid"], choice_idx=cidx)
                    _madness_resolve_discards(sim, s_bot, s_opp)
                if not ok:
                    continue

                lp_sim = _madness_check_exact_lethal(sim, s_bot, s_opp)
                if lp_sim is not None:
                    sac_cnt = sum(1 for step in lp_sim if step[0] == "sac")
                    # Предпочитаем чистый летал без лишних жертв (0 жертв > 1 жертва), а при равенстве — больший прямой урон
                    sc = 10000.0 - sac_cnt * 200.0 + sim["pool"]["madness"] * 2.0
                else:
                    my_p = _madness_deck_profile(sim, s_bot)
                    opp_p = _madness_deck_profile(sim, s_opp, is_self=False)
                    sit = _madness_situation(sim, s_bot, s_opp, my_p, opp_p)
                    role = sit["role"]
                    horizon = sit["horizon"]

                    # 1. Ценность покупок с полученного Влияния (+ X2: учёт выгодной pre_buy-жертвы на Влияние)
                    buy_plans = _madness_best_buy_plans(sim, s_bot, s_opp, sim["pool"]["influence"], my_p, opp_p, top_k=1)
                    buy_net = max(0.0, buy_plans[0][0]) if buy_plans else 0.0
                    if s_bot["sanity"] > 18 and horizon > 2.6:
                        for z in ("in_play", "locations"):
                            for x in s_bot[z]:
                                ai = _card(sim, x["card_id"]).get("sacrifice", {}).get("influence", 0)
                                if ai > 0:
                                    sac_net = _madness_sacrifice_net_value(
                                        sim, s_bot, s_opp, z, x, my_p, opp_p, sit, phase="pre_buy", base_buy_net=buy_net
                                    )
                                    if sac_net >= 1.15:
                                        bp2 = _madness_best_buy_plans(sim, s_bot, s_opp, sim["pool"]["influence"] + ai, my_p, opp_p, top_k=1)
                                        if bp2 and bp2[0][0] > buy_net:
                                            buy_net = max(buy_net, buy_net + sac_net * 0.85)
                    if role == "develop":
                        inf_w = 0.94 if horizon >= 4.8 else (0.64 if horizon >= 3.4 else 0.32)
                    elif role == "defend":
                        inf_w = 0.72 if horizon >= 4.0 else 0.30
                    else:  # race
                        inf_w = 0.65 if horizon >= 4.0 else 0.28
                    if has_held_draws and buy_net > 0:
                        inf_w *= 1.15

                    # 2. Ценность Урона (с учётом Стражей и destroy_loc)
                    if role == "race":
                        dmg_w = 2.30 if horizon <= 3.6 else 1.78
                    elif role == "defend":
                        dmg_w = 1.90 if horizon <= 3.6 else 1.45
                    else:
                        dmg_w = 1.05 if horizon >= 5.0 else 1.72
                    mad = sim["pool"]["madness"]
                    mad_val = mad * dmg_w
                    guards = [l for l in s_opp["locations"] if _card(sim, l["card_id"]).get("guardian")]
                    if guards:
                        mg = min(l["hp"] for l in guards)
                        if mad >= mg:
                            mad_val += 7.5
                        elif sim["pool"]["destroy_loc"] == 0:
                            mad_val *= 0.35

                    # 3. Ценность Отхила (критична при spike_danger и defend)
                    if sit["spike_danger"]:
                        heal_w = 2.65
                    elif role == "defend":
                        heal_w = 2.15
                    elif s_bot["sanity"] >= 55:
                        heal_w = 0.45
                    else:
                        heal_w = 0.95
                    san_gain = (s_bot["sanity"] - bot["sanity"]) * heal_w

                    # 4. Добор и Прокрутка в пуле (обнуляем, если колода пуста или рука после выборов пуста и нет discarded-комбо)
                    can_draw_sim = _can_draw_from_deck(s_bot)
                    draw_unit = (2.6 + min(2.4, my_p["deck_draw_quality"] * 0.45)) if can_draw_sim else 0.0
                    draw_gain = max(0, int(sim["pool"].get("draw", 0)) - base_draw)
                    loot_gain = max(0, int(sim["pool"].get("loot", 0)) - base_loot)
                    has_disc_cb = (not sim["turn_flags"].get("discarded")) and any(
                        (not y.get("combo_triggered")) and _card(sim, y["card_id"]).get("combo_req") == "discarded"
                        for y in (s_bot["in_play"] + s_bot["locations"])
                    )
                    has_sim_weak_for_loot = any(
                        x["card_id"] in ("starter_follower", "starter_whisper", STAPLE_CARD_ID)
                        or (
                            _card(sim, x["card_id"])["cost"] <= 2
                            and _card(sim, x["card_id"])["type"] != "location"
                            and _card(sim, x["card_id"]).get("effect", {}).get("draw", 0) == 0
                            and _card(sim, x["card_id"]).get("effect", {}).get("trash", 0) == 0
                        )
                        for x in s_bot["hand"]
                    )
                    has_sim_hand_or_draw = bool(s_bot["hand"]) or int(sim["pool"].get("draw", 0)) > 0
                    if not can_draw_sim or not has_sim_hand_or_draw:
                        loot_unit = 0.0
                    elif has_sim_weak_for_loot or has_disc_cb:
                        loot_unit = 1.95
                    else:
                        loot_unit = 0.65
                    extra_cards = draw_gain * draw_unit + loot_gain * loot_unit

                    # 5. Очистка (trash)
                    trash_gain = max(0, sim["pool"]["trash"] - base_trash)
                    trash_unit = 2.3 if my_p["starters"] >= 2 else (1.5 if sim["pool"]["return_exiled"] > 0 else 0.9)
                    trash_val = trash_gain * trash_unit

                    # 6. Сброс карты сопернику (opp_discard)
                    opp_disc_gain = max(0, int(s_opp.get("pending_discard", 0)) - base_opp_disc)
                    opp_disc_val = opp_disc_gain * (3.2 if (sit["spike_danger"] or role in ("race", "defend")) else 2.2)

                    # 7. Мгновенный снос локации (destroy_loc)
                    destroy_gain = max(0, int(sim["pool"].get("destroy_loc", 0)) - base_destroy)
                    destroy_val = 0.0
                    if destroy_gain > 0 and s_opp["locations"]:
                        best_threat = max(_location_threat(sim, l) + l["hp"] * 0.35 for l in s_opp["locations"])
                        destroy_val = destroy_gain * (best_threat + 2.5)

                    # 8. Возврат изгнанной карты (return_exiled)
                    ret_gain = max(0, int(sim["pool"].get("return_exiled", 0)) - base_return)
                    ret_val = 0.0
                    if ret_gain > 0:
                        if sim["exiled_this_turn"]:
                            ret_val = ret_gain * 3.8
                        elif sim["pool"]["trash"] > 0 and any(_card(sim, m["card_id"])["cost"] <= MAX_EXILE_MARKET_COST for m in sim["market"]):
                            ret_val = ret_gain * 4.8

                    sc = (
                        buy_net * inf_w
                        + mad_val
                        + san_gain
                        + extra_cards
                        + trash_val
                        + opp_disc_val
                        + destroy_val
                        + ret_val
                    )

                if sc > best_score:
                    best_score = sc
                    best_combo = combo

            if best_combo is None:
                break
            for inst_orig, cidx in zip(batch, best_combo):
                if state["status"] != "active":
                    break
                if any(y["uid"] == inst_orig["uid"] for y in bot["hand"]):
                    play_card(state, uid, inst_orig["uid"], choice_idx=cidx)
                    _madness_resolve_discards(state, bot, human)
            if _has_zero_sac_lethal():
                break
            play_non_choice_and_utils(hold_draws=has_held_draws)

    # 1. Динамический розыгрыш руки: при короткой колоде и выборе «ИЛИ» на Влияние
    #    сначала набираем Влияние (включая «ИЛИ»), покупаем карту ДО перетасовки, и только потом тратим добор/прокрутку!
    hold_draws = _should_hold_draws_for_choices()
    if hold_draws:
        play_non_choice_and_utils(hold_draws=True)
        resolve_choice_cards_exact(has_held_draws=True)
        play_non_choice_and_utils(hold_draws=False)
        resolve_choice_cards_exact(has_held_draws=False)
    else:
        play_non_choice_and_utils(hold_draws=False)
        resolve_choice_cards_exact(has_held_draws=False)

    # Доигрываем остатки руки и добора (если после выборов открылись новые карты)
    for _ in range(12):
        if state["status"] != "active" or _has_zero_sac_lethal():
            break
        if int(state["pool"].get("draw", 0)) > 0 and _can_draw_from_deck(bot):
            play_non_choice_and_utils(hold_draws=False)
            resolve_choice_cards_exact(has_held_draws=False)
            continue
        if not bot["hand"]:
            break
        non_ch = [x for x in bot["hand"] if not _card(state, x["card_id"]).get("choices") and not _card(state, x["card_id"]).get("unplayable")]
        if non_ch:
            play_card(state, uid, non_ch[0]["uid"])
            _madness_resolve_discards(state, bot, human)
            if int(state["pool"].get("draw", 0)) > 0 or int(state["pool"].get("loot", 0)) > 0 or state["pool"]["trash"] > 0:
                play_non_choice_and_utils(hold_draws=False)
        else:
            resolve_choice_cards_exact(has_held_draws=False)
            break

    def run_horizon_sacrifices(phase: str) -> bool:
        """Универсальный отбор жертв на основе горизонта партии, плотности колоды, спасения и exiled-комбо."""
        did_any = False
        for _ in range(8):
            if state["status"] != "active":
                break
            _madness_resolve_discards(state, bot, human)
            my_p = _madness_deck_profile(state, bot, is_self=True)
            opp_p = _madness_deck_profile(state, human, is_self=False)
            sit = _madness_situation(state, bot, human, my_p, opp_p)
            base_buy_net = 0.0
            if phase == "pre_buy":
                bp = _madness_best_buy_plans(state, bot, human, state["pool"]["influence"], my_p, opp_p, top_k=1)
                base_buy_net = max(0.0, bp[0][0]) if bp else 0.0

            best_cand: tuple[float, str, str] | None = None
            for z in ("in_play", "locations"):
                for x in bot[z]:
                    c = _card(state, x["card_id"])
                    sac = c.get("sacrifice") or {}
                    if not _has_any_effect(sac):
                        continue
                    # В предпокупочной фазе жжём только то, что влияет на покупки/добор/чистку/exiled-комбо (или в бесплатный возврат)
                    if phase == "pre_buy":
                        # M4: Не сжигаем карты ради Влияния в сброс при предсмертном HP / коротком горизонте (если нет перетасовки)
                        if sac.get("influence", 0) > 0 and sac.get("draw", 0) == 0 and sac.get("trash", 0) == 0:
                            if (bot["sanity"] <= 18 or sit["horizon"] <= 2.5) and not my_p["reshuffle_soon"]:
                                continue
                        useful_pre = (
                            sac.get("influence", 0) > 0
                            or sac.get("trash", 0) > 0
                            or sac.get("draw", 0) > 0
                            or (not state["turn_flags"].get("exiled") and _madness_unfired_exiled_gain(state, bot, human, my_p, opp_p, sit) >= 2.4)
                        )
                        if not useful_pre:
                            continue
                    net = _madness_sacrifice_net_value(
                        state, bot, human, z, x, my_p, opp_p, sit, phase=phase, base_buy_net=base_buy_net
                    )
                    # M4: Отчаянная жертва на добор при нехватке 1-4 урона до летала и риске гибели в следующем ходу
                    if phase == "post_buy" and sac.get("draw", 0) > 0 and _can_draw_from_deck(bot):
                        req_dmg = sum(l["hp"] for l in human["locations"] if _card(state, l["card_id"]).get("guardian")) + human["sanity"]
                        if 0 < req_dmg - state["pool"]["madness"] <= 4 and bot["sanity"] <= opp_p["next_dmg"] + 4:
                            net += 12.0
                    if best_cand is None or net > best_cand[0]:
                        best_cand = (net, z, x["uid"])

            threshold = 1.15 if phase == "pre_buy" else 0.65
            if best_cand is None or best_cand[0] < threshold:
                break

            _, best_z, best_uid = best_cand
            if not any(y["uid"] == best_uid for y in bot[best_z]):
                break
            sacrifice_card(state, uid, best_z, best_uid)
            _madness_resolve_discards(state, bot, human)
            did_any = True
            # Если жертва дала добор, прокрутку, очистку, возврат или комбо — сразу доигрываем пришедшее!
            if state["status"] == "active" and (
                bot["hand"]
                or int(state["pool"].get("draw", 0)) > 0
                or int(state["pool"].get("loot", 0)) > 0
                or state["pool"]["trash"] > 0
                or state["pool"]["return_exiled"] > 0
            ):
                play_non_choice_and_utils(hold_draws=False)
                resolve_choice_cards_exact(has_held_draws=False)
                while state["status"] == "active" and bot["hand"]:
                    non_ch2 = [y for y in bot["hand"] if not _card(state, y["card_id"]).get("choices") and not _card(state, y["card_id"]).get("unplayable")]
                    if non_ch2:
                        play_card(state, uid, non_ch2[0]["uid"])
                        _madness_resolve_discards(state, bot, human)
                    else:
                        resolve_choice_cards_exact(has_held_draws=False)
                        break
            # После каждой жертвы в post_buy проверяем, не открылся ли гарантированный летал!
            if phase == "post_buy" and state["status"] == "active":
                if _madness_check_exact_lethal(state, bot, human) is not None:
                    break

        # X3: Групповой пробой Стража 2-3 дешёвыми жертвами (cost<=2), если урон иначе сгорит
        if phase == "post_buy" and state["status"] == "active" and state["pool"]["destroy_loc"] == 0:
            guards = [l for l in human["locations"] if _card(state, l["card_id"]).get("guardian")]
            if guards:
                min_g = min(guards, key=lambda l: l["hp"])
                cur_m = state["pool"]["madness"]
                if cur_m < min_g["hp"]:
                    need = min_g["hp"] - cur_m
                    cheap_sacs = []
                    for x in bot["in_play"]:
                        c = _card(state, x["card_id"])
                        dm = c.get("sacrifice", {}).get("madness", 0)
                        if dm > 0 and c["cost"] <= 2:
                            cheap_sacs.append((c["cost"], -dm, x["uid"], dm))
                    cheap_sacs.sort()
                    if sum(t[3] for t in cheap_sacs) >= need and len(cheap_sacs) >= 2:
                        chosen: list[str] = []
                        acc = 0
                        for _, _, xuid, dm in cheap_sacs:
                            chosen.append(xuid)
                            acc += dm
                            if acc >= need:
                                break
                        if cur_m >= 2 and len(chosen) <= 3:
                            for xuid in chosen:
                                if state["status"] == "active" and any(y["uid"] == xuid for y in bot["in_play"]):
                                    sacrifice_card(state, uid, "in_play", xuid)
                                    _madness_resolve_discards(state, bot, human)
                                    did_any = True
        return did_any

    # 1.5. Проверка точного летала ДО покупок и предпокупочных жертв — не покупаем карты на уже летальном ходу!
    if state["status"] == "active":
        early_lethal = _madness_check_exact_lethal(state, bot, human)
        if early_lethal is not None:
            _execute_madness_lethal(early_lethal)
            return

    # 2. Предпокупочные жертвы (горизонтная оценка: влияние, чистка, добор, универсальный запуск exiled-комбо)
    if state["status"] == "active":
        run_horizon_sacrifices("pre_buy")

    # 3. Оптимальный knapsack-подбор покупок с рынка (с горизонтной защитой от захламления)
    if state["status"] == "active" and state["pool"]["influence"] > 0:
        _madness_resolve_discards(state, bot, human)
        my_p = _madness_deck_profile(state, bot)
        opp_p = _madness_deck_profile(state, human, is_self=False)
        plans = _madness_best_buy_plans(state, bot, human, state["pool"]["influence"], my_p, opp_p, top_k=1)
        if plans and plans[0][0] > 0.0:
            _, chosen_uids, buy_staple = plans[0]
            for m_uid in chosen_uids:
                if state["status"] == "active" and any(m["uid"] == m_uid for m in state["market"]):
                    buy_market_card(state, uid, m_uid)
            if buy_staple and state["status"] == "active" and state["pool"]["influence"] >= _card(state, STAPLE_CARD_ID)["cost"]:
                buy_staple_card(state, uid)
            if state["status"] == "active" and state["pool"]["influence"] >= 2:
                my_p = _madness_deck_profile(state, bot)
                opp_p = _madness_deck_profile(state, human, is_self=False)
                extra = _madness_best_buy_plans(state, bot, human, state["pool"]["influence"], my_p, opp_p, top_k=1)
                if extra and extra[0][0] > 0.8:
                    for m_uid in extra[0][1]:
                        if state["status"] == "active" and any(m["uid"] == m_uid for m in state["market"]):
                            buy_market_card(state, uid, m_uid)

    # 4. Проверка точного летала (с цепочками destroy_loc + жертвы + exiled-комбо)
    if state["status"] == "active":
        lethal_plan = _madness_check_exact_lethal(state, bot, human)
        if lethal_plan is not None:
            _execute_madness_lethal(lethal_plan)
            return

    # 5. Пост-покупочные жертвы (горизонтный эндшпиль: 3-8⚡ карты, сжатие Послушника, снос Стража, добор/сброс/отхил)
    if state["status"] == "active":
        run_horizon_sacrifices("post_buy")

    # 6. Отложенный оптимальный destroy_loc + честные Monte Carlo роллауты для боевой фазы
    if state["status"] == "active":
        _madness_resolve_discards(state, bot, human)
        while state["pool"]["destroy_loc"] > 0 and human["locations"] and state["status"] == "active":
            guards = [l for l in human["locations"] if _card(state, l["card_id"]).get("guardian")]
            if guards:
                tgt = max(guards, key=lambda l: (l["hp"], _location_threat(state, l)))
            else:
                tgt = max(human["locations"], key=lambda l: (_location_threat(state, l), l["hp"]))
            destroy_opponent_location(state, uid, tgt["uid"])

        while state["pool"]["madness"] > 0 and state["status"] == "active":
            guards = [l for l in human["locations"] if _card(state, l["card_id"]).get("guardian")]
            if not guards:
                break
            kg = [l for l in guards if l["hp"] <= state["pool"]["madness"]]
            if not kg:
                break
            total_g_hp = sum(l["hp"] for l in guards)
            tgt = (
                max(kg, key=lambda l: l["hp"])
                if state["pool"]["madness"] >= total_g_hp
                else max(kg, key=lambda l: _location_threat(state, l) / max(1, l["hp"]))
            )
            attack_location(state, uid, tgt["uid"])

        if state["status"] == "active" and state["pool"]["madness"] > 0 and not _has_guardian(state, human):
            if state["pool"]["madness"] >= human["sanity"]:
                attack_player(state, uid)
            else:
                kng = [l for l in human["locations"] if l["hp"] <= state["pool"]["madness"]]
                if kng:
                    kng_sorted = sorted(kng, key=lambda l: _location_threat(state, l) / max(1, l["hp"]), reverse=True)
                    combat_plans: list[list[str]] = [[], [kng_sorted[0]["uid"]]]
                    if len(kng_sorted) >= 2 and (kng_sorted[0]["hp"] + kng_sorted[1]["hp"]) <= state["pool"]["madness"]:
                        combat_plans.append([kng_sorted[0]["uid"], kng_sorted[1]["uid"]])
                    best_plan = _madness_pick_combat_plan_rollout(state, uid, combat_plans, n_rollouts=8, plies=4)
                    for lu in best_plan:
                        if state["status"] == "active" and any(l["uid"] == lu for l in human["locations"]):
                            attack_location(state, uid, lu)
                    if state["status"] == "active" and state["pool"]["madness"] > 0:
                        attack_player(state, uid)
                else:
                    attack_player(state, uid)

    if state["status"] == "active":
        _finish_turn_cycle(state)


def _run_bot_turn(state: dict[str, Any]) -> None:
    _ensure_state_compat(state)
    diff = state.get("bot_difficulty", "normal")
    if diff == "madness":
        _run_madness_bot_turn(state)
    elif diff == "hard":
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
        "unplayable": bool(card.get("unplayable", False)),
        "is_curse": bool(card.get("is_curse", False)),
        "is_seal": bool(card.get("is_seal", False)),
        "unbuyable": bool(card.get("unbuyable", False)),
        "custom_desc": str(card.get("custom_desc") or ""),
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
            "max_sanity": int(me.get("max_sanity", STARTING_SANITY)),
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
                "max_sanity": int(opp.get("max_sanity", STARTING_SANITY)),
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
