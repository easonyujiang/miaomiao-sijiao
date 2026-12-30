# 视频 → 可交互沙盒引擎架构设计

> 比赛版定位：先把「宏观战略模拟」打磨到最好，再向评委证明同一引擎可以泛化到任意视频。
> 一句话主张：**把每一条财金/地缘/商业视频，变成一局可推演、可重玩、可分享的战略沙盘游戏。**

---

## 1. 定位与边界

### 1.1 核心愿景

让视频不只是被观看的内容，而是可以被进入、试错、完成的互动入口。本次比赛深扎一个场景：

- **玩家角色**：国家 / 央行 / 财团 / 企业
- **内容来源**：B站/抖音财金、地缘、商业类视频（如空山猎人、巫师财经风格内容）
- **核心闭环**：观看 → 进入沙盘 → 关卡推演 → 获得反馈 → 回看原视频 → 再推演 → 分享复盘

### 1.2 明确不做

- 不产生任何真实交易，不连接真实证券账户。
- 不提供投资建议，所有结果均为教育模拟。
- 不复制博主声音、外貌或人格。
- 比赛阶段不做唱歌音频评分管道的真实实现（只作为架构层面的第二插件示意）。

### 1.3 关键产品决策

| 决策 | 选择 |
|---|---|
| 主线玩法 | 宏观战略沙盘（国家/央行/财团决策） |
| 前端形态 | 手机端「人生大富翁」式轨道关卡为主，扩展浮窗紧凑决策卡为备选 |
| 数据 | 历史宏观数据为主，当前市场数据为辅，均只用于沙盘计算 |
| 泛化叙事 | 用户刷到同类视频，扩展自动识别并生成可进入的沙盒 |
| 自动化程度 | 比赛：自动草案 + 人工审核发布；商业化：逐步走向全自动化 |

---

## 2. 核心抽象层与插件协议

### 2.1 通用引擎一等对象

通用引擎只理解以下对象，不包含任何领域字段：

| 对象 | 职责 |
|---|---|
| `VideoEvidenceBundle` | 视频元数据、时间轴、字幕/关键帧/音频特征的血缘包 |
| `MethodModel` | 从视频提取的目标、概念、步骤、规则、假设，且每条都带 `evidence_refs` |
| `SandboxDefinition` | 已发布的玩法定义：初始状态、合法动作、迁移规则、评估配置、产物模板 |
| `SandboxSession` | 一次用户运行实例 |
| `Action` / `Event` | 用户或系统提交的动作，以及动作产生后不可变的事件 |
| `StateSnapshot` | 某一事件序号后的完整状态快照 |
| `EvaluationResult` | 评估输出：分数、维度、违规、改进建议、推荐回溯点 |
| `Artifact` | 可分享的成果产物 |

### 2.2 插件接口 `ScenarioPlugin`

每个插件必须实现：

```text
manifest()
definition_schema()
state_schema()
action_schemas()
compile(method_model, author_config)
validate_definition(definition)
create_initial_state(definition, user_context)
apply_action(state, action, context) -> (new_state, events)
evaluate(state, events, definition)
build_feedback(evaluation, context)
build_artifact(session)
```

### 2.3 关键约束

1. **LLM 不决定运行时规则**。它只用于「从视频抽方法」和「生成反馈文案」。状态迁移由版本化的插件 reducer 完成。
2. **定义版本化**。`SandboxDefinition` 一旦发布不可原地修改，只能发新版本；旧 session 固定使用启动时的版本。
3. **事件可重放**。给定同一个定义、同一组事件、同一个随机种子，必须得到相同状态。

---

## 3. 后端模块、数据模型与 API

### 3.1 目录结构

```text
server/ewa/
├── platform/
│   ├── media/          # 视频登记、素材处理、证据包
│   ├── extraction/     # MethodModel 提取 + PluginMatcher
│   ├── authoring/      # 草稿、编译、审核、发布
│   ├── sandbox/        # Runtime、Registry、Event、Snapshot
│   ├── evaluation/     # 评估编排
│   ├── artifacts/      # 产物生成与分享
│   ├── jobs/           # 异步任务
│   └── market_data/    # 历史/当前市场数据适配器
└── plugins/
    ├── macro_strategy/ # 宏观战略模拟（比赛主打）
    └── singing/        # 后续迁移示意
```

### 3.2 市场数据层

| 数据源 | 用途 | 备注 |
|---|---|---|
| **AKShare** | 主选 | 免费、无 Token，适合比赛 demo |
| **Tushare Pro** | 备选 | 更稳定，但实时/高级数据需积分 |
| **Cached Provider** | 离线兜底 | 预存 JSON/CSV，保证无网络也能演示 |

