import {
  Badge,
  Card,
  Group,
  Loader,
  SimpleGrid,
  Stack,
  Table,
  Tabs,
  Text,
  Title,
  Timeline,
} from '@mantine/core';
import {
  IconAlertTriangle,
  IconCheck,
  IconCoin,
  IconLock,
  IconRobot,
  IconShield,
  IconTool,
  IconX,
} from '@tabler/icons-react';
import { useGovernance } from '../hooks/useGovernance';

function formatCost(v: number) {
  return `$${v.toFixed(4)}`;
}

function SeverityBadge({ severity }: { severity: string }) {
  const color =
    severity === 'critical' ? 'red' :
    severity === 'high' ? 'orange' :
    severity === 'medium' ? 'yellow' : 'gray';
  return <Badge size="xs" color={color}>{severity}</Badge>;
}

function RiskBadge({ tier }: { tier: string }) {
  const color = tier === 'high' ? 'red' : tier === 'medium' ? 'orange' : 'green';
  return <Badge size="xs" color={color}>{tier}</Badge>;
}

function StatusBadge({ status }: { status: string }) {
  const color =
    status === 'approved' ? 'green' :
    status === 'denied' ? 'red' :
    status === 'pending' ? 'yellow' : 'gray';
  return <Badge size="xs" color={color}>{status}</Badge>;
}

