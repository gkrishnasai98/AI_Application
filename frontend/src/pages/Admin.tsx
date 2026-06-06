import { Stack, Title, Text } from '@mantine/core';
import { UsageMonitor } from '../components/UsageMonitor';

export function AdminPage() {
  return (
    <Stack>
      <Title order={2}>Admin / Monitoring</Title>
      <Text c="dimmed" size="sm">Token budgets, prompt audit, and agent usage</Text>
      <UsageMonitor />
    </Stack>
  );
}
