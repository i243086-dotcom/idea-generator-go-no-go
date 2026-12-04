/* Generated from canonical schemas/json; run npm run generate:types. */

export type JsonValue = unknown;
export type Event = string;
export type Id = number;
export type Ts = string;

export interface RunEvent {
  data: Data;
  event: Event;
  id: Id;
  ts: Ts;
}
export interface Data {
  [k: string]: JsonValue;
}
