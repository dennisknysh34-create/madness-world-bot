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
import campaign as cmp_mod
import tutorial as tut_mod
from database import Database, STAT_BUCKET_LABELS, build_stats_breakdown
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
    use_draw,
    use_loot,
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
MENTOR_SRC_DIR = WEB_DIR / "mentor"
MENTOR_OPT_DIR = WEB_DIR / "mentor_opt"
VIDEO_DIR = WEB_DIR / "video"
CAMPAIGN_SRC_DIR = WEB_DIR / "campaign"
CAMPAIGN_OPT_DIR = WEB_DIR / "campaign_opt"

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
RAW_WEBAPP_URL = os.environ.get("WEBAPP_URL", "").strip().rstrip("/")
INIT_DATA_MAX_AGE_SEC = 86400


def _parse_id_set(*env_names: str) -> set[int]:
    out: set[int] = set()
    for name in env_names:
        raw = os.environ.get(name, "").strip()
        if not raw:
            continue
        for chunk in raw.replace(";", ",").split(","):
            s = chunk.strip()
            if s.lstrip("-").isdigit():
                out.add(int(s))
    return out


ADMIN_IDS: set[int] = _parse_id_set("ADMIN_IDS", "ADMIN_ID")
TESTER_IDS: set[int] = _parse_id_set("TESTER_IDS", "TESTER_ID")
AUTO_CLEANUP_ROOMS: bool = os.environ.get("AUTO_CLEANUP_ROOMS", "").strip().lower() in ("1", "true", "yes")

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
friend_invite_ts: dict[str, float] = {}
PLAYER_UPSERT_TTL_SEC = 300.0
PLAYER_TITLE_TTL_SEC = 300.0
_player_seen_cache: dict[int, tuple[float, str, str]] = {}
_player_title_cache: dict[int, tuple[float, dict[str, str]]] = {}
bot_info: dict[str, Any] = {"username": "", "first_name": "Миры Безумия"}
art_manifest: dict[str, str] = {}
board_manifest: dict[str, str] = {}
mentor_manifest: dict[str, str] = {}
ambient_audio_url: str = ""
music_tracks: dict[str, str] = {}
sfx_manifest: dict[str, str] = {}
intro_media: dict[str, str] = {}
campaign_portraits: dict[str, str] = {}
campaign_videos: dict[str, dict[str, str]] = {}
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
        "Собран каталог карт для галереи: %d карт",
        len(result.get(cards_db.DEFAULT_RULESET, [])),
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



def find_music_tracks() -> dict[str, str]:
    """Сканирует web/music/ (а также web/ambient.* и web/art/ambient.*) для контекстных саундтреков.
    Поддерживаемые ключи: ambient, lobby, battle, campaign, cmp_act1..cmp_act4, cmp_boss_p2.
    """
    audio_exts = {".mp3", ".ogg", ".m4a", ".wav"}
    tracks: dict[str, str] = {}

    music_dir = WEB_DIR / "music"
    if music_dir.exists() and music_dir.is_dir():
        for p in sorted(music_dir.iterdir(), key=lambda x: x.name.lower()):
            if p.is_file() and p.suffix.lower() in audio_exts:
                key = p.stem.lower()
                ver = int(p.stat().st_mtime)
                tracks[key] = f"/static/music/{quote(p.name)}?v={ver}"

    if "ambient" not in tracks:
        for folder in (WEB_DIR, ART_SRC_DIR):
            if not folder.exists():
                continue
            for ext in (".mp3", ".ogg", ".m4a", ".wav"):
                cand = folder / f"ambient{ext}"
                if cand.exists() and cand.is_file():
                    rel = cand.relative_to(WEB_DIR).as_posix()
                    ver = int(cand.stat().st_mtime)
                    tracks["ambient"] = f"/static/{quote(rel)}?v={ver}"
                    break
            if "ambient" in tracks:
                break

    if tracks:
        logger.info("Загружено саундтреков (%d): %s", len(tracks), sorted(tracks.keys()))
    return tracks


def find_ambient_audio() -> str:
    """Возвращает базовый ambient-трек для обратной совместимости."""
    tracks = find_music_tracks()
    return tracks.get("lobby") or tracks.get("ambient") or ""



def optimize_mentor_assets() -> dict[str, str]:
    """Сканирует web/mentor/ (и mentor_* в web/art/) и сжимает спрайты наставника в прозрачный WebP."""
    result: dict[str, str] = {}
    valid_exts = {".png", ".webp"}
    candidates: list[tuple[str, Path]] = []

    if MENTOR_SRC_DIR.exists():
        for p in sorted(MENTOR_SRC_DIR.iterdir(), key=lambda x: x.name.lower()):
            if p.is_file() and p.suffix.lower() in valid_exts:
                key = p.stem.lower().removeprefix("mentor_")
                candidates.append((key, p))

    if ART_SRC_DIR.exists():
        for p in sorted(ART_SRC_DIR.iterdir(), key=lambda x: x.name.lower()):
            if p.is_file() and p.suffix.lower() in valid_exts and p.stem.lower().startswith("mentor_"):
                key = p.stem.lower().removeprefix("mentor_")
                if not any(k == key for k, _ in candidates):
                    candidates.append((key, p))

    if not candidates:
        return result

    if Image is not None and ImageOps is not None:
        MENTOR_OPT_DIR.mkdir(parents=True, exist_ok=True)

    for key, src in candidates:
        src_mtime = int(src.stat().st_mtime)
        if Image is not None and ImageOps is not None:
            dst = MENTOR_OPT_DIR / f"{key}.webp"
            try:
                need_build = (not dst.exists()) or (dst.stat().st_mtime < src.stat().st_mtime)
                if need_build:
                    with Image.open(src) as img:
                        img = ImageOps.exif_transpose(img)
                        if img.mode != "RGBA":
                            img = img.convert("RGBA")
                        img.thumbnail((480, 640), Image.Resampling.LANCZOS)
                        img.save(dst, format="WEBP", quality=86, method=4)
                ver = int(dst.stat().st_mtime)
                result[key] = f"/static/mentor_opt/{quote(dst.name)}?v={ver}"
                continue
            except Exception as exc:
                logger.warning("Не удалось сжать спрайт наставника %s: %s", src.name, exc)

        rel = src.relative_to(WEB_DIR).as_posix()
        result[key] = f"/static/{quote(rel)}?v={src_mtime}"

    if result:
        logger.info("Загружено спрайтов наставника: %s", list(result.keys()))
    return result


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


def find_intro_video() -> dict[str, str]:
    """Ищет вступительный ролик intro.mp4/.webm и постер intro_poster.webp/.jpg/.png в web/video/ или web/."""
    info: dict[str, str] = {}
    search_dirs = [VIDEO_DIR, WEB_DIR]
    for folder in search_dirs:
        if not folder.exists():
            continue
        for ext in (".mp4", ".webm"):
            cand = folder / f"intro{ext}"
            if cand.exists() and cand.is_file():
                rel = cand.relative_to(WEB_DIR).as_posix()
                ver = int(cand.stat().st_mtime)
                info["url"] = f"/static/{quote(rel)}?v={ver}"
                break
        if "url" in info:
            break
    if "url" in info:
        for folder in search_dirs:
            if not folder.exists():
                continue
            for ext in (".webp", ".jpg", ".jpeg", ".png"):
                cand = folder / f"intro_poster{ext}"
                if cand.exists() and cand.is_file():
                    rel = cand.relative_to(WEB_DIR).as_posix()
                    ver = int(cand.stat().st_mtime)
                    info["poster"] = f"/static/{quote(rel)}?v={ver}"
                    break
            if "poster" in info:
                break
        logger.info("Найден вступительный ролик: %s", info)
    return info


