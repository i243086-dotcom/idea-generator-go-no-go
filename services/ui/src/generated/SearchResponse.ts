/* Generated from canonical schemas/json; run npm run generate:types. */

export type CacheHit = boolean;
export type Chunks = number;
export type CorpusVersion = string;
export type LatestFetchedAt = string | null;
export type MissingPublicationDates = number;
export type StaleCards = number;
export type UniqueCards = number;
export type EmbeddingVersion = string;
export type InsufficientReason = string | null;
export type LatencyMs = number;
export type Mode = "lexical" | "semantic" | "hybrid" | "hybrid_rerank";
export type Query = string;
export type RerankerVersion = string;
/**
 * @maxItems 20
 */
export type Results =
  | []
  | [RankedEvidence]
  | [RankedEvidence, RankedEvidence]
  | [RankedEvidence, RankedEvidence, RankedEvidence]
  | [RankedEvidence, RankedEvidence, RankedEvidence, RankedEvidence]
  | [RankedEvidence, RankedEvidence, RankedEvidence, RankedEvidence, RankedEvidence]
  | [RankedEvidence, RankedEvidence, RankedEvidence, RankedEvidence, RankedEvidence, RankedEvidence]
  | [RankedEvidence, RankedEvidence, RankedEvidence, RankedEvidence, RankedEvidence, RankedEvidence, RankedEvidence]
  | [
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence
    ]
  | [
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence
    ]
  | [
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence
    ]
  | [
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence
    ]
  | [
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence
    ]
  | [
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence
    ]
  | [
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence
    ]
  | [
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence
    ]
  | [
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence
    ]
  | [
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence
    ]
  | [
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence
    ]
  | [
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence
    ]
  | [
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence,
      RankedEvidence
    ];
export type CardId = string;
export type EvidenceId = string;
export type Platform = string;
export type Quote = string;
export type RetrievedAt = string;
export type Source = string;
export type SourceGroupId = string;
export type Url = string;
export type FusionScore = number | null;
export type LexicalScore = number | null;
export type NicheTags = string[];
export type PublishedAt = string | null;
export type Rank = number;
export type RerankScore = number | null;
export type SemanticScore = number | null;
export type RetrievalVersion = string;

export interface SearchResponse {
  cache_hit: CacheHit;
  corpus: CorpusStats;
  embedding_version: EmbeddingVersion;
  insufficient_reason?: InsufficientReason;
  latency_ms: LatencyMs;
  mode: Mode;
  query: Query;
  reranker_version: RerankerVersion;
  results: Results;
  retrieval_version?: RetrievalVersion;
}
export interface CorpusStats {
  chunks: Chunks;
  corpus_version: CorpusVersion;
  latest_fetched_at: LatestFetchedAt;
  missing_publication_dates: MissingPublicationDates;
  niche_counts: NicheCounts;
  source_counts: SourceCounts;
  stale_cards: StaleCards;
  unique_cards: UniqueCards;
}
export interface NicheCounts {
  [k: string]: number;
}
export interface SourceCounts {
  [k: string]: number;
}
export interface RankedEvidence {
  evidence: EvidenceItem;
  fusion_score?: FusionScore;
  lexical_score?: LexicalScore;
  niche_tags: NicheTags;
  published_at: PublishedAt;
  rank: Rank;
  rerank_score?: RerankScore;
  semantic_score?: SemanticScore;
}
export interface EvidenceItem {
  card_id: CardId;
  evidence_id: EvidenceId;
  platform: Platform;
  quote: Quote;
  retrieved_at: RetrievedAt;
  source: Source;
  source_group_id: SourceGroupId;
  url: Url;
}
