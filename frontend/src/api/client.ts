const ROLE_STORAGE = 'ai_demo_app_role';

export type UserRole = 'user' | 'admin';

const API_KEYS: Record<UserRole, string> = {
  user: 'demo-key-12345',
  admin: 'admin-key-67890',
};

export function getRole(): UserRole {
  const stored = localStorage.getItem(ROLE_STORAGE);
  return stored === 'admin' ? 'admin' : 'user';
}

export function setRole(role: UserRole) {
  localStorage.setItem(ROLE_STORAGE, role);
}

export function getApiKey(): string {
  return API_KEYS[getRole()];
}

export function isAdmin(): boolean {
  return getRole() === 'admin';
}

export async function apiFetch<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(path, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      'X-API-Key': getApiKey(),
      ...(options.headers || {}),
    },
  });

  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || response.statusText);
  }

  return response.json();
}

function parseSseChunk(chunk: string, onEvent: (event: Record<string, unknown>) => void) {
  const normalized = chunk.replace(/\r\n/g, '\n').trim();
  if (!normalized) return;

  const lines = normalized.split('\n');
  let data = '';

  for (const line of lines) {
    if (line.startsWith('data:')) {
      data += line.slice(5).trimStart();
    }
  }

  if (!data) return;

  try {
    const parsed = JSON.parse(data) as Record<string, unknown>;
    onEvent(parsed);
  } catch {
    // ignore malformed chunks
  }
}

export async function streamChat(
  message: string,
  threadId: string | null,
  onEvent: (event: Record<string, unknown>) => void,
  signal?: AbortSignal,
): Promise<string> {
  const response = await fetch('/api/chat/stream', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'text/event-stream',
      'X-API-Key': getApiKey(),
    },
    body: JSON.stringify({ message, thread_id: threadId }),
    signal,
    cache: 'no-store',
  });

  if (!response.ok) {
    throw new Error(await response.text());
  }

  const reader = response.body?.getReader();
  if (!reader) throw new Error('No response body');

  const decoder = new TextDecoder();
  let buffer = '';
  let finalThreadId = threadId || '';

  const processBuffer = (flushAll = false) => {
    // SSE uses CRLF; normalize so event boundaries (\n\n) are detected reliably
    buffer = buffer.replace(/\r\n/g, '\n');

    const separator = '\n\n';
    let boundary = buffer.indexOf(separator);
    while (boundary !== -1) {
      const chunk = buffer.slice(0, boundary);
      buffer = buffer.slice(boundary + separator.length);
      parseSseChunk(chunk, onEvent);
      boundary = buffer.indexOf(separator);
    }

    if (flushAll && buffer.trim()) {
      parseSseChunk(buffer, onEvent);
      buffer = '';
    }
  };

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    processBuffer(false);
  }

  buffer += decoder.decode();
  processBuffer(true);

  // thread id may arrive in done event via callback; also return last known
  return finalThreadId;
}

// Allow streamChat to capture thread_id from events
export async function streamChatWithThread(
  message: string,
  threadId: string | null,
  onEvent: (event: Record<string, unknown>) => void,
  signal?: AbortSignal,
): Promise<string> {
  let resolvedThreadId = threadId || '';
  await streamChat(
    message,
    threadId,
    (event) => {
      if (event.type === 'done' && event.thread_id) {
        resolvedThreadId = String(event.thread_id);
      }
      onEvent(event);
    },
    signal,
  );
  return resolvedThreadId;
}
