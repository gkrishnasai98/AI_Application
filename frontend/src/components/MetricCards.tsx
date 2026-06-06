import { Card, Grid, Group, Loader, Text, Title } from '@mantine/core';
import { MetricsSummary } from '../hooks/useMetrics';

interface Props {
  summary: MetricsSummary | null;
  loading: boolean;
}

function MetricCard({ title, value, subtitle }: { title: string; value: string; subtitle?: string }) {
  return (
    <Card withBorder padding="lg" radius="md">
      <Text size="sm" c="dimmed">{title}</Text>
      <Title order={3}>{value}</Title>
      {subtitle && <Text size="xs" c="dimmed" mt={4}>{subtitle}</Text>}
    </Card>
  );
}

export function MetricCards({ summary, loading }: Props) {
  if (loading && !summary) {
    return <Group><Loader size="sm" /><Text>Loading metrics...</Text></Group>;
  }

  const openai = summary?.openai || {};
  const github = summary?.github || {};
  const cursor = summary?.cursor || {};
  const agent = summary?.agent || {};

  return (
    <Grid>
      <Grid.Col span={{ base: 12, sm: 6, md: 4 }}>
        <MetricCard
          title="OpenAI Tokens"
          value={Number(openai.total_tokens || 0).toLocaleString()}
          subtitle={`$${Number(openai.total_cost || 0).toFixed(4)} · ${openai.total_requests || 0} requests`}
        />
      </Grid.Col>
      <Grid.Col span={{ base: 12, sm: 6, md: 4 }}>
        <MetricCard
          title="GitHub Activity"
          value={`${github.commits || 0} commits`}
          subtitle={`${github.pull_requests || 0} PRs · ${github.repos || 0} repos`}
        />
      </Grid.Col>
      <Grid.Col span={{ base: 12, sm: 6, md: 4 }}>
        <MetricCard
          title="Cursor Usage"
          value={Number(cursor.tokens || 0).toLocaleString()}
          subtitle={`${cursor.sessions || 0} sessions`}
        />
      </Grid.Col>
      <Grid.Col span={{ base: 12, sm: 6, md: 4 }}>
        <MetricCard
          title="Agent Traces"
          value={Number(agent.tokens || 0).toLocaleString()}
          subtitle={`$${Number(agent.cost || 0).toFixed(4)} Langfuse/agent cost`}
        />
      </Grid.Col>
      <Grid.Col span={{ base: 12, sm: 6, md: 4 }}>
        <MetricCard
          title="Budget Used Today"
          value={Number(summary?.budget_used_today || 0).toLocaleString()}
          subtitle="tokens from agent traces today"
        />
      </Grid.Col>
    </Grid>
  );
}
