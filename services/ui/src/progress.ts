/** Describe actual progress without displaying internal payloads or invented agent activity. */
export function progressMessage(name: string, data: unknown): string {
  const value = data && typeof data === 'object' ? data as Record<string, unknown> : {};
  switch (name) {
    case 'run_started': return 'Your idea has been accepted.';
    case 'validation_started': return 'Checking your submitted idea.';
    case 'evidence_started': return 'Looking for related public-source evidence.';
    case 'tool_call':
      if (value.tool === 'search_kb' || value.tool === 'search_kb_after_scout') return 'Searching the knowledge base.';
      if (value.tool === 'scout_on_demand') return 'Checking permitted public sources.';
      if (value.tool === 'ingest_on_demand') return 'Indexing newly collected records.';
      return 'Processing evidence.';
    case 'evidence_ready':
      return typeof value.count === 'number' && Number.isInteger(value.count) && value.count >= 0
        ? `${value.count} related excerpts found${value.cache_hit === true ? ' in the current corpus cache' : ''}.`
        : 'Evidence search finished.';
    case 'verdict_ready': return 'Verdict calculated.';
    case 'done': return 'Validation complete.';
    case 'error': return 'The run stopped. See the error details.';
    default: return '';
  }
}
