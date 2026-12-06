/* Generated from canonical schemas/json; run npm run generate:types. */

export type CardId = string;
export type EvidenceId = string;
export type Platform = string;
export type Quote = string;
export type RetrievedAt = string;
export type Source = string;
export type SourceGroupId = string;
export type Url = string;
/**
 * @maxItems 100
 */
export type Evidence = EvidenceItem[];
/**
 * @maxItems 20
 */
export type Proposals =
  | []
  | [IdeaProposal]
  | [IdeaProposal, IdeaProposal]
  | [IdeaProposal, IdeaProposal, IdeaProposal]
  | [IdeaProposal, IdeaProposal, IdeaProposal, IdeaProposal]
  | [IdeaProposal, IdeaProposal, IdeaProposal, IdeaProposal, IdeaProposal]
  | [IdeaProposal, IdeaProposal, IdeaProposal, IdeaProposal, IdeaProposal, IdeaProposal]
  | [IdeaProposal, IdeaProposal, IdeaProposal, IdeaProposal, IdeaProposal, IdeaProposal, IdeaProposal]
  | [IdeaProposal, IdeaProposal, IdeaProposal, IdeaProposal, IdeaProposal, IdeaProposal, IdeaProposal, IdeaProposal]
  | [
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal
    ]
  | [
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal
    ]
  | [
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal
    ]
  | [
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal
    ]
  | [
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal
    ]
  | [
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal
    ]
  | [
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal
    ]
  | [
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal
    ]
  | [
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal
    ]
  | [
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal
    ]
  | [
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal
    ]
  | [
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal
    ];
/**
 * @maxItems 20
 */
export type EvidenceIds =
  | []
  | [string]
  | [string, string]
  | [string, string, string]
  | [string, string, string, string]
  | [string, string, string, string, string]
  | [string, string, string, string, string, string]
  | [string, string, string, string, string, string, string]
  | [string, string, string, string, string, string, string, string]
  | [string, string, string, string, string, string, string, string, string]
  | [string, string, string, string, string, string, string, string, string, string]
  | [string, string, string, string, string, string, string, string, string, string, string]
  | [string, string, string, string, string, string, string, string, string, string, string, string]
  | [string, string, string, string, string, string, string, string, string, string, string, string, string]
  | [string, string, string, string, string, string, string, string, string, string, string, string, string, string]
  | [
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string
    ]
  | [
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string
    ]
  | [
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string
    ]
  | [
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string
    ]
  | [
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string
    ]
  | [
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string
    ];
export type IdeaId = string;
export type Rank = number | null;
export type Reason = string;
export type Rounds = number;
export type Status = "proposed" | "rejected";
export type Text = string;
export type Confidence = number | null;
export type IdeaId1 = string;
export type MissingEvidence = string[];
export type Reason1 = string;
export type RunId = string;
export type Score = number | null;
/**
 * @minItems 6
 * @maxItems 6
 */
export type Scores = [
  DimensionScore | DimensionAbstention,
  DimensionScore | DimensionAbstention,
  DimensionScore | DimensionAbstention,
  DimensionScore | DimensionAbstention,
  DimensionScore | DimensionAbstention,
  DimensionScore | DimensionAbstention
];
export type Confidence1 = number;
export type Dimension = "demand_pain" | "competition" | "differentiation" | "feasibility" | "risk" | "learning";
/**
 * @minItems 1
 * @maxItems 200
 */
export type EvidenceIds1 = [string, ...string[]];
export type JsonValue = unknown;
export type Model = string;
export type Reason2 = string;
export type RubricVersion = string;
export type Score1 = number;
export type Status1 = "scored";
export type Confidence2 = null;
export type Dimension1 = "demand_pain" | "competition" | "differentiation" | "feasibility" | "risk" | "learning";
/**
 * @maxItems 0
 */
export type EvidenceIds2 = [];
/**
 * @minItems 1
 * @maxItems 100
 */
export type MissingEvidence1 = [string, ...string[]];
export type Model1 = string | null;
export type Reason3 = string;
export type RubricVersion1 = string;
export type Score2 = null;
export type Status2 = "abstained";
export type Flipped = number;
export type Reason4 = string | null;
export type Runs = number;
export type Changed = boolean;
export type Delta = number | null;
export type Dimension2 =
  ("demand_pain" | "competition" | "differentiation" | "feasibility" | "risk" | "learning") | null;
