import { Paper, Text } from '@mantine/core';
import { ChartRenderer } from './ChartRenderer';
import { ChatContent } from './ChatContent';
import type { ChartSpec } from '../types/chart';

interface Props {
  role: 'user' | 'assistant';
  content: string;
  charts?: ChartSpec[];
  isStreaming?: boolean;
}

export function ChatMessage({ role, content, charts, isStreaming }: Props) {
  const fallback = isStreaming && !content ? 'Thinking...' : undefined;

  return (
    <Paper
      p="sm"
      mb="sm"
      withBorder
      bg={role === 'user' ? 'blue.0' : 'gray.0'}
      style={{ alignSelf: role === 'user' ? 'flex-end' : 'flex-start', maxWidth: '95%', width: role === 'assistant' ? '100%' : undefined }}
    >
      <Text size="xs" c="dimmed" mb={4}>{role === 'user' ? 'You' : 'Assistant'}</Text>
      {role === 'assistant' ? (
        <>
          {charts?.map((spec, idx) => (
            <ChartRenderer key={`${spec.title}-${idx}`} spec={spec} />
          ))}
          <ChatContent content={content} fallback={fallback} />
        </>
      ) : (
        <Text>{content}</Text>
      )}
    </Paper>
  );
}
