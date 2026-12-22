from __future__ import annotations

import hashlib
import hmac
import secrets
import sqlite3
from datetime import UTC, datetime, timedelta
from pathlib import Path

from pydantic import BaseModel, Field

from backend.app.config import get_settings


class AuthenticatedUser(BaseModel):
    id: int
    email: str
    full_name: str
    role: str
    department: str
    initials: str


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=120)
    password: str = Field(..., min_length=4, max_length=128)


class RegisterRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=120)
    full_name: str = Field(..., min_length=2, max_length=80)
    password: str = Field(..., min_length=6, max_length=128)
    department: str = Field(default="SAP Architecture", max_length=60)


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_at: str
    user: AuthenticatedUser


SEED_USERS: list[tuple[str, str, str, str, str]] = [
    (
        "anurag@coreguard.io",
        "Anurag Sharma",
        "Lead Architect",
        "S/4HANA Transformation",
        "CoreGuard#2026",
    ),
    (
        "elena.vance@coreguard.io",
        "Elena Vance",
        "Basis Administrator",
        "Platform Operations",
        "BasisOps#2026",
    ),
    (
        "marcus.chen@coreguard.io",
        "Marcus Chen",
        "Release Manager",
        "Change Control Board",
        "Release#2026",
    ),
]

PBKDF2_ITERATIONS = 180_000
SESSION_TTL_HOURS = 24


def _compute_initials(full_name: str) -> str:
    parts = [p for p in full_name.strip().split() if p]
    if not parts:
        return "CG"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def _hash_password(password: str, salt_hex: str | None = None) -> tuple[str, str]:
    salt = bytes.fromhex(salt_hex) if salt_hex else secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return digest.hex(), salt.hex()


def _hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


class AuthStore:
    """SQLite-backed workspace authentication with salted PBKDF2 passwords and revocable sessions."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()
        self._seed_defaults()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA busy_timeout=5000;")
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS workspace_users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email TEXT UNIQUE NOT NULL,
                    full_name TEXT NOT NULL,
                    role TEXT NOT NULL,
                    department TEXT NOT NULL,
                    password_hash TEXT NOT NULL,
                    password_salt TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS workspace_sessions (
                    token_hash TEXT PRIMARY KEY,
                    user_id INTEGER NOT NULL,
                    created_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    revoked INTEGER NOT NULL DEFAULT 0,
                    FOREIGN KEY (user_id) REFERENCES workspace_users(id)
                )
                """
            )
            conn.commit()

    def _seed_defaults(self) -> None:
        now = datetime.now(UTC).isoformat()
        with self._connect() as conn:
            for email, full_name, role, department, raw_password in SEED_USERS:
                existing = conn.execute(
                    "SELECT id FROM workspace_users WHERE email = ?",
                    (email.lower(),),
                ).fetchone()
                if existing:
                    continue
                pw_hash, pw_salt = _hash_password(raw_password)
                conn.execute(
                    """
                    INSERT INTO workspace_users (
                        email, full_name, role, department,
                        password_hash, password_salt, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (email.lower(), full_name, role, department, pw_hash, pw_salt, now),
                )
            conn.commit()

    def _row_to_user(self, row: sqlite3.Row) -> AuthenticatedUser:
        return AuthenticatedUser(
            id=int(row["id"]),
            email=str(row["email"]),
            full_name=str(row["full_name"]),
            role=str(row["role"]),
            department=str(row["department"]),
            initials=_compute_initials(str(row["full_name"])),
        )

    def _create_session(self, conn: sqlite3.Connection, user_row: sqlite3.Row) -> AuthResponse:
        raw_token = f"cg_sess_{secrets.token_urlsafe(32)}"
        now = datetime.now(UTC)
        expires = now + timedelta(hours=SESSION_TTL_HOURS)
        conn.execute(
            """
            INSERT INTO workspace_sessions (token_hash, user_id, created_at, expires_at, revoked)
            VALUES (?, ?, ?, ?, 0)
            """,
            (_hash_token(raw_token), int(user_row["id"]), now.isoformat(), expires.isoformat()),
        )
        conn.commit()
        return AuthResponse(
            access_token=raw_token,
            expires_at=expires.isoformat(),
            user=self._row_to_user(user_row),
        )

    def authenticate(self, email: str, password: str) -> AuthResponse | None:
        normalized = email.strip().lower()
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM workspace_users WHERE email = ?",
                (normalized,),
            ).fetchone()
            if not row:
                return None
            computed, _ = _hash_password(password, str(row["password_salt"]))
            if not hmac.compare_digest(computed, str(row["password_hash"])):
                return None
            return self._create_session(conn, row)

    def register(self, req: RegisterRequest) -> AuthResponse | None:
        normalized = req.email.strip().lower()
        if "@" not in normalized or "." not in normalized.split("@")[-1]:
            return None
        now = datetime.now(UTC).isoformat()
        pw_hash, pw_salt = _hash_password(req.password)
        with self._connect() as conn:
            existing = conn.execute(
                "SELECT id FROM workspace_users WHERE email = ?",
                (normalized,),
            ).fetchone()
            if existing:
                return None
            cur = conn.execute(
                """
                INSERT INTO workspace_users (
                    email, full_name, role, department,
                    password_hash, password_salt, created_at
                ) VALUES (?, ?, 'Architect Reviewer', ?, ?, ?, ?)
                """,
                (normalized, req.full_name.strip(), req.department.strip() or "SAP Architecture", pw_hash, pw_salt, now),
            )
            user_row = conn.execute(
                "SELECT * FROM workspace_users WHERE id = ?",
                (cur.lastrowid,),
            ).fetchone()
            if not user_row:
                return None
            return self._create_session(conn, user_row)

    def get_user_by_token(self, raw_token: str) -> AuthenticatedUser | None:
        if not raw_token or not raw_token.startswith("cg_sess_"):
            return None
        tok_hash = _hash_token(raw_token)
        now = datetime.now(UTC)
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT u.*, s.expires_at, s.revoked
                FROM workspace_sessions s
                JOIN workspace_users u ON u.id = s.user_id
                WHERE s.token_hash = ?
                """,
                (tok_hash,),
            ).fetchone()
            if not row or int(row["revoked"]) != 0:
                return None
            expires_at = datetime.fromisoformat(str(row["expires_at"]))
            if expires_at < now:
                return None
            return self._row_to_user(row)

    def revoke_token(self, raw_token: str) -> bool:
        if not raw_token:
            return False
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE workspace_sessions SET revoked = 1 WHERE token_hash = ?",
                (_hash_token(raw_token),),
            )
            conn.commit()
            return cur.rowcount > 0


def get_auth_store() -> AuthStore:
    settings = get_settings()
    return AuthStore(settings.audit_db_path)
