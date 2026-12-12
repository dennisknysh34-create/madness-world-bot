from __future__ import annotations

import random
from typing import Any

from cards_db import (
    CARDS_BY_ID,
    FACTIONS,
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
MAX_LOG_ITEMS = 25


class GameError(Exception):
    pass


def _next_uid(state: dict[str, Any]) -> str:
    state["uid_seq"] += 1
    return f"c{state['uid_seq']}"


def _make_instance(state: dict[str, Any], card_id: str) -> dict[str, Any]:
    card = get_card(card_id)
    inst: dict[str, Any] = {
        "uid": _next_uid(state),
        "card_id": card_id,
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


def _reset_pool(state: dict[str, Any]) -> None:
    state["pool"] = {"influence": 0, "madness": 0, "trash": 0}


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
        "pool": {"influence": 0, "madness": 0, "trash": 0},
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
        # Первый игрок начинает с 3 карт для баланса первого хода
        _draw_cards(state["players"][0], 3)
        _draw_cards(state["players"][1], 5)
        _add_log(state, f"Партия против ИИ началась! {host['name']} ходит первым (3 карты).")
    else:
        _add_log(state, f"{host['name']} создал(а) комнату {code.upper()}. Ждём соперника...")

    return state


def join_game_state(state: dict[str, Any], guest_id: int, guest_name: str) -> dict[str, Any]:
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


def _get_active_and_opp(state: dict[str, Any], user_id: int) -> tuple[dict[str, Any], dict[str, Any]]:
    if state["status"] != "active":
        raise GameError("Партия сейчас не активна.")
    active = state["players"][state["active_idx"]]
    if active["user_id"] != user_id:
        raise GameError("Сейчас ход соперника.")
    opp = state["players"][1 - state["active_idx"]]
    return active, opp


def _apply_effect(
    state: dict[str, Any],
    player: dict[str, Any],
    opp: dict[str, Any],
    eff: dict[str, int],
    source_label: str,
    is_combo: bool = False,
) -> None:
    parts: list[str] = []
    if eff.get("influence", 0) > 0:
        state["pool"]["influence"] += eff["influence"]
        parts.append(f"+{eff['influence']}⚡")
    if eff.get("madness", 0) > 0:
        state["pool"]["madness"] += eff["madness"]
        parts.append(f"+{eff['madness']}💀")
    if eff.get("heal", 0) > 0:
        old_s = player["sanity"]
        player["sanity"] = min(MAX_SANITY, player["sanity"] + eff["heal"])
        gained = player["sanity"] - old_s
        if gained > 0:
            parts.append(f"+{gained}🧠")
    if eff.get("draw", 0) > 0:
        drawn = _draw_cards(player, eff["draw"])
        if drawn:
            parts.append(f"+{len(drawn)}🃏")
    if eff.get("trash", 0) > 0:
        state["pool"]["trash"] += eff["trash"]
        parts.append(f"+{eff['trash']}🗑")
    if eff.get("opp_discard", 0) > 0:
        opp["pending_discard"] = min(2, opp["pending_discard"] + eff["opp_discard"])
        parts.append(f"сброс сопернику ({eff['opp_discard']})")

    if parts and is_combo:
        _add_log(state, f"✨ Комбо «{source_label}»: {', '.join(parts)}")


def _has_combo_effect(card: dict[str, Any]) -> bool:
    return any(v > 0 for v in card["combo"].values())


def _check_faction_combos(state: dict[str, Any], player: dict[str, Any], opp: dict[str, Any]) -> None:
    board_cards = player["in_play"] + player["locations"]
    counts: dict[str, int] = {}
    for inst in board_cards:
        faction = get_card(inst["card_id"])["faction"]
        if faction != "starter":
            counts[faction] = counts.get(faction, 0) + 1

    # Повторный проход на случай, если комбо вытянуло и не разыграло (добор не кладёт в in_play, поэтому 1 прохода достаточно)
    for inst in board_cards:
        card = get_card(inst["card_id"])
        faction = card["faction"]
        if faction != "starter" and counts.get(faction, 0) >= 2 and not inst.get("combo_triggered"):
            inst["combo_triggered"] = True
            if _has_combo_effect(card):
                _apply_effect(state, player, opp, card["combo"], card["name"], is_combo=True)


def play_card(state: dict[str, Any], user_id: int, uid: str) -> dict[str, Any]:
    player, opp = _get_active_and_opp(state, user_id)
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
        _add_log(state, f"{player['name']} выставляет локацию «{card['name']}» (🛡{card['defense']}).")
    else:
        player["in_play"].append(inst)

    _apply_effect(state, player, opp, card["effect"], card["name"], is_combo=False)
    _check_faction_combos(state, player, opp)
    return state


def play_all_cards(state: dict[str, Any], user_id: int) -> dict[str, Any]:
    player, _ = _get_active_and_opp(state, user_id)
    if not player["hand"]:
        raise GameError("В руке нет карт для розыгрыша.")
    snapshot_uids = [c["uid"] for c in player["hand"]]
    for uid in snapshot_uids:
        if any(c["uid"] == uid for c in player["hand"]):
            play_card(state, user_id, uid)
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
    _add_log(state, f"{player['name']} покупает «{card['name']}» за {card['cost']}⚡.")
    return state


def buy_staple_card(state: dict[str, Any], user_id: int) -> dict[str, Any]:
    player, _ = _get_active_and_opp(state, user_id)
    card = get_card(STAPLE_CARD_ID)
    if state["pool"]["influence"] < card["cost"]:
        raise GameError(f"Не хватает влияния: нужно {card['cost']}, есть {state['pool']['influence']}.")

    state["pool"]["influence"] -= card["cost"]
    player["discard"].append(_make_instance(state, STAPLE_CARD_ID))
    _add_log(state, f"{player['name']} нанимает «{card['name']}» за {card['cost']}⚡.")
    return state


def trash_card(state: dict[str, Any], user_id: int, zone: str, uid: str) -> dict[str, Any]:
    player, _ = _get_active_and_opp(state, user_id)
    if state["pool"]["trash"] <= 0:
        raise GameError("Нет доступных зарядов очистки в этом ходу.")
    if zone not in ("hand", "discard"):
        raise GameError("Очищать можно только карты из руки или сброса.")

    pile = player[zone]
    idx = next((i for i, c in enumerate(pile) if c["uid"] == uid), None)
    if idx is None:
        raise GameError("Карта для очистки не найдена.")

    removed = pile.pop(idx)
    card = get_card(removed["card_id"])
    state["pool"]["trash"] -= 1
    player["exiled_count"] += 1
    zone_ru = "руки" if zone == "hand" else "сброса"
    _add_log(state, f"{player['name']} изгоняет «{card['name']}» из {zone_ru}.")
    return state


def _has_guardian(opp: dict[str, Any]) -> bool:
    return any(get_card(loc["card_id"]).get("guardian") for loc in opp["locations"])


def attack_location(state: dict[str, Any], user_id: int, uid: str) -> dict[str, Any]:
    player, opp = _get_active_and_opp(state, user_id)
    if state["pool"]["madness"] <= 0:
        raise GameError("Нет очков Безумия для атаки.")

    idx = next((i for i, loc in enumerate(opp["locations"]) if loc["uid"] == uid), None)
    if idx is None:
        raise GameError("Локация соперника не найдена.")

    loc = opp["locations"][idx]
    card = get_card(loc["card_id"])
    if _has_guardian(opp) and not card.get("guardian"):
        raise GameError("Сначала нужно уничтожить локацию со Стражем (🛡).")

    dmg = min(state["pool"]["madness"], loc["hp"])
    state["pool"]["madness"] -= dmg
    loc["hp"] -= dmg

    if loc["hp"] <= 0:
        destroyed = opp["locations"].pop(idx)
        destroyed["hp"] = destroyed["max_hp"]
        destroyed["combo_triggered"] = False
        opp["discard"].append(destroyed)
        _add_log(state, f"💥 {player['name']} разрушает локацию «{card['name']}» ({dmg}💀).")
    else:
        _add_log(
            state,
            f"⚔️ {player['name']} наносит {dmg}💀 по «{card['name']}» (осталось {loc['hp']}/{loc['max_hp']}🛡).",
        )
    return state


def attack_player(state: dict[str, Any], user_id: int) -> dict[str, Any]:
    player, opp = _get_active_and_opp(state, user_id)
    if state["pool"]["madness"] <= 0:
        raise GameError("Нет очков Безумия для атаки.")
    if _has_guardian(opp):
        raise GameError("Путь перекрыт! Сначала разрушьте локацию со Стражем (🛡).")

    dmg = state["pool"]["madness"]
    state["pool"]["madness"] = 0
    opp["sanity"] = max(0, opp["sanity"] - dmg)
    _add_log(state, f"💀 {player['name']} наносит {dmg} безумия! Рассудок {opp['name']}: {opp['sanity']}.")

    if opp["sanity"] <= 0:
        state["status"] = "finished"
        state["winner_id"] = player["user_id"]
        _add_log(state, f"🏆 {player['name']} сводит соперника с ума и побеждает!")

    return state


def _begin_next_turn(state: dict[str, Any]) -> None:
    player = state["players"][state["active_idx"]]
    opp = state["players"][1 - state["active_idx"]]

    _reset_pool(state)

    # Применяем отложенный сброс карт от эффектов соперника
    if player["pending_discard"] > 0 and player["hand"]:
        to_drop = min(player["pending_discard"], len(player["hand"]))
        dropped_names: list[str] = []
        for _ in range(to_drop):
            ridx = random.randrange(len(player["hand"]))
            dropped = player["hand"].pop(ridx)
            player["discard"].append(dropped)
            dropped_names.append(get_card(dropped["card_id"])["name"])
        _add_log(state, f"🌀 {player['name']} сбрасывает из-за безумия: {', '.join(dropped_names)}.")
    player["pending_discard"] = 0

    # Активируем все локации активного игрока в начале его хода
    for loc in player["locations"]:
        loc["combo_triggered"] = False
        card = get_card(loc["card_id"])
        _apply_effect(state, player, opp, card["effect"], card["name"], is_combo=False)
    _check_faction_combos(state, player, opp)


def _finish_turn_cycle(state: dict[str, Any]) -> None:
    player = state["players"][state["active_idx"]]
    opp = state["players"][1 - state["active_idx"]]

    # Недобитые локации соперника восстанавливают прочность в конце хода
    for loc in opp["locations"]:
        loc["hp"] = loc["max_hp"]

    # Сбрасываем разыгранные карты и остаток руки активного игрока
    for inst in player["in_play"] + player["hand"]:
        inst["combo_triggered"] = False
        player["discard"].append(inst)
    player["in_play"] = []
    player["hand"] = []

    # Добираем 5 новых карт на следующий ход
    _draw_cards(player, 5)

    # Передаём ход
    state["active_idx"] = 1 - state["active_idx"]
    if state["active_idx"] == 0:
        state["turn"] += 1

    _begin_next_turn(state)


def end_turn(state: dict[str, Any], user_id: int) -> dict[str, Any]:
    _get_active_and_opp(state, user_id)
    _finish_turn_cycle(state)

    # Если следующий игрок — ИИ, сразу проигрываем его ход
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


def _run_bot_turn(state: dict[str, Any]) -> None:
    bot = state["players"][state["active_idx"]]
    human = state["players"][1 - state["active_idx"]]
    uid = bot["user_id"]

    # 1. Разыгрываем всю руку (включая добранные карты)
    safety = 0
    while bot["hand"] and safety < 20:
        safety += 1
        play_card(state, uid, bot["hand"][0]["uid"])

    # 2. Чистим стартовый мусор, если есть заряды очистки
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
        if not target_uid or not target_zone:
            break
        trash_card(state, uid, target_zone, target_uid)

    # 3. Покупаем лучшие доступные карты с учётом синергии фракций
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
                synergy = min(factions.get(c["faction"], 0), 4) * 0.7
                loc_bonus = 1.2 if c["type"] == "location" else 0.0
                return c["cost"] * 2.0 + synergy + loc_bonus

            best = max(affordable, key=score)
            buy_market_card(state, uid, best["uid"])
        elif state["pool"]["influence"] >= get_card(STAPLE_CARD_ID)["cost"]:
            buy_staple_card(state, uid)
        else:
            break

    # 4. Атакуем локации-Стражи, затем обычные локации, затем самого игрока
    while state["pool"]["madness"] > 0 and state["status"] == "active":
        guardians = [loc for loc in human["locations"] if get_card(loc["card_id"]).get("guardian")]
        if guardians:
            killable = [loc for loc in guardians if loc["hp"] <= state["pool"]["madness"]]
            if killable:
                target = max(killable, key=lambda l: l["hp"])
                attack_location(state, uid, target["uid"])
                continue
            # Не можем пробить стража — прерываем атаку
            break

        non_guardians = [loc for loc in human["locations"] if not get_card(loc["card_id"]).get("guardian")]
        killable_ng = [loc for loc in non_guardians if loc["hp"] <= state["pool"]["madness"]]
        if killable_ng and human["sanity"] > state["pool"]["madness"]:
            target = max(killable_ng, key=lambda l: l["hp"])
            attack_location(state, uid, target["uid"])
            continue

        attack_player(state, uid)
        break

    # 5. Завершаем ход бота, если партия продолжается
    if state["status"] == "active":
        _finish_turn_cycle(state)


def _serialize_card(inst: dict[str, Any]) -> dict[str, Any]:
    card = get_card(inst["card_id"])
    f_info = FACTIONS[card["faction"]]
    data = {
        "uid": inst["uid"],
        "card_id": inst["card_id"],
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
        "effect": card["effect"],
        "combo": card["combo"],
        "combo_triggered": bool(inst.get("combo_triggered", False)),
    }
    if card["type"] == "location":
        data["hp"] = inst.get("hp", card["defense"])
        data["max_hp"] = inst.get("max_hp", card["defense"])
    return data


def get_public_state(state: dict[str, Any], viewer_id: int) -> dict[str, Any]:
    me_idx = next((i for i, p in enumerate(state["players"]) if p["user_id"] == viewer_id), None)
    if me_idx is None:
        raise GameError("Вы не участвуете в этой партии.")

    me = state["players"][me_idx]
    opp = state["players"][1 - me_idx] if len(state["players"]) > 1 else None
    is_my_turn = state["status"] == "active" and state["active_idx"] == me_idx

    # Считаем активные фракции на столе, чтобы фронт мог красиво подсвечивать синергию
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
        "pool": state["pool"] if is_my_turn else {"influence": 0, "madness": 0, "trash": 0},
        "active_factions": active_factions,
        "market_deck_count": len(state["market_deck"]),
        "market": [_serialize_card(c) for c in state["market"]],
        "staple": {
            "card_id": staple["id"],
            "name": staple["name"],
            "cost": staple["cost"],
            "icon": staple["icon"],
            "effect": staple["effect"],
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
        "log": state["log"][-12:],
    }
