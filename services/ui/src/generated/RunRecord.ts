/* Generated from canonical schemas/json; run npm run generate:types. */

export type CreatedAt = string;
export type Code = string;
export type Message = string;
export type Retryable = boolean;
export type IdeaId = string;
export type IdeaText = string;
export type Compute = "laptop" | "free_gpu" | "paid";
export type Goal = "startup" | "portfolio" | "course_project";
export type HoursPerWeek = number;
/**
 * @maxItems 100
 */
export type Interests = string[];
export type ProfileVersion = number;
/**
 * @maxItems 100
 */
export type Skills = string[];
export type TeamSize = number;
export type UserId = string;
export type WeeksAvailable = number;
export type Confidence = number | null;
export type IdeaId1 = string;
export type MissingEvidence = string[];
export type Reason = string;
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
export type EvidenceIds = [string, ...string[]];
export type JsonValue = unknown;
export type Model = string;
export type Reason1 = string;
export type RubricVersion = string;
export type Score1 = number;
export type Status = "scored";
export type Confidence2 = null;
export type Dimension1 = "demand_pain" | "competition" | "differentiation" | "feasibility" | "risk" | "learning";
/**
 * @maxItems 0
 */
export type EvidenceIds1 = [];
/**
 * @minItems 1
 * @maxItems 100
 */
export type MissingEvidence1 = [string, ...string[]];
export type Model1 = string | null;
export type Reason2 = string;
export type RubricVersion1 = string;
export type Score2 = null;
export type Status1 = "abstained";
export type Flipped = number;
export type Reason3 = string | null;
export type Runs = number;
export type Changed = boolean;
export type Delta = number | null;
export type Dimension2 =
  ("demand_pain" | "competition" | "differentiation" | "feasibility" | "risk" | "learning") | null;
export type Name = string;
export type Reason4 = string | null;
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
export type RunId1 = string;
export type State =
  "queued" | "running" | "awaiting_answer" | "awaiting_approval" | "completed" | "failed" | "cancelled";
export type Title = string;
export type UpdatedAt = string;
export type UserId1 = string;
export type Version1 = number;

export interface RunRecord {
  created_at: CreatedAt;
  error?: ErrorDetail | null;
  idea_id: IdeaId;
  idea_text: IdeaText;
  profile: StudentProfile;
  result?: VerdictResult | null;
  run_id: RunId1;
  state: State;
  title: Title;
  updated_at: UpdatedAt;
  user_id: UserId1;
  version: Version1;
}
export interface ErrorDetail {
  code: Code;
  message: Message;
  retryable: Retryable;
}
export interface StudentProfile {
  compute: Compute;
  goal: Goal;
  hours_per_week: HoursPerWeek;
  interests: Interests;
  profile_version: ProfileVersion;
  skills: Skills;
  team_size: TeamSize;
  user_id: UserId;
  weeks_available: WeeksAvailable;
}
export interface VerdictResult {
  confidence: Confidence;
  gate_reasons: GateReasons;
  gates: Gates;
  idea_id: IdeaId1;
  missing_evidence?: MissingEvidence;
  reason: Reason;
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
  evidence_ids: EvidenceIds;
  features?: Features;
  model: Model;
  reason: Reason1;
  rubric_version: RubricVersion;
  score: Score1;
  status?: Status;
}
export interface Features {
  [k: string]: JsonValue;
}
export interface DimensionAbstention {
  confidence?: Confidence2;
  dimension: Dimension1;
  evidence_ids?: EvidenceIds1;
  features?: Features1;
  missing_evidence: MissingEvidence1;
  model?: Model1;
  reason: Reason2;
  rubric_version: RubricVersion1;
  score?: Score2;
  status?: Status1;
}
export interface Features1 {
  [k: string]: JsonValue;
}
export interface Sensitivity {
  flipped: Flipped;
  reason?: Reason3;
  runs: Runs;
  scenarios?: Scenarios;
}
export interface SensitivityScenario {
  changed?: Changed;
  delta?: Delta;
  dimension?: Dimension2;
  name: Name;
  reason?: Reason4;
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