```text
market_data/
├── adapter.py
├── akshare_provider.py
├── tushare_provider.py
└── cached_provider.py
```

### 3.3 核心数据表

通用层：

- `videos`：视频元数据、授权状态、内容哈希
- `method_models`：从视频提取的方法模型
- `sandbox_definitions` / `sandbox_definition_versions`：已发布定义，immutable
- `sandbox_sessions`：运行实例
- `session_events`：不可变事件流，`UNIQUE(session_id, seq)`
- `session_snapshots`：状态快照
- `evaluations`：评估结果
- `artifacts` / `share_links`：产物与分享

### 3.4 API 设计

统一 `/api/v1/`：

```http
# 视频与处理
POST /api/v1/videos
POST /api/v1/videos/{id}/process
GET  /api/v1/jobs/{id}

# 方法与创作
POST /api/v1/videos/{id}/method-extractions
GET  /api/v1/methods/{id}
POST /api/v1/sandbox-drafts
POST /api/v1/sandbox-drafts/{id}/compile
POST /api/v1/sandbox-drafts/{id}/publish

# 插件能力
GET /api/v1/plugins
GET /api/v1/plugins/{plugin_id}/definition-schema

# 运行时
POST /api/v1/sandboxes/{id}/sessions
GET  /api/v1/sessions/{id}
POST /api/v1/sessions/{id}/actions
GET  /api/v1/sessions/{id}/events
GET  /api/v1/sessions/{id}/evaluations
POST /api/v1/sessions/{id}/complete

# 产物与分享
POST /api/v1/sessions/{id}/artifacts
GET  /api/v1/artifacts/{id}
GET  /s/{token}
```

Action 请求必须带幂等键与预期状态版本：

```json
{
  "action_id": "client-uuid",
  "type": "set_interest_rate",
  "payload": { "rate": 2.5 },
  "expected_state_version": 7
}
```

---

## 4. 前端沙盒壳与插件渲染层

### 4.1 核心组件

| 组件 | 职责 |
|---|---|
| `SandboxShell` | 页面框架：标题、进度、全局控件 |
| `PluginRenderer` | 根据 `definition.plugin.id` 加载对应插件 UI |
| `ActionPanel` | 渲染当前合法动作（按钮、卡片、滑块） |
| `FeedbackPanel` | 显示猫导师反馈、评分、推荐回溯点 |
| `ArtifactViewer` | 展示可分享产物 |
| `VideoBridge` | 与扩展或原生 `<video>` 通信，实现 `seek`/`play`/`pause` |

### 4.2 插件 UI 协议

```typescript
export interface SandboxPluginUI {
  render(state: unknown, actions: Action[]): React.ReactNode;
  renderFeedback(evaluation: EvaluationResult): React.ReactNode;
  renderArtifact(artifact: Artifact): React.ReactNode;
}
```

### 4.3 宏观战略插件的手机端 UI：人生大富翁

- 一条时间轴/轨道，每个格子是一个 `Stage`
- 右下角资产盘：现金、外汇储备、国债、企业估值、民意/股东满意度
- 行动卡：加息/降息、财政刺激、贸易谈判、并购、对冲
- 危机格/奖励格触发历史事件
- 终点生成「战略复盘报告」

### 4.4 底部常驻控件

```text
[⏪ 倒带回上一关]  [▶️ 回看原视频]  [📊 当前状态]  [🏁 结束并生成报告]
```

- **倒带**：回退到上一关或指定 checkpoint，状态重算。
- **回看原视频**：跳转到该关卡对应的视频时间戳 `source_video_ms`。

---

## 5. 宏观战略模拟插件（比赛核心）

### 5.1 可扮演角色

| 角色 | 适用视频 |
|---|---|
| 国家 / 央行 | 日本失去的三十年、德国依赖中国、委内瑞拉危机 |
| 财团 / 企业 | LV资本帝国、波音崛起、华为换道超车 |
| 投资人 / 基金 | 香港金融保卫战、并购案例 |

### 5.2 关卡 `Stage` 来自视频叙事

以《日本失去的三十年》为例：

| 关卡 | 视频节点 | 玩家决策 |
|---|---|---|
| 广场协议前夜 | 日元升值压力 | 央行是否干预汇率？ |
| 泡沫巅峰 | 股市/楼市狂热 | 是否加息刺破泡沫？ |
| 泡沫破裂 | 银行坏账爆发 | 救助银行还是放任破产？ |
| 失去的三十年 | 通缩螺旋 | 财政刺激还是结构性改革？ |
| 终局 | 对比现实结果 | 你的路线 vs 历史路线 |

