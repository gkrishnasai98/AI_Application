import {
  Badge,
  Button,
  Card,
  Grid,
  Group,
  Loader,
  SimpleGrid,
  Stack,
  Text,
  Title,
} from '@mantine/core';
import { IconChartBar, IconRefresh } from '@tabler/icons-react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  AdoptionWeekly,
  ClaudeDaily,
  CostByModel,
  CostDaily,
  DevexWeekly,
  GovernanceDaily,
  PerformanceDaily,
  TokensDaily,
  useAnalytics,
} from '../hooks/useAnalytics';

const COLORS = ['#228be6', '#40c057', '#fab005', '#fa5252', '#7950f2', '#20c997', '#fd7e14'];

function formatDate(d: string) {
  return new Date(d).toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
}

function CostSection({ costDaily, costByModel }: { costDaily: CostDaily[]; costByModel: CostByModel[] }) {
  const dailyAgg = [...costDaily]
    .reverse()
    .reduce<Record<string, { date: string; cost: number; requests: number }>>((acc, r) => {
      const key = r.period_start;
      if (!acc[key]) acc[key] = { date: formatDate(key), cost: 0, requests: 0 };
      acc[key].cost += Number(r.total_cost_usd);
      acc[key].requests += r.request_count;
      return acc;
    }, {});
  const dailyData = Object.values(dailyAgg);

  const modelData = costByModel.map((r) => ({
    name: r.model.replace(/-20\d{2}.*/, ''),
    cost: Number(r.total_cost),
    requests: r.total_requests,
  }));

  const sourceData = costByModel.reduce<Record<string, number>>((acc, r) => {
    acc[r.source] = (acc[r.source] || 0) + Number(r.total_cost);
    return acc;
  }, {});
  const pieData = Object.entries(sourceData).map(([name, value]) => ({ name, value: Number(value.toFixed(4)) }));

  return (
    <Card shadow="sm" padding="lg" radius="md" withBorder>
      <Group mb="md">
        <IconChartBar size={20} />
        <Title order={4}>Cost Analytics</Title>
      </Group>
      <Grid>
        <Grid.Col span={8}>
          <Text size="sm" fw={500} mb="xs">Daily Cost Trend (USD)</Text>
          <ResponsiveContainer width="100%" height={220}>
            <LineChart data={dailyData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" fontSize={11} />
              <YAxis fontSize={11} tickFormatter={(v) => `$${v.toFixed(2)}`} />
              <Tooltip formatter={(v: number) => `$${v.toFixed(4)}`} />
              <Line type="monotone" dataKey="cost" stroke="#228be6" strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </Grid.Col>
        <Grid.Col span={4}>
          <Text size="sm" fw={500} mb="xs">Cost by Source</Text>
          <ResponsiveContainer width="100%" height={220}>
            <PieChart>
              <Pie data={pieData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={70} label={({ name, value }) => `${name}: $${value}`}>
                {pieData.map((_, i) => (
                  <Cell key={i} fill={COLORS[i % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip formatter={(v: number) => `$${v.toFixed(4)}`} />
            </PieChart>
          </ResponsiveContainer>
        </Grid.Col>
        <Grid.Col span={12}>
          <Text size="sm" fw={500} mb="xs">Cost by Model</Text>
          <ResponsiveContainer width="100%" height={180}>
            <BarChart data={modelData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="name" fontSize={11} />
              <YAxis fontSize={11} tickFormatter={(v) => `$${v.toFixed(3)}`} />
              <Tooltip formatter={(v: number) => `$${v.toFixed(4)}`} />
              <Bar dataKey="cost" fill="#228be6" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </Grid.Col>
      </Grid>
    </Card>
  );
}

function TokensSection({ tokensDaily }: { tokensDaily: TokensDaily[] }) {
  const dailyAgg = [...tokensDaily]
    .reverse()
    .reduce<Record<string, { date: string; input: number; output: number; total: number }>>((acc, r) => {
      const key = r.period_start;
      if (!acc[key]) acc[key] = { date: formatDate(key), input: 0, output: 0, total: 0 };
      acc[key].input += Number(r.input_tokens);
      acc[key].output += Number(r.output_tokens);
      acc[key].total += Number(r.total_tokens);
      return acc;
    }, {});
  const dailyData = Object.values(dailyAgg);

  const byModel = tokensDaily.reduce<Record<string, { model: string; input: number; output: number }>>((acc, r) => {
    const key = r.model.replace(/-20\d{2}.*/, '');
    if (!acc[key]) acc[key] = { model: key, input: 0, output: 0 };
    acc[key].input += Number(r.input_tokens);
    acc[key].output += Number(r.output_tokens);
    return acc;
  }, {});
  const modelData = Object.values(byModel).filter((r) => r.input + r.output > 0);

  return (
    <Card shadow="sm" padding="lg" radius="md" withBorder>
      <Group mb="md">
        <IconChartBar size={20} />
        <Title order={4}>Token Usage</Title>
      </Group>
      <Grid>
        <Grid.Col span={7}>
          <Text size="sm" fw={500} mb="xs">Daily Token Volume</Text>
          <ResponsiveContainer width="100%" height={220}>
            <AreaChart data={dailyData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" fontSize={11} />
              <YAxis fontSize={11} tickFormatter={(v) => `${(v / 1000).toFixed(0)}k`} />
              <Tooltip formatter={(v: number) => v.toLocaleString()} />
              <Area type="monotone" dataKey="input" stackId="1" stroke="#228be6" fill="#228be6" fillOpacity={0.6} name="Input" />
              <Area type="monotone" dataKey="output" stackId="1" stroke="#40c057" fill="#40c057" fillOpacity={0.6} name="Output" />
              <Legend />
            </AreaChart>
          </ResponsiveContainer>
        </Grid.Col>
        <Grid.Col span={5}>
          <Text size="sm" fw={500} mb="xs">Tokens by Model (Input vs Output)</Text>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={modelData} layout="vertical">
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis type="number" fontSize={11} tickFormatter={(v) => `${(v / 1000).toFixed(0)}k`} />
              <YAxis type="category" dataKey="model" fontSize={11} width={80} />
              <Tooltip formatter={(v: number) => v.toLocaleString()} />
              <Bar dataKey="input" fill="#228be6" stackId="a" name="Input" />
              <Bar dataKey="output" fill="#40c057" stackId="a" name="Output" />
              <Legend />
            </BarChart>
          </ResponsiveContainer>
        </Grid.Col>
      </Grid>
    </Card>
  );
}

function PerformanceSection({ performanceDaily }: { performanceDaily: PerformanceDaily[] }) {
  const data = [...performanceDaily].reverse().map((r) => ({
    date: formatDate(r.period_start),
    avg: Number(r.avg_latency_ms),
    p95: Number(r.p95_latency_ms),
    requests: r.total_requests,
    model: r.model,
  }));

  const byModel = performanceDaily.reduce<Record<string, { model: string; requests: number; avgLatency: number; count: number }>>((acc, r) => {
    const key = r.model;
    if (!acc[key]) acc[key] = { model: key, requests: 0, avgLatency: 0, count: 0 };
    acc[key].requests += r.total_requests;
    acc[key].avgLatency += Number(r.avg_latency_ms);
    acc[key].count += 1;
    return acc;
  }, {});
  const modelData = Object.values(byModel).map((r) => ({ ...r, avgLatency: r.avgLatency / r.count }));

  return (
    <Card shadow="sm" padding="lg" radius="md" withBorder>
      <Group mb="md">
        <IconChartBar size={20} />
        <Title order={4}>Performance</Title>
      </Group>
      <Grid>
        <Grid.Col span={7}>
          <Text size="sm" fw={500} mb="xs">Latency Trend (ms)</Text>
          <ResponsiveContainer width="100%" height={220}>
            <LineChart data={data}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" fontSize={11} />
              <YAxis fontSize={11} unit="ms" />
              <Tooltip />
              <Line type="monotone" dataKey="avg" stroke="#228be6" strokeWidth={2} name="Avg" dot={false} />
              <Line type="monotone" dataKey="p95" stroke="#fa5252" strokeWidth={2} strokeDasharray="5 5" name="P95" dot={false} />
              <Legend />
            </LineChart>
          </ResponsiveContainer>
        </Grid.Col>
        <Grid.Col span={5}>
          <Text size="sm" fw={500} mb="xs">Requests by Model</Text>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={modelData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="model" fontSize={11} />
              <YAxis fontSize={11} />
              <Tooltip />
              <Bar dataKey="requests" fill="#7950f2" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </Grid.Col>
      </Grid>
    </Card>
  );
}

function DevExSection({ devexWeekly }: { devexWeekly: DevexWeekly[] }) {
  const byAuthor = devexWeekly.reduce<Record<string, { author: string; commits: number; prs_opened: number; prs_merged: number }>>((acc, r) => {
    const key = r.author_login;
    if (!acc[key]) acc[key] = { author: key, commits: 0, prs_opened: 0, prs_merged: 0 };
    acc[key].commits += r.commits;
    acc[key].prs_opened += r.prs_opened;
    acc[key].prs_merged += r.prs_merged;
    return acc;
  }, {});
  const authorData = Object.values(byAuthor).sort((a, b) => b.commits - a.commits).slice(0, 10);

  const cycleData = [...devexWeekly]
    .reverse()
    .map((r) => ({
      date: formatDate(r.period_start),
      cycle_hours: Number(r.avg_pr_cycle_hours?.toFixed(1)) || 0,
      lines_per_commit: Number(r.avg_lines_per_commit?.toFixed(0)) || 0,
    }));

  return (
    <Card shadow="sm" padding="lg" radius="md" withBorder>
      <Group mb="md">
        <IconChartBar size={20} />
        <Title order={4}>Developer Experience</Title>
      </Group>
      <Grid>
        <Grid.Col span={6}>
          <Text size="sm" fw={500} mb="xs">Activity by Developer</Text>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={authorData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="author" fontSize={11} />
              <YAxis fontSize={11} />
              <Tooltip />
              <Bar dataKey="commits" fill="#228be6" name="Commits" />
              <Bar dataKey="prs_merged" fill="#40c057" name="PRs Merged" />
              <Legend />
            </BarChart>
          </ResponsiveContainer>
        </Grid.Col>
        <Grid.Col span={6}>
          <Text size="sm" fw={500} mb="xs">PR Cycle Time & Commit Size</Text>
          <ResponsiveContainer width="100%" height={220}>
            <LineChart data={cycleData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" fontSize={11} />
              <YAxis yAxisId="left" fontSize={11} unit="h" />
              <YAxis yAxisId="right" orientation="right" fontSize={11} unit=" loc" />
              <Tooltip />
              <Line yAxisId="left" type="monotone" dataKey="cycle_hours" stroke="#fab005" strokeWidth={2} name="Cycle Hours" />
              <Line yAxisId="right" type="monotone" dataKey="lines_per_commit" stroke="#7950f2" strokeWidth={2} name="Lines/Commit" />
              <Legend />
            </LineChart>
          </ResponsiveContainer>
        </Grid.Col>
      </Grid>
    </Card>
  );
}

function AdoptionSection({ adoptionWeekly }: { adoptionWeekly: AdoptionWeekly[] }) {
  const data = [...adoptionWeekly].reverse().map((r) => ({
    date: formatDate(r.period_start),
    active: r.active_users,
    openai: r.openai_users,
    cursor: r.cursor_users,
    github: r.github_users,
    agent: r.agent_users,
    adoption_rate: Number(r.tool_adoption_rate_pct?.toFixed(1)) || 0,
  }));

  return (
    <Card shadow="sm" padding="lg" radius="md" withBorder>
      <Group mb="md">
        <IconChartBar size={20} />
        <Title order={4}>Adoption</Title>
      </Group>
      <Grid>
        <Grid.Col span={7}>
          <Text size="sm" fw={500} mb="xs">Users by Tool (Weekly)</Text>
          <ResponsiveContainer width="100%" height={220}>
            <AreaChart data={data}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" fontSize={11} />
              <YAxis fontSize={11} />
              <Tooltip />
              <Area type="monotone" dataKey="openai" stackId="1" stroke="#228be6" fill="#228be6" fillOpacity={0.7} name="OpenAI" />
              <Area type="monotone" dataKey="cursor" stackId="1" stroke="#40c057" fill="#40c057" fillOpacity={0.7} name="Cursor" />
              <Area type="monotone" dataKey="github" stackId="1" stroke="#fab005" fill="#fab005" fillOpacity={0.7} name="GitHub" />
              <Area type="monotone" dataKey="agent" stackId="1" stroke="#7950f2" fill="#7950f2" fillOpacity={0.7} name="Agent" />
              <Legend />
            </AreaChart>
          </ResponsiveContainer>
        </Grid.Col>
        <Grid.Col span={5}>
          <Text size="sm" fw={500} mb="xs">Multi-Tool Adoption Rate</Text>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={data}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" fontSize={11} />
              <YAxis fontSize={11} unit="%" />
              <Tooltip formatter={(v: number) => `${v}%`} />
              <Bar dataKey="adoption_rate" fill="#20c997" radius={[4, 4, 0, 0]} name="Multi-tool %" />
            </BarChart>
          </ResponsiveContainer>
        </Grid.Col>
      </Grid>
    </Card>
  );
}

function ClaudeSection({ claudeDaily }: { claudeDaily: ClaudeDaily[] }) {
  const dailyAgg = [...claudeDaily]
    .reverse()
    .reduce<Record<string, { date: string; cost: number; tokens: number; cache_read: number; cache_create: number; sessions: number }>>((acc, r) => {
      const key = r.period_start;
      if (!acc[key]) acc[key] = { date: formatDate(key), cost: 0, tokens: 0, cache_read: 0, cache_create: 0, sessions: 0 };
      acc[key].cost += Number(r.total_cost_usd);
      acc[key].tokens += Number(r.total_tokens);
      acc[key].cache_read += Number(r.cache_read_tokens);
      acc[key].cache_create += Number(r.cache_creation_tokens);
      acc[key].sessions += r.session_count;
      return acc;
    }, {});
  const dailyData = Object.values(dailyAgg);

  const byModel = claudeDaily.reduce<Record<string, { model: string; cost: number; tokens: number }>>((acc, r) => {
    const key = r.model?.replace(/-20\d{2}.*/, '') || 'unknown';
    if (!acc[key]) acc[key] = { model: key, cost: 0, tokens: 0 };
    acc[key].cost += Number(r.total_cost_usd);
    acc[key].tokens += Number(r.total_tokens);
    return acc;
  }, {});
  const modelData = Object.values(byModel).sort((a, b) => b.cost - a.cost);

  return (
    <Card shadow="sm" padding="lg" radius="md" withBorder>
      <Group mb="md">
        <IconChartBar size={20} />
        <Title order={4}>Claude Usage</Title>
      </Group>
      <Grid>
        <Grid.Col span={7}>
          <Text size="sm" fw={500} mb="xs">Daily Cost &amp; Sessions</Text>
          <ResponsiveContainer width="100%" height={220}>
            <LineChart data={dailyData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" fontSize={11} />
              <YAxis yAxisId="left" fontSize={11} tickFormatter={(v) => `$${v.toFixed(2)}`} />
              <YAxis yAxisId="right" orientation="right" fontSize={11} />
              <Tooltip />
              <Line yAxisId="left" type="monotone" dataKey="cost" stroke="#7950f2" strokeWidth={2} name="Cost (USD)" dot={false} />
              <Line yAxisId="right" type="monotone" dataKey="sessions" stroke="#20c997" strokeWidth={2} name="Sessions" dot={false} />
              <Legend />
            </LineChart>
          </ResponsiveContainer>
        </Grid.Col>
        <Grid.Col span={5}>
          <Text size="sm" fw={500} mb="xs">Cost by Model</Text>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={modelData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="model" fontSize={11} />
              <YAxis fontSize={11} tickFormatter={(v) => `$${v.toFixed(2)}`} />
              <Tooltip formatter={(v: number) => `$${v.toFixed(4)}`} />
              <Bar dataKey="cost" fill="#7950f2" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </Grid.Col>
        <Grid.Col span={12}>
          <Text size="sm" fw={500} mb="xs">Cache Tokens (Read vs Creation)</Text>
          <ResponsiveContainer width="100%" height={180}>
            <AreaChart data={dailyData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" fontSize={11} />
              <YAxis fontSize={11} tickFormatter={(v) => `${(v / 1000).toFixed(0)}k`} />
              <Tooltip formatter={(v: number) => v.toLocaleString()} />
              <Area type="monotone" dataKey="cache_read" stackId="1" stroke="#20c997" fill="#20c997" fillOpacity={0.7} name="Cache Read" />
              <Area type="monotone" dataKey="cache_create" stackId="1" stroke="#fd7e14" fill="#fd7e14" fillOpacity={0.7} name="Cache Create" />
              <Legend />
            </AreaChart>
          </ResponsiveContainer>
        </Grid.Col>
      </Grid>
    </Card>
  );
}

function GovernanceSection({ governanceDaily }: { governanceDaily: GovernanceDaily[] }) {
  const byRiskTier = governanceDaily.reduce<Record<string, { risk_tier: string; cost: number; sessions: number }>>((acc, r) => {
    const key = r.risk_tier || 'unknown';
    if (!acc[key]) acc[key] = { risk_tier: key, cost: 0, sessions: 0 };
    acc[key].cost += Number(r.total_cost_usd);
    acc[key].sessions += r.session_count;
    return acc;
  }, {});
  const riskData = Object.values(byRiskTier);

  const byTeam = governanceDaily.reduce<Record<string, { team: string; cost: number; sessions: number }>>((acc, r) => {
    const key = r.team || 'unknown';
    if (!acc[key]) acc[key] = { team: key, cost: 0, sessions: 0 };
    acc[key].cost += Number(r.total_cost_usd);
    acc[key].sessions += r.session_count;
    return acc;
  }, {});
  const teamData = Object.values(byTeam).sort((a, b) => b.cost - a.cost);

  const dailyAgg = [...governanceDaily]
    .reverse()
    .reduce<Record<string, { date: string; cost: number; high_risk: number; violations: number }>>((acc, r) => {
      const key = r.period_start;
      if (!acc[key]) acc[key] = { date: formatDate(key), cost: 0, high_risk: 0, violations: 0 };
      acc[key].cost += Number(r.total_cost_usd);
      acc[key].high_risk += r.high_risk_sessions;
      acc[key].violations += r.policy_violations;
      return acc;
    }, {});
  const dailyData = Object.values(dailyAgg);

  return (
    <Card shadow="sm" padding="lg" radius="md" withBorder>
      <Group mb="md">
        <IconChartBar size={20} />
        <Title order={4}>Governance &amp; Risk</Title>
      </Group>
      <Grid>
        <Grid.Col span={7}>
          <Text size="sm" fw={500} mb="xs">Daily Cost &amp; High-Risk Sessions</Text>
          <ResponsiveContainer width="100%" height={220}>
            <LineChart data={dailyData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" fontSize={11} />
              <YAxis yAxisId="left" fontSize={11} tickFormatter={(v) => `$${v.toFixed(2)}`} />
              <YAxis yAxisId="right" orientation="right" fontSize={11} />
              <Tooltip />
              <Line yAxisId="left" type="monotone" dataKey="cost" stroke="#228be6" strokeWidth={2} name="Cost (USD)" dot={false} />
              <Line yAxisId="right" type="monotone" dataKey="high_risk" stroke="#fa5252" strokeWidth={2} name="High-Risk" dot={false} />
              <Legend />
            </LineChart>
          </ResponsiveContainer>
        </Grid.Col>
        <Grid.Col span={5}>
          <Text size="sm" fw={500} mb="xs">Cost by Risk Tier</Text>
          <ResponsiveContainer width="100%" height={220}>
            <PieChart>
              <Pie data={riskData} dataKey="cost" nameKey="risk_tier" cx="50%" cy="50%" outerRadius={70} label={({ risk_tier, cost }) => `${risk_tier}: $${cost.toFixed(2)}`}>
                {riskData.map((_, i) => (
                  <Cell key={i} fill={COLORS[i % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip formatter={(v: number) => `$${v.toFixed(4)}`} />
            </PieChart>
          </ResponsiveContainer>
        </Grid.Col>
        <Grid.Col span={12}>
          <Text size="sm" fw={500} mb="xs">Cost by Team</Text>
          <ResponsiveContainer width="100%" height={180}>
            <BarChart data={teamData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="team" fontSize={11} />
              <YAxis fontSize={11} tickFormatter={(v) => `$${v.toFixed(2)}`} />
              <Tooltip formatter={(v: number) => `$${v.toFixed(4)}`} />
              <Bar dataKey="cost" fill="#fd7e14" radius={[4, 4, 0, 0]} name="Cost (USD)" />
            </BarChart>
          </ResponsiveContainer>
        </Grid.Col>
      </Grid>
    </Card>
  );
}

export function Analytics() {
  const { data, loading, error, refresh } = useAnalytics();

  if (loading) {
    return (
      <Stack align="center" justify="center" h={400}>
        <Loader size="lg" />
        <Text c="dimmed">Loading analytics...</Text>
      </Stack>
    );
  }

  return (
    <Stack>
      <Group justify="space-between">
        <div>
          <Title order={2}>Analytics Dashboard</Title>
          <Text c="dimmed" size="sm">
            Visualizations from materialized metric views
            <Badge ml="xs" variant="light" size="sm">Databricks</Badge>
          </Text>
        </div>
        <Button leftSection={<IconRefresh size={16} />} variant="light" onClick={refresh}>
          Refresh
        </Button>
      </Group>

      {error && <Text c="red">{error}</Text>}

      <SimpleGrid cols={1} spacing="lg">
        <CostSection costDaily={data.costDaily} costByModel={data.costByModel} />
        <TokensSection tokensDaily={data.tokensDaily} />
        <ClaudeSection claudeDaily={data.claudeDaily} />
        <GovernanceSection governanceDaily={data.governanceDaily} />
        <PerformanceSection performanceDaily={data.performanceDaily} />
        <DevExSection devexWeekly={data.devexWeekly} />
        <AdoptionSection adoptionWeekly={data.adoptionWeekly} />
      </SimpleGrid>
    </Stack>
  );
}
