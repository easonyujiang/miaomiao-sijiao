"""沙盒运行时核心

职责：
- 创建、恢复、结束 session
- 校验动作格式、幂等、乐观并发
- 调用插件 reducer 生成新状态与事件
- 追加不可变事件与快照
- 调用评估器与反馈生成
"""
from __future__ import annotations

import hashlib
import json
from typing import Any

from .registry import get_plugin
from .schemas import (
    Action,
    Artifact,
    DomainEvent,
    EvaluationResult,
    SandboxDefinition,
    SandboxSession,
    StateSnapshot,
)
from .store import SandboxStore


class SandboxRuntime:
    """沙盒运行时。"""

    def __init__(self, store: SandboxStore | None = None) -> None:
        self.store = store or SandboxStore()

    def create_session(
        self,
        definition: SandboxDefinition,
        user_id: str = "",
        user_context: dict[str, Any] | None = None,
        random_seed: int = 42,
    ) -> SandboxSession:
        plugin = get_plugin(definition.plugin.plugin_id, definition.plugin.version)
        state = plugin.create_initial_state(definition, user_context or {})

        session = SandboxSession(
            sandbox_id=definition.sandbox_id,
            definition_version=definition.version,
            plugin_id=definition.plugin.plugin_id,
            plugin_version=definition.plugin.version,
            user_id=user_id,
            random_seed=random_seed,
        )
        self.store.save_session(session)

        # 初始事件 seq=0
        initial_event = DomainEvent(
            seq=0,
            action_id=None,
            event_type="session_started",
            payload={"state": state, "random_seed": random_seed},
            actor_type="system",
            plugin_version=definition.plugin.version,
        )
        self.store.append_event(session.session_id, initial_event)
        self._take_snapshot(session, state, 0)

        session.state_version = 1
        session.latest_event_seq = 0
        self.store.save_session(session)
        return session

    def apply_action(
        self,
        session: SandboxSession,
        definition: SandboxDefinition,
        action: Action,
    ) -> tuple[SandboxSession, list[DomainEvent], EvaluationResult | None, dict[str, Any]]:
        plugin = get_plugin(definition.plugin.plugin_id, definition.plugin.version)

        # 乐观并发控制
        if action.expected_state_version is not None:
            if action.expected_state_version != session.state_version:
                raise StateVersionConflict(
                    expected=action.expected_state_version, current=session.state_version
                )

        # 幂等：同一 action_id 已处理则直接返回
        existing = self.store.get_event_by_action_id(session.session_id, action.action_id)
        if existing:
            events = self.store.get_events_after(session.session_id, existing.seq)
            return session, events, None, {}

        current_state = self._rebuild_state(session.session_id)
        new_state, event_payloads = plugin.apply_action(
            current_state, action, definition, {"random_seed": session.random_seed}
        )

        next_seq = session.latest_event_seq + 1
        events: list[DomainEvent] = []
        for idx, payload in enumerate(event_payloads):
            event = DomainEvent(
                seq=next_seq + idx,
                action_id=action.action_id,
                event_type=payload.get("event_type", "state_changed"),
                payload=payload,
                actor_type=action.actor_type,
                actor_id=action.actor_id,
                plugin_version=definition.plugin.version,
            )
            self.store.append_event(session.session_id, event)
            events.append(event)

        final_seq = next_seq + len(event_payloads) - 1
        self._take_snapshot(session, new_state, final_seq)

        session.latest_event_seq = final_seq
        session.state_version += 1
        self.store.save_session(session)

        # 评估
        all_events = self.store.get_events_after(session.session_id, 0)
        evaluation = plugin.evaluate(new_state, [e.model_dump() for e in all_events], definition)
        self.store.save_evaluation(session.session_id, evaluation)

        feedback = plugin.build_feedback(evaluation, new_state, definition)

        return session, events, evaluation, feedback

    def complete_session(
        self, session: SandboxSession, definition: SandboxDefinition
    ) -> Artifact:
        plugin = get_plugin(definition.plugin.plugin_id, definition.plugin.version)
        state = self._rebuild_state(session.session_id)
        events = self.store.get_events_after(session.session_id, 0)
        artifact = plugin.build_artifact(
            session, state, [e.model_dump() for e in events], definition
        )
        session.status = "completed"
        session.completed_at = __import__("datetime").datetime.utcnow()
        self.store.save_session(session)
        self.store.save_artifact(session.session_id, artifact)
        return artifact

    def _rebuild_state(self, session_id: str) -> dict[str, Any]:
        events = self.store.get_events_after(session_id, 0)
        if not events:
            return {}
        # 初始状态在 seq=0 的 payload.state 中
        state = events[0].payload.get("state", {})
        # 后续事件如需重建状态，应由插件在 apply_action 时通过 store 读取前一个状态
        # 这里简化：返回最新快照的状态
        latest_snapshot = self.store.get_latest_snapshot(session_id)
        if latest_snapshot:
            return latest_snapshot.state
        return state

    def _take_snapshot(
        self, session: SandboxSession, state: dict[str, Any], event_seq: int
    ) -> StateSnapshot:
        state_json = json.dumps(state, sort_keys=True, ensure_ascii=False)
        state_hash = hashlib.sha256(state_json.encode()).hexdigest()[:16]
        snapshot = StateSnapshot(
            event_seq=event_seq,
            state=state,
            state_hash=state_hash,
        )
        self.store.save_snapshot(session.session_id, snapshot)
        session.current_snapshot_id = snapshot.snapshot_id
        return snapshot


class StateVersionConflict(Exception):
    """乐观并发冲突。"""

    def __init__(self, expected: int, current: int) -> None:
        self.expected = expected
        self.current = current
        super().__init__(f"State version conflict: expected {expected}, got {current}")
