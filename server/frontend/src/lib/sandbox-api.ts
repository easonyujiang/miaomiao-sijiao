/**
 * 沙盒引擎前端 API 客户端
 */

const API_BASE = '/api/v1'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...init?.headers },
  })
  if (!response.ok) {
    const err = await response.json().catch(() => ({}))
    throw new Error(err.detail || `API ${response.status}`)
  }
  return response.json() as Promise<T>
}

export type SandboxDefinition = {
  sandbox_id: string
  version: number
  plugin: {
    plugin_id: string
    version: string
    name: string
  }
  title: string
  description?: string
  role?: string
  initial_state: Record<string, unknown>
  stages: Array<{
    stage_id: string
    title: string
    source_video_ms?: number
    event: { text: string; year?: number }
    decisions: Array<{
      id: string
      text: string
      effects?: Record<string, number>
    }>
  }>
}

export type SandboxSession = {
  session_id: string
  sandbox_id: string
  state_version: number
  latest_event_seq: number
  status: string
}

export type ActionPayload = {
  action_id?: string
  type: string
  payload: Record<string, unknown>
  expected_state_version: number
}

export type ActionResponse = {
  session: SandboxSession
  events: Array<Record<string, unknown>>
  evaluation: {
    overall_score: number
    dimensions: Array<{ key: string; score: number; label: string }>
  } | null
  feedback: {
    messages: string[]
    severity: 'info' | 'warning' | 'error'
    recommended_actions: Array<{ type: string; payload: Record<string, unknown> }>
  }
}

export type Artifact = {
  artifact_id: string
  title: string
  payload: Record<string, unknown>
}

export function publishSandbox(definition: SandboxDefinition) {
  return request<{ sandbox_id: string; version: number }>('/sandboxes', {
    method: 'POST',
    body: JSON.stringify({ definition }),
  })
}

export function fetchSandbox(sandboxId: string) {
  return request<SandboxDefinition>(`/sandboxes/${sandboxId}`)
}

export function createSession(sandboxId: string, randomSeed = 42) {
  return request<SandboxSession>(`/sandboxes/${sandboxId}/sessions`, {
    method: 'POST',
    body: JSON.stringify({ user_id: '', random_seed: randomSeed }),
  })
}

export function fetchSession(sessionId: string) {
  return request<SandboxSession>(`/sessions/${sessionId}`)
}

export function submitAction(sessionId: string, action: ActionPayload) {
  return request<ActionResponse>(`/sessions/${sessionId}/actions`, {
    method: 'POST',
    body: JSON.stringify({ action }),
  })
}

export function completeSession(sessionId: string) {
  return request<Artifact>(`/sessions/${sessionId}/complete`, {
    method: 'POST',
  })
}

export function fetchArtifact(artifactId: string) {
  return request<Artifact>(`/artifacts/${artifactId}`)
}
