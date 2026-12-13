from __future__ import annotations

import random
from typing import Any

from cards_db import (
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


def _empty_pool() -> dict[str, int]:
    return {
        "influence": 0,
        "madness": 0,
        "trash": 0,
        "destroy_loc": 0,
        "retrieve": 0,
    }


def _ensure_compat(state: dict[str, Any]) -> None:
    """Гарантирует совместимость со старыми партиями из базы SQLite."""
    pool = state.setdefault("pool", _empty_pool())
    for k in ("influence", "madness", "trash", "destroy_loc", "retrieve"):
        pool.setdefault(k, 0)
    state.setdefault("exiled_this_turn", [])
    state.setdefault("exiled_happened_this_turn", False)
    state.setdefault("discarded_this_turn", False)
    for p in state.get("players", []):
        p.setdefault("pending_discard", 0)
        p.setdefault("pending_self_discard", 0)
        p.setdefault("exiled_count", 0)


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


def _reset_turn_state(state: dict[str, Any]) -> None:
    state["pool"] = _empty_pool()
    state["exiled_this_turn"] = []
    state["exiled_happened_this_turn"] = False
    state["discarded_this_turn"] = False


def _has_eff(eff: dict[str, int] | None) -> bool:
    return bool(eff and any(v > 0 for v in eff.values()))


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
        "exiled_this_turn": [],
        "exiled_happened_this_turn": False,
        "discarded_this_turn": False,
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
        _add_log(state, f"Партия против ИИ началась! {host['name']} ходит первым (3 карты).")
    else:
        _add_log(state, f"{host['name']} создал(а) комнату {code.upper()}. Ждём соперника...")

    return state


def join_game_state(state: dict[str, Any], guest_id: int, guest_name: str) -> dict[str, Any]:
    _ensure_compat(state)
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
    _add_log(state, f"{guest['name']} присоединился(ась)! Первым ходит {first['name']} (3 карты).")
    return state


def _get_active_and_opp(
    state: dict[str, Any], user_id: int, allow_during_discard: bool = False
) -> tuple[dict[str, Any], dict[str, Any]]:
    _ensure_compat(state)
    if state["status"] != "active":
        raise GameError("Партия сейчас не активна.")
    active = state["players"][state["active_idx"]]
    if active["user_id"] != user_id:
        raise GameError("Сейчас ход соперника.")
    if not active["hand"] and active["pending_self_discard"] > 0:
        active["pending_self_discard"] = 0
    if not allow_during_discard and active["pending_self_discard"] > 0:
        raise GameError(
            f"Сначала выберите карту из руки для сброса (осталось: {active['pending_self_discard']})."
        )
    opp = state["players"][1 - state["active_idx"]]
    return active, opp


def _apply_effect(
    state: dict[str, Any],
    player: dict[str, Any],
    opp: dict[str, Any],
    eff: dict[str, int],
    source_label: str,
    prefix: str = "",
) -> None:
    parts: list[str] = []
    if eff.get("influence", 0) > 0:
        state["pool"]["influence"] += eff["influence"]
        parts.append(f"+{eff['influence']} Влияние")
    if eff.get("madness", 0) > 0:
        state["pool"]["madness"] += eff["madness"]
        parts.append(f"+{eff['madness']} Урон")
    if eff.get("heal", 0) > 0:
        old_s = player["sanity"]
        player["sanity"] = min(MAX_SANITY, player["sanity"] + eff["heal"])
        gained = player["sanity"] - old_s
        if gained > 0:
            parts.append(f"+{gained} Рассудок")
    if eff.get("draw", 0) > 0:
        drawn = _draw_cards(player, eff["draw"])
        if drawn:
            parts.append(f"добор +{len(drawn)}")
    if eff.get("self_discard", 0) > 0:
        need = min(eff["self_discard"], len(player["hand"]))
        if need > 0:
            player["pending_self_discard"] += need
            parts.append(f"сброс {need}")
    if eff.get("trash", 0) > 0:
        state["pool"]["trash"] += eff["trash"]
        parts.append(f"отречение {eff['trash']}")
    if eff.get("opp_discard", 0) > 0:
        opp["pending_discard"] = min(2, opp["pending_discard"] + eff["opp_discard"])
        state["discarded_this_turn"] = True
        parts.append(f"сброс врагу ({eff['opp_discard']})")
    if eff.get("destroy_loc", 0) > 0:
        state["pool"]["destroy_loc"] += eff["destroy_loc"]
        parts.append("разрушить локацию")
    if eff.get("retrieve", 0) > 0:
        state["pool"]["retrieve"] += eff["retrieve"]
        parts.append("вернуть карту")

    if parts and prefix:
        _add_log(state, f"{prefix} «{source_label}»: {', '.join(parts)}.")


def _check_triggers(state: dict[str, Any], player: dict[str, Any], opp: dict[str, Any]) -> None:
    for _ in range(5):
        fired_any = False
        board_cards = player["in_play"] + player["locations"]
        f_counts: dict[str, int] = {}
        for inst in board_cards:
            f = get_card(inst["card_id"])["faction"]
            if f != "starter":
                f_counts[f] = f_counts.get(f, 0) + 1
        loc_count = len(player["locations"])

        for inst in board_cards:
            if inst.get("combo_triggered"):
                continue
            card = get_card(inst["card_id"])
            if not _has_eff(card.get("combo")):
                continue

            req = card.get("combo_req", "faction")
            met = False
            if req == "faction":
                met = card["faction"] != "starter" and f_counts.get(card["faction"], 0) >= 2
            elif req == "location":
                met = (loc_count >= 2) if card["type"] == "location" else (loc_count >= 1)
            elif req == "exiled":
                met = bool(state.get("exiled_happened_this_turn"))
            elif req == "discarded":
                met = bool(state.get("discarded_this_turn"))

            if met:
                inst["combo_triggered"] = True
                fired_any = True
                _apply_effect(state, player, opp, card["combo"], card["name"], prefix="Комбо")

        if not fired_any:
            break


def discard_from_hand(state: dict[str, Any], user_id: int, uid: str) -> dict[str, Any]:
    player, opp = _get_active_and_opp(state, user_id, allow_during_discard=True)
    if player["pending_self_discard"] <= 0:
        raise GameError("Сейчас не требуется сбрасывать карты.")

    idx = next((i for i, c in enumerate(player["hand"]) if c["uid"] == uid), None)
    if idx is None:
        raise GameError("Карта не найдена в вашей руке.")

    dropped = player["hand"].pop(idx)
    dropped["combo_triggered"] = False
    player["discard"].append(dropped)
    player["pending_self_discard"] = max(0, player["pending_self_discard"] - 1)
    if not player["hand"]:
        player["pending_self_discard"] = 0

    state["discarded_this_turn"] = True
    _add_log(state, f"{player['name']} сбрасывает «{get_card(dropped['card_id'])['name']}».")
    _check_triggers(state, player, opp)
    return state


def play_card(state: dict[str, Any], user_id: int, uid: str, choice: int | None = None) -> dict[str, Any]:
    player, opp = _get_active_and_opp(state, user_id)
    idx = next((i for i, c in enumerate(player["hand"]) if c["uid"] == uid), None)
    if idx is None:
        raise GameError("Эта карта не найдена в вашей руке.")

    inst = player["hand"][idx]
    card = get_card(inst["card_id"])
    choices = card.get("choices") or []

    chosen_eff: dict[str, int] | None = None
    if choices:
        if choice not in (0, 1):
            raise GameError("Выберите один из двух эффектов карты.")
        chosen_eff = choices[choice]

    player["hand"].pop(idx)
    inst["combo_triggered"] = False

    if card["type"] == "location":
        inst["hp"] = int(card["defense"])
        inst["max_hp"] = int(card["defense"])
        player["locations"].append(inst)
        _add_log(state, f"{player['name']} выставляет локацию «{card['name']}» ({card['defense']}).")
    else:
        player["in_play"].append(inst)

    if _has_eff(card.get("effect")):
        _apply_effect(state, player, opp, card["effect"], card["name"])
    if chosen_eff and _has_eff(chosen_eff):
        _apply_effect(state, player, opp, chosen_eff, card["name"], prefix="Выбор")

    _check_triggers(state, player, opp)
    return state


def play_all_cards(state: dict[str, Any], user_id: int) -> dict[str, Any]:
    """Разыгрывает только простые карты без выбора «ИЛИ» и без обязательного сброса."""
    player, _ = _get_active_and_opp(state, user_id)
    if not player["hand"]:
        raise GameError("В руке нет карт для розыгрыша.")

    played_any = False
    for _ in range(20):
        if player["pending_self_discard"] > 0:
            break
        nxt = next(
            (
                c
                for c in player["hand"]
                if not get_card(c["card_id"]).get("choices")
                and get_card(c["card_id"])["effect"].get("self_discard", 0) == 0
            ),
            None,
        )
        if not nxt:
            break
        play_card(state, user_id, nxt["uid"])
        played_any = True

    if not played_any:
        raise GameError("Оставшиеся карты в руке требуют вашего выбора.")
    return state


def sacrifice_card(state: dict[str, Any], user_id: int, uid: str) -> dict[str, Any]:
    player, opp = _get_active_and_opp(state, user_id)
    zone_name = None
    idx = None
    for z in ("in_play", "locations"):
        found = next((i for i, c in enumerate(player[z]) if c["uid"] == uid), None)
        if found is not None:
            zone_name = z
            idx = found
            break

    if zone_name is None or idx is None:
        raise GameError("Карта для жертвы не найдена на вашем столе.")

    inst = player[zone_name][idx]
    card = get_card(inst["card_id"])
    sac_eff = card.get("sacrifice") or {}
    if not _has_eff(sac_eff):
        raise GameError("У этой карты нет способности Жертвы.")

    removed = player[zone_name].pop(idx)
    removed["combo_triggered"] = False
    if card["type"] == "location":
        removed["hp"] = int(card["defense"])
        removed["max_hp"] = int(card["defense"])

    player["exiled_count"] += 1
    state["exiled_this_turn"].append(removed)
    state["exiled_happened_this_turn"] = True

    _apply_effect(state, player, opp, sac_eff, card["name"], prefix="Жертва")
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
    return state


def buy_staple_card(state: dict[str, Any], user_id: int) -> dict[str, Any]:
    player, _ = _get_active_and_opp(state, user_id)
    card = get_card(STAPLE_CARD_ID)
    if state["pool"]["influence"] < card["cost"]:
        raise GameError(f"Не хватает влияния: нужно {card['cost']}, есть {state['pool']['influence']}.")

    state["pool"]["influence"] -= card["cost"]
    player["discard"].append(_make_instance(state, STAPLE_CARD_ID))
    _add_log(state, f"{player['name']} нанимает «{card['name']}» за {card['cost']} Влияния.")
    return state


def trash_card(state: dict[str, Any], user_id: int, zone: str, uid: str) -> dict[str, Any]:
    player, opp = _get_active_and_opp(state, user_id)
    if state["pool"]["trash"] <= 0:
        raise GameError("Нет доступных зарядов отречения в этом ходу.")
    if zone not in ("hand", "discard", "market"):
        raise GameError("Отрекаться можно от карт из руки, сброса или рынка.")

    pile = state["market"] if zone == "market" else player[zone]
    idx = next((i for i, c in enumerate(pile) if c["uid"] == uid), None)
    if idx is None:
        raise GameError("Карта для отречения не найдена.")

    card = get_card(pile[idx]["card_id"])
    if card["cost"] > MAX_EXILE_COST:
        raise GameError(f"Отречься можно только от карты ценой {MAX_EXILE_COST} или меньше.")

    removed = pile.pop(idx)
    removed["combo_triggered"] = False
    state["pool"]["trash"] -= 1
    player["exiled_count"] += 1
    state["exiled_this_turn"].append(removed)
    state["exiled_happened_this_turn"] = True

    if zone == "market":
        _refill_market(state)
        zone_ru = "рынка"
    elif zone == "hand":
        zone_ru = "руки"
    else:
        zone_ru = "сброса"

    _add_log(state, f"{player['name']} отрекается от «{card['name']}» ({zone_ru}).")
    _check_triggers(state, player, opp)
    return state


def retrieve_exiled_card(state: dict[str, Any], user_id: int, uid: str) -> dict[str, Any]:
    player, _ = _get_active_and_opp(state, user_id)
    if state["pool"]["retrieve"] <= 0:
        raise GameError("Нет доступных зарядов возврата карты.")

    idx = next((i for i, c in enumerate(state["exiled_this_turn"]) if c["uid"] == uid), None)
    if idx is None:
        raise GameError("Эта карта не найдена среди изгнанных в текущем ходу.")

    restored = state["exiled_this_turn"].pop(idx)
    restored["combo_triggered"] = False
    card = get_card(restored["card_id"])
    if card["type"] == "location":
        restored["hp"] = int(card["defense"])
        restored["max_hp"] = int(card["defense"])

    # Конец списка deck — верх колоды (pop берет с конца)
    player["deck"].append(restored)
    state["pool"]["retrieve"] -= 1
    _add_log(state, f"{player['name']} возвращает «{card['name']}» на верх колоды.")
    return state


def destroy_location_effect(state: dict[str, Any], user_id: int, uid: str) -> dict[str, Any]:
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
    if state["pool"]["madness"] <= 0:
        raise GameError("Нет очков Урона для атаки.")
    if _has_guardian(opp):
        raise GameError("Путь перекрыт! Сначала разрушьте локацию со Стражем.")

    dmg = state["pool"]["madness"]
    state["pool"]["madness"] = 0
    opp["sanity"] = max(0, opp["sanity"] - dmg)
    _add_log(state, f"{player['name']} наносит {dmg} урона! Рассудок {opp['name']}: {opp['sanity']}.")

    if opp["sanity"] <= 0:
        state["status"] = "finished"
        state["winner_id"] = player["user_id"]
        _add_log(state, f"{player['name']} сводит соперника с ума и побеждает!")

    return state


def _check_market_depletion_winner(state: dict[str, Any]) -> bool:
    if state["market_deck"]:
        return False
    p0, p1 = state["players"][0], state["players"][1]
    if p0["sanity"] != p1["sanity"]:
        winner = p0 if p0["sanity"] > p1["sanity"] else p1
    else:
        c0 = len(p0["deck"]) + len(p0["hand"]) + len(p0["discard"]) + len(p0["locations"])
        c1 = len(p1["deck"]) + len(p1["hand"]) + len(p1["discard"]) + len(p1["locations"])
        winner = p0 if c0 >= c1 else p1
    state["status"] = "finished"
    state["winner_id"] = winner["user_id"]
    _add_log(
        state,
        f"Колода рынка иссякла! Побеждает {winner['name']} ({winner['sanity']} рассудка).",
    )
    return True


def _begin_next_turn(state: dict[str, Any]) -> None:
    player = state["players"][state["active_idx"]]
    opp = state["players"][1 - state["active_idx"]]

    _reset_turn_state(state)

    if player["pending_discard"] > 0 and player["hand"]:
        need = min(player["pending_discard"], len(player["hand"]))
        player["pending_self_discard"] += need
        _add_log(state, f"{player['name']} должен сбросить карт из руки: {need}.")
    player["pending_discard"] = 0

    for loc in player["locations"]:
        loc["combo_triggered"] = False
        card = get_card(loc["card_id"])
        if _has_eff(card.get("effect")):
            _apply_effect(state, player, opp, card["effect"], card["name"])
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

    if _check_market_depletion_winner(state):
        return

    state["active_idx"] = 1 - state["active_idx"]
    if state["active_idx"] == 0:
        state["turn"] += 1

    _begin_next_turn(state)


def end_turn(state: dict[str, Any], user_id: int) -> dict[str, Any]:
    _get_active_and_opp(state, user_id)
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


def _bot_resolve_discards(state: dict[str, Any], bot: dict[str, Any]) -> None:
    while bot["pending_self_discard"] > 0 and bot["hand"]:
        worst = min(bot["hand"], key=lambda c: get_card(c["card_id"])["cost"])
        discard_from_hand(state, bot["user_id"], worst["uid"])


def _run_bot_turn(state: dict[str, Any]) -> None:
    bot = state["players"][state["active_idx"]]
    human = state["players"][1 - state["active_idx"]]
    uid = bot["user_id"]

    # 1. Решаем стартовый сброс
    _bot_resolve_discards(state, bot)

    # 2. Разыгрываем всю руку (с умным выбором ИЛИ)
    safety = 0
    while bot["hand"] and safety < 25:
        safety += 1
        _bot_resolve_discards(state, bot)
        if not bot["hand"]:
            break
        inst = bot["hand"][0]
        card = get_card(inst["card_id"])
        choice = None
        if card.get("choices"):
            # Если мало HP у соперника или поздняя игра — берём урон (1), иначе влияние (0)
            if human["sanity"] <= 15 or state["turn"] >= 9:
                choice = 1
            else:
                choice = 0
        play_card(state, uid, inst["uid"], choice=choice)
        _bot_resolve_discards(state, bot)

    # 3. Мгновенное разрушение локаций соперника
    while state["pool"]["destroy_loc"] > 0 and human["locations"]:
        target = max(
            human["locations"],
            key=lambda l: (1 if get_card(l["card_id"]).get("guardian") else 0, l["max_hp"]),
        )
        destroy_location_effect(state, uid, target["uid"])

    # 4. Отречение: сначала чистим свой стартовый мусор, иначе сжигаем дорогую карту рынка (<=6)
    while state["pool"]["trash"] > 0:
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
                c
                for c in state["market"]
                if get_card(c["card_id"])["cost"] <= MAX_EXILE_COST
                and get_card(c["card_id"])["cost"] > state["pool"]["influence"]
            ]
            if exilable_market:
                best_m = max(exilable_market, key=lambda c: get_card(c["card_id"])["cost"])
                target_zone = "market"
                target_uid = best_m["uid"]
        if not target_uid or not target_zone:
            break
        trash_card(state, uid, target_zone, target_uid)

    # 5. Жертва Послушника/Фанатика в поздней игре ради добивания или чистки
    if state["turn"] >= 6:
        for inst in list(bot["in_play"]):
            c = get_card(inst["card_id"])
            if c["id"] == STAPLE_CARD_ID and _has_eff(c.get("sacrifice")):
                sacrifice_card(state, uid, inst["uid"])

    # 6. Возврат лучшей изгнанной карты (ценой >= 2) на верх колоды
    while state["pool"]["retrieve"] > 0 and state["exiled_this_turn"]:
        good = [c for c in state["exiled_this_turn"] if get_card(c["card_id"])["cost"] >= 2]
        if not good:
            break
        best = max(good, key=lambda c: get_card(c["card_id"])["cost"])
        retrieve_exiled_card(state, uid, best["uid"])

    # 7. Покупки на рынке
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
                loc_bonus = 1.25 if c["type"] == "location" else 0.0
                return c["cost"] * 2.0 + synergy + loc_bonus

            best = max(affordable, key=score)
            buy_market_card(state, uid, best["uid"])
        elif state["pool"]["influence"] >= get_card(STAPLE_CARD_ID)["cost"]:
            buy_staple_card(state, uid)
        else:
            break

    # 8. Атаки по локациям и игроку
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
    data = {
        "uid": inst["uid"],
        "card_id": card["id"],
        "name": card["name"],
        "faction": card["faction"],
        "faction_name": f_info["name"],
        "faction_color": f_info["color"],
        "type": card["type"],
        "cost": card["cost"],
        "guardian": card["guardian"],
        "defense": card["defense"],
        "effect": card["effect"],
        "choices": card.get("choices") or [],
        "combo_req": card.get("combo_req", "faction"),
        "combo": card["combo"],
        "sacrifice": card.get("sacrifice") or {},
        "has_sacrifice": _has_eff(card.get("sacrifice")),
        "combo_triggered": bool(inst.get("combo_triggered", False)),
    }
    if card["type"] == "location":
        data["hp"] = inst.get("hp", card["defense"])
        data["max_hp"] = inst.get("max_hp", card["defense"])
    return data


