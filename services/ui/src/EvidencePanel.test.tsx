import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { EvidencePanel } from './EvidencePanel';
import type { SearchResponse } from './generated/SearchResponse';

const fixture: SearchResponse = {
  query: 'SYNTHETIC test query', mode: 'hybrid_rerank', results: [{ rank: 1,
    evidence: { evidence_id: 'synthetic_card#c0', card_id: 'synthetic_card', quote: 'SYNTHETIC source excerpt <script>never execute</script>',
      source: 'github', platform: 'github', source_group_id: 'synthetic_origin', url: 'https://example.invalid/test', retrieved_at: '2026-12-05T00:00:00Z' },
    published_at: '2025-01-01', niche_tags: [] }],
  corpus: { corpus_version: 'synthetic_fixture', unique_cards: 1, chunks: 1, source_counts: { github: 1 },
    missing_publication_dates: 0, stale_cards: 0, latest_fetched_at: null, niche_counts: {} },
  cache_hit: false, latency_ms: 1, embedding_version: 'synthetic', reranker_version: 'synthetic', retrieval_version: 'synthetic',
};

describe('actual-result evidence renderer', () => {
  it('renders supplied citation/source and treats source markup as text', () => {
    const { container } = render(<EvidencePanel retrieval={fixture}/>);
    expect(screen.getByRole('heading', { name: 'Retrieved evidence' })).toBeInTheDocument();
    expect(screen.getByRole('link')).toHaveAttribute('href', 'https://example.invalid/test');
    expect(screen.getByText(/Citation synthetic_card#c0/)).toBeInTheDocument();
    expect(container.querySelector('script')).toBeNull();
    expect(screen.getByText(/scoring agents have not evaluated/)).toBeInTheDocument();
  });
  it('shows an honest empty result and current-cache provenance', () => {
    render(<EvidencePanel retrieval={{ ...fixture, results: [], cache_hit: true, insufficient_reason: 'No relevant evidence in the filtered corpus' }}/>);
    expect(screen.getByText('No relevant evidence in the filtered corpus')).toBeInTheDocument();
    expect(screen.getByText(/served from the current corpus cache/)).toBeInTheDocument();
    expect(screen.queryByRole('link')).not.toBeInTheDocument();
  });
});
