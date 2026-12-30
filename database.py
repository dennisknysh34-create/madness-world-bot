from __future__ import annotations

import json
import logging
import os
import sqlite3
import threading
import time
from typing import Any, Callable, TypeVar
from urllib.parse import urlparse

try:
    import psycopg2
    import psycopg2.extras
except ImportError:
    psycopg2 = None  # type: ignore[assignment]

try:
    import psycopg
    import psycopg.rows
except ImportError:
    psycopg = None  # type: ignore[assignment]

logger = logging.getLogger("cthulhu-deck.db")

T = TypeVar("T")

AI_DIFF_BUCKETS: tuple[str, ...] = ("easy", "normal", "hard", "madness")
STAT_BUCKETS: tuple[str, ...] = ("easy", "normal", "hard", "madness", "pvp")
STAT_BUCKET_LABELS: dict[str, str] = {
    "easy": "Новичок",
    "normal": "Обычный",
    "hard": "Мастер",
    "madness": "Безумие",
    "pvp": "PvP 1 на 1",
}


def build_stats_breakdown(stats_row: dict[str, Any], counters: dict[str, int]) -> dict[str, Any]:
    """Собирает разбивку побед/поражений/винрейта/серий по каждой сложности ИИ и PvP."""
    rows: list[dict[str, Any]] = []
    tracked_solo_wins = 0
    tracked_pvp_wins = 0
    tracked_losses = 0

    for key in STAT_BUCKETS:
        w = max(0, int(counters.get(f"stat_{key}_wins", 0)))
        l = max(0, int(counters.get(f"stat_{key}_losses", 0)))
        st = max(0, int(counters.get(f"stat_{key}_streak", 0)))
        bst = max(0, int(counters.get(f"stat_{key}_best_streak", 0)))
        games = w + l
        wr = round((w / games) * 100) if games > 0 else None
        if key == "pvp":
            tracked_pvp_wins += w
        else:
            tracked_solo_wins += w
        tracked_losses += l
        rows.append(
            {
                "key": key,
                "label": STAT_BUCKET_LABELS[key],
                "wins": w,
                "losses": l,
                "games": games,
                "winrate": wr,
                "streak": st,
                "best_streak": bst,
            }
        )

    total_solo = max(0, int(stats_row.get("solo_wins", 0)))
    total_pvp = max(0, int(stats_row.get("wins", 0)))
    total_losses = max(0, int(stats_row.get("losses", 0)))
    has_legacy = (
        total_solo > tracked_solo_wins
        or total_pvp > tracked_pvp_wins
        or total_losses > tracked_losses
    )
    return {
        "rows": rows,
        "tracked_solo_wins": tracked_solo_wins,
        "tracked_pvp_wins": tracked_pvp_wins,
        "tracked_losses": tracked_losses,
        "has_legacy_untracked": has_legacy,
    }


def _normalize_pg_url(raw_url: str) -> str:
    url = raw_url.strip()
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://") :]
    return url


def _safe_pg_target(url: str) -> str:
    try:
        parsed = urlparse(url)
        host = parsed.hostname or "unknown"
        port = f":{parsed.port}" if parsed.port else ""
        dbname = (parsed.path or "").lstrip("/") or "default"
        return f"{host}{port}/{dbname}"
    except Exception:
        return "postgresql"