每个 `Stage` 的配置从 `MethodModel` 提取：

```json
{
  "stage_id": "japan_plaza_accord",
  "title": "广场协议前夜",
  "role": "central_bank",
  "setup": {
    "year": 1985,
    "gdp_growth": 5.0,
    "inflation": 2.0,
    "usd_jpy": 250
  },
  "event": {
    "text": "美国施压要求日元升值，出口企业利润将被压缩",
    "source_video_ms": 185000
  },
  "decisions": [
    { "id": "intervene", "text": "大举抛售美元买入日元" },
    { "id": "resist", "text": "拖延谈判，保护出口" },
    { "id": "accede", "text": "接受广场协议，允许日元升值" }
  ],
  "historical_outcome": "accede"
}
```

### 5.3 评估维度

| 维度 | 说明 |
|---|---|
| 与现实路线的契合度 | 你的选择是否接近历史或博主认为的最优解 |
| 经济稳定性 | GDP、通胀、失业率、汇率波动 |
| 资本效率 | 资产回报率、债务可持续性 |
| 地缘韧性 | 对外依存度、供应链安全 |
| 民众/股东满意度 | 社会成本或企业估值 |

### 5.4 产物 Artifact

「战略复盘报告」：

- 你每一关的选择时间轴
- 关键指标走势图 vs 历史真实走势
- 与博主推荐路线的偏差分析
- 可分享的「如果我是央行行长」卡片

---

## 6. 泛化叙事：刷到视频就能玩

真正的泛化不是代码接口表，而是**用户旅程的泛化**：

```text
刷到视频
  → 扩展检测到可沙盒化
  → 自动分类
  → 生成草稿
  → 用户一键进入
  → 推演
  → 分享
```

### 6.1 自动识别与匹配

在 `extraction` 层增加 `PluginMatcher`：

1. **视频元数据**：标题、标签、UP主、简介
2. **内容信号**：字幕关键词、实体、年份、事件
3. **插件声明**：每个插件在 manifest 中声明 `content_signals`

```json
{
  "plugin_id": "macro_strategy",
  "content_signals": {
    "keywords": ["央行", "汇率", "GDP", "通胀", "广场协议", "债务危机"],
    "entities": ["国家", "央行", "财团"],
    "time_periods": true
  }
}
```

### 6.2 浏览器扩展入口

- 该视频已有已发布 `SandboxDefinition` → 显示「进入沙盘」
- 该视频可生成但尚未发布 → 显示「为此视频生成沙盘」
- 不属于任何插件信号 → 只保留聊天/问答

### 6.3 比赛 Demo 脚本

1. 打开抖音/B站，刷到「日本失去的三十年」视频
2. 扩展提示「已为该视频生成战略沙盘」
3. 点击进入，扮演日本央行做决策
4. 中途点击「回看原视频」跳到讲解节点
5. 完成生成复盘报告
6. 切换到「华为/小米资本博弈」视频，扩展自动识别为企业战略插件
7. 评委看到：同一个产品，不同视频自动变出不同玩法

---

## 7. 数据流、错误处理、测试与商业化路径

### 7.1 核心数据流

```text
视频 URL/上传
  → Media Service（取字幕、关键帧）
  → Extraction Service（LLM 生成 MethodModel + 关卡候选）
  → PluginMatcher（匹配 macro_strategy / singing / legal 等插件）
  → Authoring Service（生成 SandboxDraft，人工审核）
  → Publish（生成 immutable SandboxDefinition）
  → Extension/Frontend 发现 → 用户进入
  → Runtime（Action → Event → Snapshot → Evaluation → Feedback）
  → Artifact（复盘报告 + 分享）
```

### 7.2 错误处理与降级

| 风险点 | 处理策略 |
|---|---|
| AKShare/Tushare 失效 | 自动切 cached_provider；离线 demo 预存数据 |
| LLM 提取质量低 | 每个 stage 有 `confidence`，低于阈值进人工审核 |
| 动作非法/状态冲突 | 运行时返回 `400 action_invalid` 或 `409 state_conflict` |
| 视频无匹配插件 | 扩展只显示聊天，不显示「进入沙盘」 |
| 生成失败 | 进入 `draft_failed` 状态，作者可重试或放弃 |

### 7.3 测试策略

1. **回放测试**：固定 definition + events + 随机种子，状态必须一致。
2. **黄金案例**：为比赛视频准备手工验证过的期望输出。
3. **插件契约测试**：每个插件独立测试 reducer/evaluator/artifact。
4. **数据 provider mock**：AKShare/Tushare 用本地 fixture 替换，确保 CI 稳定。

