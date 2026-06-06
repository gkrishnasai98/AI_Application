import { useCallback, useEffect, useState } from 'react';
import { apiFetch } from '../api/client';
import { endpoints } from '../api/endpoints';

export interface CostDaily {
  period_start: string;
  source: string;
  model: string;
  user_identifier: string;
  total_cost_usd: number;
  avg_cost_per_request: number;
  cost_per_1k_tokens: number;
  budget_utilization_pct: number;
  request_count: number;
}

export interface CostByModel {
  model: string;
  source: string;
  total_cost: number;
  total_requests: number;
  avg_cost_per_1k_tokens: number;
}

export interface TokensDaily {
  period_start: string;
  source: string;
  model: string;
  total_tokens: number;
  input_tokens: number;
  output_tokens: number;
  avg_tokens_per_request: number;
  input_output_ratio: number;
}

export interface PerformanceDaily {
  period_start: string;
  model: string;
  avg_latency_ms: number;
  p95_latency_ms: number;
  max_latency_ms: number;
  total_requests: number;
  requests_per_minute: number;
  tool_call_rate: number;
}

export interface DevexWeekly {
  period_start: string;
  author_login: string;
  commits: number;
  prs_opened: number;
  prs_merged: number;
  avg_pr_cycle_hours: number;
  avg_lines_per_commit: number;
}

export interface AdoptionWeekly {
  period_start: string;
  active_users: number;
  new_users: number;
  openai_users: number;
  cursor_users: number;
  github_users: number;
  agent_users: number;
  avg_sessions_per_user: number;
  tool_adoption_rate_pct: number;
}

export interface ClaudeDaily {
  period_start: string;
  model: string;
  team: string;
  use_case: string;
  total_tokens: number;
  input_tokens: number;
  output_tokens: number;
  cache_creation_tokens: number;
  cache_read_tokens: number;
  total_cost_usd: number;
  session_count: number;
  mcp_calls: number;
  permission_requests: number;
  error_count: number;
}

export interface GovernanceDaily {
  period_start: string;
  provider: string;
  model: string;
  team: string;
  use_case: string;
  risk_tier: string;
  total_tokens: number;
  total_cost_usd: number;
  session_count: number;
  policy_violations: number;
  high_risk_sessions: number;
}

export interface AnalyticsData {
  costDaily: CostDaily[];
  costByModel: CostByModel[];
  tokensDaily: TokensDaily[];
  performanceDaily: PerformanceDaily[];
  devexWeekly: DevexWeekly[];
  adoptionWeekly: AdoptionWeekly[];
  claudeDaily: ClaudeDaily[];
  governanceDaily: GovernanceDaily[];
}

export function useAnalytics() {
  const [data, setData] = useState<AnalyticsData>({
    costDaily: [],
    costByModel: [],
    tokensDaily: [],
    performanceDaily: [],
    devexWeekly: [],
    adoptionWeekly: [],
    claudeDaily: [],
    governanceDaily: [],
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [costDaily, costByModel, tokensDaily, performanceDaily, devexWeekly, adoptionWeekly, claudeDaily, governanceDaily] =
        await Promise.all([
          apiFetch<CostDaily[]>(endpoints.costDaily),
          apiFetch<CostByModel[]>(endpoints.costByModel),
          apiFetch<TokensDaily[]>(endpoints.tokensDaily),
          apiFetch<PerformanceDaily[]>(endpoints.performanceDaily),
          apiFetch<DevexWeekly[]>(endpoints.devexWeekly),
          apiFetch<AdoptionWeekly[]>(endpoints.adoptionWeekly),
          apiFetch<ClaudeDaily[]>(endpoints.claudeDaily),
          apiFetch<GovernanceDaily[]>(endpoints.governanceDaily),
        ]);
      setData({ costDaily, costByModel, tokensDaily, performanceDaily, devexWeekly, adoptionWeekly, claudeDaily, governanceDaily });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch analytics');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  return { data, loading, error, refresh };
}
