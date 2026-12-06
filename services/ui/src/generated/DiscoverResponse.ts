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
export type Reason = string;
export type Rounds = number;
export type Status = "proposed" | "rejected";
export type Text = string;
export type Reason1 = string | null;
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
  reason?: Reason1;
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
  reason: Reason;
  rounds: Rounds;
  status: Status;
  text: Text;
}
