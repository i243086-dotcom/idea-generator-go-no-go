import { describe, expect, it } from 'vitest';
import { progressMessage } from './progress';

describe('actual progress descriptions', () => {
  it('reports measured evidence count/cache without leaking internal fields', () => {
    expect(progressMessage('evidence_ready', { count: 7, cache_hit: true, step_id: 10 }))
      .toBe('7 related excerpts found in the current corpus cache.');
    expect(progressMessage('tool_call', { tool: 'search_kb', step_id: 10 }))
      .toBe('Searching the knowledge base.');
  });
  it('does not render arbitrary internal payloads or invent counts', () => {
    expect(progressMessage('unknown', { private: 'internal' })).toBe('');
    expect(progressMessage('evidence_ready', { count: 'many' })).toBe('Evidence search finished.');
  });
});
