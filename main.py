from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import logging
import os
import random
import time
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, quote

import aiohttp
from aiohttp import web

try:
    from PIL import Image, ImageOps
except ImportError:
    Image = None  # type: ignore[assignment]
    ImageOps = None  # type: ignore[assignment]

import achievements as ach_mod
import cards_db
from database import Database
from game_engine import (
    GameError,
    attack_location,
    attack_player,
    buy_market_card,
    buy_staple_card,
    create_game_state,
    destroy_opponent_location,
    discard_hand_card,
    end_turn,
    get_public_state,
    join_game_state,
    play_all_cards,
    play_card,
    return_exiled_card,
    sacrifice_card,
    trash_card,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("cthulhu-deck")

BASE_DIR = Path(__file__).resolve().parent
WEB_DIR = BASE_DIR / "web"
ART_SRC_DIR = WEB_DIR / "art"
ART_OPT_DIR = WEB_DIR / "art_opt"

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
RAW_WEBAPP_URL = os.environ.get("WEBAPP_URL", "").strip().rstrip("/")
INIT_DATA_MAX_AGE_SEC = 86400

FACTION_META: dict[str, tuple[str, str, int]] = {
    "starter": ("Базовая", "#8b949e", 0),
    "neutral": ("Базовая", "#8b949e", 0),
    "cult": ("Культисты", "#e04646", 1),
    "investigator": ("Сыщики", "#4897f7", 2),
    "elder": ("Древние", "#a86ef7", 3),
}

db = Database()
room_locks: dict[str, asyncio.Lock] = {}
last_notify_ts: dict[str, float] = {}
bot_info: dict[str, Any] = {"username": "", "first_name": "Миры Безумия"}
art_manifest: dict[str, str] = {}
board_manifest: dict[str, str] = {}
ambient_audio_url: str = ""
sfx_manifest: dict[str, str] = {}
catalog_cards: list[dict[str, Any]] = []
catalogs_by_ruleset: dict[str, list[dict[str, Any]]] = {}


def _extract_card_dict(raw: Any, fallback_id: str = "", uid_prefix: str = "cat") -> dict[str, Any] | None:
    if hasattr(raw, "__dataclass_fields__"):
        raw = {k: getattr(raw, k) for k in raw.__dataclass_fields__}
    elif hasattr(raw, "_asdict"):
        raw = raw._asdict()
    if not isinstance(raw, dict):
        return None
    if not ("name" in raw and "faction" in raw and "effect" in raw):
        return None

    cid = str(raw.get("card_id") or raw.get("id") or fallback_id).strip().lower()
    if not cid:
        return None

    faction = str(raw.get("faction") or "starter").strip().lower()
    f_name, f_color, _ = FACTION_META.get(faction, ("Базовая", "#8b949e", 0))
    sac = dict(raw.get("sacrifice") or {})
    return {
        "uid": f"{uid_prefix}_{cid}",
        "card_id": cid,
        "name": str(raw.get("name") or cid),
        "faction": faction,
        "faction_name": str(raw.get("faction_name") or f_name),
        "faction_color": str(raw.get("faction_color") or f_color),
        "type": str(raw.get("type") or "entity"),
        "cost": int(raw.get("cost") or 0),
        "copies": int(raw.get("copies") or 0),
        "defense": int(raw.get("defense") or 0),
        "guardian": bool(raw.get("guardian", False)),
        "effect": dict(raw.get("effect") or {}),
        "choices": list(raw.get("choices") or []),
        "combo": dict(raw.get("combo") or {}),
        "combo_req": str(raw.get("combo_req") or "faction"),
        "sacrifice": sac,
        "has_sacrifice": any(int(v or 0) > 0 for v in sac.values()),
    }


def load_catalogs_by_ruleset() -> dict[str, list[dict[str, Any]]]:
    result: dict[str, list[dict[str, Any]]] = {}
    for rs in cards_db.VALID_RULESETS:
        items: list[dict[str, Any]] = []
        for raw in cards_db.get_all_cards(rs):
            item = _extract_card_dict(raw, uid_prefix=f"cat_{rs}")
            if item:
                items.append(item)
        items.sort(
            key=lambda c: (
                FACTION_META.get(c["faction"], ("", "", 9))[2],
                c["cost"],
                c["name"],
            )
        )
        result[rs] = items
    logger.info(
        "Собраны каталоги карт для галереи: classic=%d, rebalance=%d",
        len(result.get("classic", [])),
        len(result.get("rebalance", [])),
    )
    return result


def optimize_assets() -> tuple[dict[str, str], dict[str, str]]:
    """Сжимает арты карт (2:3 -> 420x630) и поля боя board_* (9:16 -> 720x1280) в WebP."""
    cards_map: dict[str, str] = {}
    boards_map: dict[str, str] = {}
    if not ART_SRC_DIR.exists():
        return cards_map, boards_map

    valid_exts = {".jpg", ".jpeg", ".png", ".webp"}
    files = sorted(
        (p for p in ART_SRC_DIR.iterdir() if p.is_file() and p.suffix.lower() in valid_exts),
        key=lambda p: p.name.lower(),
    )
    if not files:
        return cards_map, boards_map

    if Image is not None and ImageOps is not None:
        ART_OPT_DIR.mkdir(parents=True, exist_ok=True)

    for src in files:
        asset_id = src.stem.lower()
        is_board = asset_id.startswith("board_")
        target_size = (720, 1280) if is_board else (420, 630)
        target_dict = boards_map if is_board else cards_map
        src_mtime = int(src.stat().st_mtime)

        if Image is not None and ImageOps is not None:
            dst = ART_OPT_DIR / f"{asset_id}.webp"
            try:
                need_build = (not dst.exists()) or (dst.stat().st_mtime < src.stat().st_mtime)
                if need_build:
                    with Image.open(src) as img:
                        img = ImageOps.exif_transpose(img)
                        if img.mode not in ("RGB", "RGBA"):
                            img = img.convert("RGB")
                        elif img.mode == "RGBA":
                            bg = Image.new("RGB", img.size, (8, 12, 16))
                            bg.paste(img, mask=img.split()[3])
                            img = bg
                        fitted = ImageOps.fit(img, target_size, method=Image.Resampling.LANCZOS)
                        fitted.save(dst, format="WEBP", quality=82, method=4)
                        logger.info(
                            "Сжат ассет %s -> %s (%d КБ)",
                            src.name,
                            dst.name,
                            dst.stat().st_size // 1024,
                        )
                ver = int(dst.stat().st_mtime)
                target_dict[asset_id] = f"/static/art_opt/{asset_id}.webp?v={ver}"
                continue
            except Exception as exc:
                logger.warning("Не удалось сжать %s: %s (отдаю оригинал)", src.name, exc)

        target_dict[asset_id] = f"/static/art/{quote(src.name)}?v={src_mtime}"

    logger.info("Загружено артов карт: %d | полей боя: %d", len(cards_map), len(boards_map))
    return cards_map, boards_map



def find_ambient_audio() -> str:
    """Если пользователь загрузит свой ambient.mp3 / .ogg в web/ или web/art/, сервер отдаст его."""
    audio_exts = (".mp3", ".ogg", ".m4a", ".wav")
    search_dirs = [WEB_DIR, ART_SRC_DIR]
    for folder in search_dirs:
        if not folder.exists():
            continue
        for ext in audio_exts:
            cand = folder / f"ambient{ext}"
            if cand.exists() and cand.is_file():
                rel = cand.relative_to(WEB_DIR).as_posix()
                ver = int(cand.stat().st_mtime)
                logger.info("Найден пользовательский саундтрек: %s", rel)
                return f"/static/{quote(rel)}?v={ver}"
    return ""



def find_sfx_files() -> dict[str, str]:
    """Сканирует web/sfx/ на наличие реальных аудиофайлов (play, buy, hit, combo, heal)."""
    sfx_dir = WEB_DIR / "sfx"
    result: dict[str, str] = {}
    if not sfx_dir.exists():
        return result
    valid_exts = {".mp3", ".ogg", ".wav", ".m4a"}
    for p in sorted(sfx_dir.iterdir(), key=lambda x: x.name.lower()):
        if p.is_file() and p.suffix.lower() in valid_exts:
            key = p.stem.lower()
            ver = int(p.stat().st_mtime)
            result[key] = f"/static/sfx/{quote(p.name)}?v={ver}"
    if result:
        logger.info("Загружено пользовательских SFX: %s", list(result.keys()))
    return result


def get_room_lock(code: str) -> asyncio.Lock:
    key = code.upper()
    lock = room_locks.get(key)
    if lock is None:
        lock = asyncio.Lock()
        room_locks[key] = lock
    return lock


def generate_room_code(length: int = 5) -> str:
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    for _ in range(30):
        code = "".join(random.choices(alphabet, k=length))
        if db.get_room(code) is None:
            return code
    return "".join(random.choices(alphabet, k=length + 2))


def get_webapp_base_url(request: web.Request | None = None) -> str:
    if RAW_WEBAPP_URL:
        return RAW_WEBAPP_URL
    if request is not None:
        proto = request.headers.get("X-Forwarded-Proto", request.scheme or "https")
        host = request.headers.get("X-Forwarded-Host", request.host)
        if host:
            return f"{proto}://{host}".rstrip("/")
    return ""


def build_room_webapp_url(base_url: str, room_code: str = "") -> str:
    if not base_url:
        return ""
    if not room_code:
        return base_url
    sep = "&" if "?" in base_url else "?"
    return f"{base_url}{sep}room={quote(room_code.upper())}"


def build_invite_link(room_code: str) -> str:
    username = bot_info.get("username", "")
    if not username:
        return ""
    return f"https://t.me/{username}?start=join_{room_code.upper()}"


def verify_telegram_init_data(init_data: str) -> dict[str, Any]:
    if not BOT_TOKEN:
        raise web.HTTPInternalServerError(
            text=json.dumps({"ok": False, "error": "На сервере не задан BOT_TOKEN."}, ensure_ascii=False),
            content_type="application/json",
        )
    if not init_data:
        raise web.HTTPUnauthorized(
            text=json.dumps(
                {"ok": False, "error": "Откройте игру через кнопку в Telegram-боте."},
                ensure_ascii=False,
            ),
            content_type="application/json",
        )

    pairs = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = pairs.pop("hash", None)
    if not received_hash:
        raise web.HTTPUnauthorized(
            text=json.dumps({"ok": False, "error": "Отсутствует подпись Telegram."}, ensure_ascii=False),
            content_type="application/json",
        )

    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
    secret_key = hmac.new(b"WebAppData", BOT_TOKEN.encode("utf-8"), hashlib.sha256).digest()
    calc_hash = hmac.new(secret_key, data_check_string.encode("utf-8"), hashlib.sha256).hexdigest()

    if not hmac.compare_digest(calc_hash, received_hash):
        raise web.HTTPUnauthorized(
            text=json.dumps({"ok": False, "error": "Недействительная подпись Telegram."}, ensure_ascii=False),
            content_type="application/json",
        )

    auth_date = int(pairs.get("auth_date", "0") or 0)
    if auth_date <= 0 or (time.time() - auth_date) > INIT_DATA_MAX_AGE_SEC:
        raise web.HTTPUnauthorized(
            text=json.dumps(
                {"ok": False, "error": "Сессия устарела. Закройте и откройте окно заново."},
                ensure_ascii=False,
            ),
            content_type="application/json",
        )

    raw_user = pairs.get("user")
    if not raw_user:
        raise web.HTTPUnauthorized(
            text=json.dumps({"ok": False, "error": "Не переданы данные пользователя."}, ensure_ascii=False),
            content_type="application/json",
        )

    user_obj = json.loads(raw_user)
    first_name = (user_obj.get("first_name") or "").strip()
    last_name = (user_obj.get("last_name") or "").strip()
    full_name = f"{first_name} {last_name}".strip() or user_obj.get("username") or "Игрок"

    return {
        "user_id": int(user_obj["id"]),
        "name": full_name[:35],
        "username": (user_obj.get("username") or "").strip(),
    }


def authenticate_request(request: web.Request) -> dict[str, Any]:
    init_data = request.headers.get("X-Telegram-Init-Data", "").strip()
    user = verify_telegram_init_data(init_data)
    db.upsert_player(user["user_id"], user["name"], user["username"])
    return user


def json_ok(payload: dict[str, Any]) -> web.Response:
    body = {"ok": True, **payload}
    return web.Response(text=json.dumps(body, ensure_ascii=False), content_type="application/json")


def json_err(message: str, status: int = 400) -> web.Response:
    body = {"ok": False, "error": message}
    return web.Response(
        text=json.dumps(body, ensure_ascii=False),
        status=status,
        content_type="application/json",
    )


async def tg_api_call(
    session: aiohttp.ClientSession,
    method: str,
    payload: dict[str, Any] | None = None,
    timeout_sec: int = 15,
) -> dict[str, Any] | None:
    if not BOT_TOKEN:
        return None
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/{method}"
    try:
        async with session.post(
            url,
            json=payload or {},
            timeout=aiohttp.ClientTimeout(total=timeout_sec),
        ) as resp:
            data = await resp.json(content_type=None)
            if not data.get("ok"):
                logger.warning("Telegram API %s error: %s", method, data.get("description"))
                return None
            return data.get("result")
    except Exception as exc:
        logger.warning("Telegram API %s exception: %s", method, exc)
        return None


async def notify_player_turn(
    app: web.Application,
    target_user_id: int,
    room_code: str,
    text: str,
    force: bool = False,
) -> None:
    if target_user_id <= 0 or not BOT_TOKEN:
        return
    base_url = get_webapp_base_url()
    if not base_url:
        return

    throttle_key = f"{room_code}:{target_user_id}"
    now = time.time()
    if not force and (now - last_notify_ts.get(throttle_key, 0.0)) < 25.0:
        return
    last_notify_ts[throttle_key] = now

    session: aiohttp.ClientSession | None = app.get("http_session")
    if session is None or session.closed:
        return

    open_url = build_room_webapp_url(base_url, room_code)
    payload = {
        "chat_id": target_user_id,
        "text": text,
        "reply_markup": {
            "inline_keyboard": [
                [{"text": f"Открыть стол ({room_code})", "web_app": {"url": open_url}}]
            ]
        },
    }
    await tg_api_call(session, "sendMessage", payload, timeout_sec=10)


def _attach_player_titles(public_state: dict[str, Any]) -> dict[str, Any]:
    me = public_state.get("me")
    if me and int(me.get("user_id") or 0) > 0:
        st_me = db.get_player_stats(int(me["user_id"]))
        me["title"] = ach_mod.get_title_label(st_me.get("title_id"))
    opp = public_state.get("opponent")
    if opp and int(opp.get("user_id") or 0) > 0 and not opp.get("is_bot"):
        st_opp = db.get_player_stats(int(opp["user_id"]))
        opp["title"] = ach_mod.get_title_label(st_opp.get("title_id"))
    elif opp:
        opp["title"] = ""
    return public_state


def _pop_unseen_achievements(state: dict[str, Any], user_id: int) -> list[dict[str, Any]]:
    unseen_map = state.setdefault("unseen_achievements", {})
    key = str(user_id)
    return list(unseen_map.pop(key, []) or [])


def process_match_progress(state: dict[str, Any], viewer_id: int) -> list[dict[str, Any]]:
    """Фиксирует финал партии (если завершилась) и проверяет достижения Balance 2.0."""
    just_finished = False
    if state.get("status") == "finished" and not state.get("stats_recorded"):
        state["stats_recorded"] = True
        just_finished = True
        winner_id = int(state.get("winner_id") or 0)
        loser_id = 0
        for p in state.get("players", []):
            if int(p["user_id"]) != winner_id:
                loser_id = int(p["user_id"])
                break
        is_solo = state.get("mode") == "solo"
        db.record_game_result(winner_id, loser_id, is_solo)

    unlocked_map = ach_mod.evaluate_match_achievements(db, state, is_finalizing=just_finished)
    unseen_store = state.setdefault("unseen_achievements", {})
    for uid, items in unlocked_map.items():
        if not items:
            continue
        key = str(uid)
        bucket = unseen_store.setdefault(key, [])
        existing_ids = {x["id"] for x in bucket}
        for it in items:
            if it["id"] not in existing_ids:
                bucket.append(it)
                existing_ids.add(it["id"])

    return _pop_unseen_achievements(state, viewer_id)


# --- HTTP Endpoints ---


async def handle_health(request: web.Request) -> web.Response:
    classic_cat = catalogs_by_ruleset.get("classic", catalog_cards)
    rebal_cat = catalogs_by_ruleset.get("rebalance", [])
    return json_ok(
        {
            "status": "running",
            "bot": bot_info.get("username", ""),
            "db_backend": db.backend,
            "db_ok": db.ping(),
            "arts_loaded": len(art_manifest),
            "boards_loaded": len(board_manifest),
            "catalog_cards": len(classic_cat),
            "catalog_classic": len(classic_cat),
            "catalog_rebalance": len(rebal_cat),
            "missing_arts": [
                c["card_id"] for c in classic_cat if c["card_id"] not in art_manifest
            ],
            "missing_arts_rebalance": [
                c["card_id"] for c in rebal_cat if c["card_id"] not in art_manifest
            ],
        }
    )


async def handle_art_manifest(request: web.Request) -> web.Response:
    return json_ok(
        {
            "arts": art_manifest,
            "boards": board_manifest,
            "catalog": catalog_cards,
            "catalogs": catalogs_by_ruleset,
            "rulesets": cards_db.RULESETS,
            "ambient_url": ambient_audio_url,
            "sfx_urls": sfx_manifest,
        }
    )


async def handle_index(request: web.Request) -> web.StreamResponse:
    index_file = WEB_DIR / "index.html"
    if not index_file.exists():
        return web.Response(
            text="Файл web/index.html ещё не загружен в репозиторий.",
            status=404,
            content_type="text/plain",
        )
    return web.FileResponse(
        index_file,
        headers={"Cache-Control": "no-store, no-cache, must-revalidate"},
    )


async def handle_bootstrap(request: web.Request) -> web.Response:
    user = authenticate_request(request)
    stats = db.get_player_stats(user["user_id"])
    unlocked_map = db.get_player_achievements(user["user_id"])
    counters = db.get_player_counters(user["user_id"])
    ach_payload = ach_mod.build_player_achievements_payload(
        unlocked_map,
        counters,
        active_title_id=str(stats.get("title_id") or ""),
    )
    active_rooms = db.get_user_active_rooms(user["user_id"], limit=15)
    return json_ok(
        {
            "user": user,
            "stats": stats,
            "achievements": ach_payload,
            "active_rooms": active_rooms,
            "bot_username": bot_info.get("username", ""),
            "arts": art_manifest,
            "boards": board_manifest,
            "catalog": catalog_cards,
            "catalogs": catalogs_by_ruleset,
            "rulesets": cards_db.RULESETS,
            "ambient_url": ambient_audio_url,
            "sfx_urls": sfx_manifest,
        }
    )


async def handle_create_room(request: web.Request) -> web.Response:
    user = authenticate_request(request)
    try:
        body = await request.json()
    except Exception:
        body = {}

    mode = str(body.get("mode", "solo")).strip().lower()
    if mode not in ("solo", "pvp"):
        return json_err("Неверный режим игры.")

    difficulty = str(body.get("difficulty", "normal")).strip().lower()
    if difficulty not in ("easy", "normal", "hard", "madness"):
        difficulty = "normal"

    ruleset = cards_db.normalize_ruleset(body.get("ruleset"))

    code = generate_room_code()
    state = create_game_state(
        code,
        mode,
        user["user_id"],
        user["name"],
        bot_difficulty=difficulty,
        ruleset=ruleset,
    )
    db.create_room(code, mode, user["user_id"], state)

    public_state = _attach_player_titles(get_public_state(state, user["user_id"]))
    return json_ok(
        {
            "code": code,
            "invite_link": build_invite_link(code) if mode == "pvp" else "",
            "state": public_state,
            "newly_unlocked": [],
        }
    )


async def handle_join_room(request: web.Request) -> web.Response:
    user = authenticate_request(request)
    try:
        body = await request.json()
    except Exception:
        body = {}

    code = str(body.get("code", "")).strip().upper()
    if not code:
        return json_err("Введите код комнаты.")

    async with get_room_lock(code):
        room = db.get_room(code)
        if not room:
            return json_err("Комната с таким кодом не найдена.", status=404)

        state = room["state"]
        prev_status = state["status"]
        try:
            state = join_game_state(state, user["user_id"], user["name"])
        except GameError as exc:
            return json_err(str(exc))

        newly = _pop_unseen_achievements(state, user["user_id"])
        db.update_room(code, state)
        public_state = _attach_player_titles(get_public_state(state, user["user_id"]))

        if prev_status == "waiting" and state["status"] == "active":
            host_id = int(state["players"][0]["user_id"])
            if host_id != user["user_id"]:
                active_p = state["players"][state["active_idx"]]
                turn_hint = (
                    "Твой первый ход!"
                    if active_p["user_id"] == host_id
                    else f"Первым ходит {active_p['name']}."
                )
                asyncio.create_task(
                    notify_player_turn(
                        request.app,
                        host_id,
                        code,
                        f"{user['name']} вошёл(ла) в комнату {code}! {turn_hint}",
                        force=True,
                    )
                )

        return json_ok(
            {
                "code": code,
                "invite_link": build_invite_link(code) if state["mode"] == "pvp" else "",
                "state": public_state,
                "newly_unlocked": newly,
            }
        )


async def handle_get_room_state(request: web.Request) -> web.Response:
    user = authenticate_request(request)
    code = request.match_info["code"].strip().upper()

    async with get_room_lock(code):
        room = db.get_room(code)
        if not room:
            return json_err("Комната не найдена.", status=404)

        state = room["state"]
        try:
            public_state = _attach_player_titles(get_public_state(state, user["user_id"]))
        except GameError as exc:
            return json_err(str(exc), status=403)

        newly = _pop_unseen_achievements(state, user["user_id"])
        if newly:
            db.update_room(code, state)

    return json_ok(
        {
            "code": code,
            "invite_link": build_invite_link(code) if state["mode"] == "pvp" else "",
            "state": public_state,
            "newly_unlocked": newly,
        }
    )


async def handle_room_action(request: web.Request) -> web.Response:
    user = authenticate_request(request)
    code = request.match_info["code"].strip().upper()
    try:
        body = await request.json()
    except Exception:
        return json_err("Некорректный JSON в запросе.")

    action = str(body.get("action", "")).strip()
    uid = str(body.get("uid", "")).strip()
    zone = str(body.get("zone", "")).strip()
    raw_choice = body.get("choice_idx", None)
    choice_idx = int(raw_choice) if isinstance(raw_choice, (int, float)) else None

    async with get_room_lock(code):
        room = db.get_room(code)
        if not room:
            return json_err("Комната не найдена.", status=404)

        state = room["state"]
        try:
            if action == "play":
                play_card(state, user["user_id"], uid, choice_idx=choice_idx)
            elif action == "play_all":
                play_all_cards(state, user["user_id"])
            elif action == "discard_hand":
                discard_hand_card(state, user["user_id"], uid)
            elif action == "sacrifice":
                sacrifice_card(state, user["user_id"], zone, uid)
            elif action == "buy":
                buy_market_card(state, user["user_id"], uid)
            elif action == "buy_staple":
                buy_staple_card(state, user["user_id"])
            elif action == "trash":
                trash_card(state, user["user_id"], zone, uid)
            elif action == "return_exiled":
                return_exiled_card(state, user["user_id"], uid)
            elif action == "destroy_location":
                destroy_opponent_location(state, user["user_id"], uid)
            elif action == "attack_location":
                attack_location(state, user["user_id"], uid)
            elif action == "attack_player":
                attack_player(state, user["user_id"])
            elif action == "end_turn":
                end_turn(state, user["user_id"])
            else:
                return json_err(f"Неизвестное действие: {action}")
        except GameError as exc:
            return json_err(str(exc))

        newly = process_match_progress(state, user["user_id"])
        db.update_room(code, state)
        public_state = _attach_player_titles(get_public_state(state, user["user_id"]))

        if state["mode"] == "pvp" and len(state["players"]) == 2:
            opp = next((p for p in state["players"] if p["user_id"] != user["user_id"]), None)
            if opp and opp["user_id"] > 0:
                if state["status"] == "finished":
                    asyncio.create_task(
                        notify_player_turn(
                            request.app,
                            opp["user_id"],
                            code,
                            f"Партия {code} завершена! Победитель: {user['name']}.",
                            force=True,
                        )
                    )
                elif action == "end_turn" and state["status"] == "active":
                    active_p = state["players"][state["active_idx"]]
                    if active_p["user_id"] == opp["user_id"]:
                        asyncio.create_task(
                            notify_player_turn(
                                request.app,
                                opp["user_id"],
                                code,
                                f"Твой ход в партии {code}! ({user['name']} завершил ход)",
                                force=False,
                            )
                        )

        return json_ok(
            {
                "code": code,
                "invite_link": build_invite_link(code) if state["mode"] == "pvp" else "",
                "state": public_state,
                "newly_unlocked": newly,
            }
        )


async def handle_surrender(request: web.Request) -> web.Response:
    user = authenticate_request(request)
    code = request.match_info["code"].strip().upper()

    async with get_room_lock(code):
        room = db.get_room(code)
        if not room:
            return json_err("Комната не найдена.", status=404)

        state = room["state"]
        me = next((p for p in state["players"] if p["user_id"] == user["user_id"]), None)
        if not me:
            return json_err("Вы не участвуете в этой партии.", status=403)

        if state["status"] == "waiting":
            state["status"] = "cancelled"
            state["log"].append(f"{me['name']} отменил(а) ожидание в комнате.")
        elif state["status"] == "active":
            opp = next((p for p in state["players"] if p["user_id"] != user["user_id"]), None)
            state["status"] = "finished"
            state["winner_id"] = opp["user_id"] if opp else None
            state["win_reason"] = "surrender"
            state["log"].append(f"{me['name']} сдаётся!")
            process_match_progress(state, user["user_id"])
            if state["mode"] == "pvp" and opp and opp["user_id"] > 0:
                asyncio.create_task(
                    notify_player_turn(
                        request.app,
                        opp["user_id"],
                        code,
                        f"Соперник ({me['name']}) сдался в партии {code}. Победа за тобой!",
                        force=True,
                    )
                )

        db.update_room(code, state)
        return json_ok(
            {
                "code": code,
                "state": _attach_player_titles(get_public_state(state, user["user_id"])),
                "newly_unlocked": [],
            }
        )




async def handle_dismiss_room(request: web.Request) -> web.Response:
    user = authenticate_request(request)
    code = request.match_info["code"].strip().upper()

    async with get_room_lock(code):
        room = db.get_room(code)
        if not room:
            return json_err("Комната не найдена.", status=404)

        state = room["state"]
        me = next((p for p in state["players"] if p["user_id"] == user["user_id"]), None)
        if not me:
            return json_err("Вы не участвуете в этой партии.", status=403)

        if state.get("status") in ("waiting", "active"):
            state["status"] = "cancelled"
            state.setdefault("log", []).append(f"{me['name']} удалил(а) партию из списка.")
            db.update_room(code, state)

    return json_ok({"dismissed": code})


async def handle_set_title(request: web.Request) -> web.Response:
    user = authenticate_request(request)
    try:
        body = await request.json()
    except Exception:
        body = {}

    title_id = str(body.get("title_id", "")).strip()
    unlocked_map = db.get_player_achievements(user["user_id"])
    if title_id:
        ach = ach_mod.ACHIEVEMENTS_BY_ID.get(title_id)
        if not ach or not ach.get("title"):
            return json_err("Такого титула не существует.")
        if title_id not in unlocked_map:
            return json_err("Сначала откройте это достижение.")

    db.set_player_title(user["user_id"], title_id)
    counters = db.get_player_counters(user["user_id"])
    ach_payload = ach_mod.build_player_achievements_payload(
        unlocked_map,
        counters,
        active_title_id=title_id,
    )
    return json_ok({"achievements": ach_payload})


async def handle_clear_rooms(request: web.Request) -> web.Response:
    user = authenticate_request(request)
    rooms = db.get_user_active_rooms(user["user_id"], limit=50)
    cleared = 0

    for r in rooms:
        code = str(r.get("code") or "").strip().upper()
        if not code:
            continue
        async with get_room_lock(code):
            room = db.get_room(code)
            if not room:
                continue
            state = room["state"]
            me = next((p for p in state["players"] if p["user_id"] == user["user_id"]), None)
            if not me:
                continue
            if state.get("status") in ("waiting", "active"):
                state["status"] = "cancelled"
                state.setdefault("log", []).append(f"{me['name']} очистил(а) список партий.")
                db.update_room(code, state)
                cleared += 1

    return json_ok({"cleared_count": cleared})


# --- Telegram Bot Long Polling ---


async def process_tg_update(session: aiohttp.ClientSession, update: dict[str, Any]) -> None:
    msg = update.get("message")
    if not msg:
        return
    chat = msg.get("chat") or {}
    if chat.get("type") != "private":
        return

    chat_id = chat.get("id")
    text = (msg.get("text") or "").strip()
    user_obj = msg.get("from") or {}
    if user_obj.get("id"):
        first = (user_obj.get("first_name") or "").strip()
        last = (user_obj.get("last_name") or "").strip()
        full = f"{first} {last}".strip() or user_obj.get("username") or "Игрок"
        db.upsert_player(int(user_obj["id"]), full, user_obj.get("username") or "")

    base_url = get_webapp_base_url()
    if not base_url:
        await tg_api_call(
            session,
            "sendMessage",
            {
                "chat_id": chat_id,
                "text": "На сервере ещё не настроена переменная WEBAPP_URL с HTTPS-доменом бота.",
            },
        )
        return

    join_code = ""
    if text.startswith("/start"):
        parts = text.split(maxsplit=1)
        if len(parts) > 1:
            arg = parts[1].strip()
            if arg.lower().startswith("join_"):
                join_code = arg[5:].strip().upper()
            elif arg.isalnum() and 4 <= len(arg) <= 8:
                join_code = arg.upper()

    if join_code:
        room = db.get_room(join_code)
        if not room:
            await tg_api_call(
                session,
                "sendMessage",
                {
                    "chat_id": chat_id,
                    "text": f"Комната {join_code} не найдена или уже закрыта.",
                    "reply_markup": {
                        "inline_keyboard": [
                            [{"text": "Открыть игровой стол", "web_app": {"url": base_url}}]
                        ]
                    },
                },
            )
            return

        open_url = build_room_webapp_url(base_url, join_code)
        await tg_api_call(
            session,
            "sendMessage",
            {
                "chat_id": chat_id,
                "text": (
                    f"Приглашение в дуэль (комната {join_code})\n\n"
                    "Нажми кнопку ниже, чтобы сесть за карточный стол:"
                ),
                "reply_markup": {
                    "inline_keyboard": [
                        [{"text": f"Войти в комнату {join_code}", "web_app": {"url": open_url}}]
                    ]
                },
            },
        )
        return

    await tg_api_call(
        session,
        "sendMessage",
        {
            "chat_id": chat_id,
            "text": (
                "Миры Безумия — тёмный карточный колодострой\n\n"
                "• Выборы эффектов ИЛИ, жертвы карт и комбо фракций\n"
                "• Очистка колоды и рынка, возврат изгнанных карт, разрушение локаций\n"
                "• Дуэли 1 на 1 с друзьями и партии против ИИ:"
            ),
            "reply_markup": {
                "inline_keyboard": [
                    [{"text": "Играть", "web_app": {"url": base_url}}]
                ]
            },
        },
    )


async def telegram_polling_worker(app: web.Application) -> None:
    if not BOT_TOKEN:
        logger.warning("BOT_TOKEN не задан — Telegram polling отключён.")
        return

    session: aiohttp.ClientSession = app["http_session"]
    me = await tg_api_call(session, "getMe", timeout_sec=10)
    if me:
        bot_info["username"] = me.get("username", "")
        bot_info["first_name"] = me.get("first_name", "Миры Безумия")
        logger.info("Telegram бот авторизован: @%s", bot_info["username"])

    base_url = get_webapp_base_url()
    if base_url:
        await tg_api_call(
            session,
            "setChatMenuButton",
            {
                "menu_button": {
                    "type": "web_app",
                    "text": "Играть",
                    "web_app": {"url": base_url},
                }
            },
        )

    offset = 0
    cleanup_counter = 0
    while True:
        try:
            updates = await tg_api_call(
                session,
                "getUpdates",
                {"offset": offset, "timeout": 25, "allowed_updates": ["message"]},
                timeout_sec=35,
            )
            if updates:
                for upd in updates:
                    offset = max(offset, int(upd["update_id"]) + 1)
                    await process_tg_update(session, upd)

            cleanup_counter += 1
            if cleanup_counter >= 120:
                cleanup_counter = 0
                deleted = db.cleanup_old_rooms(72)
                if deleted:
                    logger.info("Очищено старых партий: %s", deleted)
        except asyncio.CancelledError:
            break
        except Exception as exc:
            logger.error("Ошибка в цикле polling: %s", exc)
            await asyncio.sleep(3)


async def on_startup(app: web.Application) -> None:
    app["http_session"] = aiohttp.ClientSession()
    app["polling_task"] = asyncio.create_task(telegram_polling_worker(app))


async def on_cleanup(app: web.Application) -> None:
    task: asyncio.Task | None = app.get("polling_task")
    if task:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
    session: aiohttp.ClientSession | None = app.get("http_session")
    if session and not session.closed:
        await session.close()
    db.close()


def create_app() -> web.Application:
    global art_manifest, board_manifest, catalog_cards, catalogs_by_ruleset, ambient_audio_url, sfx_manifest
    art_manifest, board_manifest = optimize_assets()
    catalogs_by_ruleset = load_catalogs_by_ruleset()
    catalog_cards = catalogs_by_ruleset.get("classic", [])
    ambient_audio_url = find_ambient_audio()
    sfx_manifest = find_sfx_files()

    app = web.Application()
    app.on_startup.append(on_startup)
    app.on_cleanup.append(on_cleanup)

    app.router.add_get("/health", handle_health)
    app.router.add_get("/api/art-manifest", handle_art_manifest)
    app.router.add_get("/", handle_index)
    app.router.add_get("/api/bootstrap", handle_bootstrap)
    app.router.add_post("/api/profile/title", handle_set_title)
    app.router.add_post("/api/rooms/create", handle_create_room)
    app.router.add_post("/api/rooms/join", handle_join_room)
    app.router.add_get("/api/rooms/{code}/state", handle_get_room_state)
    app.router.add_post("/api/rooms/{code}/action", handle_room_action)
    app.router.add_post("/api/rooms/{code}/surrender", handle_surrender)
    app.router.add_post("/api/rooms/{code}/dismiss", handle_dismiss_room)
    app.router.add_post("/api/rooms/clear", handle_clear_rooms)

    if WEB_DIR.exists():
        app.router.add_static("/static/", path=str(WEB_DIR), name="static")

    return app


async def main() -> None:
    app = create_app()
    runner = web.AppRunner(app)
    await runner.setup()

    env_port = os.environ.get("PORT", "").strip()
    if env_port.isdigit():
        ports = [int(env_port)]
    else:
        ports = [8080, 8000]

    started_ports: list[int] = []
    for port in ports:
        try:
            site = web.TCPSite(runner, host="0.0.0.0", port=port)
            await site.start()
            started_ports.append(port)
        except OSError as exc:
            logger.warning("Не удалось занять порт %s: %s", port, exc)

    if not started_ports:
        raise RuntimeError("Не удалось запустить HTTP-сервер ни на одном порту.")

    logger.info("Сервер запущен на портах: %s", started_ports)
    try:
        while True:
            await asyncio.sleep(3600)
    except asyncio.CancelledError:
        pass
    finally:
        await runner.cleanup()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass