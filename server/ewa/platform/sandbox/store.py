"""沙盒运行时存储接口与内存实现

比赛阶段先用内存实现，后续可替换为 SQLite/PostgreSQL 实现。
"""
from __future__ import annotations

from typing import Any

from .schemas import Artifact, DomainEvent, EvaluationResult, SandboxSession, StateSnapshot


class SandboxStore:
    """存储接口。"""

    def __init__(self) -> None:
        self._sessions: dict[str, SandboxSession] = {}
        self._events: dict[str, list[DomainEvent]] = {}
        self._snapshots: dict[str, list[StateSnapshot]] = {}
        self._evaluations: dict[str, list[EvaluationResult]] = {}
        self._artifacts: dict[str, Artifact] = {}

    def save_session(self, session: SandboxSession) -> None:
        self._sessions[session.session_id] = session

    def get_session(self, session_id: str) -> SandboxSession | None:
        return self._sessions.get(session_id)

    def append_event(self, session_id: str, event: DomainEvent) -> None:
        self._events.setdefault(session_id, []).append(event)
        self._events[session_id].sort(key=lambda e: e.seq)

    def get_events_after(self, session_id: str, seq: int) -> list[DomainEvent]:
        events = self._events.get(session_id, [])
        return [e for e in events if e.seq >= seq]

    def get_event_by_action_id(self, session_id: str, action_id: str) -> DomainEvent | None:
        for event in self._events.get(session_id, []):
            if event.action_id == action_id:
                return event
        return None

    def save_snapshot(self, session_id: str, snapshot: StateSnapshot) -> None:
        self._snapshots.setdefault(session_id, []).append(snapshot)

    def get_latest_snapshot(self, session_id: str) -> StateSnapshot | None:
        snapshots = self._snapshots.get(session_id, [])
        if not snapshots:
            return None
        return max(snapshots, key=lambda s: s.event_seq)

    def save_evaluation(self, session_id: str, evaluation: EvaluationResult) -> None:
        self._evaluations.setdefault(session_id, []).append(evaluation)

    def get_evaluations(self, session_id: str) -> list[EvaluationResult]:
        return self._evaluations.get(session_id, [])

    def save_artifact(self, session_id: str, artifact: Artifact) -> None:
        self._artifacts[session_id] = artifact

    def get_artifact(self, session_id: str) -> Artifact | None:
        return self._artifacts.get(session_id)