def optimize_campaign_portraits() -> dict[str, str]:
    """Сканирует web/campaign/ (boss_*.png/.webp/.jpg) и сжимает портреты боссов в WebP."""
    result: dict[str, str] = {}
    if not CAMPAIGN_SRC_DIR.exists():
        return result
    valid_exts = {".png", ".webp", ".jpg", ".jpeg"}
    files = sorted(
        (p for p in CAMPAIGN_SRC_DIR.iterdir() if p.is_file() and p.suffix.lower() in valid_exts),
        key=lambda p: p.name.lower(),
    )
    if not files:
        return result
    if Image is not None and ImageOps is not None:
        CAMPAIGN_OPT_DIR.mkdir(parents=True, exist_ok=True)
    for src in files:
        key = src.stem.lower()
        src_mtime = int(src.stat().st_mtime)
        if Image is not None and ImageOps is not None:
            dst = CAMPAIGN_OPT_DIR / f"{key}.webp"
            try:
                if (not dst.exists()) or (dst.stat().st_mtime < src.stat().st_mtime):
                    with Image.open(src) as img:
                        img = ImageOps.exif_transpose(img)
                        if img.mode not in ("RGB", "RGBA"):
                            img = img.convert("RGBA")
                        img.thumbnail((512, 640), Image.Resampling.LANCZOS)
                        img.save(dst, format="WEBP", quality=84, method=4)
                ver = int(dst.stat().st_mtime)
                result[key] = f"/static/campaign_opt/{quote(dst.name)}?v={ver}"
                continue
            except Exception as exc:
                logger.warning("Не удалось сжать портрет босса %s: %s", src.name, exc)
        rel = src.relative_to(WEB_DIR).as_posix()
        result[key] = f"/static/{quote(rel)}?v={src_mtime}"
    if result:
        logger.info("Загружено портретов боссов кампании: %s", list(result.keys()))
    return result


def find_campaign_videos() -> dict[str, dict[str, str]]:
    """Ищет ролики актов (ch1_act1.mp4/.webm и т.д.) и постеры в web/video/."""
    result: dict[str, dict[str, str]] = {}
    if not VIDEO_DIR.exists():
        return result
    for act in cmp_mod.CHAPTER_1["acts"]:
        vkey = str(act["video_key"])
        entry: dict[str, str] = {}
        for ext in (".mp4", ".webm"):
            cand = VIDEO_DIR / f"{vkey}{ext}"
            if cand.exists() and cand.is_file():
                rel = cand.relative_to(WEB_DIR).as_posix()
                entry["url"] = f"/static/{quote(rel)}?v={int(cand.stat().st_mtime)}"
                break
        if "url" in entry:
            for ext in (".webp", ".jpg", ".jpeg", ".png"):
                pcand = VIDEO_DIR / f"{vkey}_poster{ext}"
                if pcand.exists() and pcand.is_file():
                    rel = pcand.relative_to(WEB_DIR).as_posix()
                    entry["poster"] = f"/static/{quote(rel)}?v={int(pcand.stat().st_mtime)}"
                    break
            result[vkey] = entry
    if result:
        logger.info("Найдены ролики кампании: %s", list(result.keys()))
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

    raw_photo = str(user_obj.get("photo_url") or "").strip()
    photo_url = raw_photo[:500] if raw_photo.startswith(("https://", "http://")) else ""
    return {
        "user_id": int(user_obj["id"]),
        "name": full_name[:35],
        "username": (user_obj.get("username") or "").strip(),
        "photo_url": photo_url,
    }


def _sync_player_if_needed(user: dict[str, Any], force: bool = False) -> None:
    uid = int(user["user_id"])
    name = user["name"]
    username = user["username"]
    now = time.time()
    cached = _player_seen_cache.get(uid)
    if not force and cached is not None:
        ts, prev_name, prev_user = cached
        if (now - ts) < PLAYER_UPSERT_TTL_SEC and prev_name == name and prev_user == username:
            return
    db.upsert_player(uid, name, username)
    _player_seen_cache[uid] = (now, name, username)


def authenticate_request(request: web.Request, *, sync_db: bool = False) -> dict[str, Any]:
    init_data = request.headers.get("X-Telegram-Init-Data", "").strip()
    user = verify_telegram_init_data(init_data)
    if sync_db:
        _sync_player_if_needed(user, force=True)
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


async def tg_api_call_ex(
    session: aiohttp.ClientSession,
    method: str,
    payload: dict[str, Any] | None = None,
    timeout_sec: int = 15,
) -> tuple[Any, str]:
    if not BOT_TOKEN:
        return None, "На сервере не задан BOT_TOKEN."
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/{method}"
    try:
        async with session.post(
            url,
            json=payload or {},
            timeout=aiohttp.ClientTimeout(total=timeout_sec),
        ) as resp:
            data = await resp.json(content_type=None)
            if not data.get("ok"):
                desc = str(data.get("description") or "Telegram API error")
                logger.warning("Telegram API %s error: %s", method, desc)
                return None, desc
            return data.get("result"), ""
    except Exception as exc:
        logger.warning("Telegram API %s exception: %s", method, exc)
        return None, str(exc)


async def tg_api_call(
    session: aiohttp.ClientSession,
    method: str,
    payload: dict[str, Any] | None = None,
    timeout_sec: int = 15,
) -> dict[str, Any] | None:
    res, _ = await tg_api_call_ex(session, method, payload, timeout_sec=timeout_sec)
    return res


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


def _get_cached_title_meta(user_id: int) -> dict[str, str]:
    if user_id <= 0:
        return {"id": "", "label": "", "tier": "", "icon": ""}
    now = time.time()
    cached = _player_title_cache.get(user_id)
    if cached is not None and (now - cached[0]) < PLAYER_TITLE_TTL_SEC:
        return cached[1]
    st = db.get_player_stats(user_id)
    meta = ach_mod.get_title_meta(st.get("title_id"))
    _player_title_cache[user_id] = (now, meta)
    return meta


def _attach_player_titles(public_state: dict[str, Any], raw_state: dict[str, Any] | None = None) -> dict[str, Any]:
    me = public_state.get("me")
    if me and int(me.get("user_id") or 0) > 0:
        tm = _get_cached_title_meta(int(me["user_id"]))
        me["title"] = tm["label"]
        me["title_tier"] = tm["tier"]
        me["title_icon"] = tm["icon"]
    opp = public_state.get("opponent")
    if opp and int(opp.get("user_id") or 0) > 0 and not opp.get("is_bot"):
        tm = _get_cached_title_meta(int(opp["user_id"]))
        opp["title"] = tm["label"]
        opp["title_tier"] = tm["tier"]
        opp["title_icon"] = tm["icon"]
    elif opp:
        opp["title"] = ""
        opp["title_tier"] = ""
        opp["title_icon"] = ""
    if raw_state is not None and raw_state.get("mode") == "tutorial":
        public_state["tutorial"] = tut_mod.get_tutorial_payload(raw_state)
    elif raw_state is not None and raw_state.get("mode") == "campaign":
        public_state["campaign"] = cmp_mod.get_campaign_public_payload(raw_state, campaign_portraits, campaign_videos)
    return public_state


def _pop_unseen_achievements(state: dict[str, Any], user_id: int) -> list[dict[str, Any]]:
    unseen_map = state.setdefault("unseen_achievements", {})
    key = str(user_id)
    return list(unseen_map.pop(key, []) or [])


def process_match_progress(state: dict[str, Any], viewer_id: int) -> list[dict[str, Any]]:
    """Фиксирует финал партии (если завершилась) и проверяет достижения Balance 2.0."""
    if state.get("mode") == "campaign":
        if state.get("status") == "finished" and not state.get("stats_recorded"):
            state["stats_recorded"] = True
            winner_id = int(state.get("winner_id") or 0)
            cmp = state.get("campaign") or {}
            if winner_id > 0 and winner_id == int(viewer_id) and cmp:
                act_id = int(cmp.get("act_id", 1))
                diff = str(cmp.get("difficulty", "normal"))
                prog, first_time = cmp_mod.record_campaign_victory(
                    db,
                    winner_id,
                    act_id,
                    diff,
                )
                if first_time and diff == "nightmare":
                    cmp["board_unlocked_now"] = True
                elif first_time and diff == "normal":
                    cmp["cards_unlocked_now"] = len(cmp_mod.CAMPAIGN_REWARD_CARDS.get(act_id, []))
                unlocked_cmp = ach_mod.evaluate_campaign_achievements(db, winner_id, prog)
                if unlocked_cmp:
                    bucket = state.setdefault("unseen_achievements", {}).setdefault(str(winner_id), [])
                    seen_ids = {x["id"] for x in bucket}
                    for it in unlocked_cmp:
                        if it["id"] not in seen_ids:
                            bucket.append(it)
                            seen_ids.add(it["id"])
        return _pop_unseen_achievements(state, viewer_id)

    if state.get("mode") == "tutorial":
        if state.get("status") == "finished" and not state.get("stats_recorded"):
            state["stats_recorded"] = True
            winner_id = int(state.get("winner_id") or 0)
            if winner_id > 0 and winner_id == int(viewer_id):
                lid = tut_mod.normalize_lesson_id(state.get("tutorial_lesson", 1))
                unlocked_tut = ach_mod.evaluate_tutorial_achievements(db, winner_id, lid)
                if unlocked_tut:
                    bucket = state.setdefault("unseen_achievements", {}).setdefault(str(winner_id), [])
                    seen_ids = {x["id"] for x in bucket}
                    for it in unlocked_tut:
                        if it["id"] not in seen_ids:
                            bucket.append(it)
                            seen_ids.add(it["id"])
        return _pop_unseen_achievements(state, viewer_id)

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
        diff = str(state.get("bot_difficulty") or "normal") if is_solo else "pvp"
        db.record_game_result(winner_id, loser_id, is_solo, bot_difficulty=diff)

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
    db_ok = await asyncio.to_thread(db.ping)
    return json_ok(
        {
            "status": "running",
            "bot": bot_info.get("username", ""),
            "db_backend": db.backend,
            "db_ok": db_ok,
            "arts_loaded": len(art_manifest),
            "boards_loaded": len(board_manifest),
            "intro_video_loaded": bool(intro_media.get("url")),
            "music_tracks_loaded": len(music_tracks),
            "catalog_cards": len(catalog_cards),
            "missing_arts": [
                c["card_id"] for c in catalog_cards if c["card_id"] not in art_manifest
            ],
        }
    )


