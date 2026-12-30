"""插件注册表与协议基类

所有场景插件必须实现 ScenarioPlugin 接口，并通过 register_plugin 注册。
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from .schemas import (
    Action,
    Artifact,
    EvaluationResult,
    PluginManifest,
    SandboxDefinition,
    SandboxSession,
    StateSnapshot,
)


class ScenarioPlugin(ABC):
    """场景插件接口。"""

    @property
    @abstractmethod
    def manifest(self) -> PluginManifest:
        """返回插件声明。"""
        ...

    @abstractmethod
    def definition_schema(self) -> dict[str, Any]:
        """返回 definition 的 JSON Schema。"""
        ...

    @abstractmethod
    def state_schema(self) -> dict[str, Any]:
        """返回 state 的 JSON Schema。"""
        ...

    @abstractmethod
    def action_schemas(self) -> dict[str, dict[str, Any]]:
        """返回各 action type 的 JSON Schema。"""
        ...

    @abstractmethod
    def compile(self, method_model: dict[str, Any], author_config: dict[str, Any]) -> dict[str, Any]:
        """把 MethodModel 编译成插件定义草稿。"""
        ...

    @abstractmethod
    def validate_definition(self, definition: dict[str, Any]) -> tuple[bool, list[str]]:
        """校验定义是否合法。"""
        ...

    @abstractmethod
    def create_initial_state(
        self, definition: SandboxDefinition, user_context: dict[str, Any]
    ) -> dict[str, Any]:
        """创建初始状态。"""
        ...

    @abstractmethod
    def apply_action(
        self,
        state: dict[str, Any],
        action: Action,
        definition: SandboxDefinition,
        context: dict[str, Any],
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        """应用动作，返回 (new_state, events_payloads)。"""
        ...

    @abstractmethod
    def evaluate(
        self,
        state: dict[str, Any],
        events: list[dict[str, Any]],
        definition: SandboxDefinition,
    ) -> EvaluationResult:
        """评估当前状态。"""
        ...

    @abstractmethod
    def build_feedback(
        self, evaluation: EvaluationResult, state: dict[str, Any], definition: SandboxDefinition
    ) -> dict[str, Any]:
        """构建反馈文案/推荐动作。"""
        ...

    @abstractmethod
    def build_artifact(
        self, session: SandboxSession, state: dict[str, Any], events: list[dict[str, Any]],
        definition: SandboxDefinition,
    ) -> Artifact:
        """构建最终产物。"""
        ...

    def redact_public_artifact(self, artifact: Artifact) -> Artifact:
        """公开分享前脱敏，默认原样返回。"""
        return artifact


class PluginRegistry:
    """插件注册表。"""

    def __init__(self) -> None:
        self._plugins: dict[str, ScenarioPlugin] = {}

    def register(self, plugin: ScenarioPlugin) -> None:
        manifest = plugin.manifest
        key = f"{manifest.plugin_id}@{manifest.version}"
        self._plugins[key] = plugin
        # 同时注册不带版本号的最新版引用
        self._plugins[manifest.plugin_id] = plugin

    def get(self, plugin_id: str, version: str | None = None) -> ScenarioPlugin:
        key = f"{plugin_id}@{version}" if version else plugin_id
        if key not in self._plugins:
            raise KeyError(f"Plugin not found: {key}")
        return self._plugins[key]

    def list_manifests(self) -> list[PluginManifest]:
        seen = set()
        manifests = []
        for plugin in self._plugins.values():
            m = plugin.manifest
            if m.plugin_id in seen:
                continue
            seen.add(m.plugin_id)
            manifests.append(m)
        return manifests


# 全局注册表实例
_registry = PluginRegistry()


def register_plugin(plugin: ScenarioPlugin) -> None:
    _registry.register(plugin)


def get_plugin(plugin_id: str, version: str | None = None) -> ScenarioPlugin:
    return _registry.get(plugin_id, version)


def list_plugins() -> list[PluginManifest]:
    return _registry.list_manifests()


def load_builtin_plugins() -> None:
    """加载仓库内置插件。"""
    from ewa.plugins.macro_strategy.plugin import MacroStrategyPlugin

    register_plugin(MacroStrategyPlugin())
