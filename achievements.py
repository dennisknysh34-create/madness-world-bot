"""Система достижений и титулов «Миры Безумия» (строго режим «Баланс 2.0»)."""
from __future__ import annotations

from collections import Counter
from typing import Any

from cards_db import get_card

LEGENDARY_C8_IDS = ("eld_cthulhu", "cult_wilbur_whateley", "inv_dean_halsey")
STARTER_JUNK_IDS = ("starter_follower", "starter_whisper")
NON_EASY_DIFFS = ("normal", "hard", "madness")

# 20 достижений от стартовых к ультра-редким секретным (без повторов по типу)
ACHIEVEMENTS: list[dict[str, Any]] = [
    {
        "id": "arkham_pioneer",
        "order": 0,
        "name": "Первопроходец Аркхэма",
        "desc": "Особый знак отличия для тех, кто первым ступил за грань в Мирах Безумия.",
        "tier": "pioneer",
        "icon": "✦",
        "secret": True,
        "manual_only": True,
        "counter_key": None,
        "target": 1,
        "title": "Первопроходец Аркхэма",
        "no_easy": False,
    },
    {
        "id": "beef_mentor",
        "order": 0,
        "name": "Пастырь Безнадёжных",
        "desc": "За работу с особо отсталыми оккультистами.",
        "tier": "blood",
        "icon": "☠️",
        "secret": True,
        "manual_only": True,
        "counter_key": None,
        "target": 1,
        "title": "Говяжий ментор",
        "no_easy": False,
    },
    {
        "id": "first_win",
        "order": 1,
        "name": "Первая кровь",
        "desc": "Одержите первую победу в режиме «Баланс 2.0».",
        "tier": "bronze",
        "icon": "🩸",
        "secret": False,
        "counter_key": None,
        "target": 1,
        "title": "Неофит",
        "no_easy": False,
    },
    {
        "id": "beat_normal",
        "order": 2,
        "name": "Посвящённый",
        "desc": "Победите ИИ уровня «Обычный» или выше.",
        "tier": "bronze",
        "icon": "🕯️",
        "secret": False,
        "counter_key": None,
        "target": 1,
        "title": "",
        "no_easy": True,
    },
    {
        "id": "first_pvp",
        "order": 3,
        "name": "Живой разум",
        "desc": "Одержите первую победу в дуэли PvP 1 на 1.",
        "tier": "bronze",
        "icon": "⚔️",
        "secret": False,
        "counter_key": None,
        "target": 1,
        "title": "Дуэлянт",
        "no_easy": False,
    },
    {
        "id": "triple_alliance",
        "order": 4,
        "name": "Тройственный союз",
        "desc": "Победите колодой, где собрано минимум по 2 карты каждой из 3 фракций.",
        "tier": "bronze",
        "icon": "🔱",
        "secret": False,
        "counter_key": None,
        "target": 1,
        "title": "Хранитель равновесия",
        "no_easy": False,
    },
    {
        "id": "market_thief",
        "order": 5,
        "name": "Карманник Р'льеха",
        "desc": "Изгоните карту с рынка и верните её на верх своей колоды в тот же ход.",
        "tier": "silver",
        "icon": "🗝️",
        "secret": False,
        "counter_key": None,
        "target": 1,
        "title": "Похититель тайн",
        "no_easy": False,
    },
    {
        "id": "blood_oath",
        "order": 6,
        "name": "Кровавая клятва",
        "desc": "Принесите в жертву 20 карт за все партии в «Балансе 2.0».",
        "tier": "silver",
        "icon": "🔥",
        "secret": False,
        "counter_key": "sacrificed",
        "target": 20,
        "title": "Жрец жертвенника",
        "no_easy": False,
    },
    {
        "id": "fortress_breaker",
        "order": 7,
        "name": "Разрушитель твердынь",
        "desc": "Разрушьте 15 локаций соперника за все партии в «Балансе 2.0».",
        "tier": "silver",
        "icon": "💥",
        "secret": False,
        "counter_key": "locs_destroyed",
        "target": 15,
        "title": "Сокрушитель",
        "no_easy": False,
    },
    {
        "id": "inquisitor",
        "order": 8,
        "name": "Инквизитор",
        "desc": "Изгоните 50 карт за все партии в «Балансе 2.0».",
        "tier": "silver",
        "icon": "⚖️",
        "secret": False,
        "counter_key": "exiled",
        "target": 50,
        "title": "Инквизитор",
        "no_easy": False,
    },
    {
        "id": "surgical_precision",
        "order": 9,
        "name": "Хирургическая точность",
        "desc": "Добейте соперника ровно до 0 рассудка без единицы лишнего урона (от «Обычного» или PvP).",
        "tier": "silver",
        "icon": "🎯",
        "secret": False,
        "counter_key": None,
        "target": 1,
        "title": "",
        "no_easy": True,
    },
    {
        "id": "win_streak_3",
        "order": 10,
        "name": "Серия побед",
        "desc": "Выиграйте 3 партии подряд в «Балансе 2.0» без поражений и сдач.",
        "tier": "silver",
        "icon": "⚡",
        "secret": False,
        "counter_key": "b2_best_streak",
        "target": 3,
        "title": "Неудержимый",
        "no_easy": False,
    },
    {
        "id": "beat_master",
        "order": 11,
        "name": "Укротитель Бездны",
        "desc": "Победите ИИ уровня «Мастер» или «Безумие».",
        "tier": "gold",
        "icon": "👑",
        "secret": False,
        "counter_key": None,
        "target": 1,
        "title": "Мастер Аркхэма",
        "no_easy": True,
    },
    {
        "id": "vortex_madness",
        "order": 12,
        "name": "Вихрь безумия",
        "desc": "Разыграйте 8 или более карт за один ход (от «Обычного» или PvP).",
        "tier": "gold",
        "icon": "🌀",
        "secret": False,
        "counter_key": None,
        "target": 1,
        "title": "",
        "no_easy": True,
    },
    {
        "id": "architect",
        "order": 13,
        "name": "Архитектор",
        "desc": "Удержите 4 или более свои локации на столе одновременно (от «Обычного» или PvP).",
        "tier": "gold",
        "icon": "🏛️",
        "secret": False,
        "counter_key": None,
        "target": 1,
        "title": "Архитектор",
        "no_easy": True,
    },
    {
        "id": "perfect_deck",
        "order": 14,
        "name": "Идеальная колода",
        "desc": "Победите, полностью вычистив стартовые карты — 0 Последователей и Шёпотов (от «Обычного» или PvP).",
        "tier": "gold",
        "icon": "💎",
        "secret": False,
        "counter_key": None,
        "target": 1,
        "title": "Чистый разум",
        "no_easy": True,
    },
    {
        "id": "avatar_of_dread",
        "order": 15,
        "name": "Воплощение ужаса",
        "desc": "Нанесите 25 или более урона за один ход (от «Обычного» или PvP).",
        "tier": "gold",
        "icon": "💀",
        "secret": False,
        "counter_key": None,
        "target": 1,
        "title": "Вестник ужаса",
        "no_easy": True,
    },
    {
        "id": "unbreakable_mind",
        "order": 16,
        "name": "Несокрушимый разум",
        "desc": "Закончите победную партию с 60 или более рассудка (от «Обычного» или PvP).",
        "tier": "mythic",
        "icon": "🛡️",
        "secret": False,
        "counter_key": None,
        "target": 1,
        "title": "Несокрушимый",
        "no_easy": True,
    },
    {
        "id": "pantheon",
        "order": 17,
        "name": "Пантеон",
        "desc": "Разыграйте 2 разные легендарные карты за 8 Влияния в одной победной партии (от «Обычного» или PvP).",
        "tier": "mythic",
        "icon": "🐙",
        "secret": False,
        "counter_key": None,
        "target": 1,
        "title": "Избранник Древних",
        "no_easy": True,
    },
    {
        "id": "power_of_small",
        "order": 18,
        "name": "Сила малых",
        "desc": "Победите, ни разу за партию не купив карту дороже 4 Влияния (от «Обычного» или PvP).",
        "tier": "mythic",
        "icon": "🗡️",
        "secret": False,
        "counter_key": None,
        "target": 1,
        "title": "",
        "no_easy": True,
    },
    {
        "id": "edge_of_abyss",
        "order": 19,
        "name": "На краю пропасти",
        "desc": "Победите в партии, побывав ровно на 1 рассудке (от «Обычного» или PvP).",
        "tier": "mythic",
        "icon": "👁️",
        "secret": True,
        "counter_key": None,
        "target": 1,
        "title": "Выживший",
        "no_easy": True,
    },
    {
        "id": "last_page",
        "order": 20,
        "name": "Последняя страница",
        "desc": "Победите за счёт исчерпания колоды рынка.",
        "tier": "mythic",
        "icon": "📖",
        "secret": True,
        "counter_key": None,
        "target": 1,
        "title": "Летописец конца",
        "no_easy": False,
    },
    {
        "id": "tut_basic",
        "order": 21,
        "name": "Первый ритуал",
        "desc": "Пройдите базовый курс обучения у профессора Блэквуда.",
        "tier": "bronze",
        "icon": "📜",
        "secret": False,
        "counter_key": None,
        "target": 1,
        "title": "",
        "no_easy": False,
    },
    {
        "id": "tut_full",
        "order": 22,
        "name": "Выпускник Мискатоника",
        "desc": "Пройдите все 3 курса обучения и одолейте ИИ на экзамене.",
        "tier": "gold",
        "icon": "🎓",
        "secret": False,
        "counter_key": "tut_completed_count",
        "target": 3,
        "title": "Выпускник Мискатоника",
        "no_easy": False,
    },
    {
        "id": "cmp_ch1_first",
        "order": 23,
        "name": "Побег из Седьмой",
        "desc": "Пройдите Акт I сюжетной кампании «Протокол Седьмой Палаты».",
        "tier": "bronze",
        "icon": "🗝️",
        "secret": False,
        "counter_key": None,
        "target": 1,
        "title": "",
        "no_easy": False,
    },
    {
        "id": "cmp_ch1_normal",
        "order": 24,
        "name": "Тайна Седьмой Палаты",
        "desc": "Пройдите все 4 акта Главы I кампании на Обычной сложности.",
        "tier": "gold",
        "icon": "🌑",
        "secret": False,
        "counter_key": "cmp_ch1_normal_done",
        "target": 4,
        "title": "Следопыт затмения",
        "no_easy": False,
    },
    {
        "id": "cmp_ch1_nightmare",
        "order": 25,
        "name": "Кошмар Аркхэма",
        "desc": "Пройдите все 4 акта Главы I кампании на сложности «Кошмар».",
        "tier": "mythic",
        "icon": "👁️‍🗨️",
        "secret": False,
        "counter_key": "cmp_ch1_nightmare_done",
        "target": 4,
        "title": "Повелитель затмения",
        "no_easy": False,
    },
]

