import { ActionIcon, Group, Textarea } from '@mantine/core';
import { IconPlayerStop, IconSend } from '@tabler/icons-react';

interface Props {
  value: string;
  onChange: (value: string) => void;
  onSend: () => void;
  onStop: () => void;
  isStreaming: boolean;
}

export function ChatInput({ value, onChange, onSend, onStop, isStreaming }: Props) {
  return (
    <Group align="flex-end" gap="xs">
      <Textarea
        placeholder="Ask about OpenAI usage, GitHub activity, or cross-tool identity..."
        value={value}
        onChange={(e) => onChange(e.currentTarget.value)}
        autosize
        minRows={2}
        maxRows={6}
        style={{ flex: 1 }}
        onKeyDown={(e) => {
          if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            if (!isStreaming) onSend();
          }
        }}
      />
      {isStreaming ? (
        <ActionIcon color="red" size="lg" onClick={onStop} variant="filled">
          <IconPlayerStop size={18} />
        </ActionIcon>
      ) : (
        <ActionIcon color="blue" size="lg" onClick={onSend} variant="filled" disabled={!value.trim()}>
          <IconSend size={18} />
        </ActionIcon>
      )}
    </Group>
  );
}
