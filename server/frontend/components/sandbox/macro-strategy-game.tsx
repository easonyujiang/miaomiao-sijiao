"use client"

import { useCallback, useEffect, useMemo, useState } from "react"
import {
  completeSession,
  createSession,
  fetchSandbox,
  submitAction,
  type ActionResponse,
  type SandboxDefinition,
  type SandboxSession,
} from "@/src/lib/sandbox-api"

interface GameState {
  definition: SandboxDefinition | null
  session: SandboxSession | null
  state: Record<string, any>
  lastEvaluation: ActionResponse["evaluation"] | null
  feedback: ActionResponse["feedback"] | null
  loading: boolean
  finished: boolean
  artifact: any
}

export function MacroStrategyGame({ sandboxId }: { sandboxId: string }) {
  const [game, setGame] = useState<GameState>({
    definition: null,
    session: null,
    state: {},
    lastEvaluation: null,
    feedback: null,
    loading: true,
    finished: false,
    artifact: null,
  })

  const load = useCallback(async () => {
    try {
      const definition = await fetchSandbox(sandboxId)
      const session = await createSession(sandboxId)
      setGame((g) => ({
        ...g,
        definition,
        session,
        state: definition.initial_state,
        loading: false,
      }))
    } catch (err) {
      alert(err instanceof Error ? err.message : "加载失败")
      setGame((g) => ({ ...g, loading: false }))
    }
  }, [sandboxId])

  useEffect(() => {
    load()
  }, [load])

  const currentStageIndex = game.state?.stage_index ?? 0
  const currentStage = game.definition?.stages?.[currentStageIndex]
  const isLastStage = currentStageIndex >= (game.definition?.stages?.length ?? 0)

  const handleDecision = async (decisionId: string) => {
    if (!game.session || !currentStage) return
    setGame((g) => ({ ...g, loading: true }))
    try {
      const res = await submitAction(game.session.session_id, {
        type: "policy_decision",
        payload: { stage_id: currentStage.stage_id, decision_id: decisionId },
        expected_state_version: game.session.state_version,
      })
      const lastPayload = res.events[res.events.length - 1]?.payload as Record<string, any> | undefined
      const newState = (lastPayload?.new_state as Record<string, any>) ?? game.state
      setGame((g) => ({
        ...g,
        session: res.session,
        state: newState,
        lastEvaluation: res.evaluation,
        feedback: res.feedback,
        loading: false,
      }))
    } catch (err) {
      alert(err instanceof Error ? err.message : "提交失败")
      setGame((g) => ({ ...g, loading: false }))
    }
  }

  const handleComplete = async () => {
    if (!game.session) return
    setGame((g) => ({ ...g, loading: true }))
    try {
      const artifact = await completeSession(game.session.session_id)
      setGame((g) => ({ ...g, artifact, finished: true, loading: false }))
    } catch (err) {
      alert(err instanceof Error ? err.message : "生成报告失败")
      setGame((g) => ({ ...g, loading: false }))
    }
  }

  const handleSeekVideo = (ms = 0) => {
    const seconds = Math.floor(ms / 1000)

    // 1. 同页扩展桥接（content script 注入）
    if (typeof window !== "undefined" && (window as any).miaoSandboxBridge) {
      ;(window as any).miaoSandboxBridge.seekVideo(ms)
      return
    }

    // 2. Chrome 扩展消息：沙盘页 -> background -> 视频标签页
    const chromeRuntime = (window as any).chrome?.runtime
    if (chromeRuntime?.sendMessage) {
      chromeRuntime.sendMessage(
        { type: "SEEK_VIDEO", seconds },
        (res: any) => {
          if (!res?.ok) {
            openVideoFallback(seconds)
          }
        }
      )
      return
    }

    openVideoFallback(seconds)
  }

  const openVideoFallback = (seconds: number) => {
    const params = new URLSearchParams(window.location.search)
    const platform = params.get("platform") || "bilibili"
    const videoId = params.get("videoId") || "BV1xxx"
    let url = ""
    if (platform === "bilibili") {
      url = `https://www.bilibili.com/video/${videoId}?t=${seconds}`
    } else if (platform === "douyin") {
      url = `https://www.douyin.com/video/${videoId}?t=${seconds}`
    }
    if (url) window.open(url, "_blank")
  }

  const stageDots = useMemo(() => {
    if (!game.definition) return []
    return game.definition.stages.map((_, idx) => idx)
  }, [game.definition])

  if (game.loading && !game.definition) {
    return (
      <div className="flex h-screen items-center justify-center bg-slate-950 text-white">
        <p className="text-lg">正在进入沙盘…</p>
      </div>
    )
  }

  if (game.finished && game.artifact) {
    return (
      <div className="min-h-screen bg-slate-950 px-4 py-6 text-white">
        <div className="mx-auto max-w-md rounded-2xl border border-slate-700 bg-slate-900 p-6 shadow-2xl">
          <h1 className="mb-2 text-2xl font-bold">{game.artifact.title}</h1>
          <p className="mb-4 text-slate-400">你的最终得分</p>
          <div className="mb-6 text-center text-5xl font-black text-emerald-400">
            {Math.round((game.artifact.payload?.final_score ?? 0) * 100)}
          </div>
          <div className="space-y-2 text-sm">
            {game.artifact.payload?.decisions?.map((d: any, i: number) => (
              <div key={i} className="rounded-lg bg-slate-800 p-3">
                <span className="text-slate-400">{d.stage_id}</span>
                <p>{d.text}</p>
              </div>
            ))}
          </div>
          <button
            onClick={() => window.location.reload()}
            className="mt-6 w-full rounded-xl bg-indigo-600 py-3 font-semibold active:bg-indigo-700"
          >
            再玩一次
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-slate-950 px-4 py-4 text-white">
      <div className="mx-auto max-w-md">
        {/* Header */}
        <header className="mb-4 text-center">
          <h1 className="text-xl font-bold">
            {game.definition?.title || "战略沙盘"}
          </h1>
          <p className="text-xs text-slate-400">
            {game.definition?.description || ""}
          </p>
        </header>

        {/* Progress track */}
        <div className="mb-6 flex items-center justify-between rounded-full bg-slate-900 px-3 py-2">
          {stageDots.map((idx) => (
            <div
              key={idx}
              className={`flex h-8 w-8 items-center justify-center rounded-full text-xs font-bold ${
                idx < currentStageIndex
                  ? "bg-emerald-500 text-slate-950"
                  : idx === currentStageIndex
                    ? "bg-indigo-500 text-white ring-2 ring-indigo-300"
                    : "bg-slate-800 text-slate-500"
              }`}
            >
              {idx + 1}
            </div>
          ))}
        </div>

        {/* Event card */}
        {currentStage && !isLastStage && (
          <div className="mb-4 rounded-2xl border border-slate-700 bg-gradient-to-br from-slate-900 to-slate-800 p-5 shadow-xl">
            <div className="mb-2 text-xs font-semibold uppercase tracking-wider text-indigo-400">
              第 {currentStageIndex + 1} 关 · {currentStage.title}
            </div>
            {currentStage.event.year && (
              <div className="mb-2 text-sm text-amber-400">
                📅 {currentStage.event.year} 年
              </div>
            )}
            <p className="text-lg leading-relaxed">{currentStage.event.text}</p>
          </div>
        )}

        {/* Decisions */}
        {currentStage && !isLastStage && (
          <div className="mb-6 space-y-3">
            {currentStage.decisions.map((d) => (
              <button
                key={d.id}
                disabled={game.loading}
                onClick={() => handleDecision(d.id)}
                className="w-full rounded-xl border border-slate-600 bg-slate-800 p-4 text-left text-base font-medium shadow transition active:scale-95 active:bg-slate-700 disabled:opacity-50"
              >
                {d.text}
              </button>
            ))}
          </div>
        )}

        {/* Finish button */}
        {isLastStage && (
          <div className="mb-6 text-center">
            <p className="mb-4 text-lg">所有关卡已完成！</p>
            <button
              onClick={handleComplete}
              disabled={game.loading}
              className="w-full rounded-xl bg-emerald-600 py-4 text-lg font-bold active:bg-emerald-700 disabled:opacity-50"
            >
              生成复盘报告
            </button>
          </div>
        )}

        {/* Feedback */}
        {game.feedback && (
          <div
            className={`mb-4 rounded-xl border p-4 text-sm ${
              game.feedback.severity === "warning"
                ? "border-amber-700 bg-amber-950/40 text-amber-100"
                : "border-indigo-700 bg-indigo-950/40 text-indigo-100"
            }`}
          >
            {game.feedback.messages.map((m, i) => (
              <p key={i}>{m}</p>
            ))}
          </div>
        )}

        {/* Score */}
        {game.lastEvaluation && (
          <div className="mb-4 rounded-xl bg-slate-900 p-3 text-sm">
            <div className="mb-2 flex items-center justify-between">
              <span className="text-slate-400">当前评分</span>
              <span className="text-lg font-bold text-emerald-400">
                {Math.round(game.lastEvaluation.overall_score * 100)}
              </span>
            </div>
            <div className="grid grid-cols-2 gap-2">
              {game.lastEvaluation.dimensions.map((dim) => (
                <div key={dim.key} className="rounded bg-slate-800 p-2">
                  <div className="text-xs text-slate-400">{dim.label}</div>
                  <div className="font-semibold">
                    {Math.round(dim.score * 100)}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Status dashboard */}
        <div className="mb-6 grid grid-cols-2 gap-3 rounded-2xl bg-slate-900 p-4 text-sm">
          <Stat label="GDP 增速" value={game.state?.gdp_growth} suffix="%" />
          <Stat label="通胀" value={game.state?.inflation} suffix="%" />
          <Stat label="失业率" value={game.state?.unemployment} suffix="%" />
          <Stat label="汇率" value={game.state?.usd_jpy} />
          <Stat label="外汇储备" value={game.state?.reserves} />
          <Stat label="债务/GDP" value={game.state?.debt_gdp_ratio} suffix="%" />
        </div>

        {/* Bottom controls */}
        <div className="fixed bottom-0 left-0 right-0 border-t border-slate-800 bg-slate-950/95 px-4 py-3 backdrop-blur">
          <div className="mx-auto flex max-w-md gap-3">
            <button
              onClick={() => window.location.reload()}
              className="flex-1 rounded-lg bg-slate-800 py-3 text-sm font-medium active:bg-slate-700"
            >
              ⏪ 倒带重来
            </button>
            <button
              onClick={() => handleSeekVideo(currentStage?.source_video_ms || 0)}
              className="flex-1 rounded-lg bg-indigo-600 py-3 text-sm font-medium active:bg-indigo-700"
            >
              📺 回看原视频
            </button>
          </div>
        </div>

        {/* Spacer for fixed bottom bar */}
        <div className="h-20" />
      </div>
    </div>
  )
}

function Stat({
  label,
  value,
  suffix,
}: {
  label: string
  value: number | undefined
  suffix?: string
}) {
  const display =
    typeof value === "number" ? `${value.toFixed(1)}${suffix || ""}` : "-"
  return (
    <div className="rounded-lg bg-slate-800 p-2">
      <div className="text-xs text-slate-400">{label}</div>
      <div className="font-semibold">{display}</div>
    </div>
  )
}
