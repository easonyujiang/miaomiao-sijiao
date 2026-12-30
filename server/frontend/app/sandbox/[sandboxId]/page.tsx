import { MacroStrategyGame } from "@/components/sandbox/macro-strategy-game"

export async function generateStaticParams() {
  return [{ sandboxId: 'japan_lost_30_demo' }]
}

export default async function SandboxPage({
  params,
}: {
  params: Promise<{ sandboxId: string }>
}) {
  // Next.js 15 async params
  const { sandboxId } = await params
  return <MacroStrategyGame sandboxId={sandboxId} />
}