ACHIEVEMENTS_BY_ID: dict[str, dict[str, Any]] = {a["id"]: a for a in ACHIEVEMENTS}


def get_title_meta(title_id: str | None) -> dict[str, str]:
    if not title_id:
        return {"id": "", "label": "", "tier": "", "icon": ""}
    aid = str(title_id).strip()
    ach = ACHIEVEMENTS_BY_ID.get(aid)
    if not ach or not ach.get("title"):
        return {"id": "", "label": "", "tier": "", "icon": ""}
    return {
        "id": aid,
        "label": str(ach.get("title") or ""),
        "tier": str(ach.get("tier") or ""),
        "icon": str(ach.get("icon") or ""),
    }


def get_title_label(title_id: str | None) -> str:
    return get_title_meta(title_id)["label"]


def build_achievement_toast_item(achievement_id: str) -> dict[str, Any] | None:
    aid = str(achievement_id or "").strip()
    ach = ACHIEVEMENTS_BY_ID.get(aid)
    if not ach:
        return None
    return {
        "id": ach["id"],
        "name": ach["name"],
        "desc": ach["desc"],
        "tier": ach["tier"],
        "icon": ach["icon"],
        "title": ach["title"],
    }


def build_player_achievements_payload(
    unlocked_map: dict[str, float],
    counters: dict[str, int],
    active_title_id: str = "",
) -> dict[str, Any]:
    items: list[dict[str, Any]] = []
    unlocked_count = 0
    visible_total = 0
    for ach in ACHIEVEMENTS:
        aid = ach["id"]
        unlocked_at = unlocked_map.get(aid)
        is_unlocked = unlocked_at is not None
        is_manual = bool(ach.get("manual_only"))
        if is_manual and not is_unlocked:
            continue
        visible_total += 1
        if is_unlocked:
            unlocked_count += 1
        ckey = ach["counter_key"]
        target = int(ach["target"])
        if ckey:
            progress = target if is_unlocked else min(target, int(counters.get(ckey, 0)))
        else:
            progress = 1 if is_unlocked else 0

        is_secret_locked = bool(ach["secret"]) and not is_unlocked
        items.append(
            {
                "id": aid,
                "order": ach["order"],
                "name": "???" if is_secret_locked else ach["name"],
                "desc": "Секретное достижение — условия раскроются при получении." if is_secret_locked else ach["desc"],
                "tier": ach["tier"],
                "icon": "❓" if is_secret_locked else ach["icon"],
                "secret": bool(ach["secret"]),
                "manual_only": is_manual,
                "unlocked": is_unlocked,
                "unlocked_at": unlocked_at,
                "progress": progress,
                "target": target,
                "has_progress": bool(ckey),
                "title": "" if is_secret_locked else ach["title"],
                "title_equipped": is_unlocked and bool(ach["title"]) and active_title_id == aid,
            }
        )

    valid_title_id = active_title_id if active_title_id in unlocked_map else ""
    t_meta = get_title_meta(valid_title_id)
    return {
        "total": visible_total,
        "unlocked": unlocked_count,
        "active_title_id": t_meta["id"],
        "active_title": t_meta["label"],
        "active_title_tier": t_meta["tier"],
        "active_title_icon": t_meta["icon"],
        "items": items,
    }


