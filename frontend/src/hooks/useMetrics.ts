import { useCallback, useEffect, useState } from 'react';
import { apiFetch } from '../api/client';
import { endpoints } from '../api/endpoints';

export interface MetricsSummary {
  openai: { total_tokens?: number; total_cost?: number; total_requests?: number };
  github: { commits?: number; pull_requests?: number; repos?: number };
  cursor: { tokens?: number; sessions?: number };
  agent: { tokens?: number; cost?: number };
  budget_used_today?: number;
}

export function useMetrics() {
  const [summary, setSummary] = useState<MetricsSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiFetch<MetricsSummary>(endpoints.metricsSummary);
      setSummary(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load metrics');
    } finally {
      setLoading(false);
    }
  }, []);

  const ingestAll = useCallback(async () => {
    setLoading(true);
    try {
      await apiFetch(endpoints.ingestAll, { method: 'POST' });
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Ingestion failed');
      setLoading(false);
    }
  }, [refresh]);

  const ingestSeed = useCallback(async () => {
    setLoading(true);
    try {
      await apiFetch('/api/ingest/seed', { method: 'POST' });
      await apiFetch('/api/ingest/governance/seed', { method: 'POST' });
      await apiFetch('/api/ingest/materialize', { method: 'POST' });
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Seed ingestion failed');
      setLoading(false);
    }
  }, [refresh]);

  useEffect(() => {
    refresh();
  }, [refresh]);

  return { summary, loading, error, refresh, ingestAll, ingestSeed };
}