async def handle_art_manifest(request: web.Request) -> web.Response:
    return json_ok(
        {
            "arts": art_manifest,
            "boards": board_manifest,
            "mentor": mentor_manifest,
            "catalog": catalog_cards,
            "catalogs": catalogs_by_ruleset,
            "rulesets": cards_db.RULESETS,
            "ambient_url": ambient_audio_url,
            "music_tracks": music_tracks,
            "sfx_urls": sfx_manifest,
            "intro_video": intro_media,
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

    def _load_bootstrap() -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], list[dict[str, Any]], dict[str, Any], int, list[dict[str, Any]]]:
        _sync_player_if_needed(user, force=True)
        uid = user["user_id"]
        st_row = db.get_player_stats(uid)
        title_id = str(st_row.get("title_id") or "")
        _player_title_cache[uid] = (time.time(), ach_mod.get_title_meta(title_id))
        unlocked = db.get_player_achievements(uid)
        cnts = db.get_player_counters(uid)
        cmp_prog = cmp_mod.load_campaign_progress(db, uid)
        cmp_ov = cmp_mod.build_campaign_overview(cmp_prog, campaign_portraits, campaign_videos)
        pending_toasts: list[dict[str, Any]] = []
        # Ретро-синхронизация ачивок Главы I для игроков, уже прошедших акты до v35
        cmp_norm_d = int(cmp_ov.get("normal_done", 0))
        cmp_nm_d = int(cmp_ov.get("nightmare_done", 0))
        if (
            cmp_norm_d > int(cnts.get("cmp_ch1_normal_done", 0))
            or cmp_nm_d > int(cnts.get("cmp_ch1_nightmare_done", 0))
            or (cmp_norm_d >= 1 and "cmp_ch1_first" not in unlocked)
            or (cmp_norm_d >= 4 and "cmp_ch1_normal" not in unlocked)
            or (cmp_nm_d >= 4 and "cmp_ch1_nightmare" not in unlocked)
        ):
            retro_cmp = ach_mod.evaluate_campaign_achievements(db, uid, cmp_prog)
            cnts["cmp_ch1_normal_done"] = cmp_norm_d
            cnts["cmp_ch1_nightmare_done"] = cmp_nm_d
            if retro_cmp:
                unlocked = db.get_player_achievements(uid)
                pending_toasts.extend(retro_cmp)
        stats_bd = build_stats_breakdown(st_row, cnts)
        ach_p = ach_mod.build_player_achievements_payload(unlocked, cnts, active_title_id=title_id)
        rooms = db.get_user_active_rooms(uid, limit=15)
        tut_prog = {
            "1": bool(int(cnts.get("tut_1_done", 0)) >= 1),
            "2": bool(int(cnts.get("tut_2_done", 0)) >= 1),
            "3": bool(int(cnts.get("tut_3_done", 0)) >= 1),
            "completed": sum(1 for k in (1, 2, 3) if int(cnts.get(f"tut_{k}_done", 0)) >= 1),
            "total": 3,
        }
        friends_cnt = db.count_friends(uid)
        pending_ids = db.pop_achievement_notifications(uid)
        seen_toast_ids = {t["id"] for t in pending_toasts}
        for aid in pending_ids:
            if aid in unlocked and aid not in seen_toast_ids:
                item = ach_mod.build_achievement_toast_item(aid)
                if item:
                    pending_toasts.append(item)
                    seen_toast_ids.add(aid)
        return st_row, stats_bd, ach_p, rooms, tut_prog, friends_cnt, pending_toasts, cmp_ov

    stats, stats_breakdown, ach_payload, active_rooms, tut_progress, friends_count, pending_toasts, campaign_overview = await asyncio.to_thread(_load_bootstrap)
    return json_ok(
        {
            "user": user,
            "stats": stats,
            "stats_breakdown": stats_breakdown,
            "achievements": ach_payload,
            "newly_unlocked": pending_toasts,
            "tutorial_progress": tut_progress,
            "campaign": campaign_overview,
            "friends_count": friends_count,
            "active_rooms": active_rooms,
            "bot_username": bot_info.get("username", ""),
            "arts": art_manifest,
            "boards": board_manifest,
            "mentor": mentor_manifest,
            "catalog": catalog_cards,
            "catalogs": catalogs_by_ruleset,
            "rulesets": cards_db.RULESETS,
            "ambient_url": ambient_audio_url,
            "music_tracks": music_tracks,
            "sfx_urls": sfx_manifest,
            "intro_video": intro_media,
        }
    )


async def handle_campaign_overview(request: web.Request) -> web.Response:
    user = authenticate_request(request)

    def _load_cmp() -> dict[str, Any]:
        prog = cmp_mod.load_campaign_progress(db, user["user_id"])
        return cmp_mod.build_campaign_overview(prog, campaign_portraits, campaign_videos)

    overview = await asyncio.to_thread(_load_cmp)
    return json_ok({"campaign": overview})


async def handle_create_room(request: web.Request) -> web.Response:
    user = authenticate_request(request)
    try:
        body = await request.json()
    except Exception:
        body = {}

    mode = str(body.get("mode", "solo")).strip().lower()
    if mode not in ("solo", "pvp", "tutorial", "campaign"):
        return json_err("Неверный режим игры.")

    difficulty = str(body.get("difficulty", "normal")).strip().lower()
    if mode == "campaign":
        difficulty = cmp_mod.normalize_campaign_diff(difficulty)
    elif difficulty not in ("easy", "normal", "hard", "madness"):
        difficulty = "normal"

    lesson_id = tut_mod.normalize_lesson_id(body.get("lesson_id", 1))
    act_id = cmp_mod.normalize_act_id(body.get("act_id", 1))
    ruleset = cards_db.normalize_ruleset(body.get("ruleset"))

    def _create_sync() -> tuple[str, dict[str, Any] | None, str]:
        _sync_player_if_needed(user)
        if mode == "campaign":
            cprog = cmp_mod.load_campaign_progress(db, user["user_id"])
            unlocked_ok, lock_msg = cmp_mod.is_act_unlocked(cprog, act_id, difficulty)
            if not unlocked_ok:
                return "", None, lock_msg or "Этот акт кампании ещё закрыт."
        new_code = generate_room_code()
        if mode == "tutorial":
            st = tut_mod.create_tutorial_state(new_code, lesson_id, user["user_id"], user["name"])
        elif mode == "campaign":
            st = cmp_mod.create_campaign_state(new_code, act_id, difficulty, user["user_id"], user["name"], ruleset=ruleset)
        else:
            st = create_game_state(
                new_code,
                mode,
                user["user_id"],
                user["name"],
                bot_difficulty=difficulty,
                ruleset=ruleset,
            )
        db.create_room(new_code, mode, user["user_id"], st)
        pub = _attach_player_titles(get_public_state(st, user["user_id"]), st)
        return new_code, pub, ""

    code, public_state, create_err = await asyncio.to_thread(_create_sync)
    if create_err or public_state is None:
        return json_err(create_err or "Не удалось создать партию.", status=403)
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
        def _join_sync() -> tuple[dict[str, Any] | None, str, dict[str, Any] | None, list[dict[str, Any]], bool, int | None, str]:
            _sync_player_if_needed(user)
            rm = db.get_room(code)
            if not rm:
                return None, "", None, [], False, None, "Комната с таким кодом не найдена."
            st = rm["state"]
            prev = st["status"]
            try:
                st = join_game_state(st, user["user_id"], user["name"])
            except GameError as exc:
                return None, "", None, [], False, None, str(exc)
            friends_added = False
            friends_cnt: int | None = None
            if prev == "waiting" and st.get("status") == "active" and st.get("mode") == "pvp" and st.get("players"):
                host_id = int(st["players"][0]["user_id"])
                guest_id = int(user["user_id"])
                if host_id > 0 and guest_id > 0 and host_id != guest_id:
                    friends_added = db.add_friend(host_id, guest_id)
                    friends_cnt = db.count_friends(guest_id)
            unseen = _pop_unseen_achievements(st, user["user_id"])
            db.update_room(code, st)
            pub = _attach_player_titles(get_public_state(st, user["user_id"]), st)
            return st, prev, pub, unseen, friends_added, friends_cnt, ""

        state, prev_status, public_state, newly, friends_added, friends_cnt, err_msg = await asyncio.to_thread(_join_sync)
        if err_msg or state is None or public_state is None:
            status_code = 404 if err_msg == "Комната с таким кодом не найдена." else 400
            return json_err(err_msg or "Ошибка входа в комнату.", status=status_code)

        if prev_status == "waiting" and state["status"] == "active":
            host_id = int(state["players"][0]["user_id"])
            if host_id != user["user_id"]:
                active_p = state["players"][state["active_idx"]]
                turn_hint = (
                    "Твой первый ход!"
                    if active_p["user_id"] == host_id
                    else f"Первым ходит {active_p['name']}."
                )
                friend_note = "\nВы теперь в списке друзей." if friends_added else ""
                asyncio.create_task(
                    notify_player_turn(
                        request.app,
                        host_id,
                        code,
                        f"{user['name']} вошёл(ла) в комнату {code}! {turn_hint}{friend_note}",
                        force=True,
                    )
                )

        resp_payload: dict[str, Any] = {
            "code": code,
            "invite_link": build_invite_link(code) if state["mode"] == "pvp" else "",
            "state": public_state,
            "newly_unlocked": newly,
            "friends_added": friends_added,
        }
        if friends_cnt is not None:
            resp_payload["friends_count"] = friends_cnt
        return json_ok(resp_payload)


