from __future__ import annotations

import hashlib
import json
import sqlite3
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from backend.app.config import get_settings
from backend.app.schemas import LedgerEntry, LedgerVerificationResult, TransportStageResponse

GENESIS_HASH = "0" * 64


class AuditLedger:
    """Tamper-evident SQLite persistence with strict HITL token enforcement and SHA-256 chain."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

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
                CREATE TABLE IF NOT EXISTS approval_tokens (
                    token TEXT PRIMARY KEY,
                    run_id TEXT NOT NULL,
                    scenario_title TEXT NOT NULL,
                    artifact_type TEXT NOT NULL,
                    risk_tier TEXT NOT NULL,
                    confidence_score REAL NOT NULL,
                    clean_core_before INTEGER NOT NULL,
                    clean_core_after INTEGER NOT NULL,
                    hours_saved REAL NOT NULL,
                    modernized_code TEXT NOT NULL,
                    payload_hash TEXT NOT NULL,
                    status TEXT NOT NULL CHECK (status IN ('PENDING', 'APPROVED', 'REJECTED')),
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS transport_ledger (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    transport_id TEXT UNIQUE NOT NULL,
                    run_id TEXT NOT NULL,
                    approval_token TEXT NOT NULL,
                    approved_by TEXT NOT NULL,
                    decision TEXT NOT NULL CHECK (decision IN ('APPROVED_STAGED', 'REJECTED')),
                    scenario_title TEXT NOT NULL,
                    risk_tier TEXT NOT NULL,
                    clean_core_before INTEGER NOT NULL,
                    clean_core_after INTEGER NOT NULL,
                    hours_saved REAL NOT NULL,
                    target_package TEXT NOT NULL,
                    modernized_code_sha256 TEXT NOT NULL,
                    prev_hash TEXT NOT NULL,
                    entry_hash TEXT NOT NULL,
                    notes TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    @staticmethod
    def _sha256_text(text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    @staticmethod
    def _compute_entry_hash(prev_hash: str, record: dict[str, Any]) -> str:
        canonical = json.dumps(record, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(f"{prev_hash}|{canonical}".encode()).hexdigest()

    def issue_pending_token(
        self,
        *,
        run_id: str,
        scenario_title: str,
        artifact_type: str,
        risk_tier: str,
        confidence_score: float,
        clean_core_before: int,
        clean_core_after: int,
        hours_saved: float,
        modernized_code: str,
    ) -> str:
        token = f"HITL-{uuid.uuid4().hex[:16].upper()}"
        payload_hash = self._sha256_text(modernized_code)
        now = datetime.now(UTC).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO approval_tokens (
                    token, run_id, scenario_title, artifact_type, risk_tier,
                    confidence_score, clean_core_before, clean_core_after,
                    hours_saved, modernized_code, payload_hash, status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'PENDING', ?)
                """,
                (
                    token,
                    run_id,
                    scenario_title,
                    artifact_type,
                    risk_tier,
                    confidence_score,
                    clean_core_before,
                    clean_core_after,
                    hours_saved,
                    modernized_code,
                    payload_hash,
                    now,
                ),
            )
            conn.commit()
        return token

    def stage_governed_transport(
        self,
        *,
        approval_token: str,
        approved_by: str,
        target_package: str,
        human_approved: bool,
        decision: str = "APPROVE",
        notes: str = "",
    ) -> TransportStageResponse:
        now = datetime.now(UTC).isoformat()
        if decision == "APPROVE" and not human_approved:
            return TransportStageResponse(
                status="DENIED",
                transport_id=None,
                decision="PERMISSION_DENIED_HITL_REQUIRED",
                approved_by=approved_by,
                message="Approval policy blocked transport staging: explicit sign-off confirmation is required.",
                created_at=now,
            )

        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM approval_tokens WHERE token = ?",
                (approval_token,),
            ).fetchone()
            if not row:
                return TransportStageResponse(
                    status="DENIED",
                    transport_id=None,
                    decision="INVALID_APPROVAL_TOKEN",
                    approved_by=approved_by,
                    message="Change approval check rejected an unrecognized or invalid request ID.",
                    created_at=now,
                )
            if row["status"] != "PENDING":
                return TransportStageResponse(
                    status="DENIED",
                    transport_id=None,
                    decision="TOKEN_ALREADY_CONSUMED",
                    approved_by=approved_by,
                    message=f"Approval token {approval_token} already finalized with status {row['status']}.",
                    created_at=now,
                )

            last = conn.execute(
                "SELECT id, entry_hash FROM transport_ledger ORDER BY id DESC LIMIT 1"
            ).fetchone()
            prev_hash = str(last["entry_hash"]) if last else GENESIS_HASH
            next_num = (int(last["id"]) + 1) if last else 1

            is_approve = decision == "APPROVE" and human_approved
            ledger_decision = "APPROVED_STAGED" if is_approve else "REJECTED"
            token_status = "APPROVED" if is_approve else "REJECTED"
            prefix = "SAPK900" if is_approve else "REJ900"
            transport_id = f"{prefix}{next_num:03d}"

            code_sha = str(row["payload_hash"])
            hash_payload = {
                "transport_id": transport_id,
                "run_id": str(row["run_id"]),
                "approval_token": approval_token,
                "approved_by": approved_by.strip(),
                "decision": ledger_decision,
                "scenario_title": str(row["scenario_title"]),
                "risk_tier": str(row["risk_tier"]),
                "clean_core_before": int(row["clean_core_before"]),
                "clean_core_after": int(row["clean_core_after"]),
                "hours_saved": float(row["hours_saved"]),
                "target_package": target_package.strip(),
                "modernized_code_sha256": code_sha,
                "notes": notes.strip(),
                "created_at": now,
            }
            entry_hash = self._compute_entry_hash(prev_hash, hash_payload)

            conn.execute(
                "UPDATE approval_tokens SET status = ? WHERE token = ?",
                (token_status, approval_token),
            )
            conn.execute(
                """
                INSERT INTO transport_ledger (
                    transport_id, run_id, approval_token, approved_by, decision,
                    scenario_title, risk_tier, clean_core_before, clean_core_after,
                    hours_saved, target_package, modernized_code_sha256,
                    prev_hash, entry_hash, notes, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    transport_id,
                    hash_payload["run_id"],
                    approval_token,
                    hash_payload["approved_by"],
                    ledger_decision,
                    hash_payload["scenario_title"],
                    hash_payload["risk_tier"],
                    hash_payload["clean_core_before"],
                    hash_payload["clean_core_after"],
                    hash_payload["hours_saved"],
                    hash_payload["target_package"],
                    code_sha,
                    prev_hash,
                    entry_hash,
                    hash_payload["notes"],
                    now,
                ),
            )
            conn.commit()

        return TransportStageResponse(
            status="STAGED" if is_approve else "REJECTED",
            transport_id=transport_id,
            decision=ledger_decision,
            approved_by=approved_by.strip(),
            modernized_code_sha256=code_sha,
            entry_hash=entry_hash,
            message=(
                f"Transport {transport_id} staged under package {target_package.strip()} and sealed in the audit log."
                if is_approve
                else f"Change request rejected and recorded as {transport_id} for architect review."
            ),
            created_at=now,
        )

    def list_entries(self, limit: int = 50) -> list[LedgerEntry]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM transport_ledger ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [LedgerEntry(**dict(r)) for r in rows]

    def verify_chain(self) -> LedgerVerificationResult:
        checked_at = datetime.now(UTC).isoformat()
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM transport_ledger ORDER BY id ASC").fetchall()

        prev_hash = GENESIS_HASH
        for row in rows:
            if row["prev_hash"] != prev_hash:
                return LedgerVerificationResult(
                    valid=False,
                    total_entries=len(rows),
                    broken_at_id=int(row["id"]),
                    head_hash=prev_hash,
                    checked_at=checked_at,
                    message=f"Hash chain break at entry id={row['id']}: prev_hash mismatch.",
                )
            hash_payload = {
                "transport_id": str(row["transport_id"]),
                "run_id": str(row["run_id"]),
                "approval_token": str(row["approval_token"]),
                "approved_by": str(row["approved_by"]),
                "decision": str(row["decision"]),
                "scenario_title": str(row["scenario_title"]),
                "risk_tier": str(row["risk_tier"]),
                "clean_core_before": int(row["clean_core_before"]),
                "clean_core_after": int(row["clean_core_after"]),
                "hours_saved": float(row["hours_saved"]),
                "target_package": str(row["target_package"]),
                "modernized_code_sha256": str(row["modernized_code_sha256"]),
                "notes": str(row["notes"]),
                "created_at": str(row["created_at"]),
            }
            expected = self._compute_entry_hash(prev_hash, hash_payload)
            if row["entry_hash"] != expected:
                return LedgerVerificationResult(
                    valid=False,
                    total_entries=len(rows),
                    broken_at_id=int(row["id"]),
                    head_hash=str(row["entry_hash"]),
                    checked_at=checked_at,
                    message=f"Tampering detected at entry id={row['id']} ({row['transport_id']}): SHA-256 mismatch.",
                )
            prev_hash = str(row["entry_hash"])

        return LedgerVerificationResult(
            valid=True,
            total_entries=len(rows),
            broken_at_id=None,
            head_hash=prev_hash,
            checked_at=checked_at,
            message=(
                f"Verified {len(rows)} ledger {('entry' if len(rows) == 1 else 'entries')}. Integrity check passed."
                if rows
                else "Audit ledger initialized and intact (0 transports recorded yet)."
            ),
        )


def get_audit_ledger() -> AuditLedger:
    settings = get_settings()
    return AuditLedger(settings.audit_db_path)
