"""Local synthetic consent and human-approval ledger for the project demo."""

from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
import uuid
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path


SCOPES = {"health", "education"}
ACTION_SCOPES = {
    "health_referral": "health",
    "education_referral": "education",
    "scheme_review": "both",
}


class ConsentDenied(PermissionError):
    """Raised when a request lacks a valid purpose-specific scope."""


class ApprovalRequired(PermissionError):
    """Raised when a named caseworker has not approved the exact proposal."""


@dataclass(frozen=True)
class ActionProposal:
    child_id: str
    action_type: str
    owner: str
    due_date: str
    expected_benefit: str
    idempotency_key: str

    @property
    def required_scope(self) -> str:
        try:
            return ACTION_SCOPES[self.action_type]
        except KeyError as exc:
            raise ValueError("unsupported action type") from exc

    @property
    def proposal_hash(self) -> str:
        payload = json.dumps(self.__dict__, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(payload.encode()).hexdigest()


class ConsentActionLedger:
    """SQLite demo ledger. Production writes belong in the AlloyDB schema."""

    def __init__(self, path: str | Path = ":memory:") -> None:
        self.path = str(path)
        self._lock = threading.RLock()
        self._connection = sqlite3.connect(self.path, check_same_thread=False, isolation_level=None)
        self._connection.row_factory = sqlite3.Row
        self._connection.execute("PRAGMA foreign_keys = ON")
        self._create_schema()

    def close(self) -> None:
        self._connection.close()

    def _create_schema(self) -> None:
        self._connection.executescript("""
            CREATE TABLE IF NOT EXISTS consent_ledger (
                child_id TEXT NOT NULL,
                scope TEXT NOT NULL CHECK(scope IN ('health', 'education')),
                status TEXT NOT NULL CHECK(status IN ('granted', 'withdrawn')),
                valid_until TEXT,
                PRIMARY KEY (child_id, scope)
            );
            CREATE TABLE IF NOT EXISTS caseworker_approvals (
                approval_id TEXT PRIMARY KEY,
                proposal_hash TEXT NOT NULL,
                approved_by TEXT NOT NULL,
                created_at TEXT NOT NULL,
                used_at TEXT
            );
            CREATE TABLE IF NOT EXISTS case_actions (
                action_id TEXT PRIMARY KEY,
                child_id TEXT NOT NULL,
                action_type TEXT NOT NULL,
                required_scope TEXT NOT NULL,
                owner TEXT NOT NULL,
                due_date TEXT NOT NULL,
                expected_benefit TEXT NOT NULL,
                idempotency_key TEXT NOT NULL UNIQUE,
                approval_id TEXT NOT NULL REFERENCES caseworker_approvals(approval_id),
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS referrals (
                referral_id TEXT PRIMARY KEY,
                action_id TEXT NOT NULL UNIQUE REFERENCES case_actions(action_id),
                child_id TEXT NOT NULL,
                referral_type TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'proposed'
            );
            CREATE TABLE IF NOT EXISTS scheme_entitlements (
                entitlement_id TEXT PRIMARY KEY,
                action_id TEXT NOT NULL UNIQUE REFERENCES case_actions(action_id),
                child_id TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'review_requested'
            );
            CREATE TABLE IF NOT EXISTS action_audit (
                audit_id INTEGER PRIMARY KEY,
                occurred_at TEXT NOT NULL,
                agent_name TEXT NOT NULL,
                purpose TEXT NOT NULL,
                tool_name TEXT NOT NULL,
                input_hash TEXT NOT NULL,
                output_summary TEXT NOT NULL,
                approval_status TEXT NOT NULL,
                reason_code TEXT
            );
        """)

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _request_hash(child_id: str, scope: str, purpose: str, tool: str) -> str:
        value = json.dumps([child_id, scope, purpose, tool], separators=(",", ":"))
        return hashlib.sha256(value.encode()).hexdigest()

    def _audit(self, *, agent: str, purpose: str, tool: str, input_hash: str,
               summary: str, approval: str, reason: str | None = None) -> None:
        self._connection.execute(
            "INSERT INTO action_audit(occurred_at,agent_name,purpose,tool_name,input_hash,output_summary,approval_status,reason_code) "
            "VALUES(?,?,?,?,?,?,?,?)",
            (self._now(), agent, purpose, tool, input_hash, summary[:240], approval, reason),
        )

    def grant_demo_consent(self, child_id: str, scope: str, *, valid_until: str | None = None) -> None:
        """Create a synthetic consent fixture. Never use this method for real consent."""
        if scope not in SCOPES:
            raise ValueError("scope must be health or education")
        with self._lock:
            self._connection.execute(
                "INSERT INTO consent_ledger VALUES(?,?, 'granted', ?) "
                "ON CONFLICT(child_id, scope) DO UPDATE SET status='granted', valid_until=excluded.valid_until",
                (child_id, scope, valid_until),
            )

    def withdraw_demo_consent(self, child_id: str, scope: str) -> None:
        if scope not in SCOPES:
            raise ValueError("scope must be health or education")
        with self._lock:
            self._connection.execute(
                "UPDATE consent_ledger SET status='withdrawn' WHERE child_id=? AND scope=?",
                (child_id, scope),
            )

    def authorize_read(self, child_id: str, scope: str, *, agent: str, purpose: str,
                       tool: str) -> None:
        """Audit and authorize one scoped read before data access."""
        request_hash = self._request_hash(child_id, scope, purpose, tool)
        with self._lock:
            row = self._connection.execute(
                "SELECT status, valid_until FROM consent_ledger WHERE child_id=? AND scope=?",
                (child_id, scope),
            ).fetchone() if scope in SCOPES else None
            valid = bool(row and row["status"] == "granted"
                         and (row["valid_until"] is None or row["valid_until"] >= self._now()))
            if not valid:
                self._audit(agent=agent, purpose=purpose, tool=tool, input_hash=request_hash,
                            summary="read blocked before data access", approval="denied",
                            reason="consent_missing_withdrawn_expired_or_scope_invalid")
                raise ConsentDenied("consent scope does not authorize this read")
            self._audit(agent=agent, purpose=purpose, tool=tool, input_hash=request_hash,
                        summary="scoped read authorized", approval="not_required")

    def approve_action(self, proposal: ActionProposal, *, caseworker_id: str) -> str:
        if not caseworker_id.strip():
            raise ApprovalRequired("named caseworker approval required")
        self.authorize_read(proposal.child_id, proposal.required_scope if proposal.required_scope in SCOPES else "health",
                            agent="CaseworkerCompanion", purpose="review_action_proposal",
                            tool="check_consent")
        if proposal.required_scope == "both":
            self.authorize_read(proposal.child_id, "education", agent="CaseworkerCompanion",
                                purpose="review_action_proposal", tool="check_consent")
        approval_id = str(uuid.uuid4())
        with self._lock:
            self._connection.execute(
                "INSERT INTO caseworker_approvals VALUES(?,?,?,?,NULL)",
                (approval_id, proposal.proposal_hash, caseworker_id.strip(), self._now()),
            )
            self._audit(agent="CaseworkerCompanion", purpose="approve_specific_action",
                        tool="approve_action", input_hash=proposal.proposal_hash,
                        summary="caseworker approved proposal", approval="approved")
        return approval_id

    def commit_approved_action(self, proposal: ActionProposal, *, approval_id: str,
                               caseworker_id: str) -> str:
        if proposal.required_scope == "both":
            scopes = ("health", "education")
        else:
            scopes = (proposal.required_scope,)
        if not proposal.idempotency_key.strip():
            raise ValueError("idempotency key is required")
        with self._lock:
            self._connection.execute("BEGIN IMMEDIATE")
            try:
                for scope in scopes:
                    consent = self._connection.execute(
                        "SELECT status, valid_until FROM consent_ledger WHERE child_id=? AND scope=?",
                        (proposal.child_id, scope),
                    ).fetchone()
                    valid = bool(consent and consent["status"] == "granted"
                                 and (consent["valid_until"] is None or consent["valid_until"] >= self._now()))
                    if not valid:
                        raise ConsentDenied("consent scope no longer authorizes this action")

                existing = self._connection.execute(
                    "SELECT action_id FROM case_actions WHERE idempotency_key=?",
                    (proposal.idempotency_key,),
                ).fetchone()
                if existing:
                    action_id = existing["action_id"]
                    self._audit(agent="CaseworkerCompanion", purpose="commit_case_action",
                                tool="record_case_action", input_hash=proposal.proposal_hash,
                                summary="idempotent duplicate returned existing action", approval="approved")
                    self._connection.execute("COMMIT")
                    return action_id

                approval = self._connection.execute(
                    "SELECT proposal_hash, approved_by, used_at FROM caseworker_approvals WHERE approval_id=?",
                    (approval_id,),
                ).fetchone()
                if not (approval and approval["proposal_hash"] == proposal.proposal_hash
                        and approval["approved_by"] == caseworker_id and approval["used_at"] is None):
                    raise ApprovalRequired("matching, unused caseworker approval required")

                action_id = str(uuid.uuid4())
                self._connection.execute(
                    "INSERT INTO case_actions VALUES(?,?,?,?,?,?,?,?,?,?)",
                    (action_id, proposal.child_id, proposal.action_type, proposal.required_scope,
                     proposal.owner, date.fromisoformat(proposal.due_date).isoformat(),
                     proposal.expected_benefit[:240], proposal.idempotency_key, approval_id, self._now()),
                )
                if proposal.action_type.endswith("referral"):
                    self._connection.execute(
                        "INSERT INTO referrals VALUES(?,?,?,?,'proposed')",
                        (str(uuid.uuid4()), action_id, proposal.child_id, proposal.action_type),
                    )
                else:
                    self._connection.execute(
                        "INSERT INTO scheme_entitlements VALUES(?,?,?,'review_requested')",
                        (str(uuid.uuid4()), action_id, proposal.child_id),
                    )
                self._connection.execute(
                    "UPDATE caseworker_approvals SET used_at=? WHERE approval_id=?",
                    (self._now(), approval_id),
                )
                self._audit(agent="CaseworkerCompanion", purpose="commit_case_action",
                            tool="record_case_action", input_hash=proposal.proposal_hash,
                            summary="approved action and audit committed atomically", approval="approved")
                self._connection.execute("COMMIT")
                return action_id
            except Exception as exc:
                self._connection.execute("ROLLBACK")
                if isinstance(exc, (ConsentDenied, ApprovalRequired)):
                    self._audit(agent="CaseworkerCompanion", purpose="commit_case_action",
                                tool="record_case_action", input_hash=proposal.proposal_hash,
                                summary="write blocked; transaction rolled back", approval="denied",
                                reason="consent_or_approval_check_failed")
                raise

    def audit_events(self) -> list[dict[str, object]]:
        rows = self._connection.execute(
            "SELECT occurred_at,agent_name,purpose,tool_name,input_hash,output_summary,approval_status,reason_code "
            "FROM action_audit ORDER BY audit_id"
        ).fetchall()
        return [dict(row) for row in rows]

    def audit_external_tool(self, *, agent: str, purpose: str, tool: str,
                            arguments: dict[str, object], summary: str,
                            approval: str = "not_required", reason: str | None = None) -> None:
        request_hash = hashlib.sha256(
            json.dumps(arguments, sort_keys=True, default=str, separators=(",", ":")).encode()
        ).hexdigest()
        with self._lock:
            self._audit(agent=agent, purpose=purpose, tool=tool, input_hash=request_hash,
                        summary=summary, approval=approval, reason=reason)

    def action_count(self) -> int:
        return self._connection.execute("SELECT COUNT(*) FROM case_actions").fetchone()[0]
