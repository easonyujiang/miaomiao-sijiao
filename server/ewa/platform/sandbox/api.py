"""沙盒引擎 REST API

提供 /api/v1/plugins、/api/v1/sandboxes、/api/v1/sessions。
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .registry import list_plugins, load_builtin_plugins
from .runtime import SandboxRuntime, StateVersionConflict
from .schemas import Action, Artifact, SandboxDefinition, SandboxSession
from .store import SandboxStore

router = APIRouter(prefix="/api/v1")

# 启动时加载内置插件
load_builtin_plugins()

_runtime = SandboxRuntime(store=SandboxStore())

# 内存中的定义仓库（比赛阶段先简单处理）
_definitions: dict[str, SandboxDefinition] = {}

# 种子：内置场景自动发布
def _seed_default_sandboxes() -> None:
    from ewa.plugins.macro_strategy.scenarios import DEFAULT_SCENARIOS

    for scenario in DEFAULT_SCENARIOS.values():
        try:
            definition = SandboxDefinition(**scenario)
            definition.status = "published"
            _definitions[definition.sandbox_id] = definition
        except Exception:
            pass


_seed_default_sandboxes()


class CreateSessionRequest(BaseModel):
    user_id: str = ""
    user_context: dict[str, Any] = Field(default_factory=dict)
    random_seed: int = 42


class SubmitActionRequest(BaseModel):
    action: Action


class SandboxDefinitionPayload(BaseModel):
    definition: SandboxDefinition


@router.get("/plugins")
async def list_plugin_manifests():
    return {"plugins": [m.model_dump() for m in list_plugins()]}


@router.get("/plugins/{plugin_id}/definition-schema")
async def get_definition_schema(plugin_id: str):
    from .registry import get_plugin

    try:
        plugin = get_plugin(plugin_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Plugin not found")
    return {"schema": plugin.definition_schema()}


@router.post("/sandboxes")
async def publish_sandbox(payload: SandboxDefinitionPayload):
    definition = payload.definition
    definition.status = "published"
    _definitions[definition.sandbox_id] = definition
    return {"sandbox_id": definition.sandbox_id, "version": definition.version}


@router.get("/sandboxes/{sandbox_id}")
async def get_sandbox(sandbox_id: str):
    if sandbox_id not in _definitions:
        raise HTTPException(status_code=404, detail="Sandbox not found")
    return _definitions[sandbox_id].model_dump()


@router.post("/sandboxes/{sandbox_id}/sessions")
async def create_session(sandbox_id: str, req: CreateSessionRequest):
    if sandbox_id not in _definitions:
        raise HTTPException(status_code=404, detail="Sandbox not found")
    definition = _definitions[sandbox_id]
    session = _runtime.create_session(
        definition, req.user_id, req.user_context, req.random_seed
    )
    return session.model_dump()


@router.get("/sessions/{session_id}")
async def get_session(session_id: str):
    session = _runtime.store.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session.model_dump()


@router.post("/sessions/{session_id}/actions")
async def submit_action(session_id: str, req: SubmitActionRequest):
    session = _runtime.store.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    definition = _definitions.get(session.sandbox_id)
    if not definition:
        raise HTTPException(status_code=404, detail="Sandbox definition not found")

    try:
        session, events, evaluation, feedback = _runtime.apply_action(
            session, definition, req.action
        )
    except StateVersionConflict as exc:
        raise HTTPException(
            status_code=409,
            detail={
                "error": "state_version_conflict",
                "expected": exc.expected,
                "current": exc.current,
            },
        )

    return {
        "session": session.model_dump(),
        "events": [e.model_dump() for e in events],
        "evaluation": evaluation.model_dump() if evaluation else None,
        "feedback": feedback,
    }


@router.get("/sessions/{session_id}/events")
async def get_events(session_id: str):
    events = _runtime.store.get_events_after(session_id, 0)
    return {"events": [e.model_dump() for e in events]}


@router.get("/sessions/{session_id}/evaluations")
async def get_evaluations(session_id: str):
    evaluations = _runtime.store.get_evaluations(session_id)
    return {"evaluations": [e.model_dump() for e in evaluations]}


@router.post("/sessions/{session_id}/complete")
async def complete_session(session_id: str):
    session = _runtime.store.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    definition = _definitions.get(session.sandbox_id)
    if not definition:
        raise HTTPException(status_code=404, detail="Sandbox definition not found")

    artifact = _runtime.complete_session(session, definition)
    return artifact.model_dump()


@router.get("/artifacts/{artifact_id}")
async def get_artifact(artifact_id: str):
    # 简单线性扫描
    for artifact in _runtime.store._artifacts.values():
        if artifact.artifact_id == artifact_id:
            return artifact.model_dump()
    raise HTTPException(status_code=404, detail="Artifact not found")


@router.get("/market-data/health")
async def market_data_health():
    from ewa.platform.market_data import get_market_data_adapter

    adapter = get_market_data_adapter()
    return adapter.health()


@router.get("/market-data/macro")
async def market_data_macro(country: str, start_year: int, end_year: int):
    from ewa.platform.market_data import get_market_data_adapter

    adapter = get_market_data_adapter()
    try:
        data = adapter.get_macro_history(country, start_year, end_year)
        return {"country": country, "data": data}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
