import { useCallback, useRef, useState } from 'react';
import { streamChatWithThread } from '../api/client';
import type { ChartSpec } from '../types/chart';

export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  charts?: ChartSpec[];
}

function parseChartSpec(raw: unknown): ChartSpec | null {
  if (!raw || typeof raw !== 'object') return null;
  const spec = raw as Record<string, unknown>;
  if (!spec.type || !Array.isArray(spec.data)) return null;
  return {
    type: spec.type as ChartSpec['type'],
    title: String(spec.title || ''),
    data: spec.data as Record<string, unknown>[],
    xKey: String(spec.xKey || ''),
    yKeys: Array.isArray(spec.yKeys) ? spec.yKeys.map(String) : [],
    columns: Array.isArray(spec.columns) ? spec.columns.map(String) : undefined,
  };
}

function deltaToText(delta: unknown): string {
  if (typeof delta === 'string') return delta;
  if (Array.isArray(delta)) {
    return delta
      .map((part) => {
        if (typeof part === 'string') return part;
        if (part && typeof part === 'object' && 'text' in part) {
          return String((part as { text?: string }).text || '');
        }
        return '';
      })
      .join('');
  }
  if (delta == null) return '';
  return String(delta);
}

export function useChat() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [progress, setProgress] = useState<string | null>(null);
  const [threadId, setThreadId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  const sendMessage = useCallback(async (text: string) => {
    if (!text.trim() || isStreaming) return;

    setError(null);
    setIsStreaming(true);
    setProgress('Connecting...');
    setMessages((prev) => [
      ...prev,
      { role: 'user', content: text },
      { role: 'assistant', content: '', charts: [] },
    ]);

    const controller = new AbortController();
    abortRef.current = controller;
    let assistantText = '';

    try {
      const newThreadId = await streamChatWithThread(
        text,
        threadId,
        (event) => {
          if (event.type === 'content') {
            const piece = deltaToText(event.delta);
            if (piece) {
              assistantText += piece;
              setMessages((prev) => {
                const copy = [...prev];
                const last = copy[copy.length - 1];
                copy[copy.length - 1] = {
                  ...last,
                  role: 'assistant',
                  content: assistantText,
                };
                return copy;
              });
              setProgress(null);
            }
          } else if (event.type === 'chart') {
            const spec = parseChartSpec(event.spec);
            if (spec) {
              setMessages((prev) => {
                const copy = [...prev];
                const last = copy[copy.length - 1];
                copy[copy.length - 1] = {
                  ...last,
                  role: 'assistant',
                  charts: [...(last.charts || []), spec],
                };
                return copy;
              });
              setProgress(null);
            }
          } else if (event.type === 'progress') {
            setProgress(String(event.step || 'Working...'));
          } else if (event.type === 'error') {
            setError(String(event.message));
          } else if (event.type === 'done' && event.thread_id) {
            setThreadId(String(event.thread_id));
            setProgress(null);
          }
        },
        controller.signal,
      );
      if (newThreadId) setThreadId(newThreadId);
    } catch (err) {
      if ((err as Error).name !== 'AbortError') {
        setError(err instanceof Error ? err.message : 'Chat failed');
      }
    } finally {
      setIsStreaming(false);
      setProgress(null);
      abortRef.current = null;
    }
  }, [isStreaming, threadId]);

  const stop = useCallback(() => {
    abortRef.current?.abort();
    setIsStreaming(false);
    setProgress(null);
  }, []);

  const clear = useCallback(() => {
    setMessages([]);
    setThreadId(null);
    setError(null);
    setProgress(null);
  }, []);

  return { messages, isStreaming, progress, error, sendMessage, stop, clear, threadId };
}