def evaluate_tutorial_achievements(
    db: Any,
    user_id: int,
    lesson_id: int,
) -> list[dict[str, Any]]:
    """Фиксирует прохождение учебного курса и выдаёт учебные ачивки."""
    uid = int(user_id or 0)
    if uid <= 0 or lesson_id not in (1, 2, 3):
        return []
    counters = db.get_player_counters(uid)
    key = f"tut_{lesson_id}_done"
    counters[key] = 1
    completed = sum(1 for k in (1, 2, 3) if int(counters.get(f"tut_{k}_done", 0)) >= 1)
    updates = {key: 1, "tut_completed_count": completed}
    if hasattr(db, "set_counters"):
        db.set_counters(uid, updates)
    else:
        for k, v in updates.items():
            db.set_counter(uid, k, v)

    candidates: list[str] = []
    if lesson_id == 1:
        candidates.append("tut_basic")
    if completed >= 3:
        candidates.append("tut_full")
    if not candidates:
        return []
    unlocked_now = db.unlock_achievements(uid, candidates)
    return [
        {
            "id": aid,
            "name": ACHIEVEMENTS_BY_ID[aid]["name"],
            "desc": ACHIEVEMENTS_BY_ID[aid]["desc"],
            "icon": ACHIEVEMENTS_BY_ID[aid]["icon"],
            "tier": ACHIEVEMENTS_BY_ID[aid]["tier"],
            "title": ACHIEVEMENTS_BY_ID[aid]["title"],
            "secret": ACHIEVEMENTS_BY_ID[aid]["secret"],
        }
        for aid in unlocked_now
        if aid in ACHIEVEMENTS_BY_ID
    ]


