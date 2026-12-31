export interface TmaUser {
  id: number;
  first_name: string;
  last_name: string | null;
  username: string | null;
  photo_url: string | null;
  is_premium: boolean;
}

export interface TmaMe {
  user: TmaUser;
  library: {
    artists: number;
    albums: number;
    tracks: number;
  } | null;
  /** The interface language of this user. */
  locale: string;
  dev_mode: boolean;
  version: string;
  /** Little space is left on the disk of the library. */
  disk_low: boolean;
  /** Runs the server. */
  is_admin: boolean;
  /** For links to the bot; `null` until it has started once. */
  bot_username: string | null;
  /** Somebody else uses the server too. */
  several_people: boolean;
}

/** Somebody who may use the server. */
export interface Person {
  id: number;
  name: string | null;
  username: string | null;
  is_admin: boolean;
  /** Came by an invitation, so an administrator may take the access back. */
  removable: boolean;
  joined_at: string | null;
  /** In force; 0 is no limit. */
  limits: PersonLimits;
  /** Set for this person; `null` is the limit of the server. */
  own_limits: { [Name in keyof PersonLimits]: number | null };
  /** Today, and the requests under way. */
  use: { requests: number; active: number; llm_tokens: number };
}

export interface PersonLimits {
  requests_per_day: number;
  active_requests: number;
  llm_tokens_per_day: number;
}

/** An invitation that still works. */
export interface Invitation {
  id: number;
  created_at: string;
  expires_at: string;
  created_by: string | null;
}

/** An invitation just made: its token is shown once. */
export interface NewInvitation {
  id: number;
  token: string;
  expires_at: string;
}
