import { useEffect, useState } from 'react';
import { Paper, Table, Text, Title } from '@mantine/core';
import { apiFetch, isAdmin as checkIsAdmin } from '../api/client';
import { endpoints } from '../api/endpoints';

export function UsageMonitor() {
  const [usage, setUsage] = useState<Record<string, unknown> | null>(null);
  const [prompts, setPrompts] = useState<Array<Record<string, unknown>>>([]);
  const [error, setError] = useState<string | null>(null);
  const admin = checkIsAdmin();

  useEffect(() => {
    if (!admin) return;

    Promise.all([
      apiFetch<Record<string, unknown>>(endpoints.adminUsage),
      apiFetch<Array<Record<string, unknown>>>(endpoints.adminPrompts),
    ])
      .then(([usageData, promptData]) => {
        setUsage(usageData);
        setPrompts(promptData);
      })
      .catch((err) => setError(err.message));
  }, [admin]);

  if (!admin) {
    return (
      <Paper withBorder p="md">
        <Text>Switch to Admin mode to view monitoring data.</Text>
      </Paper>
    );
  }

  if (error) return <Text c="red">{error}</Text>;

  return (
    <>
      <Paper withBorder p="md" mb="md">
        <Title order={4} mb="sm">Usage Summary</Title>
        <Text size="sm">Daily budget: {String(usage?.daily_budget || 0)}</Text>
        <Text size="sm">Used today: {String(usage?.used_today || 0)}</Text>
        <Text size="sm">Remaining: {String(usage?.remaining || 0)}</Text>
      </Paper>

      <Paper withBorder p="md">
        <Title order={4} mb="sm">Prompt Audit Log</Title>
        <Table striped>
          <Table.Thead>
            <Table.Tr>
              <Table.Th>Time</Table.Th>
              <Table.Th>User</Table.Th>
              <Table.Th>Model</Table.Th>
              <Table.Th>Tokens</Table.Th>
              <Table.Th>Preview</Table.Th>
            </Table.Tr>
          </Table.Thead>
          <Table.Tbody>
            {prompts.map((p) => (
              <Table.Tr key={String(p.trace_id)}>
                <Table.Td>{String(p.timestamp || '')}</Table.Td>
                <Table.Td>{String(p.user_id || '')}</Table.Td>
                <Table.Td>{String(p.model || '')}</Table.Td>
                <Table.Td>{String(p.total_tokens || 0)}</Table.Td>
                <Table.Td>{String(p.prompt_preview || '')}</Table.Td>
              </Table.Tr>
            ))}
          </Table.Tbody>
        </Table>
      </Paper>
    </>
  );
}