def evaluate_campaign_achievements(
    db: Any,
    user_id: int,
    progress: dict[str, Any],
) -> list[dict[str, Any]]:
    """Обновляет счётчики Главы I кампании и выдаёт сюжетные достижения и титулы."""
    uid = int(user_id or 0)
    if uid <= 0 or not isinstance(progress, dict):
        return []
    ch1 = (progress.get("chapters") or {}).get("ch1") or {}
    norm_map = ch1.get("normal") or {}
    nm_map = ch1.get("nightmare") or {}
    norm_done = sum(1 for k in ("1", "2", "3", "4") if norm_map.get(k))
    nm_done = sum(1 for k in ("1", "2", "3", "4") if nm_map.get(k))

    updates = {
        "cmp_ch1_normal_done": norm_done,
        "cmp_ch1_nightmare_done": nm_done,
    }
    if hasattr(db, "set_counters"):
        db.set_counters(uid, updates)
    else:
        for k, v in updates.items():
            db.set_counter(uid, k, v)

    candidates: list[str] = []
    if norm_map.get("1") or nm_map.get("1"):
        candidates.append("cmp_ch1_first")
    if norm_done >= 4:
        candidates.append("cmp_ch1_normal")
    if nm_done >= 4:
        candidates.append("cmp_ch1_nightmare")
    if not candidates:
        return []

    unlocked_now = db.unlock_achievements(uid, candidates)
    return [
        {
            "id": aid,
            "name": ACHIEVEMENTS_BY_ID[aid]["name"],
            "desc": ACHIEVEMENTS_BY_ID[aid]["desc"],
            "icon": ACHIEVEMENTS_BY_ID[aid]["icon"],
            "tier": ACHIEVEMENTS_BY_ID[aid]["tier"],
            "title": ACHIEVEMENTS_BY_ID[aid]["title"],
            "secret": ACHIEVEMENTS_BY_ID[aid]["secret"],
        }
        for aid in unlocked_now
        if aid in ACHIEVEMENTS_BY_ID
    ]


