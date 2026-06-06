import { Accordion, Badge, Button, Card, Group, List, SegmentedControl, SimpleGrid, Stack, Text, ThemeIcon, Title } from '@mantine/core';
import { useDisclosure } from '@mantine/hooks';
import { IconApi, IconBrain, IconCloud, IconDatabase, IconPlant, IconRefresh } from '@tabler/icons-react';
import { useState } from 'react';
import { getRole, setRole, UserRole } from '../api/client';
import { ChatPanel } from '../components/ChatPanel';
import { MetricCards } from '../components/MetricCards';
import { UserIdentity } from '../components/UserIdentity';
import { useMetrics } from '../hooks/useMetrics';

export function Dashboard() {
  const { summary, loading, error, refresh, ingestAll, ingestSeed } = useMetrics();
  const [chatOpened, { open: openChat, close: closeChat }] = useDisclosure(false);
  const [role, setRoleState] = useState<UserRole>(getRole());

  const handleRoleChange = (value: string) => {
    const newRole = value as UserRole;
    setRoleState(newRole);
    setRole(newRole);
    refresh();
  };

  return (
    <Stack>
      <Group justify="space-between">
        <div>
          <Title order={2}>Developer Analytics Dashboard</Title>
          <Text c="dimmed" size="sm">AI telemetry from OpenAI, Claude, GitHub, Cursor, and Langfuse</Text>
        </div>
        <Group>
          <SegmentedControl
            value={role}
            onChange={handleRoleChange}
            data={[
              { label: 'User', value: 'user' },
              { label: 'Admin', value: 'admin' },
            ]}
          />
          <Button leftSection={<IconRefresh size={16} />} variant="light" onClick={refresh} loading={loading}>
            Refresh
          </Button>
          <Button leftSection={<IconBrain size={16} />} onClick={openChat}>
            AI Chat
          </Button>
        </Group>
      </Group>

      {/* Ingestion Controls */}
      <Card shadow="xs" padding="md" withBorder>
        <Group justify="space-between">
          <div>
            <Text fw={500} size="sm">Data Ingestion</Text>
            <Text size="xs" c="dimmed">Pull data from live APIs or seed realistic demo data</Text>
          </div>
          <Group>
            <Button
              leftSection={<IconApi size={16} />}
              onClick={ingestAll}
              loading={loading}
              variant="filled"
              color="blue"
              size="sm"
            >
              Ingest Real Data
            </Button>
            <Button
              leftSection={<IconPlant size={16} />}
              onClick={ingestSeed}
              loading={loading}
              variant="filled"
              color="teal"
              size="sm"
            >
              Seed Demo Data
            </Button>
          </Group>
        </Group>
      </Card>

      {error && <Text c="red">{error}</Text>}

      <MetricCards summary={summary} loading={loading} />
      <UserIdentity />

      {/* Data Sources Explanation */}
      <Card shadow="xs" padding="md" withBorder>
        <Title order={5} mb="sm">How We Get the Data</Title>
        <Accordion variant="contained">
          <Accordion.Item value="real">
            <Accordion.Control icon={<ThemeIcon size="sm" color="blue" variant="light"><IconCloud size={14} /></ThemeIcon>}>
              <Group gap="xs">
                <Text size="sm" fw={500}>Real Data (Ingest Real Data)</Text>
                <Badge size="xs" color="blue">Live APIs</Badge>
              </Group>
            </Accordion.Control>
            <Accordion.Panel>
              <SimpleGrid cols={2} spacing="xs">
                <List size="xs" spacing={4}>
                  <List.Item><Text size="xs"><b>OpenAI Usage</b> — Organization Usage API (`/v1/organization/usage`). Pulls token counts, costs, and models grouped by day and user. Cost is estimated from model pricing when the API returns $0.</Text></List.Item>
                  <List.Item><Text size="xs"><b>GitHub</b> — REST API for commits, PRs, repos, and Copilot seats. Fetches from configured org/repos using a personal access token.</Text></List.Item>
                </List>
                <List size="xs" spacing={4}>
                  <List.Item><Text size="xs"><b>Langfuse Traces</b> — Langfuse API fetches recent traces with model, tokens, latency, and tool call counts. Used for agent performance metrics.</Text></List.Item>
                  <List.Item><Text size="xs"><b>Cursor Sessions</b> — Reads from local Cursor IDE telemetry (session files). Captures model, tokens, duration per session.</Text></List.Item>
                  <List.Item><Text size="xs"><b>Claude</b> — Reads from OTel JSON export or Anthropic API (when configured). Captures cache tokens, MCP calls, permissions.</Text></List.Item>
                </List>
              </SimpleGrid>
            </Accordion.Panel>
          </Accordion.Item>

          <Accordion.Item value="demo">
            <Accordion.Control icon={<ThemeIcon size="sm" color="teal" variant="light"><IconPlant size={14} /></ThemeIcon>}>
              <Group gap="xs">
                <Text size="sm" fw={500}>Demo Data (Seed Demo Data)</Text>
                <Badge size="xs" color="teal">Synthetic</Badge>
              </Group>
            </Accordion.Control>
            <Accordion.Panel>
              <Text size="xs" mb="xs">Generates deterministic, realistic data using a fixed random seed (reproducible across runs). Useful when API keys are not configured or for demos.</Text>
              <List size="xs" spacing={4}>
                <List.Item><Text size="xs"><b>OpenAI + Cursor + GitHub + Langfuse</b> — 30 days of usage across 4 developers, multiple models (gpt-4o, o3-mini, etc.), repos, and sessions.</Text></List.Item>
                <List.Item><Text size="xs"><b>Claude Events</b> — 80 events across teams, repos, models (Sonnet 4, Opus 4, Haiku 3.5) with cache tokens, MCP calls, and risk tiers.</Text></List.Item>
                <List.Item><Text size="xs"><b>Governance</b> — 6 use cases, 8 model inventory entries, 25 policy events, 18 approval events, 12 prompt audits.</Text></List.Item>
              </List>
            </Accordion.Panel>
          </Accordion.Item>

          <Accordion.Item value="processing">
            <Accordion.Control icon={<ThemeIcon size="sm" color="violet" variant="light"><IconDatabase size={14} /></ThemeIcon>}>
              <Group gap="xs">
                <Text size="sm" fw={500}>Processing &amp; Aggregation</Text>
                <Badge size="xs" color="violet">Pipeline</Badge>
              </Group>
            </Accordion.Control>
            <Accordion.Panel>
              <List size="xs" spacing={4}>
                <List.Item><Text size="xs"><b>Raw tables</b> — Ingested data lands in DuckDB (or Databricks Delta Lake in production). One table per source.</Text></List.Item>
                <List.Item><Text size="xs"><b>Materialized Aggregates</b> — Pre-computed at hourly/daily/weekly grains: cost, tokens, performance, DevEx, adoption, governance, Claude usage, policy events, and approvals. Truncate + INSERT SELECT on each ingestion.</Text></List.Item>
                <List.Item><Text size="xs"><b>Metric Views</b> — Databricks views with YAML metadata (dimensions, measures, synonyms) so AI agents understand the schema semantically.</Text></List.Item>
                <List.Item><Text size="xs"><b>Cost Calculation</b> — When APIs return $0 cost, we apply model-specific pricing (e.g., GPT-4o: $5/$15 per 1M tokens, Claude Sonnet 4: $3/$15 per 1M tokens) to estimate spend.</Text></List.Item>
              </List>
            </Accordion.Panel>
          </Accordion.Item>
        </Accordion>
      </Card>

      <ChatPanel opened={chatOpened} onClose={closeChat} />
    </Stack>
  );
}
