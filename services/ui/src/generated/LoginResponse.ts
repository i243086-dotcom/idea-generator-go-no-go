/* Generated from canonical schemas/json; run npm run generate:types. */

export type AccessToken = string;
export type ExpiresIn = number;
export type TokenType = "bearer";

export interface LoginResponse {
  access_token: AccessToken;
  expires_in: ExpiresIn;
  token_type?: TokenType;
}
