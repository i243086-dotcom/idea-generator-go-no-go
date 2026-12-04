import { expect, it, vi } from 'vitest';
import { consumeEvents } from './api';

it('reads fragmented SSE with ordered reconnect ids and real event data', async () => {
  const chunks = ['id: 1\nevent: state\nda', 'ta: {"state":"running"}\n\nid: 2\nevent: done\ndata: {"state":"completed"}\n\n'];
  const response = new Response(new ReadableStream({ start(controller) { chunks.forEach((chunk) => controller.enqueue(new TextEncoder().encode(chunk))); controller.close(); } }));
  const events = vi.fn(); const ids = vi.fn();
  await consumeEvents(response, events, ids);
  expect(ids.mock.calls.map((call) => call[0])).toEqual(['1','2']);
  expect(events).toHaveBeenLastCalledWith('done', { state: 'completed' });
});

it('handles CRLF boundaries split across network chunks', async () => {
  const chunks = ['id: 1\r', '\nevent: done\r\ndata: {"state":"completed"}\r', '\n\r\n'];
  const response = new Response(new ReadableStream({ start(controller) { chunks.forEach((chunk) => controller.enqueue(new TextEncoder().encode(chunk))); controller.close(); } }));
  const events = vi.fn();
  await consumeEvents(response, events, vi.fn());
  expect(events).toHaveBeenCalledOnce();
  expect(events).toHaveBeenCalledWith('done', { state: 'completed' });
});
