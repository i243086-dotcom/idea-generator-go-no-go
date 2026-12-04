export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message); }
}

export async function api<T>(path: string, token: string, init: RequestInit = {}): Promise<T> {
  const response = await fetch('/api' + path, {
    ...init,
    headers: { ...(init.body ? { 'Content-Type': 'application/json' } : {}), ...(token ? { Authorization: `Bearer ${token}` } : {}), ...init.headers },
  });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new ApiError(response.status, body.error?.message ?? 'The request could not be completed.');
  return body as T;
}

export async function consumeEvents(response: Response, onEvent: (event: string, data: unknown) => void, onId: (id: string) => void): Promise<void> {
  if (!response.body) throw new Error('Live progress is unavailable in this browser.');
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let pending = '';
  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      pending = (pending + decoder.decode(value, { stream: true })).replace(/\r\n/g, '\n');
      if (pending.length > 1_000_000) throw new Error('Progress event exceeds the supported size.');
      let boundary: number;
      while ((boundary = pending.indexOf('\n\n')) >= 0) {
        const frame = pending.slice(0, boundary); pending = pending.slice(boundary + 2);
        const lines = frame.split('\n');
        const event = lines.find((line) => line.startsWith('event:'))?.slice(6).trim() ?? 'message';
        const id = lines.find((line) => line.startsWith('id:'))?.slice(3).trim();
        const data = lines.filter((line) => line.startsWith('data:')).map((line) => line.slice(5).trimStart()).join('\n');
        if (id && /^\d+$/.test(id)) onId(id);
        if (data) { try { onEvent(event, JSON.parse(data)); } catch { throw new Error('Invalid progress event received.'); } }
      }
    }
  } finally { reader.releaseLock(); }
}
