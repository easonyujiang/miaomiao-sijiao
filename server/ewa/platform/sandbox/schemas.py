"""沙盒引擎核心数据模型与 JSON Schema

所有字段均为通用层字段，不包含任何垂类语义。
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field


class PluginManifest(BaseModel):
    """插件声明。"""

    plugin_id: str
    version: str
    schema_version: str = "1"
    name: str
    description: str = ""
    content_signals: dict[str, Any] = Field(default_factory=dict)


class SandboxDefinition(BaseModel):
    """已发布的沙盒定义，immutable。"""

    sandbox_id: str
    version: int = 1
    plugin: PluginManifest
    title: str
    description: str = ""
    role: str = ""
    learning_objectives: list[str] = Field(default_factory=list)
    initial_state: dict[str, Any] = Field(default_factory=dict)
    stages: list[dict[str, Any]] = Field(default_factory=list)
    available_actions: list[dict[str, Any]] = Field(default_factory=list)
    evaluation_config: dict[str, Any] = Field(default_factory=dict)
    feedback_config: dict[str, Any] = Field(default_factory=dict)
    artifact_config: dict[str, Any] = Field(default_factory=dict)
    status: Literal["draft", "published", "archived"] = "published"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    content_hash: str = ""


class Action(BaseModel):
    """用户或系统提交的动作。"""

    action_id: str = Field(default_factory=lambda: str(uuid4()))
    type: str
    payload: dict[str, Any] = Field(default_factory=dict)
    expected_state_version: int | None = None
    actor_type: Literal["user", "system", "plugin"] = "user"
    actor_id: str = ""
    created_at: datetime = Field(default_factory=datetime.utcnow)


class DomainEvent(BaseModel):
    """动作产生后追加的不可变事件。"""

    event_id: str = Field(default_factory=lambda: str(uuid4()))
    seq: int
    action_id: str | None = None
    event_type: str
    payload: dict[str, Any] = Field(default_factory=dict)
    actor_type: Literal["user", "system", "plugin"] = "user"
    actor_id: str = ""
    plugin_version: str = ""
    created_at: datetime = Field(default_factory=datetime.utcnow)


class StateSnapshot(BaseModel):
    """状态快照。"""

    snapshot_id: str = Field(default_factory=lambda: str(uuid4()))
    event_seq: int
    state_schema_version: str = "1"
    state: dict[str, Any] = Field(default_factory=dict)
    state_hash: str = ""
    created_at: datetime = Field(default_factory=datetime.utcnow)


class EvaluationResult(BaseModel):
    """评估结果。"""

    evaluation_id: str = Field(default_factory=lambda: str(uuid4()))
    evaluator_id: str = ""
    evaluator_version: str = ""
    status: Literal["valid", "invalid", "pending"] = "valid"
    overall_score: float = 0.0
    confidence: float = 1.0
    dimensions: list[dict[str, Any]] = Field(default_factory=list)
    violations: list[dict[str, Any]] = Field(default_factory=list)
    improvement_actions: list[dict[str, Any]] = Field(default_factory=list)
    source_event_seq: int = 0
    recommended_checkpoint: int | None = None
    result_json: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Artifact(BaseModel):
    """可分享产物。"""

    artifact_id: str = Field(default_factory=lambda: str(uuid4()))
    artifact_type: str = ""
    schema_version: str = "1"
    title: str = ""
    payload: dict[str, Any] = Field(default_factory=dict)
    rendered_assets: list[dict[str, Any]] = Field(default_factory=list)
    visibility: Literal["private", "unlisted", "public"] = "unlisted"
    definition_version: int = 1
    final_event_seq: int = 0
    created_at: datetime = Field(default_factory=datetime.utcnow)


class SandboxSession(BaseModel):
    """沙盒运行会话。"""

    session_id: str = Field(default_factory=lambda: str(uuid4()))
    sandbox_id: str
    definition_version: int
    plugin_id: str
    plugin_version: str
    user_id: str = ""
    status: Literal["active", "completed", "abandoned"] = "active"
    state_version: int = 0
    latest_event_seq: int = 0
    current_snapshot_id: str | None = None
    random_seed: int = 42
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: datetime | None = None


class MethodModel(BaseModel):
    """从视频提取的方法模型。"""

    method_id: str = Field(default_factory=lambda: str(uuid4()))
    video_id: str
    goal: str = ""
    concepts: list[dict[str, Any]] = Field(default_factory=list)
    steps: list[dict[str, Any]] = Field(default_factory=list)
    rules: list[dict[str, Any]] = Field(default_factory=list)
    decisions: list[dict[str, Any]] = Field(default_factory=list)
    assumptions: list[dict[str, Any]] = Field(default_factory=list)
    confidence: float = 0.0
    created_at: datetime = Field(default_factory=datetime.utcnow)
