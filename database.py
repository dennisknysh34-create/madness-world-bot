from __future__ import annotations

import json
import os
import sqlite3
import time
from typing import Any


class Database:
    def __init__(self, db_path: str | None = None) -> None:
        self.db_path = db_path or os.environ.get("DB_PATH", "data/game.db")
        parent = os.path.dirname(self.db_path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        self.init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=15)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        return conn

    def init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS players (
                    user_id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    username TEXT DEFAULT '',
                    wins INTEGER DEFAULT 0,
                    losses INTEGER DEFAULT 0,
                    solo_wins INTEGER DEFAULT 0,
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
                """
            )

    def upsert_player(self, user_id: int, name: str, username: str = "") -> None:
        now = time.time()
        clean_name = (name or "Игрок").strip()[:40]
        clean_user = (username or "").strip()[:40]
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO players (user_id, name, username, updated_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    name = excluded.name,
                    username = excluded.username,
                    updated_at = excluded.updated_at
                """,
                (user_id, clean_name, clean_user, now),
            )

    def get_player_stats(self, user_id: int) -> dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT user_id, name, wins, losses, solo_wins FROM players WHERE user_id = ?",
                (user_id,),
            ).fetchone()
        if not row:
            return {"user_id": user_id, "name": "Игрок", "wins": 0, "losses": 0, "solo_wins": 0}
        return dict(row)

    def create_room(self, code: str, mode: str, host_id: int, state: dict[str, Any]) -> None:
        now = time.time()
        guest_id = state["players"][1]["user_id"] if len(state.get("players", [])) > 1 else None
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO rooms (code, mode, status, host_id, guest_id, winner_id, state_json, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, NULL, ?, ?, ?)
                """,
                (
                    code,
                    mode,
                    state["status"],
                    host_id,
                    guest_id,
                    json.dumps(state, ensure_ascii=False),
                    now,
                    now,
                ),
            )

    def get_room(self, code: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM rooms WHERE code = ?", (code.upper(),)).fetchone()
        if not row:
            return None
        data = dict(row)
        data["state"] = json.loads(data["state_json"])
        return data

    def update_room(self, code: str, state: dict[str, Any]) -> None:
        now = time.time()
        guest_id = state["players"][1]["user_id"] if len(state.get("players", [])) > 1 else None
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE rooms
                SET status = ?, guest_id = ?, winner_id = ?, state_json = ?, updated_at = ?
                WHERE code = ?
                """,
                (
                    state["status"],
                    guest_id,
                    state.get("winner_id"),
                    json.dumps(state, ensure_ascii=False),
                    now,
                    code.upper(),
                ),
            )

    def record_game_result(self, winner_id: int, loser_id: int, is_solo: bool) -> None:
        now = time.time()
        with self._connect() as conn:
            if is_solo:
                if winner_id > 0:
                    conn.execute(
                        "UPDATE players SET solo_wins = solo_wins + 1, updated_at = ? WHERE user_id = ?",
                        (now, winner_id),
                    )
                elif loser_id > 0:
                    conn.execute(
                        "UPDATE players SET losses = losses + 1, updated_at = ? WHERE user_id = ?",
                        (now, loser_id),
                    )
            else:
                if winner_id > 0:
                    conn.execute(
                        "UPDATE players SET wins = wins + 1, updated_at = ? WHERE user_id = ?",
                        (now, winner_id),
                    )
                if loser_id > 0:
                    conn.execute(
                        "UPDATE players SET losses = losses + 1, updated_at = ? WHERE user_id = ?",
                        (now, loser_id),
                    )

    def get_user_active_rooms(self, user_id: int, limit: int = 5) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT code, mode, status, host_id, guest_id, updated_at, state_json
                FROM rooms
                WHERE (host_id = ? OR guest_id = ?) AND status IN ('waiting', 'active')
                ORDER BY updated_at DESC
                LIMIT ?
                """,
                (user_id, user_id, limit),
            ).fetchall()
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

    def cleanup_old_rooms(self, max_age_hours: int = 72) -> int:
        cutoff = time.time() - max_age_hours * 3600
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM rooms WHERE updated_at < ?", (cutoff,))
            return cur.rowcount