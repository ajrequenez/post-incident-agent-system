import { useInvestigationContext } from '../context/InvestigationContext'

export function useInvestigation() {
  const context = useInvestigationContext()
  
  return {
    currentPhase: context.phase,
    progress: context.progress,
    agents: Object.values(context.agents),
    metrics: context.metrics,
    timeline: context.timeline,
    logs: context.logs,
    currentInvestigation: context.currentInvestigation,
    investigations: context.investigations,
  }
}