### 7.4 商业化演进路径

| 阶段 | 自动化程度 | 关键动作 |
|---|---|---|
| 比赛 | 半自动 | LLM 生草案，人工审核发布 |
| 内测 | 自动 + 人工抽检 | 高置信度自动发布，低置信度进审核 |
| 商业化 | 全自动为主 | 用户反馈闭环、模型微调、A/B 测试关卡质量 |

质量指标：完成率、重玩率、分享率、关卡评分、与原视频契合度。

---

## 8. 分阶段实现建议

### Phase 0：协议与黄金样本（1 周）

- 定义 `MethodModel`、`SandboxDefinition`、`Action`、`Event`、`EvaluationResult` JSON Schema
- 手工制作 2 个宏观战略沙盒（如日本、德国）
- 明确插件接口和版本策略

### Phase 1：通用 Runtime Core（2–3 周）

- Plugin Registry
- Sandbox Definition 版本与发布
- Session / Action / Event / Snapshot
- 乐观并发与幂等
- `/api/v1/sandboxes` 和 `/sessions`
- SQLite repository，接口兼容未来 PostgreSQL

### Phase 2：宏观战略插件 + 手机端 UI（3 周）

- `macro_strategy` 插件：state schema、action schemas、reducer、evaluator、artifact
- 人生大富翁式手机端 UI
- 底部倒带/回看原视频控件
- 市场数据适配器（AKShare + cached fallback）

### Phase 3：自动识别与扩展集成（2 周）

- `PluginMatcher` 内容信号匹配
- 扩展端自动入口
- LLM 自动生成 SandboxDraft
- 人工审核台

### Phase 4：比赛 Demo 打磨（1–2 周）

- 精选 3–5 条视频，手工打磨关卡
- 录制 demo 脚本
- 离线 fallback 数据
- 分享卡片与复盘报告优化

### Phase 5：后续垂类迁移（比赛后）

- 唱歌插件迁移到通用引擎
- 法律角色扮演插件
- 多人同步沙盒

---

## 9. 风险与红线

### 9.1 产品风险

- **LLM 幻觉规则**：自动生成的关卡可能包含视频未提及的规则。必须保留 `evidence_refs` 和 `confidence`，低置信度进审核。
- **运行时非确定性**：禁止 LLM 直接修改状态；所有状态改变来自已记录 Action/Event。
- **金融/法律安全**：不连接真实账户、不提供投资建议、不生成确定性专业结论。

### 9.2 技术风险

- **数据 provider 不稳定**：AKShare 依赖网页结构，必须配 cached fallback。
- **SQLite 瓶颈**：演示期可用，但事件高频追加时需开启 WAL、短事务；商业化前迁 PostgreSQL。
- **插件安全**：比赛阶段只支持仓库内受信插件，禁止用户上传可执行代码。

### 9.3 合规红线

- 不克隆博主声音、外貌、人格。
- 不复制未授权内容。
- 分享产物必须脱敏，不暴露用户原始输入。
- 对教育模拟与真实建议做明确区分和免责声明。

---

## 10. 附录：关键 JSON 示例

### 10.1 SandboxDefinition（宏观战略）

```json
{
  "sandbox_id": "sb_japan_lost_30",
  "version": 1,
  "plugin": { "id": "macro_strategy", "version": "1.0.0" },
  "title": "日本失去的三十年：如果你是央行行长",
  "role": "central_bank",
  "learning_objectives": ["理解汇率政策与资产泡沫的关系"],
  "initial_state": { "year": 1985, "gdp_growth": 5.0, "inflation": 2.0, "usd_jpy": 250 },
  "stages": [
    { "stage_id": "japan_plaza_accord", "title": "广场协议前夜", "source_video_ms": 185000 }
  ],
  "evaluation_config": { "dimensions": ["historical_fit", "stability", "resilience"] },
  "status": "published"
}
```

### 10.2 Action

```json
{
  "action_id": "client-uuid",
  "type": "policy_decision",
  "payload": { "stage_id": "japan_plaza_accord", "decision_id": "accede" },
  "expected_state_version": 3
}
```

### 10.3 Artifact

```json
{
  "artifact_id": "art_123",
  "type": "macro_strategy_report",
  "payload": {
    "final_score": 0.82,
    "historical_fit": 0.9,
    "key_decisions": ["accede", "raise_rate", "bailout_banks"],
    "comparison_to_historical": "..."
  },
  "visibility": "unlisted"
}
```

---

*文档生成时间：2026-07-21*
*对应项目：miaomiao-sijiao*
