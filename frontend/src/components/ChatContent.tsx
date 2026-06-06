import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { ScrollArea, Table, Text } from '@mantine/core';
import type { Components } from 'react-markdown';

const markdownComponents: Components = {
  table: ({ children }) => (
    <ScrollArea.Autosize mah={320} type="auto" mt="xs" mb="xs">
      <Table striped highlightOnHover withTableBorder withColumnBorders fz="sm">
        {children}
      </Table>
    </ScrollArea.Autosize>
  ),
  thead: ({ children }) => <Table.Thead>{children}</Table.Thead>,
  tbody: ({ children }) => <Table.Tbody>{children}</Table.Tbody>,
  tr: ({ children }) => <Table.Tr>{children}</Table.Tr>,
  th: ({ children }) => <Table.Th>{children}</Table.Th>,
  td: ({ children }) => <Table.Td>{children}</Table.Td>,
  p: ({ children }) => <Text size="sm" mb="xs" style={{ lineHeight: 1.6 }}>{children}</Text>,
  ul: ({ children }) => <Text component="ul" size="sm" mb="xs" pl="md">{children}</Text>,
  ol: ({ children }) => <Text component="ol" size="sm" mb="xs" pl="md">{children}</Text>,
  li: ({ children }) => <Text component="li" size="sm" mb={4}>{children}</Text>,
  strong: ({ children }) => <Text component="strong" fw={600} span>{children}</Text>,
  code: ({ children }) => (
    <Text
      component="code"
      span
      fz="xs"
      bg="gray.1"
      px={4}
      py={2}
      style={{ borderRadius: 4, fontFamily: 'monospace' }}
    >
      {children}
    </Text>
  ),
};

interface Props {
  content: string;
  fallback?: string;
}

export function ChatContent({ content, fallback }: Props) {
  const text = content.trim() || fallback || '';
  if (!text) return null;

  return (
    <ReactMarkdown remarkPlugins={[remarkGfm]} components={markdownComponents}>
      {text}
    </ReactMarkdown>
  );
}
