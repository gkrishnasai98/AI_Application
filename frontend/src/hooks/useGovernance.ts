import { useCallback, useEffect, useState } from 'react';
import { apiFetch } from '../api/client';
import { endpoints } from '../api/endpoints';

export interface GovernanceSummary {
  total_ai_spend: number;
  total_sessions: number;
  high_risk_sessions: number;
  policy_violations: number;
  critical_violations: number;
  approvals_required: number;
  approvals_denied: number;
  sensitive_data_findings: number;
  mcp_tool_calls: number;
  cache_savings_usd: number;
}

export interface UseCase {
  use_case_id: string;
  use_case_name: string;
  owner: string;
  business_unit: string;
  risk_tier: string;
  data_classification: string;
  approved_models: string;
  allowed_tools: string;
  human_approval_required: boolean;
  status: string;
}

export interface PolicyEvent {
  event_id: string;
  timestamp: string;
  user_email: string;
  tool: string;
  model: string;
  use_case: string;
  risk_tier: string;
  policy_name: string;
  policy_result: string;
  severity: string;
  reason: string;
  remediation_status: string;
}

export interface ApprovalEvent {
  approval_id: string;
  timestamp: string;
  user_email: string;
  session_id: string;
  action_type: string;
  tool_name: string;
  command_summary: string;
  approval_status: string;
  approver: string;
  risk_tier: string;
}

export interface ClaudeUsageEvent {
  event_id: string;
  timestamp: string;
  user_email: string;
  team: string;
  repo: string;
  model: string;
  input_tokens: number;
  output_tokens: number;
  cache_read_input_tokens: number;
  estimated_cost: number;
  tool_call_count: number;
  mcp_server: string;
  command_type: string;
  risk_tier: string;
  use_case: string;
  outcome: string;
}

export interface ModelInventoryItem {
  model_id: string;
  provider: string;
  model_name: string;
  model_tier: string;
  approved_for_use: boolean;
  approved_use_cases: string;
  retention_policy: string;
  cost_per_1k_input_tokens: number;
  cost_per_1k_output_tokens: number;
}

export interface BlockedPrompt {
  audit_id: string;
  timestamp: string;
  user_email: string;
  prompt_preview: string;
  block_type: string;
  reason: string;
  blocked: boolean;
}

export interface GovernanceData {
  summary: GovernanceSummary | null;
  useCases: UseCase[];
  policyEvents: PolicyEvent[];
  approvalEvents: ApprovalEvent[];
  claudeUsage: ClaudeUsageEvent[];
  modelInventory: ModelInventoryItem[];
  blockedPrompts: BlockedPrompt[];
  loading: boolean;
  error: string | null;
  refresh: () => void;
}

export function useGovernance(): GovernanceData {
  const [summary, setSummary] = useState<GovernanceSummary | null>(null);
  const [useCases, setUseCases] = useState<UseCase[]>([]);
  const [policyEvents, setPolicyEvents] = useState<PolicyEvent[]>([]);
  const [approvalEvents, setApprovalEvents] = useState<ApprovalEvent[]>([]);
  const [claudeUsage, setClaudeUsage] = useState<ClaudeUsageEvent[]>([]);
  const [modelInventory, setModelInventory] = useState<ModelInventoryItem[]>([]);
  const [blockedPrompts, setBlockedPrompts] = useState<BlockedPrompt[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [s, uc, pe, ae, cu, mi, bp] = await Promise.all([
        apiFetch<GovernanceSummary>(endpoints.governanceSummary),
        apiFetch<UseCase[]>(endpoints.governanceUseCases),
        apiFetch<PolicyEvent[]>(endpoints.governancePolicyEvents),
        apiFetch<ApprovalEvent[]>(endpoints.governanceApprovalEvents),
        apiFetch<ClaudeUsageEvent[]>(endpoints.governanceClaudeUsage),
        apiFetch<ModelInventoryItem[]>(endpoints.governanceModelInventory),
        apiFetch<BlockedPrompt[]>(endpoints.governanceBlockedPrompts),
      ]);
      setSummary(s);
      setUseCases(uc);
      setPolicyEvents(pe);
      setApprovalEvents(ae);
      setClaudeUsage(cu);
      setModelInventory(mi);
      setBlockedPrompts(bp);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Failed to load governance data');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { fetchAll(); }, [fetchAll]);

  return { summary, useCases, policyEvents, approvalEvents, claudeUsage, modelInventory, blockedPrompts, loading, error, refresh: fetchAll };
}
