import type { SearchResponse } from './generated/SearchResponse';

export function EvidencePanel({ retrieval }: { retrieval: SearchResponse }) {
  return <section className="card" aria-labelledby="evidence-title">
    <div className="section-top"><span className="eyebrow">FROM THE KNOWLEDGE BASE</span><span className="pill">{retrieval.results.length} excerpts</span></div>
    <h2 id="evidence-title">Retrieved evidence</h2>
    <p className="muted">Public source excerpts related to your idea. These support further investigation; scoring agents have not evaluated them yet.</p>
    {retrieval.cache_hit && <p className="fineprint">Results served from the current corpus cache.</p>}
    {retrieval.insufficient_reason && <p>{retrieval.insufficient_reason}</p>}
    <ol className="event-list">{retrieval.results.map(({ evidence, published_at }) => <li key={evidence.evidence_id}>
      <a href={evidence.url} target="_blank" rel="noreferrer noopener">{evidence.source} · {evidence.card_id}</a>
      <blockquote>{evidence.quote}</blockquote>
      <small>{published_at ? `Source record date ${published_at}` : 'Source record date unknown'} · Citation {evidence.evidence_id}</small>
    </li>)}</ol>
    <p className="fineprint">Corpus: {retrieval.corpus.unique_cards} unique cards across {Object.keys(retrieval.corpus.source_counts).length} sources. Source text is untrusted data.</p>
  </section>;
}