export function Governance() {
  const { summary, useCases, policyEvents, approvalEvents, claudeUsage, modelInventory, blockedPrompts, loading, error } = useGovernance();

  if (loading) return <Loader m="xl" />;
  if (error) return <Text c="red">{error}</Text>;
  if (!summary) return <Text>No governance data available. Enable DEMO_MODE and run ingestion.</Text>;

  return (
    <Stack gap="lg">
      <Title order={2}>AI Governance</Title>

      {/* Summary Cards */}
      <SimpleGrid cols={{ base: 2, sm: 4 }}>
        <Card shadow="xs" padding="md" withBorder>
          <Group gap="xs">
            <IconCoin size={20} color="var(--mantine-color-blue-6)" />
            <Text size="xs" c="dimmed">Total AI Spend</Text>
          </Group>
          <Text size="xl" fw={700}>{formatCost(summary.total_ai_spend)}</Text>
        </Card>

        <Card shadow="xs" padding="md" withBorder>
          <Group gap="xs">
            <IconAlertTriangle size={20} color="var(--mantine-color-red-6)" />
            <Text size="xs" c="dimmed">High-Risk Sessions</Text>
          </Group>
          <Text size="xl" fw={700}>{summary.high_risk_sessions}</Text>
        </Card>

        <Card shadow="xs" padding="md" withBorder>
          <Group gap="xs">
            <IconShield size={20} color="var(--mantine-color-orange-6)" />
            <Text size="xs" c="dimmed">Policy Violations</Text>
          </Group>
          <Text size="xl" fw={700}>{summary.policy_violations}</Text>
          {summary.critical_violations > 0 && (
            <Text size="xs" c="red">{summary.critical_violations} critical</Text>
          )}
        </Card>

        <Card shadow="xs" padding="md" withBorder>
          <Group gap="xs">
            <IconLock size={20} color="var(--mantine-color-yellow-6)" />
            <Text size="xs" c="dimmed">Sensitive Data Findings</Text>
          </Group>
          <Text size="xl" fw={700}>{summary.sensitive_data_findings}</Text>
        </Card>

        <Card shadow="xs" padding="md" withBorder>
          <Group gap="xs">
            <IconCheck size={20} color="var(--mantine-color-green-6)" />
            <Text size="xs" c="dimmed">Human Approvals</Text>
          </Group>
          <Text size="xl" fw={700}>{summary.approvals_required}</Text>
          {summary.approvals_denied > 0 && (
            <Text size="xs" c="red">{summary.approvals_denied} denied</Text>
          )}
        </Card>

        <Card shadow="xs" padding="md" withBorder>
          <Group gap="xs">
            <IconRobot size={20} color="var(--mantine-color-violet-6)" />
            <Text size="xs" c="dimmed">Claude Sessions</Text>
          </Group>
          <Text size="xl" fw={700}>{summary.total_sessions}</Text>
        </Card>

        <Card shadow="xs" padding="md" withBorder>
          <Group gap="xs">
            <IconTool size={20} color="var(--mantine-color-cyan-6)" />
            <Text size="xs" c="dimmed">MCP Tool Calls</Text>
          </Group>
          <Text size="xl" fw={700}>{summary.mcp_tool_calls}</Text>
        </Card>

        <Card shadow="xs" padding="md" withBorder>
          <Group gap="xs">
            <IconCoin size={20} color="var(--mantine-color-teal-6)" />
            <Text size="xs" c="dimmed">Cache Savings</Text>
          </Group>
          <Text size="xl" fw={700}>{formatCost(summary.cache_savings_usd)}</Text>
        </Card>
      </SimpleGrid>

      {/* Architecture Card */}
      <Card shadow="xs" padding="md" withBorder>
        <Title order={5} mb="xs">AI Telemetry &amp; Governance Architecture</Title>
        <Timeline bulletSize={20} lineWidth={2}>
          <Timeline.Item title="Collection">
            <Text size="xs" c="dimmed">Claude Code, Cursor, OpenAI, GitHub Copilot emit telemetry events</Text>
          </Timeline.Item>
          <Timeline.Item title="Ingestion Pipeline">
            <Text size="xs" c="dimmed">Collectors normalize events → DuckDB raw tables → Databricks Delta Lake</Text>
          </Timeline.Item>
          <Timeline.Item title="Governance Layer">
            <Text size="xs" c="dimmed">Policy engine checks risk tier, data classification, approvals. Events logged.</Text>
          </Timeline.Item>
          <Timeline.Item title="Materialized Aggregates">
            <Text size="xs" c="dimmed">Hourly/daily/weekly rollups for cost, tokens, governance metrics</Text>
          </Timeline.Item>
          <Timeline.Item title="Serving Layer">
            <Text size="xs" c="dimmed">REST APIs + Databricks Metric Views + AI Agents → Dashboard & Chat</Text>
          </Timeline.Item>
        </Timeline>
      </Card>

      {/* Data Tables */}
      <Tabs defaultValue="blocked-prompts">
        <Tabs.List>
          <Tabs.Tab value="blocked-prompts">
            Blocked Prompts {blockedPrompts.length > 0 && <Badge size="xs" color="red" ml={4}>{blockedPrompts.length}</Badge>}
          </Tabs.Tab>
          <Tabs.Tab value="policy-events">Policy Events</Tabs.Tab>
          <Tabs.Tab value="use-cases">Use Case Registry</Tabs.Tab>
          <Tabs.Tab value="approvals">Approval Events</Tabs.Tab>
          <Tabs.Tab value="claude-usage">Claude Usage</Tabs.Tab>
          <Tabs.Tab value="model-inventory">Model Inventory</Tabs.Tab>
        </Tabs.List>

        <Tabs.Panel value="blocked-prompts" pt="md">
          <Text size="sm" c="dimmed" mb="sm">
            Prompts blocked by input guardrails (injection detection, schema probing, or supervisor rejection). Each event is also traced in Langfuse.
          </Text>
          <Table striped highlightOnHover withTableBorder>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>Time</Table.Th>
                <Table.Th>User</Table.Th>
                <Table.Th>Block Type</Table.Th>
                <Table.Th>Prompt</Table.Th>
                <Table.Th>Reason</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {blockedPrompts.map((bp) => (
                <Table.Tr key={bp.audit_id}>
                  <Table.Td>{new Date(bp.timestamp).toLocaleString()}</Table.Td>
                  <Table.Td>{bp.user_email}</Table.Td>
                  <Table.Td>
                    <Badge size="xs" color={bp.block_type === 'prompt_injection' ? 'red' : bp.block_type === 'schema_exfiltration' ? 'orange' : 'yellow'}>
                      {bp.block_type}
                    </Badge>
                  </Table.Td>
                  <Table.Td><Text size="xs" lineClamp={2} maw={300}>{bp.prompt_preview}</Text></Table.Td>
                  <Table.Td><Text size="xs" lineClamp={2}>{bp.reason}</Text></Table.Td>
                </Table.Tr>
              ))}
              {blockedPrompts.length === 0 && (
                <Table.Tr>
                  <Table.Td colSpan={5}><Text size="sm" c="dimmed" ta="center">No blocked prompts yet. Try asking something malicious in the chat.</Text></Table.Td>
                </Table.Tr>
              )}
            </Table.Tbody>
          </Table>
        </Tabs.Panel>

        <Tabs.Panel value="use-cases" pt="md">
          <Table striped highlightOnHover withTableBorder>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>Name</Table.Th>
                <Table.Th>Owner</Table.Th>
                <Table.Th>Business Unit</Table.Th>
                <Table.Th>Risk Tier</Table.Th>
                <Table.Th>Classification</Table.Th>
                <Table.Th>Approval Required</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {useCases.map((uc) => (
                <Table.Tr key={uc.use_case_id}>
                  <Table.Td>{uc.use_case_name}</Table.Td>
                  <Table.Td>{uc.owner}</Table.Td>
                  <Table.Td>{uc.business_unit}</Table.Td>
                  <Table.Td><RiskBadge tier={uc.risk_tier} /></Table.Td>
                  <Table.Td>{uc.data_classification}</Table.Td>
                  <Table.Td>{uc.human_approval_required ? <IconCheck size={14} color="green" /> : <IconX size={14} color="gray" />}</Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </Tabs.Panel>

        <Tabs.Panel value="policy-events" pt="md">
          <Table striped highlightOnHover withTableBorder>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>Time</Table.Th>
                <Table.Th>User</Table.Th>
                <Table.Th>Tool</Table.Th>
                <Table.Th>Policy</Table.Th>
                <Table.Th>Severity</Table.Th>
                <Table.Th>Result</Table.Th>
                <Table.Th>Status</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {policyEvents.map((pe) => (
                <Table.Tr key={pe.event_id}>
                  <Table.Td>{new Date(pe.timestamp).toLocaleString()}</Table.Td>
                  <Table.Td>{pe.user_email}</Table.Td>
                  <Table.Td>{pe.tool}</Table.Td>
                  <Table.Td>{pe.policy_name}</Table.Td>
                  <Table.Td><SeverityBadge severity={pe.severity} /></Table.Td>
                  <Table.Td><Badge size="xs" color={pe.policy_result === 'violation' ? 'red' : 'yellow'}>{pe.policy_result}</Badge></Table.Td>
                  <Table.Td><Badge size="xs" variant="outline">{pe.remediation_status}</Badge></Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </Tabs.Panel>

        <Tabs.Panel value="approvals" pt="md">
          <Table striped highlightOnHover withTableBorder>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>Time</Table.Th>
                <Table.Th>User</Table.Th>
                <Table.Th>Action</Table.Th>
                <Table.Th>Command</Table.Th>
                <Table.Th>Risk</Table.Th>
                <Table.Th>Status</Table.Th>
                <Table.Th>Approver</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {approvalEvents.map((ae) => (
                <Table.Tr key={ae.approval_id}>
                  <Table.Td>{new Date(ae.timestamp).toLocaleString()}</Table.Td>
                  <Table.Td>{ae.user_email}</Table.Td>
                  <Table.Td>{ae.action_type}</Table.Td>
                  <Table.Td><Text size="xs" lineClamp={1}>{ae.command_summary}</Text></Table.Td>
                  <Table.Td><RiskBadge tier={ae.risk_tier} /></Table.Td>
                  <Table.Td><StatusBadge status={ae.approval_status} /></Table.Td>
                  <Table.Td>{ae.approver || '—'}</Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </Tabs.Panel>

        <Tabs.Panel value="claude-usage" pt="md">
          <Table striped highlightOnHover withTableBorder>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>Time</Table.Th>
                <Table.Th>User</Table.Th>
                <Table.Th>Model</Table.Th>
                <Table.Th>Repo</Table.Th>
                <Table.Th>Tokens</Table.Th>
                <Table.Th>Cost</Table.Th>
                <Table.Th>Risk</Table.Th>
                <Table.Th>Outcome</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {claudeUsage.map((cu) => (
                <Table.Tr key={cu.event_id}>
                  <Table.Td>{new Date(cu.timestamp).toLocaleString()}</Table.Td>
                  <Table.Td>{cu.user_email}</Table.Td>
                  <Table.Td><Text size="xs">{cu.model}</Text></Table.Td>
                  <Table.Td>{cu.repo}</Table.Td>
                  <Table.Td>{(cu.input_tokens + cu.output_tokens).toLocaleString()}</Table.Td>
                  <Table.Td>{formatCost(cu.estimated_cost)}</Table.Td>
                  <Table.Td><RiskBadge tier={cu.risk_tier} /></Table.Td>
                  <Table.Td><Badge size="xs" color={cu.outcome === 'success' ? 'green' : cu.outcome === 'error' ? 'red' : 'yellow'}>{cu.outcome}</Badge></Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </Tabs.Panel>

        <Tabs.Panel value="model-inventory" pt="md">
          <Table striped highlightOnHover withTableBorder>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>Provider</Table.Th>
                <Table.Th>Model</Table.Th>
                <Table.Th>Tier</Table.Th>
                <Table.Th>Approved</Table.Th>
                <Table.Th>Retention</Table.Th>
                <Table.Th>Input $/1k</Table.Th>
                <Table.Th>Output $/1k</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {modelInventory.map((mi) => (
                <Table.Tr key={mi.model_id}>
                  <Table.Td>{mi.provider}</Table.Td>
                  <Table.Td>{mi.model_name}</Table.Td>
                  <Table.Td><Badge size="xs" variant="light">{mi.model_tier}</Badge></Table.Td>
                  <Table.Td>{mi.approved_for_use ? <IconCheck size={14} color="green" /> : <IconX size={14} color="red" />}</Table.Td>
                  <Table.Td>{mi.retention_policy}</Table.Td>
                  <Table.Td>{formatCost(mi.cost_per_1k_input_tokens)}</Table.Td>
                  <Table.Td>{formatCost(mi.cost_per_1k_output_tokens)}</Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </Tabs.Panel>
      </Tabs>
    </Stack>
  );
}