async def handle_get_room_state(request: web.Request) -> web.Response:
    user = authenticate_request(request)
    code = request.match_info["code"].strip().upper()

    async with get_room_lock(code):
        def _poll_sync() -> tuple[dict[str, Any] | None, dict[str, Any] | None, list[dict[str, Any]], str, int]:
            rm = db.get_room(code)
            if not rm:
                return None, None, [], "Комната не найдена.", 404
            st = rm["state"]
            try:
                pub = _attach_player_titles(get_public_state(st, user["user_id"]), st)
            except GameError as exc:
                return None, None, [], str(exc), 403
            unseen = _pop_unseen_achievements(st, user["user_id"])
            if unseen:
                db.update_room(code, st)
            return st, pub, unseen, "", 200

        state, public_state, newly, err_msg, err_code = await asyncio.to_thread(_poll_sync)
        if err_msg or state is None or public_state is None:
            return json_err(err_msg or "Ошибка состояния комнаты.", status=err_code)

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
    raw_auto = body.get("auto_attack", True)
    auto_attack = True if raw_auto is None else bool(raw_auto)

    async with get_room_lock(code):
        def _action_sync() -> tuple[dict[str, Any] | None, dict[str, Any] | None, list[dict[str, Any]], str, int]:
            _sync_player_if_needed(user)
            rm = db.get_room(code)
            if not rm:
                return None, None, [], "Комната не найдена.", 404
            st = rm["state"]
            try:
                if st.get("mode") == "tutorial":
                    tut_mod.execute_tutorial_action(
                        st,
                        user["user_id"],
                        action,
                        uid=uid,
                        zone=zone,
                        choice_idx=choice_idx,
                        auto_attack=auto_attack,
                    )
                elif action == "play":
                    play_card(st, user["user_id"], uid, choice_idx=choice_idx)
                elif action == "play_all":
                    play_all_cards(st, user["user_id"])
                elif action == "discard_hand":
                    discard_hand_card(st, user["user_id"], uid)
                elif action == "use_draw":
                    use_draw(st, user["user_id"])
                elif action == "use_loot":
                    use_loot(st, user["user_id"])
                elif action == "sacrifice":
                    sacrifice_card(st, user["user_id"], zone, uid)
                elif action == "buy":
                    buy_market_card(st, user["user_id"], uid)
                elif action == "buy_staple":
                    buy_staple_card(st, user["user_id"])
                elif action == "trash":
                    trash_card(st, user["user_id"], zone, uid)
                elif action == "return_exiled":
                    return_exiled_card(st, user["user_id"], uid)
                elif action == "destroy_location":
                    destroy_opponent_location(st, user["user_id"], uid)
                elif action == "attack_location":
                    attack_location(st, user["user_id"], uid)
                elif action == "attack_player":
                    attack_player(st, user["user_id"])
                elif action == "end_turn":
                    end_turn(st, user["user_id"], auto_attack=auto_attack)
                else:
                    return None, None, [], f"Неизвестное действие: {action}", 400
            except GameError as exc:
                return None, None, [], str(exc), 400

            unseen = process_match_progress(st, user["user_id"])
            db.update_room(code, st)
            pub = _attach_player_titles(get_public_state(st, user["user_id"]), st)
            return st, pub, unseen, "", 200

        state, public_state, newly, err_msg, err_code = await asyncio.to_thread(_action_sync)
        if err_msg or state is None or public_state is None:
            return json_err(err_msg or "Ошибка действия.", status=err_code)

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
        def _surrender_sync() -> tuple[dict[str, Any] | None, dict[str, Any] | None, dict[str, Any] | None, str, int]:
            rm = db.get_room(code)
            if not rm:
                return None, None, None, "Комната не найдена.", 404
            st = rm["state"]
            me_p = next((p for p in st["players"] if p["user_id"] == user["user_id"]), None)
            if not me_p:
                return None, None, None, "Вы не участвуете в этой партии.", 403
            opp_p = None
            if st["status"] == "waiting":
                st["status"] = "cancelled"
                st["log"].append(f"{me_p['name']} отменил(а) ожидание в комнате.")
            elif st["status"] == "active":
                opp_p = next((p for p in st["players"] if p["user_id"] != user["user_id"]), None)
                st["status"] = "finished"
                st["winner_id"] = opp_p["user_id"] if opp_p else None
                st["win_reason"] = "surrender"
                st["log"].append(f"{me_p['name']} сдаётся!")
                process_match_progress(st, user["user_id"])
            db.update_room(code, st)
            pub = _attach_player_titles(get_public_state(st, user["user_id"]), st)
            return st, pub, opp_p, "", 200

        state, public_state, opp, err_msg, err_code = await asyncio.to_thread(_surrender_sync)
        if err_msg or state is None or public_state is None:
            return json_err(err_msg or "Ошибка сдачи.", status=err_code)

        if state["mode"] == "pvp" and opp and opp["user_id"] > 0:
            asyncio.create_task(
                notify_player_turn(
                    request.app,
                    opp["user_id"],
                    code,
                    f"Соперник ({user['name']}) сдался в партии {code}. Победа за тобой!",
                    force=True,
                )
            )
        return json_ok({"code": code, "state": public_state, "newly_unlocked": []})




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

    def _title_sync() -> tuple[dict[str, Any] | None, str]:
        unlocked_map = db.get_player_achievements(user["user_id"])
        if title_id:
            ach = ach_mod.ACHIEVEMENTS_BY_ID.get(title_id)
            if not ach or not ach.get("title"):
                return None, "Такого титула не существует."
            if title_id not in unlocked_map:
                return None, "Сначала откройте это достижение."
        db.set_player_title(user["user_id"], title_id)
        _player_title_cache[user["user_id"]] = (time.time(), ach_mod.get_title_meta(title_id))
        counters = db.get_player_counters(user["user_id"])
        return ach_mod.build_player_achievements_payload(unlocked_map, counters, active_title_id=title_id), ""

    ach_payload, err_msg = await asyncio.to_thread(_title_sync)
    if err_msg or ach_payload is None:
        return json_err(err_msg or "Не удалось обновить титул.")
    return json_ok({"achievements": ach_payload})


async def handle_profile_stats(request: web.Request) -> web.Response:
    user = authenticate_request(request)

    def _load_stats() -> tuple[dict[str, Any], dict[str, Any]]:
        uid = user["user_id"]
        st_row = db.get_player_stats(uid)
        cnts = db.get_player_counters(uid)
        return st_row, build_stats_breakdown(st_row, cnts)

    stats, breakdown = await asyncio.to_thread(_load_stats)
    return json_ok({"stats": stats, "stats_breakdown": breakdown})


async def handle_recent_games(request: web.Request) -> web.Response:
    user = authenticate_request(request)
    games = await asyncio.to_thread(db.get_user_recent_finished_rooms, user["user_id"], 3)
    return json_ok({"games": games})


def _enrich_friend_row(item: dict[str, Any]) -> dict[str, Any]:
    tm = ach_mod.get_title_meta(item.get("title_id"))
    return {
        "user_id": int(item["user_id"]),
        "name": str(item.get("name") or "Игрок"),
        "username": str(item.get("username") or ""),
        "title": tm["label"],
        "title_tier": tm["tier"],
        "title_icon": tm["icon"],
    }


def _load_friends_bundle(user_id: int) -> dict[str, Any]:
    friends = [_enrich_friend_row(r) for r in db.get_friends(user_id)]
    recent = [_enrich_friend_row(r) for r in db.get_recent_pvp_opponents(user_id, limit=8)]
    return {"friends": friends, "recent_opponents": recent, "friends_count": len(friends)}


def _humanize_tg_send_error(err: str) -> str:
    low = (err or "").lower()
    if "blocked" in low:
        return "Игрок заблокировал бота — отправь ссылку или код вручную."
    if "chat not found" in low or "initiate conversation" in low:
        return "Игрок ещё не нажимал /start в боте — отправь ссылку вручную."
    if "deactivated" in low:
        return "Аккаунт Telegram недоступен."
    if "bot_token" in low:
        return "На сервере не настроен BOT_TOKEN."
    return "Telegram не доставил сообщение — отправь ссылку или код вручную."


async def handle_get_friends(request: web.Request) -> web.Response:
    user = authenticate_request(request)
    bundle = await asyncio.to_thread(_load_friends_bundle, user["user_id"])
    return json_ok(bundle)


async def handle_add_friend(request: web.Request) -> web.Response:
    user = authenticate_request(request)
    try:
        body = await request.json()
    except Exception:
        body = {}

    identifier = str(body.get("identifier", "")).strip()
    if not identifier:
        return json_err("Введите @username или Telegram ID друга.")

    def _add_sync() -> tuple[dict[str, Any] | None, str]:
        _sync_player_if_needed(user)
        target = db.find_player_by_identifier(identifier)
        if not target:
            return None, (
                f"Игрок «{identifier}» пока не найден. "
                "Друг должен хотя бы раз открыть бота (/start) — после этого его можно добавить."
            )
        fid = int(target["user_id"])
        if fid <= 0:
            return None, "Нельзя добавить бота в друзья."
        if fid == int(user["user_id"]):
            return None, "Себя в список друзей добавить нельзя."
        added = db.add_friend(int(user["user_id"]), fid)
        bundle = _load_friends_bundle(int(user["user_id"]))
        bundle["added"] = added
        bundle["target"] = _enrich_friend_row(target)
        return bundle, ""

    bundle, err = await asyncio.to_thread(_add_sync)
    if err or bundle is None:
        return json_err(err or "Не удалось добавить друга.", status=404 if "не найден" in err else 400)
    return json_ok(bundle)


async def handle_remove_friend(request: web.Request) -> web.Response:
    user = authenticate_request(request)
    try:
        body = await request.json()
    except Exception:
        body = {}

    raw_fid = body.get("friend_id")
    if raw_fid is None or not str(raw_fid).lstrip("-").isdigit():
        return json_err("Неверный ID друга.")
    fid = int(raw_fid)

    def _rem_sync() -> dict[str, Any]:
        removed = db.remove_friend(int(user["user_id"]), fid)
        bundle = _load_friends_bundle(int(user["user_id"]))
        bundle["removed"] = removed
        return bundle

    bundle = await asyncio.to_thread(_rem_sync)
    return json_ok(bundle)


async def handle_invite_friend(request: web.Request) -> web.Response:
    user = authenticate_request(request)
    try:
        body = await request.json()
    except Exception:
        body = {}

    raw_fid = body.get("friend_id")
    if raw_fid is None or not str(raw_fid).lstrip("-").isdigit():
        return json_err("Неверный ID друга.")
    friend_id = int(raw_fid)
    if friend_id <= 0 or friend_id == int(user["user_id"]):
        return json_err("Выберите другого игрока для приглашения.")

    existing_code = str(body.get("room_code") or "").strip().upper()
    ruleset = cards_db.normalize_ruleset(body.get("ruleset"))

    throttle_key = f"{user['user_id']}:{friend_id}:{existing_code or 'NEW'}"
    now = time.time()
    prev_ts = friend_invite_ts.get(throttle_key, 0.0)
    cooldown = 25.0 if existing_code else 10.0
    if (now - prev_ts) < cooldown:
        wait_s = max(1, int(cooldown - (now - prev_ts)))
        return json_err(f"Вы уже отправляли приглашение. Подождите {wait_s} сек.")

    def _prepare_room() -> tuple[dict[str, Any] | None, str, dict[str, Any] | None, bool, str, int]:
        _sync_player_if_needed(user)
        target = db.find_player_by_identifier(str(friend_id))
        if not target:
            return None, "", None, False, "Игрок не найден в базе.", 404

        if existing_code:
            rm = db.get_room(existing_code)
            if not rm:
                return None, "", None, False, "Комната не найдена или уже закрыта.", 404
            st = rm["state"]
            if st.get("mode") != "pvp" or st.get("status") != "waiting":
                return None, "", None, False, "В эту комнату уже нельзя пригласить соперника.", 400
            if not any(int(p.get("user_id") or 0) == int(user["user_id"]) for p in st.get("players", [])):
                return None, "", None, False, "Вы не участвуете в этой комнате.", 403
            pub = _attach_player_titles(get_public_state(st, user["user_id"]), st)
            return target, existing_code, pub, False, "", 200

        new_code = generate_room_code()
        st = create_game_state(
            new_code,
            "pvp",
            user["user_id"],
            user["name"],
            ruleset=ruleset,
        )
        db.create_room(new_code, "pvp", user["user_id"], st)
        pub = _attach_player_titles(get_public_state(st, user["user_id"]), st)
        return target, new_code, pub, True, "", 200

    target, code, public_state, created_new, err_msg, err_code = await asyncio.to_thread(_prepare_room)
    if err_msg or target is None or public_state is None:
        return json_err(err_msg or "Не удалось создать приглашение.", status=err_code)

    base_url = get_webapp_base_url(request)
    open_url = build_room_webapp_url(base_url, code)
    inv_link = build_invite_link(code)
    sent = False
    send_error = ""

    session: aiohttp.ClientSession | None = request.app.get("http_session")
    if not BOT_TOKEN:
        send_error = "На сервере не настроен BOT_TOKEN."
    elif session is None or session.closed:
        send_error = "Telegram-сессия временно недоступна."
    elif not open_url:
        send_error = "На сервере не настроена ссылка WEBAPP_URL."
    else:
        payload = {
            "chat_id": friend_id,
            "text": (
                f"⚔️ Вызов на дуэль в «Миры Безумия»\n\n"
                f"{user['name']} приглашает тебя сыграть 1 на 1.\n"
                f"Код комнаты: {code}\n\n"
                "Нажми кнопку ниже, чтобы сразу зайти за стол:"
            ),
            "reply_markup": {
                "inline_keyboard": [
                    [{"text": f"Войти в комнату {code}", "web_app": {"url": open_url}}]
                ]
            },
        }
        res_tg, raw_err = await tg_api_call_ex(session, "sendMessage", payload, timeout_sec=10)
        if res_tg is not None:
            sent = True
            friend_invite_ts[throttle_key] = now
        else:
            send_error = _humanize_tg_send_error(raw_err)

    return json_ok(
        {
            "code": code,
            "created_new": created_new,
            "invite_link": inv_link,
            "state": public_state,
            "target": _enrich_friend_row(target),
            "sent": sent,
            "send_error": send_error,
        }
    )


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

BOT_COMMANDS_PUBLIC: list[dict[str, str]] = [
    {"command": "start", "description": "Открыть игру «Миры Безумия»"},
    {"command": "stats", "description": "Моя статистика по режимам"},
    {"command": "myid", "description": "Мой Telegram ID и роль"},
]

BOT_COMMANDS_TESTER: list[dict[str, str]] = [
    *BOT_COMMANDS_PUBLIC,
    {"command": "reset_stats", "description": "Сбросить свою статистику"},
]

BOT_COMMANDS_ADMIN: list[dict[str, str]] = [
    {"command": "start", "description": "Открыть игру «Миры Безумия»"},
    {"command": "users", "description": "Уникальные игроки и активность за 7 дней"},
    {"command": "stats", "description": "Статистика (своя или игрока)"},
    {"command": "myid", "description": "Мой Telegram ID и роль"},
    {"command": "reset_stats", "description": "Сбросить статистику игрока"},
    {"command": "grant_ach", "description": "Выдать достижение игроку"},
    {"command": "revoke_ach", "description": "Отозвать достижение игрока"},
    {"command": "grant_pioneer", "description": "Выдать «Первопроходца Аркхэма»"},
    {"command": "revoke_pioneer", "description": "Отозвать «Первопроходца»"},
    {"command": "pioneers", "description": "Список «Первопроходцев»"},
    {"command": "grant_mentor", "description": "Выдать «Говяжьего ментора»"},
    {"command": "revoke_mentor", "description": "Отозвать «Говяжьего ментора»"},
    {"command": "mentors", "description": "Список «Говяжьих менторов»"},
]

_synced_role_command_chats: set[int] = set()


async def sync_chat_role_commands(session: aiohttp.ClientSession, user_id: int) -> None:
    if user_id <= 0 or user_id in _synced_role_command_chats:
        return
    if user_id in ADMIN_IDS:
        cmds = BOT_COMMANDS_ADMIN
    elif user_id in TESTER_IDS:
        cmds = BOT_COMMANDS_TESTER
    else:
        return
    res = await tg_api_call(
        session,
        "setMyCommands",
        {
            "commands": cmds,
            "scope": {"type": "chat", "chat_id": user_id},
        },
        timeout_sec=10,
    )
    if res is not None:
        _synced_role_command_chats.add(user_id)


async def sync_bot_commands(session: aiohttp.ClientSession) -> None:
    await tg_api_call(
        session,
        "setMyCommands",
        {"commands": BOT_COMMANDS_PUBLIC, "scope": {"type": "default"}},
        timeout_sec=10,
    )
    await tg_api_call(
        session,
        "setMyCommands",
        {"commands": BOT_COMMANDS_PUBLIC, "scope": {"type": "all_private_chats"}},
        timeout_sec=10,
    )
    for uid in sorted(TESTER_IDS - ADMIN_IDS):
        await sync_chat_role_commands(session, uid)
    for uid in sorted(ADMIN_IDS):
        await sync_chat_role_commands(session, uid)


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

    sender_id = int(user_obj.get("id") or 0)
    cmd_parts = text.split()
    cmd_head = cmd_parts[0].split("@")[0].lower() if cmd_parts else ""

    is_admin = bool(ADMIN_IDS) and sender_id in ADMIN_IDS
    is_tester = bool(TESTER_IDS) and sender_id in TESTER_IDS

    if is_admin or is_tester:
        await sync_chat_role_commands(session, sender_id)

    if cmd_head == "/users":
        if not is_admin:
            await tg_api_call(
                session,
                "sendMessage",
                {"chat_id": chat_id, "text": "Эта команда доступна только администратору бота."},
            )
            return

        days = 7
        if len(cmd_parts) >= 2:
            raw_days = cmd_parts[1].strip()
            if not raw_days.isdigit() or not (1 <= int(raw_days) <= 365):
                await tg_api_call(
                    session,
                    "sendMessage",
                    {"chat_id": chat_id, "text": "Использование: /users или /users <дней от 1 до 365>"},
                )
                return
            days = int(raw_days)

        aud = await asyncio.to_thread(db.get_audience_stats, days)
        by_mode = aud.get("by_mode") or {}
        mode_labels = [
            ("solo", "Соло (ИИ)"),
            ("campaign", "Кампания"),
            ("pvp", "PvP 1 на 1"),
            ("tutorial", "Обучение"),
        ]
        lines = [
            "📊 Аудитория «Миров Безумия»",
            "",
            "Всего за всё время:",
            f"• Уникальных пользователей в базе: {aud['total_users']}",
            f"• Хотя бы раз играли партию: {aud['ever_played']}",
            "",
            f"За последние {aud['days']} дн.:",
            f"• Уникальных игравших: {aud['played_period']}",
            f"• Заходили в бота / игру: {aud['seen_period']}",
            f"• Партий: {aud['total_rooms_period']} (завершено: {aud['finished_rooms_period']})",
        ]
        for m_key, m_label in mode_labels:
            info = by_mode.get(m_key) or {"players": 0, "rooms": 0, "finished": 0}
            lines.append(f"  — {m_label}: {info['players']} игр. · {info['rooms']} парт.")
        lines.extend(
            [
                "",
                f"За последние 24 ч.: играли {aud['played_24h']} · заходили {aud['seen_24h']}",
                "",
                "Период можно менять: /users 1, /users 14, /users 30",
            ]
        )
        await tg_api_call(
            session,
            "sendMessage",
            {"chat_id": chat_id, "text": "\n".join(lines)},
        )
        return

    if cmd_head == "/myid":
        uname = (user_obj.get("username") or "").strip()
        parts_myid = [f"Твой Telegram ID: {sender_id}"]
        if uname:
            parts_myid.append(f"Username: @{uname}")
        if is_admin and is_tester:
            parts_myid.append("Роль: администратор и тестировщик")
        elif is_admin:
            parts_myid.append("Роль: администратор")
        elif is_tester:
            parts_myid.append("Роль: тестировщик")
        await tg_api_call(
            session,
            "sendMessage",
            {"chat_id": chat_id, "text": "\n".join(parts_myid)},
        )
        return

    def _normalize_reset_scope(raw_scope: str) -> str:
        s = (raw_scope or "all").strip().lower()
        aliases = {
            "all": "all", "все": "all", "всё": "all", "полностью": "all",
            "easy": "easy", "новичок": "easy", "легкий": "easy", "лёгкий": "easy",
            "normal": "normal", "обычный": "normal", "нормальный": "normal", "средний": "normal",
            "hard": "hard", "мастер": "hard", "сложный": "hard",
            "madness": "madness", "безумие": "madness", "безумный": "madness",
            "pvp": "pvp", "пвп": "pvp", "дуэль": "pvp",
        }
        return aliases.get(s, "")

    def _format_stats_text(label: str, st_row: dict[str, Any], bd: dict[str, Any]) -> str:
        solo_w = int(st_row.get("solo_wins", 0))
        pvp_w = int(st_row.get("wins", 0))
        losses = int(st_row.get("losses", 0))
        tot_g = solo_w + pvp_w + losses
        wr = f"{round(((solo_w + pvp_w) / tot_g) * 100)}%" if tot_g > 0 else "—"
        cur_s = int(st_row.get("win_streak", 0))
        best_s = int(st_row.get("best_win_streak", 0))
        lines = [
            f"Статистика: {label}",
            f"Итого: В {solo_w + pvp_w} (ИИ: {solo_w}, PvP: {pvp_w}) · П {losses} · WR {wr}",
            f"Серия: {cur_s} · Лучшая: {best_s}",
            "",
            "По режимам:",
        ]
        for r in bd.get("rows", []):
            r_wr = f"{r['winrate']}%" if r.get("winrate") is not None else "—"
            r_st = f" (лучш. серия {r['best_streak']})" if r.get("best_streak", 0) > 0 else ""
            lines.append(f"• {r['label']}: В {r['wins']} / П {r['losses']} · {r_wr}{r_st}")
        if bd.get("has_legacy_untracked"):
            lines.append("")
            lines.append("Примечание: часть прежних партий учтена только в общих итогах (до обновления).")
        return "\n".join(lines)

    if cmd_head == "/stats":
        if len(cmd_parts) >= 2:
            if not is_admin:
                await tg_api_call(
                    session,
                    "sendMessage",
                    {"chat_id": chat_id, "text": "Просмотр чужой статистики доступен только администратору бота."},
                )
                return
            t_arg = cmd_parts[1].strip()
            target_p = (
                await asyncio.to_thread(db.find_player_by_identifier, str(sender_id))
                if t_arg.lower() == "me"
                else await asyncio.to_thread(db.find_player_by_identifier, t_arg)
            )
            if not target_p:
                await tg_api_call(
                    session,
                    "sendMessage",
                    {"chat_id": chat_id, "text": f"Игрок «{t_arg}» не найден в базе."},
                )
                return
            t_uid = int(target_p["user_id"])
            t_label = f"{target_p['name']}" + (f" (@{target_p['username']})" if target_p["username"] else "") + f" [ID {t_uid}]"
        else:
            t_uid = sender_id
            t_label = f"{user_obj.get('first_name') or 'Игрок'}" + (f" (@{user_obj['username']})" if user_obj.get("username") else "")

        def _get_st_sync() -> tuple[dict[str, Any], dict[str, Any]]:
            sr = db.get_player_stats(t_uid)
            cs = db.get_player_counters(t_uid)
            return sr, build_stats_breakdown(sr, cs)

        sr, bd = await asyncio.to_thread(_get_st_sync)
        await tg_api_call(
            session,
            "sendMessage",
            {"chat_id": chat_id, "text": _format_stats_text(t_label, sr, bd)},
        )
        return

    if cmd_head == "/reset_stats":
        if not is_admin and not is_tester:
            await tg_api_call(
                session,
                "sendMessage",
                {"chat_id": chat_id, "text": "Эта команда доступна только администратору или тестировщику бота."},
            )
            return

        if len(cmd_parts) < 2:
            if is_admin:
                usage = (
                    "Использование:\n"
                    "/reset_stats <user_id | @username | me> — сбросить всю боевую статистику\n"
                    "/reset_stats <user_id | @username | me> <easy|normal|hard|madness|pvp> — сбросить один режим\n"
                    "/reset_stats <all|easy|normal|hard|madness|pvp> — быстро сбросить себе\n\n"
                    "Логи игр в базе, ачивки, титулы и обучение сохраняются."
                )
            else:
                usage = (
                    "Сброс собственной статистики тестировщика:\n"
                    "/reset_stats all — сбросить всю боевую статистику\n"
                    "/reset_stats <easy|normal|hard|madness|pvp> — сбросить один режим\n"
                    "(Можно по-русски: новичок, обычный, мастер, безумие, пвп)\n\n"
                    "Логи игр в базе, ачивки, титулы и обучение сохраняются."
                )
            await tg_api_call(session, "sendMessage", {"chat_id": chat_id, "text": usage})
            return

        sender_uname_low = (user_obj.get("username") or "").strip().lower()
        target_arg = ""
        raw_scope = "all"

        if len(cmd_parts) == 2:
            arg1 = cmd_parts[1].strip()
            arg1_low = arg1.lower()
            scope_try = (
                _normalize_reset_scope(arg1)
                if (not arg1.startswith("@") and not arg1.lstrip("-").isdigit())
                else ""
            )
            if arg1_low == "me":
                target_arg = "me"
                raw_scope = "all"
            elif scope_try:
                target_arg = "me"
                raw_scope = arg1
            else:
                target_arg = arg1
                raw_scope = "all"
        else:
            target_arg = cmd_parts[1].strip()
            raw_scope = cmd_parts[2].strip()

        scope = _normalize_reset_scope(raw_scope)
        if not scope:
            await tg_api_call(
                session,
                "sendMessage",
                {
                    "chat_id": chat_id,
                    "text": (
                        f"Неизвестный режим: «{raw_scope}».\n"
                        "Доступно: all, easy (новичок), normal (обычный), hard (мастер), madness (безумие), pvp."
                    ),
                },
            )
            return

        if target_arg.lower() == "me":
            target_player = await asyncio.to_thread(db.find_player_by_identifier, str(sender_id))
        else:
            is_self_arg = (
                (target_arg.lstrip("-").isdigit() and int(target_arg) == sender_id)
                or (bool(sender_uname_low) and target_arg.lstrip("@").strip().lower() == sender_uname_low)
            )
            if not is_admin and not is_self_arg:
                await tg_api_call(
                    session,
                    "sendMessage",
                    {"chat_id": chat_id, "text": "Тестировщикам доступен сброс только собственной статистики."},
                )
                return
            target_player = await asyncio.to_thread(db.find_player_by_identifier, target_arg)

        if not target_player:
            await tg_api_call(
                session,
                "sendMessage",
                {
                    "chat_id": chat_id,
                    "text": f"Игрок «{target_arg}» не найден в базе. Попроси его зайти в бота или укажи числовой Telegram ID.",
                },
            )
            return

        t_uid = int(target_player["user_id"])
        if not is_admin and t_uid != sender_id:
            await tg_api_call(
                session,
                "sendMessage",
                {"chat_id": chat_id, "text": "Тестировщикам доступен сброс только собственной статистики."},
            )
            return

        t_label = f"{target_player['name']}" + (f" (@{target_player['username']})" if target_player["username"] else "") + f" [ID {t_uid}]"
        res = await asyncio.to_thread(db.reset_player_stats, t_uid, scope, sender_id)

        b_row = res["before"]
        a_row = res["after"]
        b_tot_w = int(b_row.get("solo_wins", 0)) + int(b_row.get("wins", 0))
        b_tot_l = int(b_row.get("losses", 0))
        a_tot_w = int(a_row.get("solo_wins", 0)) + int(a_row.get("wins", 0))
        a_tot_l = int(a_row.get("losses", 0))

        if scope == "all":
            header = f"Боевая статистика полностью сброшена: {t_label}"
            detail = (
                f"Было: В {b_tot_w} / П {b_tot_l} (серия {b_row.get('win_streak', 0)}, лучш. {b_row.get('best_win_streak', 0)})\n"
                "Стало: В 0 / П 0 (серия 0, лучш. 0)"
            )
            note = "Логи игр в базе, история последних партий, ачивки, титулы и обучение сохранены (снимок записан в stats_reset_log)."
        else:
            sc_lbl = STAT_BUCKET_LABELS[scope]
            header = f"Сброшена статистика «{sc_lbl}»: {t_label}"
            detail = (
                f"Вычтено из «{sc_lbl}»: В {res['removed_wins']} / П {res['removed_losses']}\n"
                f"Общие итоги: В {b_tot_w} / П {b_tot_l} → В {a_tot_w} / П {a_tot_l}"
            )
            note = "Логи игр, остальные режимы, общие серии, ачивки, титулы и обучение сохранены (снимок записан в stats_reset_log)."

        await tg_api_call(
            session,
            "sendMessage",
            {"chat_id": chat_id, "text": f"{header}\n\n{detail}\n\n{note}"},
        )
        return

    special_grant_cmds: dict[str, tuple[str, str]] = {
        "/grant_pioneer": ("grant", "arkham_pioneer"),
        "/revoke_pioneer": ("revoke", "arkham_pioneer"),
        "/pioneers": ("list", "arkham_pioneer"),
        "/grant_mentor": ("grant", "beef_mentor"),
        "/revoke_mentor": ("revoke", "beef_mentor"),
        "/mentors": ("list", "beef_mentor"),
    }

    if cmd_head in special_grant_cmds or cmd_head in ("/grant_ach", "/revoke_ach"):
        if not is_admin:
            await tg_api_call(
                session,
                "sendMessage",
                {
                    "chat_id": chat_id,
                    "text": "Эта команда доступна только администратору бота.",
                },
            )
            return

        if cmd_head in special_grant_cmds:
            op_kind, ach_id = special_grant_cmds[cmd_head]
            target_arg = cmd_parts[1].strip() if len(cmd_parts) >= 2 else ""
        else:
            op_kind = "grant" if cmd_head == "/grant_ach" else "revoke"
            if len(cmd_parts) < 3:
                specials = [a for a in ach_mod.ACHIEVEMENTS if a.get("manual_only")]
                spec_lines = "\n".join(f"• {a['id']} — {a['name']} (титул: «{a['title']}»)" for a in specials)
                usage = (
                    "Использование:\n"
                    "/grant_ach <user_id | @username> <ach_id> — выдать ачивку с уведомлением\n"
                    "/revoke_ach <user_id | @username> <ach_id> — отозвать ачивку\n\n"
                    "Быстрые команды:\n"
                    "/grant_pioneer, /revoke_pioneer, /pioneers\n"
                    "/grant_mentor, /revoke_mentor, /mentors\n\n"
                    f"Особые ачивки:\n{spec_lines}"
                )
                await tg_api_call(session, "sendMessage", {"chat_id": chat_id, "text": usage})
                return
            target_arg = cmd_parts[1].strip()
            ach_id = cmd_parts[2].strip().lower()

        ach_obj = ach_mod.ACHIEVEMENTS_BY_ID.get(ach_id)
        if not ach_obj:
            await tg_api_call(
                session,
                "sendMessage",
                {"chat_id": chat_id, "text": f"Достижение «{ach_id}» не найдено."},
            )
            return

        ach_icon = str(ach_obj.get("icon") or "🏆")
        ach_name = str(ach_obj.get("name") or ach_id)
        ach_desc = str(ach_obj.get("desc") or "")
        ach_title = str(ach_obj.get("title") or "")

        if op_kind == "list":
            holders = await asyncio.to_thread(db.list_achievement_holders, ach_id)
            label_hdr = f"«{ach_title}»" if ach_title else f"«{ach_name}»"
            if not holders:
                reply = f"Достижение {label_hdr} пока никому не выдано."
            else:
                lines = [f"{ach_icon} Обладатели {label_hdr}:"]
                for h in holders:
                    u_part = f" (@{h['username']})" if h["username"] else ""
                    eq_part = " [надето]" if h["title_id"] == ach_id else ""
                    lines.append(f"• {h['name']}{u_part} — ID {h['user_id']}{eq_part}")
                reply = "\n".join(lines)
            await tg_api_call(session, "sendMessage", {"chat_id": chat_id, "text": reply})
            return

        if not target_arg:
            if ach_id == "beef_mentor":
                usage = (
                    "Использование:\n"
                    "/grant_mentor <user_id или @username>\n"
                    "/revoke_mentor <user_id или @username>\n"
                    "/mentors — список обладателей"
                )
            else:
                usage = (
                    "Использование:\n"
                    "/grant_pioneer <user_id или @username>\n"
                    "/revoke_pioneer <user_id или @username>\n"
                    "/pioneers — список обладателей"
                )
            await tg_api_call(session, "sendMessage", {"chat_id": chat_id, "text": usage})
            return

        target_player = await asyncio.to_thread(db.find_player_by_identifier, target_arg)
        if not target_player and target_arg.lstrip("-").isdigit() and int(target_arg) > 0:
            tid = int(target_arg)
            if op_kind == "grant":
                await asyncio.to_thread(db.upsert_player, tid, f"Игрок {tid}", "")
                target_player = {"user_id": tid, "name": f"Игрок {tid}", "username": "", "title_id": ""}

        if not target_player:
            await tg_api_call(
                session,
                "sendMessage",
                {
                    "chat_id": chat_id,
                    "text": f"Игрок «{target_arg}» не найден в базе. Попроси его зайти в бота или укажи числовой Telegram ID.",
                },
            )
            return

        t_uid = int(target_player["user_id"])
        t_label = f"{target_player['name']}" + (f" (@{target_player['username']})" if target_player["username"] else "") + f" [ID {t_uid}]"

        if op_kind == "grant":
            def _grant_sync() -> tuple[bool, bool]:
                unlocked_now = db.unlock_achievements(t_uid, [ach_id])
                was_new_local = bool(unlocked_now)
                auto_equipped = False
                if ach_title and not target_player.get("title_id"):
                    db.set_player_title(t_uid, ach_id)
                    auto_equipped = True
                if was_new_local:
                    db.queue_achievement_notification(t_uid, ach_id)
                _player_title_cache.pop(t_uid, None)
                return was_new_local, auto_equipped

            was_new, auto_eq = await asyncio.to_thread(_grant_sync)

            notify_status = ""
            if was_new:
                base_u = get_webapp_base_url()
                dm_lines = [
                    f"{ach_icon} Получено новое достижение!",
                    "",
                    f"«{ach_name}»",
                ]
                if ach_desc:
                    dm_lines.append(ach_desc)
                if ach_title:
                    dm_lines.append("")
                    if auto_eq:
                        dm_lines.append(f"Титул «{ach_title}» уже надет в твоём профиле.")
                    else:
                        dm_lines.append(f"Награда: титул «{ach_title}» (можно надеть во вкладке «Ачивки»).")
                dm_payload: dict[str, Any] = {
                    "chat_id": t_uid,
                    "text": "\n".join(dm_lines),
                }
                if base_u:
                    dm_payload["reply_markup"] = {
                        "inline_keyboard": [
                            [{"text": "Открыть «Миры Безумия»", "web_app": {"url": base_u}}]
                        ]
                    }
                dm_res, dm_err = await tg_api_call_ex(session, "sendMessage", dm_payload, timeout_sec=10)
                if dm_res is not None:
                    notify_status = "\nУведомление от бота отправлено игроку (+ всплывашка при входе в игру)."
                else:
                    notify_status = f"\nВсплывашка в игре поставлена в очередь. ЛС не доставлено: {_humanize_tg_send_error(dm_err)}"

            status_line = "Достижение выдано!" if was_new else "Достижение уже было открыто у игрока."
            if ach_title:
                eq_line = (
                    f"\nТитул «{ach_title}» автоматически надет в профиле."
                    if auto_eq
                    else f"\nТитул «{ach_title}» доступен во вкладке «Ачивки»."
                )
            else:
                eq_line = ""
            await tg_api_call(
                session,
                "sendMessage",
                {
                    "chat_id": chat_id,
                    "text": f"{ach_icon} {ach_name}\n{t_label}\n{status_line}{eq_line}{notify_status}",
                },
            )
            return

        if op_kind == "revoke":
            def _revoke_sync() -> bool:
                removed = db.revoke_achievement(t_uid, ach_id)
                _player_title_cache.pop(t_uid, None)
                return removed

            removed = await asyncio.to_thread(_revoke_sync)
            msg_txt = (
                f"Достижение «{ach_name}» отозвано у {t_label}."
                if removed
                else f"У {t_label} не было достижения «{ach_name}»."
            )
            await tg_api_call(session, "sendMessage", {"chat_id": chat_id, "text": msg_txt})
            return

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

    await sync_bot_commands(session)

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

            if AUTO_CLEANUP_ROOMS:
                cleanup_counter += 1
                if cleanup_counter >= 120:
                    cleanup_counter = 0
                    deleted = db.cleanup_old_rooms(72, allow_delete=True)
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


@web.middleware
async def api_json_error_middleware(request: web.Request, handler: Any) -> web.StreamResponse:
    try:
        return await handler(request)
    except web.HTTPException:
        raise
    except Exception as exc:
        logger.exception("Unhandled error on %s %s", request.method, request.path)
        if request.path.startswith("/api/"):
            return json_err(f"Внутренняя ошибка сервера ({type(exc).__name__}).", status=500)
        raise


def create_app() -> web.Application:
    global art_manifest, board_manifest, mentor_manifest, catalog_cards, catalogs_by_ruleset, ambient_audio_url, music_tracks, sfx_manifest, intro_media, campaign_portraits, campaign_videos
    art_manifest, board_manifest = optimize_assets()
    cmp_fbs = cmp_mod.get_campaign_art_fallbacks()
    for _ in range(3):
        changed = False
        for cmp_cid, fb_cid in cmp_fbs.items():
            if cmp_cid not in art_manifest and fb_cid in art_manifest:
                art_manifest[cmp_cid] = art_manifest[fb_cid]
                changed = True
        if not changed:
            break
    mentor_manifest = optimize_mentor_assets()
    catalogs_by_ruleset = load_catalogs_by_ruleset()
    catalog_cards = catalogs_by_ruleset.get(cards_db.DEFAULT_RULESET, [])
    music_tracks = find_music_tracks()
    ambient_audio_url = music_tracks.get("lobby") or music_tracks.get("ambient") or ""
    sfx_manifest = find_sfx_files()
    intro_media = find_intro_video()
    campaign_portraits = optimize_campaign_portraits()
    campaign_videos = find_campaign_videos()

    app = web.Application(middlewares=[api_json_error_middleware])
    app.on_startup.append(on_startup)
    app.on_cleanup.append(on_cleanup)

    app.router.add_get("/health", handle_health)
    app.router.add_get("/api/art-manifest", handle_art_manifest)
    app.router.add_get("/", handle_index)
    app.router.add_get("/api/bootstrap", handle_bootstrap)
    app.router.add_get("/api/campaign", handle_campaign_overview)
    app.router.add_post("/api/profile/title", handle_set_title)
    app.router.add_get("/api/profile/stats", handle_profile_stats)
    app.router.add_get("/api/profile/recent_games", handle_recent_games)
    app.router.add_get("/api/friends", handle_get_friends)
    app.router.add_post("/api/friends/add", handle_add_friend)
    app.router.add_post("/api/friends/remove", handle_remove_friend)
    app.router.add_post("/api/friends/invite", handle_invite_friend)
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