def get_public_state(state: dict[str, Any], viewer_id: int) -> dict[str, Any]:
    _ensure_compat(state)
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
        "status": state["status"],
        "turn": state["turn"],
        "is_my_turn": is_my_turn,
        "winner_id": state.get("winner_id"),
        "pool": state["pool"] if is_my_turn else _empty_pool(),
        "active_factions": active_factions,
        "exiled_happened": bool(state.get("exiled_happened_this_turn")) if is_my_turn else False,
        "discarded_happened": bool(state.get("discarded_this_turn")) if is_my_turn else False,
        "exiled_this_turn": [_serialize_card(c) for c in state.get("exiled_this_turn", [])] if is_my_turn else [],
        "market_deck_count": len(state["market_deck"]),
        "market": [_serialize_card(c) for c in state["market"]],
        "staple": {
            "card_id": staple["id"],
            "name": staple["name"],
            "cost": staple["cost"],
            "choices": staple.get("choices") or [],
            "sacrifice": staple.get("sacrifice") or {},
        },
        "me": {
            "user_id": me["user_id"],
            "name": me["name"],
            "sanity": me["sanity"],
            "max_sanity": STARTING_SANITY,
            "deck_count": len(me["deck"]),
            "discard_count": len(me["discard"]),
            "exiled_count": me["exiled_count"],
            "pending_self_discard": me["pending_self_discard"] if is_my_turn else 0,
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
                "max_sanity": STARTING_SANITY,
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
        "log": state["log"][-14:],
    }
