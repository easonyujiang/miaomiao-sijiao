"""宏观战略模拟插件

示例：日本失去的三十年、广场协议等历史事件推演。
"""
from __future__ import annotations

import json
from typing import Any

from ewa.platform.sandbox.registry import ScenarioPlugin
from ewa.platform.sandbox.schemas import (
    Action,
    Artifact,
    EvaluationResult,
    PluginManifest,
    SandboxDefinition,
    SandboxSession,
)

from .scenarios import JAPAN_LOST_30_SCENARIO


class MacroStrategyPlugin(ScenarioPlugin):
    """宏观战略插件。"""

    @property
    def manifest(self) -> PluginManifest:
        return PluginManifest(
            plugin_id="macro_strategy",
            version="1.0.0",
            name="宏观战略模拟",
            description="把财金/地缘/商业视频变成国家战略或资本推演沙盘",
            content_signals={
                "keywords": ["央行", "汇率", "GDP", "通胀", "广场协议", "债务危机", "央行行长"],
                "entities": ["国家", "央行", "财团", "企业"],
                "time_periods": True,
            },
        )

    def definition_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "required": ["role", "stages"],
            "properties": {
                "role": {"type": "string", "enum": ["central_bank", "nation", "conglomerate"]},
                "stages": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "required": ["stage_id", "title", "event", "decisions"],
                        "properties": {
                            "stage_id": {"type": "string"},
                            "title": {"type": "string"},
                            "source_video_ms": {"type": "integer"},
                            "event": {"type": "object"},
                            "decisions": {"type": "array"},
                            "historical_outcome": {"type": "string"},
                            "effects": {"type": "object"},
                        },
                    },
                },
            },
        }

    def state_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "required": ["stage_index"],
            "properties": {
                "stage_index": {"type": "integer"},
                "year": {"type": "integer"},
                "gdp_growth": {"type": "number"},
                "inflation": {"type": "number"},
                "unemployment": {"type": "number"},
                "usd_jpy": {"type": "number"},
                "reserves": {"type": "number"},
                "debt_gdp_ratio": {"type": "number"},
                "stock_index": {"type": "number"},
                "public_satisfaction": {"type": "number"},
            },
        }

    def action_schemas(self) -> dict[str, dict[str, Any]]:
        return {
            "policy_decision": {
                "type": "object",
                "required": ["stage_id", "decision_id"],
                "properties": {
                    "stage_id": {"type": "string"},
                    "decision_id": {"type": "string"},
                },
            }
        }

    def compile(self, method_model: dict[str, Any], author_config: dict[str, Any]) -> dict[str, Any]:
        # 比赛阶段：直接返回一个预置场景作为示例
        # 后续可由 LLM 根据 method_model 动态生成
        scenario = JAPAN_LOST_30_SCENARIO
        scenario["title"] = author_config.get("title", scenario["title"])
        return scenario

    def validate_definition(self, definition: dict[str, Any]) -> tuple[bool, list[str]]:
        errors = []
        if "stages" not in definition or not definition["stages"]:
            errors.append("stages 不能为空")
        for idx, stage in enumerate(definition.get("stages", [])):
            for key in ("stage_id", "title", "event", "decisions"):
                if key not in stage:
                    errors.append(f"stage[{idx}] 缺少 {key}")
        return (len(errors) == 0, errors)

    def create_initial_state(
        self, definition: SandboxDefinition, user_context: dict[str, Any]
    ) -> dict[str, Any]:
        init = definition.initial_state.copy()
        init.setdefault("stage_index", 0)
        init.setdefault("decisions_history", [])
        init.setdefault("events_history", [])
        return init

    def apply_action(
        self,
        state: dict[str, Any],
        action: Action,
        definition: SandboxDefinition,
        context: dict[str, Any],
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        new_state = json.loads(json.dumps(state))
        payload = action.payload
        action_type = action.type

        if action_type != "policy_decision":
            raise ValueError(f"Unsupported action type: {action_type}")

        stage_id = payload.get("stage_id")
        decision_id = payload.get("decision_id")
        stage_index = new_state.get("stage_index", 0)
        stages = definition.stages

        if stage_index >= len(stages):
            raise ValueError("No more stages")

        current_stage = stages[stage_index]
        if current_stage["stage_id"] != stage_id:
            raise ValueError(f"Stage mismatch: expected {current_stage['stage_id']}, got {stage_id}")

        decision = next((d for d in current_stage["decisions"] if d["id"] == decision_id), None)
        if not decision:
            raise ValueError(f"Decision not found: {decision_id}")

        # 应用决策效果
        effects = decision.get("effects", {})
        for key, delta in effects.items():
            if isinstance(delta, (int, float)) and key in new_state and isinstance(new_state[key], (int, float)):
                new_state[key] += delta

        new_state["decisions_history"].append({
            "stage_id": stage_id,
            "decision_id": decision_id,
            "text": decision.get("text", ""),
        })
        new_state["events_history"].append({
            "stage_id": stage_id,
            "event": current_stage["event"],
        })

        # 进入下一关
        new_state["stage_index"] = stage_index + 1

        event_payload = {
            "event_type": "policy_decision_applied",
            "stage_id": stage_id,
            "decision_id": decision_id,
            "new_state": new_state,
        }
        return new_state, [event_payload]

    def evaluate(
        self,
        state: dict[str, Any],
        events: list[dict[str, Any]],
        definition: SandboxDefinition,
    ) -> EvaluationResult:
        stages = definition.stages
        stage_index = state.get("stage_index", 0)
        decisions = state.get("decisions_history", [])

        historical_fit = 0.0
        if decisions and stage_index > 0:
            last_decision = decisions[-1]
            current_stage = stages[min(stage_index - 1, len(stages) - 1)]
            if current_stage.get("historical_outcome") == last_decision["decision_id"]:
                historical_fit = 1.0
            else:
                historical_fit = 0.3

        stability = self._compute_stability(state)
        resilience = self._compute_resilience(state)
        public_satisfaction = state.get("public_satisfaction", 50) / 100.0

        overall = round(
            historical_fit * 0.35 + stability * 0.25 + resilience * 0.25 + public_satisfaction * 0.15,
            2,
        )

        return EvaluationResult(
            evaluator_id="macro_strategy",
            evaluator_version="1.0.0",
            overall_score=overall,
            confidence=0.85,
            dimensions=[
                {"key": "historical_fit", "score": historical_fit, "label": "历史契合度"},
                {"key": "stability", "score": stability, "label": "经济稳定性"},
                {"key": "resilience", "score": resilience, "label": "抗风险能力"},
                {"key": "public_satisfaction", "score": public_satisfaction, "label": "民众满意度"},
            ],
            source_event_seq=events[-1]["seq"] if events else 0,
        )

    def _compute_stability(self, state: dict[str, Any]) -> float:
        gdp = state.get("gdp_growth", 0)
        inflation = state.get("inflation", 0)
        unemployment = state.get("unemployment", 0)
        score = 1.0
        if gdp < -2:
            score -= 0.3
        if inflation > 10 or inflation < -2:
            score -= 0.3
        if unemployment > 8:
            score -= 0.3
        return max(0.0, min(1.0, score))

    def _compute_resilience(self, state: dict[str, Any]) -> float:
        reserves = state.get("reserves", 0)
        debt = state.get("debt_gdp_ratio", 0)
        score = 0.5
        if reserves > 200:
            score += 0.25
        if debt < 100:
            score += 0.25
        if debt > 200:
            score -= 0.3
        return max(0.0, min(1.0, score))

    def build_feedback(
        self, evaluation: EvaluationResult, state: dict[str, Any], definition: SandboxDefinition
    ) -> dict[str, Any]:
        stage_index = state.get("stage_index", 0)
        stages = definition.stages
        next_stage = stages[stage_index] if stage_index < len(stages) else None

        messages = []
        if evaluation.overall_score >= 0.8:
            messages.append("这个决策和历史最优解非常接近，继续保持！")
        elif evaluation.overall_score >= 0.5:
            messages.append("决策合理，但还有优化空间。")
        else:
            messages.append("这个选择可能带来较大风险，建议回看原视频再思考。")

        recommended_actions = []
        if next_stage:
            recommended_actions.append({
                "type": "seek_video",
                "payload": {"source_video_ms": next_stage.get("source_video_ms", 0)},
            })

        return {
            "messages": messages,
            "severity": "info" if evaluation.overall_score >= 0.5 else "warning",
            "recommended_actions": recommended_actions,
        }

    def build_artifact(
        self,
        session: SandboxSession,
        state: dict[str, Any],
        events: list[dict[str, Any]],
        definition: SandboxDefinition,
    ) -> Artifact:
        decisions = state.get("decisions_history", [])
        return Artifact(
            artifact_type="macro_strategy_report",
            title=f"{definition.title} — 战略复盘报告",
            payload={
                "final_score": round(state.get("public_satisfaction", 50) / 100.0, 2),
                "decisions": decisions,
                "final_state": {k: v for k, v in state.items() if k not in ("decisions_history", "events_history")},
                "comparison": "你的路线 vs 历史路线（待扩展）",
            },
            final_event_seq=events[-1]["seq"] if events else 0,
            definition_version=definition.version,
        )
