/* Generated from canonical schemas/json; run npm run generate:types. */

export type IdeaText = string;
export type ProfileVersion = number;
export type Title = string | null;

export interface ValidateInput {
  idea_text: IdeaText;
  profile_version: ProfileVersion;
  title?: Title;
}
