import { useEffect, useState } from 'react';
import { Paper, Table, Text, TextInput, Title } from '@mantine/core';
import { apiFetch } from '../api/client';
import { endpoints } from '../api/endpoints';

interface UnifiedUser {
  canonical_id: string;
  github_login?: string;
  github_email?: string;
  openai_user?: string;
  cursor_user?: string;
  full_name?: string;
}

export function UserIdentity() {
  const [users, setUsers] = useState<UnifiedUser[]>([]);
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiFetch<UnifiedUser[]>(endpoints.users)
      .then(setUsers)
      .catch(() => setUsers([]))
      .finally(() => setLoading(false));
  }, []);

  const filtered = users.filter((u) => {
    const q = query.toLowerCase();
    return [u.canonical_id, u.github_login, u.full_name, u.openai_user, u.cursor_user]
      .filter(Boolean)
      .some((v) => String(v).toLowerCase().includes(q));
  });

  return (
    <Paper withBorder p="md" mt="lg">
      <Title order={4} mb="sm">Cross-Tool Identity Mappings</Title>
      <TextInput
        placeholder="Search users..."
        value={query}
        onChange={(e) => setQuery(e.currentTarget.value)}
        mb="md"
      />
      {loading ? (
        <Text size="sm">Loading users...</Text>
      ) : (
        <Table striped highlightOnHover>
          <Table.Thead>
            <Table.Tr>
              <Table.Th>Canonical ID</Table.Th>
              <Table.Th>GitHub</Table.Th>
              <Table.Th>OpenAI</Table.Th>
              <Table.Th>Cursor</Table.Th>
              <Table.Th>Name</Table.Th>
            </Table.Tr>
          </Table.Thead>
          <Table.Tbody>
            {filtered.map((u) => (
              <Table.Tr key={u.canonical_id}>
                <Table.Td>{u.canonical_id}</Table.Td>
                <Table.Td>{u.github_login || '-'}</Table.Td>
                <Table.Td>{u.openai_user || '-'}</Table.Td>
                <Table.Td>{u.cursor_user || '-'}</Table.Td>
                <Table.Td>{u.full_name || '-'}</Table.Td>
              </Table.Tr>
            ))}
          </Table.Tbody>
        </Table>
      )}
    </Paper>
  );
}