def _all_cards_of_player(player: dict[str, Any]) -> list[dict[str, Any]]:
    return (
        list(player.get("deck") or [])
        + list(player.get("hand") or [])
        + list(player.get("in_play") or [])
        + list(player.get("locations") or [])
        + list(player.get("discard") or [])
    )


def evaluate_match_achievements(
    db: Any,
    state: dict[str, Any],
    *,
    is_finalizing: bool = False,
) -> dict[int, list[dict[str, Any]]]:
    """Проверяет и сохраняет достижения для всех живых игроков партии (строго режим «Баланс 2.0»)."""
    if state.get("ruleset") != "rebalance" or state.get("mode") == "tutorial":
        return {}

    mode = state.get("mode", "solo")
    diff = state.get("bot_difficulty", "normal")
    tactical_allowed = (mode == "pvp") or (diff in NON_EASY_DIFFS)
    status = state.get("status", "active")
    winner_id = state.get("winner_id")
    win_reason = state.get("win_reason", "")
    match_stats = state.setdefault("match_stats", {})

    newly_by_user: dict[int, list[dict[str, Any]]] = {}

    for player in state.get("players", []):
        uid = int(player.get("user_id") or 0)
        if uid <= 0 or player.get("is_bot"):
            continue

        ps = match_stats.setdefault(str(uid), {})
        checked_live = set(ps.get("checked_live_achs") or [])
        pending = ps.get("pending_counters") or {}
        deltas = {k: int(v) for k, v in pending.items() if int(v or 0) > 0}

        # --- Мгновенные тактические (проверяем в памяти до любых походов в БД) ---
        live_candidates: list[str] = []
        if ps.get("steal_from_market") and "market_thief" not in checked_live:
            live_candidates.append("market_thief")
        if tactical_allowed:
            if int(ps.get("max_turn_played", 0)) >= 8 and "vortex_madness" not in checked_live:
                live_candidates.append("vortex_madness")
            if int(ps.get("max_locs_on_board", 0)) >= 4 and "architect" not in checked_live:
                live_candidates.append("architect")
            if int(ps.get("max_turn_dmg_dealt", 0)) >= 25 and "avatar_of_dread" not in checked_live:
                live_candidates.append("avatar_of_dread")

        # Быстрый выход: посреди хода не трогаем PostgreSQL, если не было новых счётчиков и триггеров!
        if not is_finalizing and not deltas and not live_candidates:
            continue

        counters: dict[str, int] = {}
        if deltas:
            counters = db.increment_counters(uid, deltas)
            ps["pending_counters"] = {k: 0 for k in pending}
        elif is_finalizing and status == "finished":
            counters = db.get_player_counters(uid)

        candidates: list[str] = list(live_candidates)

        # --- Накопительные (проверяем только когда счётчики реально обновлялись или при финале) ---
        if counters:
            if counters.get("sacrificed", 0) >= 20 and "blood_oath" not in checked_live:
                candidates.append("blood_oath")
            if counters.get("locs_destroyed", 0) >= 15 and "fortress_breaker" not in checked_live:
                candidates.append("fortress_breaker")
            if counters.get("exiled", 0) >= 50 and "inquisitor" not in checked_live:
                candidates.append("inquisitor")

        # --- Итоговые (в момент завершения партии) ---
        if is_finalizing and status == "finished":
            won = winner_id is not None and int(winner_id) == uid
            if won:
                # Серия побед строго в «Балансе 2.0» (1 транзакция вместо 2)
                cur_streak = int(counters.get("b2_win_streak", 0)) + 1
                best_streak = max(int(counters.get("b2_best_streak", 0)), cur_streak)
                if hasattr(db, "set_counters"):
                    db.set_counters(uid, {"b2_win_streak": cur_streak, "b2_best_streak": best_streak})
                else:
                    db.set_counter(uid, "b2_win_streak", cur_streak)
                    db.set_counter(uid, "b2_best_streak", best_streak)
                counters["b2_win_streak"] = cur_streak
                counters["b2_best_streak"] = best_streak

                candidates.append("first_win")
                if best_streak >= 3:
                    candidates.append("win_streak_3")
                if mode == "pvp":
                    candidates.append("first_pvp")
                else:
                    if diff in ("normal", "hard", "madness"):
                        candidates.append("beat_normal")
                    if diff in ("hard", "madness"):
                        candidates.append("beat_master")

                if win_reason == "market_exhausted":
                    candidates.append("last_page")

                # Анализ финальной колоды победителя
                all_c = _all_cards_of_player(player)
                fac_cnt: Counter[str] = Counter()
                starters_left = 0
                for inst in all_c:
                    cid = inst["card_id"]
                    if cid in STARTER_JUNK_IDS:
                        starters_left += 1
                    c = get_card(cid, "rebalance")
                    if c["faction"] != "starter":
                        fac_cnt[c["faction"]] += 1

                if fac_cnt["cult"] >= 2 and fac_cnt["investigator"] >= 2 and fac_cnt["elder"] >= 2:
                    candidates.append("triple_alliance")

                if tactical_allowed:
                    if ps.get("exact_zero_lethal"):
                        candidates.append("surgical_precision")
                    if starters_left == 0:
                        candidates.append("perfect_deck")
                    if int(player.get("sanity", 0)) >= 60:
                        candidates.append("unbreakable_mind")
                    played_c8 = set(ps.get("played_c8") or [])
                    if len(played_c8) >= 2:
                        candidates.append("pantheon")
                    if win_reason != "surrender" and int(ps.get("max_cost_bought", 0)) <= 4 and (
                        ps.get("bought_any_market") or int(state.get("turn", 1)) >= 4
                    ):
                        candidates.append("power_of_small")
                    if ps.get("hit_exact_one"):
                        candidates.append("edge_of_abyss")
            else:
                # Поражение или сдача сбрасывают серию побед в «Балансе 2.0»
                if int(counters.get("b2_win_streak", 0)) != 0:
                    db.set_counter(uid, "b2_win_streak", 0)

        if candidates:
            unlocked_now = db.unlock_achievements(uid, candidates)
            for aid in candidates:
                checked_live.add(aid)
            ps["checked_live_achs"] = sorted(checked_live)
            if unlocked_now:
                newly_by_user[uid] = [
                    {
                        "id": aid,
                        "name": ACHIEVEMENTS_BY_ID[aid]["name"],
                        "desc": ACHIEVEMENTS_BY_ID[aid]["desc"],
                        "icon": ACHIEVEMENTS_BY_ID[aid]["icon"],
                        "tier": ACHIEVEMENTS_BY_ID[aid]["tier"],
                        "title": ACHIEVEMENTS_BY_ID[aid]["title"],
                        "secret": ACHIEVEMENTS_BY_ID[aid]["secret"],
                    }
                    for aid in unlocked_now
                    if aid in ACHIEVEMENTS_BY_ID
                ]

    return newly_by_user
# stage1-v23
