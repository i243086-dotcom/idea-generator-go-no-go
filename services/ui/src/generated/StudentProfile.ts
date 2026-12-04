/* Generated from canonical schemas/json; run npm run generate:types. */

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