class Database:
    def __init__(self, db_path: str | None = None, database_url: str | None = None) -> None:
        raw_url = (
            database_url
            if database_url is not None
            else os.environ.get("DATABASE_URL", "")
        ).strip()
        self.database_url = _normalize_pg_url(raw_url) if raw_url else ""
        self.db_path = db_path or os.environ.get("DB_PATH", "data/game.db")
        self.is_postgres = bool(self.database_url)
        self.backend = "postgresql" if self.is_postgres else "sqlite"

        self._lock = threading.Lock()
        self._pg_conn: Any = None
        self._pg_driver: str = ""

        if self.is_postgres:
            if psycopg2 is not None:
                self._pg_driver = "psycopg2"
            elif psycopg is not None:
                self._pg_driver = "psycopg"
            else:
                raise RuntimeError(
                    "Задан DATABASE_URL, но не установлен драйвер PostgreSQL "
                    "(добавьте psycopg2-binary в requirements.txt)."
                )
            logger.info(
                "Инициализация PostgreSQL (%s, драйвер %s)",
                _safe_pg_target(self.database_url),
                self._pg_driver,
            )
        else:
            parent = os.path.dirname(self.db_path)
            if parent:
                os.makedirs(parent, exist_ok=True)
            logger.info("Инициализация SQLite (%s)", self.db_path)

        self.init_db()

    def _q(self, query: str) -> str:
        return query.replace("?", "%s") if self.is_postgres else query

    def _connect_sqlite(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=15)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        return conn

    def _close_pg_locked(self) -> None:
        if self._pg_conn is not None:
            try:
                self._pg_conn.close()
            except Exception:
                pass
            self._pg_conn = None

    def _get_pg_conn_locked(self) -> Any:
        if self._pg_conn is not None:
            is_closed = bool(getattr(self._pg_conn, "closed", 0))
            if not is_closed:
                return self._pg_conn
            self._close_pg_locked()

        if self._pg_driver == "psycopg2":
            self._pg_conn = psycopg2.connect(
                self.database_url,
                connect_timeout=10,
                keepalives=1,
                keepalives_idle=30,
                keepalives_interval=10,
                keepalives_count=5,
            )
        else:
            self._pg_conn = psycopg.connect(
                self.database_url,
                connect_timeout=10,
                row_factory=psycopg.rows.dict_row,
            )
        return self._pg_conn

    def _is_pg_conn_error(self, exc: Exception) -> bool:
        if self._pg_driver == "psycopg2" and psycopg2 is not None:
            return isinstance(exc, (psycopg2.OperationalError, psycopg2.InterfaceError))
        if self._pg_driver == "psycopg" and psycopg is not None:
            return isinstance(exc, (psycopg.OperationalError, psycopg.InterfaceError))
        return False

    def _run(self, fn: Callable[[Any], T]) -> T:
        if not self.is_postgres:
            with self._connect_sqlite() as conn:
                cur = conn.cursor()
                return fn(cur)

        with self._lock:
            last_exc: Exception | None = None
            for attempt in range(2):
                conn = self._get_pg_conn_locked()
                try:
                    if self._pg_driver == "psycopg2":
                        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
                    else:
                        cur = conn.cursor()
                    try:
                        res = fn(cur)
                    finally:
                        cur.close()
                    conn.commit()
                    return res
                except Exception as exc:
                    last_exc = exc
                    try:
                        conn.rollback()
                    except Exception:
                        pass
                    if attempt == 0 and self._is_pg_conn_error(exc):
                        logger.warning("Соединение с PostgreSQL оборвалось (%s), переподключаюсь...", exc)
                        self._close_pg_locked()
                        continue
                    raise
            assert last_exc is not None
            raise last_exc

    def ping(self) -> bool:
        try:
            def _check(cur: Any) -> int:
                cur.execute("SELECT 1 AS ok")
                row = cur.fetchone()
                return int(row["ok"]) if row else 0

            return self._run(_check) == 1
        except Exception as exc:
            logger.warning("Проверка БД не удалась: %s", exc)
            return False

    def close(self) -> None:
        with self._lock:
            self._close_pg_locked()

    def init_db(self) -> None:
        if self.is_postgres:
            statements = [
                """
                CREATE TABLE IF NOT EXISTS players (
                    user_id BIGINT PRIMARY KEY,
                    name TEXT NOT NULL,
                    username TEXT DEFAULT '',
                    wins INTEGER DEFAULT 0,
                    losses INTEGER DEFAULT 0,
                    solo_wins INTEGER DEFAULT 0,
                    win_streak INTEGER DEFAULT 0,
                    best_win_streak INTEGER DEFAULT 0,
                    title_id TEXT DEFAULT '',
                    updated_at DOUBLE PRECISION NOT NULL
                )
                """,
                "ALTER TABLE players ADD COLUMN IF NOT EXISTS win_streak INTEGER DEFAULT 0",
                "ALTER TABLE players ADD COLUMN IF NOT EXISTS best_win_streak INTEGER DEFAULT 0",
                "ALTER TABLE players ADD COLUMN IF NOT EXISTS title_id TEXT DEFAULT ''",
                """
                CREATE TABLE IF NOT EXISTS rooms (
                    code TEXT PRIMARY KEY,
                    mode TEXT NOT NULL,
                    status TEXT NOT NULL,
                    host_id BIGINT NOT NULL,
                    guest_id BIGINT,
                    winner_id BIGINT,
                    state_json TEXT NOT NULL,
                    created_at DOUBLE PRECISION NOT NULL,
                    updated_at DOUBLE PRECISION NOT NULL
                )
                """,
                "CREATE INDEX IF NOT EXISTS idx_rooms_host ON rooms(host_id)",
                "CREATE INDEX IF NOT EXISTS idx_rooms_guest ON rooms(guest_id)",
                "CREATE INDEX IF NOT EXISTS idx_rooms_updated ON rooms(updated_at)",
                """
                CREATE TABLE IF NOT EXISTS player_achievements (
                    user_id BIGINT NOT NULL,
                    achievement_id TEXT NOT NULL,
                    unlocked_at DOUBLE PRECISION NOT NULL,
                    PRIMARY KEY (user_id, achievement_id)
                )
                """,
                "CREATE INDEX IF NOT EXISTS idx_ach_user ON player_achievements(user_id)",
                """
                CREATE TABLE IF NOT EXISTS player_counters (
                    user_id BIGINT NOT NULL,
                    counter_key TEXT NOT NULL,
                    value INTEGER NOT NULL DEFAULT 0,
                    updated_at DOUBLE PRECISION NOT NULL,
                    PRIMARY KEY (user_id, counter_key)
                )
                """,
                "CREATE INDEX IF NOT EXISTS idx_cnt_user ON player_counters(user_id)",
                """
                CREATE TABLE IF NOT EXISTS stats_reset_log (
                    id BIGSERIAL PRIMARY KEY,
                    user_id BIGINT NOT NULL,
                    actor_id BIGINT NOT NULL,
                    scope TEXT NOT NULL,
                    removed_wins INTEGER NOT NULL DEFAULT 0,
                    removed_losses INTEGER NOT NULL DEFAULT 0,
                    before_json TEXT NOT NULL,
                    after_json TEXT NOT NULL,
                    created_at DOUBLE PRECISION NOT NULL
                )
                """,
                "CREATE INDEX IF NOT EXISTS idx_stats_reset_user ON stats_reset_log(user_id)",
                """
                CREATE TABLE IF NOT EXISTS player_friends (
                    user_id BIGINT NOT NULL,
                    friend_id BIGINT NOT NULL,
                    created_at DOUBLE PRECISION NOT NULL,
                    PRIMARY KEY (user_id, friend_id)
                )
                """,
                "CREATE INDEX IF NOT EXISTS idx_friends_user ON player_friends(user_id)",
                """
                CREATE TABLE IF NOT EXISTS player_ach_notifications (
                    id BIGSERIAL PRIMARY KEY,
                    user_id BIGINT NOT NULL,
                    achievement_id TEXT NOT NULL,
                    created_at DOUBLE PRECISION NOT NULL
                )
                """,
                "CREATE INDEX IF NOT EXISTS idx_ach_notif_user ON player_ach_notifications(user_id)",
            ]

            def _init_pg(cur: Any) -> None:
                for sql in statements:
                    cur.execute(sql)

            self._run(_init_pg)
            return

        with self._connect_sqlite() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS players (
                    user_id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    username TEXT DEFAULT '',
                    wins INTEGER DEFAULT 0,
                    losses INTEGER DEFAULT 0,
                    solo_wins INTEGER DEFAULT 0,
                    win_streak INTEGER DEFAULT 0,
                    best_win_streak INTEGER DEFAULT 0,
                    title_id TEXT DEFAULT '',
                    updated_at REAL NOT NULL
                );

                CREATE TABLE IF NOT EXISTS rooms (
                    code TEXT PRIMARY KEY,
                    mode TEXT NOT NULL,
                    status TEXT NOT NULL,
                    host_id INTEGER NOT NULL,
                    guest_id INTEGER,
                    winner_id INTEGER,
                    state_json TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_rooms_host ON rooms(host_id);
                CREATE INDEX IF NOT EXISTS idx_rooms_guest ON rooms(guest_id);
                CREATE INDEX IF NOT EXISTS idx_rooms_updated ON rooms(updated_at);

                CREATE TABLE IF NOT EXISTS player_achievements (
                    user_id INTEGER NOT NULL,
                    achievement_id TEXT NOT NULL,
                    unlocked_at REAL NOT NULL,
                    PRIMARY KEY (user_id, achievement_id)
                );

                CREATE INDEX IF NOT EXISTS idx_ach_user ON player_achievements(user_id);

                CREATE TABLE IF NOT EXISTS player_counters (
                    user_id INTEGER NOT NULL,
                    counter_key TEXT NOT NULL,
                    value INTEGER NOT NULL DEFAULT 0,
                    updated_at REAL NOT NULL,
                    PRIMARY KEY (user_id, counter_key)
                );

                CREATE INDEX IF NOT EXISTS idx_cnt_user ON player_counters(user_id);

                CREATE TABLE IF NOT EXISTS stats_reset_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    actor_id INTEGER NOT NULL,
                    scope TEXT NOT NULL,
                    removed_wins INTEGER NOT NULL DEFAULT 0,
                    removed_losses INTEGER NOT NULL DEFAULT 0,
                    before_json TEXT NOT NULL,
                    after_json TEXT NOT NULL,
                    created_at REAL NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_stats_reset_user ON stats_reset_log(user_id);

                CREATE TABLE IF NOT EXISTS player_friends (
                    user_id INTEGER NOT NULL,
                    friend_id INTEGER NOT NULL,
                    created_at REAL NOT NULL,
                    PRIMARY KEY (user_id, friend_id)
                );

                CREATE INDEX IF NOT EXISTS idx_friends_user ON player_friends(user_id);

                CREATE TABLE IF NOT EXISTS player_ach_notifications (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    achievement_id TEXT NOT NULL,
                    created_at REAL NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_ach_notif_user ON player_ach_notifications(user_id);
                """
            )
            # Безопасная миграция старых SQLite-баз, созданных до добавления колонок
            existing_cols = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(players)").fetchall()
            }
            if "win_streak" not in existing_cols:
                conn.execute("ALTER TABLE players ADD COLUMN win_streak INTEGER DEFAULT 0")
            if "best_win_streak" not in existing_cols:
                conn.execute("ALTER TABLE players ADD COLUMN best_win_streak INTEGER DEFAULT 0")
            if "title_id" not in existing_cols:
                conn.execute("ALTER TABLE players ADD COLUMN title_id TEXT DEFAULT ''")

    def upsert_player(self, user_id: int, name: str, username: str = "") -> None:
        now = time.time()
        clean_name = (name or "Игрок").strip()[:40]
        clean_user = (username or "").strip()[:40]
        sql = self._q(
            """
            INSERT INTO players (user_id, name, username, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                name = excluded.name,
                username = excluded.username,
                updated_at = excluded.updated_at
            """
        )

        def _op(cur: Any) -> None:
            cur.execute(sql, (user_id, clean_name, clean_user, now))

        self._run(_op)

    def get_player_stats(self, user_id: int) -> dict[str, Any]:
        sql = self._q(
            """
            SELECT user_id, name, wins, losses, solo_wins,
                   COALESCE(win_streak, 0) AS win_streak,
                   COALESCE(best_win_streak, 0) AS best_win_streak,
                   COALESCE(title_id, '') AS title_id
            FROM players
            WHERE user_id = ?
            """
        )

        def _op(cur: Any) -> dict[str, Any]:
            cur.execute(sql, (user_id,))
            row = cur.fetchone()
            if not row:
                return {
                    "user_id": user_id,
                    "name": "Игрок",
                    "wins": 0,
                    "losses": 0,
                    "solo_wins": 0,
                    "win_streak": 0,
                    "best_win_streak": 0,
                    "title_id": "",
                }
            return dict(row)

        return self._run(_op)

    def set_player_title(self, user_id: int, title_id: str) -> None:
        now = time.time()
        clean_title = (title_id or "").strip()[:48]
        sql = self._q("UPDATE players SET title_id = ?, updated_at = ? WHERE user_id = ?")

        def _op(cur: Any) -> None:
            cur.execute(sql, (clean_title, now, user_id))

        self._run(_op)

    def get_player_achievements(self, user_id: int) -> dict[str, float]:
        sql = self._q(
            "SELECT achievement_id, unlocked_at FROM player_achievements WHERE user_id = ?"
        )

        def _op(cur: Any) -> dict[str, float]:
            cur.execute(sql, (user_id,))
            rows = cur.fetchall()
            return {str(r["achievement_id"]): float(r["unlocked_at"]) for r in rows}

        return self._run(_op)

    def unlock_achievements(self, user_id: int, achievement_ids: list[str]) -> list[str]:
        if user_id <= 0 or not achievement_ids:
            return []
        now = time.time()
        unique_ids = list(dict.fromkeys(str(a).strip() for a in achievement_ids if str(a).strip()))
        if not unique_ids:
            return []
        check_sql = self._q(
            "SELECT achievement_id FROM player_achievements WHERE user_id = ?"
        )
        ins_sql = self._q(
            """
            INSERT INTO player_achievements (user_id, achievement_id, unlocked_at)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id, achievement_id) DO NOTHING
            """
        )

        def _op(cur: Any) -> list[str]:
            cur.execute(check_sql, (user_id,))
            already = {str(r["achievement_id"]) for r in cur.fetchall()}
            newly: list[str] = []
            for aid in unique_ids:
                if aid not in already:
                    cur.execute(ins_sql, (user_id, aid, now))
                    newly.append(aid)
                    already.add(aid)
            return newly

        return self._run(_op)

    def queue_achievement_notification(self, user_id: int, achievement_id: str) -> None:
        if user_id <= 0 or not achievement_id:
            return
        aid = str(achievement_id).strip()
        if not aid:
            return
        now = time.time()
        chk_sql = self._q(
            "SELECT 1 AS ok FROM player_ach_notifications WHERE user_id = ? AND achievement_id = ? LIMIT 1"
        )
        ins_sql = self._q(
            "INSERT INTO player_ach_notifications (user_id, achievement_id, created_at) VALUES (?, ?, ?)"
        )

        def _op(cur: Any) -> None:
            cur.execute(chk_sql, (user_id, aid))
            if cur.fetchone():
                return
            cur.execute(ins_sql, (user_id, aid, now))

        self._run(_op)

    def pop_achievement_notifications(self, user_id: int) -> list[str]:
        if user_id <= 0:
            return []
        sel_sql = self._q(
            "SELECT id, achievement_id FROM player_ach_notifications WHERE user_id = ? ORDER BY id ASC"
        )
        del_sql = self._q("DELETE FROM player_ach_notifications WHERE user_id = ?")

        def _op(cur: Any) -> list[str]:
            cur.execute(sel_sql, (user_id,))
            rows = cur.fetchall()
            if not rows:
                return []
            cur.execute(del_sql, (user_id,))
            out: list[str] = []
            seen: set[str] = set()
            for r in rows:
                aid = str(r["achievement_id"] or "").strip()
                if aid and aid not in seen:
                    seen.add(aid)
                    out.append(aid)
            return out

        return self._run(_op)

    def find_player_by_identifier(self, identifier: str) -> dict[str, Any] | None:
        raw = (identifier or "").strip()
        if not raw:
            return None
        if raw.lstrip("-").isdigit():
            uid = int(raw)
            sql = self._q(
                "SELECT user_id, name, username, COALESCE(title_id, '') AS title_id FROM players WHERE user_id = ?"
            )
            params: tuple[Any, ...] = (uid,)
        else:
            uname = raw.lstrip("@").strip()
            if not uname:
                return None
            sql = self._q(
                "SELECT user_id, name, username, COALESCE(title_id, '') AS title_id "
                "FROM players WHERE LOWER(COALESCE(username, '')) = LOWER(?) LIMIT 1"
            )
            params = (uname,)

        def _op(cur: Any) -> dict[str, Any] | None:
            cur.execute(sql, params)
            row = cur.fetchone()
            if not row:
                return None
            return {
                "user_id": int(row["user_id"]),
                "name": str(row["name"] or "Игрок"),
                "username": str(row["username"] or ""),
                "title_id": str(row["title_id"] or ""),
            }

        return self._run(_op)

    def revoke_achievement(self, user_id: int, achievement_id: str) -> bool:
        if user_id <= 0 or not achievement_id:
            return False
        aid = str(achievement_id).strip()
        del_sql = self._q("DELETE FROM player_achievements WHERE user_id = ? AND achievement_id = ?")
        del_notif_sql = self._q("DELETE FROM player_ach_notifications WHERE user_id = ? AND achievement_id = ?")
        clr_sql = self._q("UPDATE players SET title_id = '', updated_at = ? WHERE user_id = ? AND title_id = ?")
        now = time.time()

        def _op(cur: Any) -> bool:
            cur.execute(del_sql, (user_id, aid))
            removed = int(cur.rowcount or 0) > 0
            cur.execute(del_notif_sql, (user_id, aid))
            cur.execute(clr_sql, (now, user_id, aid))
            return removed

        return self._run(_op)

    def list_achievement_holders(self, achievement_id: str) -> list[dict[str, Any]]:
        aid = str(achievement_id).strip()
        sql = self._q(
            """
            SELECT pa.user_id, pa.unlocked_at,
                   COALESCE(p.name, 'Игрок') AS name,
                   COALESCE(p.username, '') AS username,
                   COALESCE(p.title_id, '') AS title_id
            FROM player_achievements pa
            LEFT JOIN players p ON p.user_id = pa.user_id
            WHERE pa.achievement_id = ?
            ORDER BY pa.unlocked_at ASC
            """
        )

        def _op(cur: Any) -> list[dict[str, Any]]:
            cur.execute(sql, (aid,))
            return [
                {
                    "user_id": int(r["user_id"]),
                    "name": str(r["name"] or "Игрок"),
                    "username": str(r["username"] or ""),
                    "title_id": str(r["title_id"] or ""),
                    "unlocked_at": float(r["unlocked_at"] or 0.0),
                }
                for r in cur.fetchall()
            ]

        return self._run(_op)

    def get_player_counters(self, user_id: int) -> dict[str, int]:
        sql = self._q(
            "SELECT counter_key, value FROM player_counters WHERE user_id = ?"
        )

        def _op(cur: Any) -> dict[str, int]:
            cur.execute(sql, (user_id,))
            rows = cur.fetchall()
            return {str(r["counter_key"]): int(r["value"]) for r in rows}

        return self._run(_op)

    def increment_counters(self, user_id: int, deltas: dict[str, int]) -> dict[str, int]:
        if user_id <= 0:
            return {}
        clean = {str(k).strip(): int(v) for k, v in deltas.items() if str(k).strip() and int(v) > 0}
        now = time.time()
        ins_sql = self._q(
            """
            INSERT INTO player_counters (user_id, counter_key, value, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id, counter_key) DO UPDATE SET
                value = player_counters.value + excluded.value,
                updated_at = excluded.updated_at
            """
        )
        sel_sql = self._q(
            "SELECT counter_key, value FROM player_counters WHERE user_id = ?"
        )

        def _op(cur: Any) -> dict[str, int]:
            for key, delta in clean.items():
                cur.execute(ins_sql, (user_id, key, delta, now))
            cur.execute(sel_sql, (user_id,))
            return {str(r["counter_key"]): int(r["value"]) for r in cur.fetchall()}

        return self._run(_op)

    def set_counter(self, user_id: int, counter_key: str, value: int) -> None:
        if user_id <= 0:
            return
        key = str(counter_key).strip()
        if not key:
            return
        now = time.time()
        sql = self._q(
            """
            INSERT INTO player_counters (user_id, counter_key, value, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id, counter_key) DO UPDATE SET
                value = excluded.value,
                updated_at = excluded.updated_at
            """
        )

        def _op(cur: Any) -> None:
            cur.execute(sql, (user_id, key, int(value), now))

        self._run(_op)

    def set_counters(self, user_id: int, values: dict[str, int]) -> None:
        if user_id <= 0 or not values:
            return
        clean = {str(k).strip(): int(v) for k, v in values.items() if str(k).strip()}
        if not clean:
            return
        now = time.time()
        sql = self._q(
            """
            INSERT INTO player_counters (user_id, counter_key, value, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id, counter_key) DO UPDATE SET
                value = excluded.value,
                updated_at = excluded.updated_at
            """
        )

        def _op(cur: Any) -> None:
            for key, val in clean.items():
                cur.execute(sql, (user_id, key, val, now))

        self._run(_op)

    def create_room(self, code: str, mode: str, host_id: int, state: dict[str, Any]) -> None:
        now = time.time()
        guest_id = state["players"][1]["user_id"] if len(state.get("players", [])) > 1 else None
        sql = self._q(
            """
            INSERT INTO rooms (code, mode, status, host_id, guest_id, winner_id, state_json, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, NULL, ?, ?, ?)
            """
        )

        def _op(cur: Any) -> None:
            cur.execute(
                sql,
                (
                    code.upper(),
                    mode,
                    state["status"],
                    host_id,
                    guest_id,
                    json.dumps(state, ensure_ascii=False),
                    now,
                    now,
                ),
            )

        self._run(_op)

    def get_room(self, code: str) -> dict[str, Any] | None:
        sql = self._q("SELECT * FROM rooms WHERE code = ?")

        def _op(cur: Any) -> dict[str, Any] | None:
            cur.execute(sql, (code.upper(),))
            row = cur.fetchone()
            if not row:
                return None
            data = dict(row)
            data["state"] = json.loads(data["state_json"])
            return data

        return self._run(_op)

    def update_room(self, code: str, state: dict[str, Any]) -> None:
        now = time.time()
        guest_id = state["players"][1]["user_id"] if len(state.get("players", [])) > 1 else None
        sql = self._q(
            """
            UPDATE rooms
            SET status = ?, guest_id = ?, winner_id = ?, state_json = ?, updated_at = ?
            WHERE code = ?
            """
        )

        def _op(cur: Any) -> None:
            cur.execute(
                sql,
                (
                    state["status"],
                    guest_id,
                    state.get("winner_id"),
                    json.dumps(state, ensure_ascii=False),
                    now,
                    code.upper(),
                ),
            )

        self._run(_op)

    def record_game_result(
        self,
        winner_id: int,
        loser_id: int,
        is_solo: bool,
        bot_difficulty: str = "",
    ) -> None:
        now = time.time()
        if is_solo:
            bucket = bot_difficulty if bot_difficulty in AI_DIFF_BUCKETS else "normal"
        else:
            bucket = "pvp"

        solo_win_sql = self._q(
            """
            UPDATE players
            SET solo_wins = solo_wins + 1,
                win_streak = COALESCE(win_streak, 0) + 1,
                best_win_streak = CASE
                    WHEN COALESCE(win_streak, 0) + 1 > COALESCE(best_win_streak, 0)
                    THEN COALESCE(win_streak, 0) + 1
                    ELSE COALESCE(best_win_streak, 0)
                END,
                updated_at = ?
            WHERE user_id = ?
            """
        )
        pvp_win_sql = self._q(
            """
            UPDATE players
            SET wins = wins + 1,
                win_streak = COALESCE(win_streak, 0) + 1,
                best_win_streak = CASE
                    WHEN COALESCE(win_streak, 0) + 1 > COALESCE(best_win_streak, 0)
                    THEN COALESCE(win_streak, 0) + 1
                    ELSE COALESCE(best_win_streak, 0)
                END,
                updated_at = ?
            WHERE user_id = ?
            """
        )
        loss_sql = self._q(
            """
            UPDATE players
            SET losses = losses + 1,
                win_streak = 0,
                updated_at = ?
            WHERE user_id = ?
            """
        )
        inc_cnt_sql = self._q(
            """
            INSERT INTO player_counters (user_id, counter_key, value, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id, counter_key) DO UPDATE SET
                value = player_counters.value + excluded.value,
                updated_at = excluded.updated_at
            """
        )
        set_cnt_sql = self._q(
            """
            INSERT INTO player_counters (user_id, counter_key, value, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id, counter_key) DO UPDATE SET
                value = excluded.value,
                updated_at = excluded.updated_at
            """
        )
        get_cnt_sql = self._q(
            "SELECT value FROM player_counters WHERE user_id = ? AND counter_key = ?"
        )

        def _bump_bucket_win(cur: Any, uid: int) -> None:
            cur.execute(inc_cnt_sql, (uid, f"stat_{bucket}_wins", 1, now))
            cur.execute(inc_cnt_sql, (uid, f"stat_{bucket}_streak", 1, now))
            cur.execute(get_cnt_sql, (uid, f"stat_{bucket}_streak"))
            r_cur = cur.fetchone()
            cur_st = int(r_cur["value"]) if r_cur else 1
            cur.execute(get_cnt_sql, (uid, f"stat_{bucket}_best_streak"))
            r_best = cur.fetchone()
            best_st = int(r_best["value"]) if r_best else 0
            if cur_st > best_st:
                cur.execute(set_cnt_sql, (uid, f"stat_{bucket}_best_streak", cur_st, now))

        def _bump_bucket_loss(cur: Any, uid: int) -> None:
            cur.execute(inc_cnt_sql, (uid, f"stat_{bucket}_losses", 1, now))
            cur.execute(set_cnt_sql, (uid, f"stat_{bucket}_streak", 0, now))

        def _op(cur: Any) -> None:
            if is_solo:
                if winner_id > 0:
                    cur.execute(solo_win_sql, (now, winner_id))
                    _bump_bucket_win(cur, winner_id)
                elif loser_id > 0:
                    cur.execute(loss_sql, (now, loser_id))
                    _bump_bucket_loss(cur, loser_id)
            else:
                if winner_id > 0:
                    cur.execute(pvp_win_sql, (now, winner_id))
                    _bump_bucket_win(cur, winner_id)
                if loser_id > 0:
                    cur.execute(loss_sql, (now, loser_id))
                    _bump_bucket_loss(cur, loser_id)

        self._run(_op)

    def reset_player_stats(self, user_id: int, scope: str = "all", actor_id: int | None = None) -> dict[str, Any]:
        """Сбрасывает боевую статистику игрока (всю или по одной сложности/PvP), сохраняя ачивки, титулы и обучение."""
        clean_scope = (scope or "all").strip().lower()
        if clean_scope != "all" and clean_scope not in STAT_BUCKETS:
            raise ValueError(f"Неизвестный режим сброса: {clean_scope}")

        now = time.time()
        sel_player_sql = self._q(
            """
            SELECT user_id, name, wins, losses, solo_wins,
                   COALESCE(win_streak, 0) AS win_streak,
                   COALESCE(best_win_streak, 0) AS best_win_streak,
                   COALESCE(title_id, '') AS title_id
            FROM players
            WHERE user_id = ?
            """
        )
        sel_cnts_sql = self._q(
            "SELECT counter_key, value FROM player_counters WHERE user_id = ?"
        )
        reset_all_sql = self._q(
            """
            UPDATE players
            SET wins = 0, losses = 0, solo_wins = 0,
                win_streak = 0, best_win_streak = 0,
                updated_at = ?
            WHERE user_id = ?
            """
        )
        sub_solo_sql = self._q(
            """
            UPDATE players
            SET solo_wins = CASE WHEN COALESCE(solo_wins, 0) - ? < 0 THEN 0 ELSE COALESCE(solo_wins, 0) - ? END,
                losses = CASE WHEN COALESCE(losses, 0) - ? < 0 THEN 0 ELSE COALESCE(losses, 0) - ? END,
                updated_at = ?
            WHERE user_id = ?
            """
        )
        sub_pvp_sql = self._q(
            """
            UPDATE players
            SET wins = CASE WHEN COALESCE(wins, 0) - ? < 0 THEN 0 ELSE COALESCE(wins, 0) - ? END,
                losses = CASE WHEN COALESCE(losses, 0) - ? < 0 THEN 0 ELSE COALESCE(losses, 0) - ? END,
                updated_at = ?
            WHERE user_id = ?
            """
        )

        if clean_scope == "all":
            keys_to_delete: tuple[str, ...] = tuple(
                k
                for b in STAT_BUCKETS
                for k in (
                    f"stat_{b}_wins",
                    f"stat_{b}_losses",
                    f"stat_{b}_streak",
                    f"stat_{b}_best_streak",
                )
            ) + ("b2_win_streak", "b2_best_streak")
        else:
            keys_to_delete = (
                f"stat_{clean_scope}_wins",
                f"stat_{clean_scope}_losses",
                f"stat_{clean_scope}_streak",
                f"stat_{clean_scope}_best_streak",
            )

        placeholders = ", ".join("?" for _ in keys_to_delete)
        del_cnts_sql = self._q(
            f"DELETE FROM player_counters WHERE user_id = ? AND counter_key IN ({placeholders})"
        )

        def _op(cur: Any) -> dict[str, Any]:
            cur.execute(sel_player_sql, (user_id,))
            p_before_raw = cur.fetchone()
            before_row = dict(p_before_raw) if p_before_raw else {
                "user_id": user_id,
                "name": "Игрок",
                "wins": 0,
                "losses": 0,
                "solo_wins": 0,
                "win_streak": 0,
                "best_win_streak": 0,
                "title_id": "",
            }
            cur.execute(sel_cnts_sql, (user_id,))
            before_cnts = {str(r["counter_key"]): int(r["value"]) for r in cur.fetchall()}
            before_bd = build_stats_breakdown(before_row, before_cnts)

            removed_wins = 0
            removed_losses = 0
            if clean_scope == "all":
                removed_wins = int(before_row.get("solo_wins", 0)) + int(before_row.get("wins", 0))
                removed_losses = int(before_row.get("losses", 0))
                cur.execute(reset_all_sql, (now, user_id))
            else:
                removed_wins = max(0, int(before_cnts.get(f"stat_{clean_scope}_wins", 0)))
                removed_losses = max(0, int(before_cnts.get(f"stat_{clean_scope}_losses", 0)))
                if clean_scope == "pvp":
                    cur.execute(sub_pvp_sql, (removed_wins, removed_wins, removed_losses, removed_losses, now, user_id))
                else:
                    cur.execute(sub_solo_sql, (removed_wins, removed_wins, removed_losses, removed_losses, now, user_id))

            cur.execute(del_cnts_sql, (user_id, *keys_to_delete))

            cur.execute(sel_player_sql, (user_id,))
            p_after_raw = cur.fetchone()
            after_row = dict(p_after_raw) if p_after_raw else before_row
            cur.execute(sel_cnts_sql, (user_id,))
            after_cnts = {str(r["counter_key"]): int(r["value"]) for r in cur.fetchall()}
            after_bd = build_stats_breakdown(after_row, after_cnts)

            ins_audit_sql = self._q(
                """
                INSERT INTO stats_reset_log (
                    user_id, actor_id, scope, removed_wins, removed_losses,
                    before_json, after_json, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """
            )
            before_payload = {"stats": before_row, "breakdown": before_bd, "counters": before_cnts}
            after_payload = {"stats": after_row, "breakdown": after_bd, "counters": after_cnts}
            cur.execute(
                ins_audit_sql,
                (
                    int(user_id),
                    int(actor_id if actor_id is not None else user_id),
                    clean_scope,
                    removed_wins,
                    removed_losses,
                    json.dumps(before_payload, ensure_ascii=False),
                    json.dumps(after_payload, ensure_ascii=False),
                    now,
                ),
            )

            return {
                "scope": clean_scope,
                "removed_wins": removed_wins,
                "removed_losses": removed_losses,
                "before": before_row,
                "after": after_row,
                "before_breakdown": before_bd,
                "after_breakdown": after_bd,
            }

        return self._run(_op)

    def get_user_active_rooms(self, user_id: int, limit: int = 5) -> list[dict[str, Any]]:
        sql = self._q(
            """
            SELECT code, mode, status, host_id, guest_id, updated_at, state_json
            FROM rooms
            WHERE (host_id = ? OR guest_id = ?) AND status IN ('waiting', 'active') AND mode != 'tutorial'
            ORDER BY updated_at DESC
            LIMIT ?
            """
        )

        def _op(cur: Any) -> list[dict[str, Any]]:
            cur.execute(sql, (user_id, user_id, limit))
            rows = cur.fetchall()
            result: list[dict[str, Any]] = []
            for row in rows:
                st = json.loads(row["state_json"])
                opponent_name = "Ожидание соперника..."
                for p in st.get("players", []):
                    if p["user_id"] != user_id:
                        opponent_name = p["name"]
                        break
                is_my_turn = False
                if st.get("status") == "active" and st.get("players"):
                    active_p = st["players"][st["active_idx"]]
                    is_my_turn = active_p["user_id"] == user_id
                result.append(
                    {
                        "code": row["code"],
                        "mode": row["mode"],
                        "ruleset": st.get("ruleset", "classic"),
                        "status": row["status"],
                        "opponent_name": opponent_name,
                        "is_my_turn": is_my_turn,
                        "turn": st.get("turn", 1),
                    }
                )
            return result

        return self._run(_op)

    def get_user_recent_finished_rooms(self, user_id: int, limit: int = 3) -> list[dict[str, Any]]:
        safe_limit = max(1, min(int(limit), 10))
        sql = self._q(
            """
            SELECT code, mode, status, host_id, guest_id, winner_id, updated_at, state_json
            FROM rooms
            WHERE (host_id = ? OR guest_id = ?) AND status = 'finished' AND mode != 'tutorial'
            ORDER BY updated_at DESC
            LIMIT ?
            """
        )

        def _op(cur: Any) -> list[dict[str, Any]]:
            cur.execute(sql, (user_id, user_id, safe_limit))
            rows = cur.fetchall()
            result: list[dict[str, Any]] = []
            for row in rows:
                try:
                    st = json.loads(row["state_json"])
                except Exception:
                    continue
                players = st.get("players") or []
                me_p = next((p for p in players if int(p.get("user_id") or 0) == user_id), None)
                if me_p is None:
                    continue
                opp_p = next((p for p in players if int(p.get("user_id") or 0) != user_id), None)
                raw_winner = row["winner_id"] if row["winner_id"] is not None else st.get("winner_id")
                won = raw_winner is not None and int(raw_winner) == user_id
                mode = str(row["mode"] or st.get("mode") or "solo")
                raw_log = st.get("log") or []
                log_lines = [str(line) for line in raw_log if line is not None]
                result.append(
                    {
                        "code": str(row["code"]),
                        "mode": mode,
                        "bot_difficulty": str(st.get("bot_difficulty") or "normal") if mode == "solo" else "",
                        "updated_at": float(row["updated_at"] or 0.0),
                        "turn": int(st.get("turn") or 1),
                        "won": won,
                        "win_reason": str(st.get("win_reason") or ""),
                        "my_name": str(me_p.get("name") or "Вы"),
                        "my_sanity": int(me_p.get("sanity") or 0),
                        "opponent_name": str(opp_p.get("name") or "Соперник") if opp_p else "Соперник",
                        "opponent_sanity": int(opp_p.get("sanity") or 0) if opp_p else 0,
                        "opponent_is_bot": bool(opp_p.get("is_bot", False)) if opp_p else (mode == "solo"),
                        "log": log_lines,
                    }
                )
            return result

        return self._run(_op)

    def add_friend(self, user_id: int, friend_id: int) -> bool:
        """Добавляет игроков в друзья взаимно (обе стороны). Возвращает True, если хотя бы одна связь была новой."""
        if user_id <= 0 or friend_id <= 0 or user_id == friend_id:
            return False
        now = time.time()
        chk_sql = self._q("SELECT 1 AS ok FROM player_friends WHERE user_id = ? AND friend_id = ?")
        ins_sql = self._q(
            """
            INSERT INTO player_friends (user_id, friend_id, created_at)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id, friend_id) DO NOTHING
            """
        )

        def _op(cur: Any) -> bool:
            cur.execute(chk_sql, (user_id, friend_id))
            has_ab = bool(cur.fetchone())
            cur.execute(chk_sql, (friend_id, user_id))
            has_ba = bool(cur.fetchone())
            if has_ab and has_ba:
                return False
            if not has_ab:
                cur.execute(ins_sql, (user_id, friend_id, now))
            if not has_ba:
                cur.execute(ins_sql, (friend_id, user_id, now))
            return True

        return self._run(_op)

    def remove_friend(self, user_id: int, friend_id: int) -> bool:
        """Удаляет игроков из друзей взаимно (обе стороны)."""
        if user_id <= 0 or friend_id <= 0:
            return False
        sql = self._q(
            "DELETE FROM player_friends WHERE (user_id = ? AND friend_id = ?) OR (user_id = ? AND friend_id = ?)"
        )

        def _op(cur: Any) -> bool:
            cur.execute(sql, (user_id, friend_id, friend_id, user_id))
            return int(cur.rowcount or 0) > 0

        return self._run(_op)

    def get_friends(self, user_id: int) -> list[dict[str, Any]]:
        if user_id <= 0:
            return []
        sql = self._q(
            """
            SELECT pf.friend_id AS user_id,
                   pf.created_at,
                   COALESCE(p.name, 'Игрок') AS name,
                   COALESCE(p.username, '') AS username,
                   COALESCE(p.title_id, '') AS title_id
            FROM player_friends pf
            LEFT JOIN players p ON p.user_id = pf.friend_id
            WHERE pf.user_id = ?
            ORDER BY pf.created_at DESC
            """
        )

        def _op(cur: Any) -> list[dict[str, Any]]:
            cur.execute(sql, (user_id,))
            return [
                {
                    "user_id": int(r["user_id"]),
                    "name": str(r["name"] or "Игрок"),
                    "username": str(r["username"] or ""),
                    "title_id": str(r["title_id"] or ""),
                    "created_at": float(r["created_at"] or 0.0),
                }
                for r in cur.fetchall()
            ]

        return self._run(_op)

    def count_friends(self, user_id: int) -> int:
        if user_id <= 0:
            return 0
        sql = self._q("SELECT COUNT(*) AS cnt FROM player_friends WHERE user_id = ?")

        def _op(cur: Any) -> int:
            cur.execute(sql, (user_id,))
            row = cur.fetchone()
            return int(row["cnt"]) if row else 0

        return self._run(_op)

    def get_recent_pvp_opponents(self, user_id: int, limit: int = 8) -> list[dict[str, Any]]:
        if user_id <= 0:
            return []
        safe_limit = max(1, min(int(limit), 20))
        rooms_sql = self._q(
            """
            SELECT host_id, guest_id, updated_at
            FROM rooms
            WHERE (host_id = ? OR guest_id = ?)
              AND mode = 'pvp'
              AND guest_id IS NOT NULL
              AND guest_id > 0
            ORDER BY updated_at DESC
            LIMIT 60
            """
        )
        friends_sql = self._q("SELECT friend_id FROM player_friends WHERE user_id = ?")

        def _op(cur: Any) -> list[dict[str, Any]]:
            cur.execute(friends_sql, (user_id,))
            friend_ids = {int(r["friend_id"]) for r in cur.fetchall()}

            cur.execute(rooms_sql, (user_id, user_id))
            seen: list[tuple[int, float]] = []
            seen_set: set[int] = set()
            for r in cur.fetchall():
                h = int(r["host_id"] or 0)
                g = int(r["guest_id"] or 0)
                other = g if h == user_id else h
                if other <= 0 or other == user_id or other in friend_ids or other in seen_set:
                    continue
                seen_set.add(other)
                seen.append((other, float(r["updated_at"] or 0.0)))
                if len(seen) >= safe_limit:
                    break

            if not seen:
                return []

            ids = [x[0] for x in seen]
            ts_map = {uid: ts for uid, ts in seen}
            ph = ", ".join("?" for _ in ids)
            p_sql = self._q(
                f"SELECT user_id, name, username, COALESCE(title_id, '') AS title_id FROM players WHERE user_id IN ({ph})"
            )
            cur.execute(p_sql, tuple(ids))
            p_map = {int(r["user_id"]): dict(r) for r in cur.fetchall()}

            out: list[dict[str, Any]] = []
            for uid in ids:
                p = p_map.get(uid)
                if not p:
                    continue
                out.append(
                    {
                        "user_id": uid,
                        "name": str(p.get("name") or "Игрок"),
                        "username": str(p.get("username") or ""),
                        "title_id": str(p.get("title_id") or ""),
                        "last_played_at": ts_map.get(uid, 0.0),
                    }
                )
            return out

        return self._run(_op)

    def get_audience_stats(self, days: int = 7) -> dict[str, Any]:
        """Возвращает статистику уникальных пользователей и уникальных игравших за период (PostgreSQL / SQLite)."""
        days = max(1, min(365, int(days)))
        now = time.time()
        cutoff_period = now - days * 86400
        cutoff_24h = now - 86400

        sql_total_users = self._q(
            "SELECT COUNT(*) AS cnt FROM players WHERE user_id > 0"
        )
        sql_ever_played = self._q(
            """
            SELECT COUNT(*) AS cnt FROM (
                SELECT host_id AS uid FROM rooms WHERE mode != 'campaign_save' AND host_id > 0
                UNION
                SELECT guest_id AS uid FROM rooms WHERE mode != 'campaign_save' AND guest_id IS NOT NULL AND guest_id > 0
                UNION
                SELECT user_id AS uid FROM players WHERE user_id > 0 AND (wins + solo_wins + losses) > 0
            ) AS t
            """
        )
        sql_seen_since = self._q(
            "SELECT COUNT(*) AS cnt FROM players WHERE user_id > 0 AND updated_at >= ?"
        )
        sql_played_since = self._q(
            """
            SELECT COUNT(*) AS cnt FROM (
                SELECT host_id AS uid FROM rooms WHERE mode != 'campaign_save' AND updated_at >= ? AND host_id > 0
                UNION
                SELECT guest_id AS uid FROM rooms WHERE mode != 'campaign_save' AND updated_at >= ? AND guest_id IS NOT NULL AND guest_id > 0
            ) AS t
            """
        )
        sql_mode_players = self._q(
            """
            SELECT mode, COUNT(*) AS cnt FROM (
                SELECT mode, host_id AS uid FROM rooms WHERE mode != 'campaign_save' AND updated_at >= ? AND host_id > 0
                UNION
                SELECT mode, guest_id AS uid FROM rooms WHERE mode != 'campaign_save' AND updated_at >= ? AND guest_id IS NOT NULL AND guest_id > 0
            ) AS t
            GROUP BY mode
            """
        )
        sql_mode_rooms = self._q(
            """
            SELECT mode,
                   COUNT(*) AS total_rooms,
                   SUM(CASE WHEN status = 'finished' THEN 1 ELSE 0 END) AS finished_rooms
            FROM rooms
            WHERE mode != 'campaign_save' AND updated_at >= ?
            GROUP BY mode
            """
        )

        def _op(cur: Any) -> dict[str, Any]:
            cur.execute(sql_total_users)
            total_users = int((cur.fetchone() or {"cnt": 0})["cnt"] or 0)

            cur.execute(sql_ever_played)
            ever_played = int((cur.fetchone() or {"cnt": 0})["cnt"] or 0)

            cur.execute(sql_seen_since, (cutoff_period,))
            seen_period = int((cur.fetchone() or {"cnt": 0})["cnt"] or 0)

            cur.execute(sql_played_since, (cutoff_period, cutoff_period))
            played_period = int((cur.fetchone() or {"cnt": 0})["cnt"] or 0)

            cur.execute(sql_seen_since, (cutoff_24h,))
            seen_24h = int((cur.fetchone() or {"cnt": 0})["cnt"] or 0)

            cur.execute(sql_played_since, (cutoff_24h, cutoff_24h))
            played_24h = int((cur.fetchone() or {"cnt": 0})["cnt"] or 0)

            cur.execute(sql_mode_players, (cutoff_period, cutoff_period))
            players_by_mode = {str(r["mode"]): int(r["cnt"] or 0) for r in cur.fetchall()}

            cur.execute(sql_mode_rooms, (cutoff_period,))
            rooms_by_mode: dict[str, dict[str, int]] = {}
            total_rooms = 0
            finished_rooms = 0
            for r in cur.fetchall():
                m = str(r["mode"])
                tot = int(r["total_rooms"] or 0)
                fin = int(r["finished_rooms"] or 0)
                total_rooms += tot
                finished_rooms += fin
                rooms_by_mode[m] = {
                    "players": players_by_mode.get(m, 0),
                    "rooms": tot,
                    "finished": fin,
                }

            return {
                "days": days,
                "total_users": total_users,
                "ever_played": ever_played,
                "seen_period": seen_period,
                "played_period": played_period,
                "seen_24h": seen_24h,
                "played_24h": played_24h,
                "total_rooms_period": total_rooms,
                "finished_rooms_period": finished_rooms,
                "by_mode": rooms_by_mode,
            }

        return self._run(_op)

    def cleanup_old_rooms(self, max_age_hours: int = 72, *, allow_delete: bool = False) -> int:
        """Сохраняет все партии и логи в БД по умолчанию; удаление возможно только при явном allow_delete=True."""
        if not allow_delete:
            return 0
        cutoff = time.time() - max_age_hours * 3600
        sql = self._q("DELETE FROM rooms WHERE updated_at < ?")

        def _op(cur: Any) -> int:
            cur.execute(sql, (cutoff,))
            return int(cur.rowcount or 0)

        return self._run(_op)