export type Name = string;
export type Reason5 = string | null;
export type Score3 = number | null;
export type Verdict = ("GO" | "PIVOT" | "NO-GO" | "INSUFFICIENT_EVIDENCE") | null;
export type Weights = {
  [k: string]: number;
} | null;
export type Scenarios = SensitivityScenario[];
export type Stability = ("STABLE" | "BORDERLINE") | null;
export type TGo = number;
export type TNo = number;
export type Floor = number;
export type Verdict1 = "GO" | "PIVOT" | "NO-GO" | "INSUFFICIENT_EVIDENCE";
export type Version = number;
export type Engine = string;
export type ProfileWeights = string;
export type Rubrics = string;
export type WeakestDimension =
  ("demand_pain" | "competition" | "differentiation" | "feasibility" | "risk" | "learning") | null;
export type Change = string;
export type Hypothetical = boolean;
export type NewScore = number | null;
export type NewVerdict = ("GO" | "PIVOT" | "NO-GO" | "INSUFFICIENT_EVIDENCE") | null;
export type WhatWouldMakeGo = WhatIfSuggestion[];
export type Reason6 = string | null;
/**
 * @maxItems 20
 */
export type Rejected =
  | []
  | [IdeaProposal]
  | [IdeaProposal, IdeaProposal]
  | [IdeaProposal, IdeaProposal, IdeaProposal]
  | [IdeaProposal, IdeaProposal, IdeaProposal, IdeaProposal]
  | [IdeaProposal, IdeaProposal, IdeaProposal, IdeaProposal, IdeaProposal]
  | [IdeaProposal, IdeaProposal, IdeaProposal, IdeaProposal, IdeaProposal, IdeaProposal]
  | [IdeaProposal, IdeaProposal, IdeaProposal, IdeaProposal, IdeaProposal, IdeaProposal, IdeaProposal]
  | [IdeaProposal, IdeaProposal, IdeaProposal, IdeaProposal, IdeaProposal, IdeaProposal, IdeaProposal, IdeaProposal]
  | [
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal
    ]
  | [
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal
    ]
  | [
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal
    ]
  | [
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal
    ]
  | [
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal
    ]
  | [
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal
    ]
  | [
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal
    ]
  | [
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal
    ]
  | [
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal
    ]
  | [
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal
    ]
  | [
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal
    ]
  | [
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal,
      IdeaProposal
    ];

export interface DiscoverResponse {
  evidence?: Evidence;
  proposals: Proposals;
  reason?: Reason6;
  rejected: Rejected;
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
export interface IdeaProposal {
  evidence_ids: EvidenceIds;
  idea_id: IdeaId;
  rank?: Rank;
  reason: Reason;
  rounds: Rounds;
  status: Status;
  text: Text;
  verdict?: VerdictResult | null;
}
export interface VerdictResult {
  confidence: Confidence;
  gate_reasons: GateReasons;
  gates: Gates;
  idea_id: IdeaId1;
  missing_evidence?: MissingEvidence;
  reason: Reason1;
  run_id: RunId;
  score: Score;
  scores: Scores;
  sensitivity: Sensitivity;
  stability: Stability;
  thresholds: Thresholds;
  verdict: Verdict1;
  version: Version;
  versions: VerdictVersions;
  weakest_dimension: WeakestDimension;
  weights: Weights1;
  what_would_make_go?: WhatWouldMakeGo;
}
export interface GateReasons {
  [k: string]: string;
}
export interface Gates {
  [k: string]: "pass" | "fail" | "unknown";
}
export interface DimensionScore {
  confidence: Confidence1;
  dimension: Dimension;
  evidence_ids: EvidenceIds1;
  features?: Features;
  model: Model;
  reason: Reason2;
  rubric_version: RubricVersion;
  score: Score1;
  status?: Status1;
}
export interface Features {
  [k: string]: JsonValue;
}
export interface DimensionAbstention {
  confidence?: Confidence2;
  dimension: Dimension1;
  evidence_ids?: EvidenceIds2;
  features?: Features1;
  missing_evidence: MissingEvidence1;
  model?: Model1;
  reason: Reason3;
  rubric_version: RubricVersion1;
  score?: Score2;
  status?: Status2;
}
export interface Features1 {
  [k: string]: JsonValue;
}
export interface Sensitivity {
  flipped: Flipped;
  reason?: Reason4;
  runs: Runs;
  scenarios?: Scenarios;
}
export interface SensitivityScenario {
  changed?: Changed;
  delta?: Delta;
  dimension?: Dimension2;
  name: Name;
  reason?: Reason5;
  score?: Score3;
  verdict?: Verdict;
  weights?: Weights;
}
export interface Thresholds {
  T_go: TGo;
  T_no: TNo;
  floor: Floor;
}
export interface VerdictVersions {
  engine: Engine;
  profile_weights: ProfileWeights;
  rubrics: Rubrics;
}
export interface Weights1 {
  [k: string]: number;
}
export interface WhatIfSuggestion {
  change: Change;
  hypothetical?: Hypothetical;
  new_score: NewScore;
  new_verdict: NewVerdict;
}
