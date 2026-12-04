/* Generated from canonical schemas/json; run npm run generate:types. */

export type IdeaId = string;
export type RunId = string;
export type State =
  "queued" | "running" | "awaiting_answer" | "awaiting_approval" | "completed" | "failed" | "cancelled";
export type Version = number;

export interface RunStart {
  idea_id: IdeaId;
  run_id: RunId;
  state: State;
  version: Version;
}
