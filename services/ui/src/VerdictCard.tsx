import type { VerdictResult } from './generated/VerdictResult';

const human = (value: string) => value.replaceAll('_', ' ');
export function VerdictCard({ result }: { result: VerdictResult }) {
  return <section className="verdict card" aria-labelledby="verdict-title">
    <div className="section-top"><span className="eyebrow">THE EVIDENCE, EXPLAINED</span><span className="pill">Version {result.version}</span></div>
    <h2 id="verdict-title">{human(result.verdict)}</h2><p className="reason">{result.reason}</p>
    <div className="verdict-summary"><div><span>Weighted score</span><strong>{result.score == null ? 'Unavailable' : `${result.score.toFixed(1)} / 100`}</strong></div><div><span>Confidence</span><strong>{result.confidence == null ? 'Unavailable' : `${Math.round(result.confidence * 100)}%`}</strong></div><div><span>Stability</span><strong>{result.stability ?? 'Not calculated'}</strong></div></div>
    {(result.missing_evidence ?? []).length > 0 && <div className="missing"><h3>What is missing</h3><ul>{(result.missing_evidence ?? []).map((reason, index) => <li key={index}>{reason}</li>)}</ul></div>}
    <h3>Decision gates</h3><div className="gates">{Object.entries(result.gates).map(([gate, status]) => <div key={gate}><div className="gate-title"><strong>{human(gate)}</strong><span className={`gate-${status}`}>{status}</span></div><p>{result.gate_reasons[gate as keyof typeof result.gate_reasons]}</p></div>)}</div>
    <h3>Six dimensions</h3><div className="dimensions">{result.scores.map((item) => <div key={item.dimension}><div><strong>{human(item.dimension)}</strong><small>{item.status === 'abstained' ? item.missing_evidence.join('; ') : item.reason}</small>{item.status === 'scored' && <small>Evidence: {item.evidence_ids.join(', ')}</small>}</div><span>{item.status === 'scored' ? `${item.score} / 5` : 'Abstained'}</span></div>)}</div>
    <p className="fineprint">Weights: {Object.entries(result.weights).map(([key, value]) => `${human(key)} ${value}`).join(' / ')}. Engine {result.versions.engine}. Rubrics {result.versions.rubrics}.</p>
  </section>;
}
