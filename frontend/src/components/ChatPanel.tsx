import React, { useEffect, useRef, useState } from 'react';
import { Drawer, ScrollArea, Stack, Text, Button, Group, Badge, Box } from '@mantine/core';
import { ChatMessage } from './ChatMessage';
import { ChatInput } from './ChatInput';
import { useChat } from '../hooks/useChat';

interface Props {
  opened: boolean;
  onClose: () => void;
}

const FOLLOW_UPS = [
  'Show Claude usage by model, repo, and team this week.',
  'Which use cases are driving the highest AI cost?',
  'Show policy violations by severity and use case.',
  'What is our cache savings from Claude usage?',
  'Give me an executive summary of AI adoption, cost, and governance risk.',
];

export function ChatPanel({ opened, onClose }: Props) {
  const { messages, isStreaming, progress, error, sendMessage, stop, clear } = useChat();
  const [input, setInput] = useState('');
  const viewportRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (viewportRef.current) {
      viewportRef.current.scrollTop = viewportRef.current.scrollHeight;
    }
  }, [messages, progress, isStreaming]);

  return (
    <Drawer
      opened={opened}
      onClose={onClose}
      title="AI Analytics Chat"
      position="right"
      size="lg"
      keepMounted
      styles={{
        body: {
          height: 'calc(100dvh - 60px)',
          display: 'flex',
          flexDirection: 'column',
          padding: 0,
          overflow: 'hidden',
        },
      }}
    >
      <Stack gap="sm" p="md" style={{ flex: 1, minHeight: 0 }}>
        <Group justify="space-between">
          <Badge color="blue" variant="light">LangGraph Supervisor</Badge>
          <Button size="xs" variant="subtle" onClick={clear}>Clear chat</Button>
        </Group>

        {progress && (
          <Text size="sm" c="blue" fw={500}>
            {progress}
          </Text>
        )}
        {error && <Text size="sm" c="red">{error}</Text>}

        <Box style={{ flex: 1, minHeight: 0 }}>
          <ScrollArea style={{ height: '100%' }} viewportRef={viewportRef} offsetScrollbars>
            {messages.length === 0 && (
              <Stack gap="xs">
                <Text size="sm" c="dimmed">Try one of these:</Text>
                {FOLLOW_UPS.map((q) => (
                  <Button key={q} variant="light" size="xs" onClick={() => sendMessage(q)}>
                    {q}
                  </Button>
                ))}
              </Stack>
            )}
            {messages.map((msg, idx) => (
              <ChatMessage
                key={idx}
                role={msg.role}
                content={msg.content}
                charts={msg.charts}
                isStreaming={isStreaming && idx === messages.length - 1 && msg.role === 'assistant'}
              />
            ))}
          </ScrollArea>
        </Box>

        <ChatInput
          value={input}
          onChange={setInput}
          isStreaming={isStreaming}
          onStop={stop}
          onSend={() => {
            sendMessage(input);
            setInput('');
          }}
        />
      </Stack>
    </Drawer>
  );
}
