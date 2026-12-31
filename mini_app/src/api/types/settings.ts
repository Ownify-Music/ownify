export type Theme = 'system' | 'light' | 'dark';

export type TranslationSetting = 'auto' | 'manual' | 'off';

export type LyricsMode = 'translated' | 'bilingual';

/** The core's settings; an extension extends this with its own (its types). */
export interface SettingsValues {
  translation: TranslationSetting;
  target_language: string;
  lyrics_mode: LyricsMode;
  cjk_romanize: boolean;
  theme: Theme;
  /** A locale; follows Telegram unless the user set it. */
  interface_language: string;
  /** Whether the album of the week is sent. */
  weekly_album: boolean;
  /** Kinds of messages. */
  notify_lyrics: boolean;
  notify_scans: boolean;
  /** `23-08` in the time zone of the server, or `off`. */
  quiet_hours: string;
}

export type SettingKey<V = SettingsValues> = Extract<keyof V, string>;

/** The user's settings in force; `V` adds an extension's settings. */
export interface EffectiveSettings<V = SettingsValues> {
  values: V;
  defaults: V;
  customized: string[];
  /** Settings the server forbids changing → the problem code. */
  locked: Partial<Record<string, string>>;
  /** Lyrics languages the user asked for, newest first. */
  recent_languages: string[];
}

/** What administrators change for everybody. */
export interface ServerSettingsValues {
  lyrics_translation_enabled: boolean;
  /** Empty: the language of the person's interface. */
  lyrics_target_language: string;
  lyrics_mode: SettingsValues['lyrics_mode'];
  lyrics_cjk_romanize: boolean;
  interface_default_language: string;
  /** Per person, but for administrators; 0 is no limit. */
  user_max_requests_per_day: number;
  user_max_active_requests: number;
  user_max_llm_tokens_per_day: number;
  /** Of everybody together, for one day; 0 is no limit. */
  llm_daily_budget_usd: number;
}

/** One change: a value, or `null` to restore the server default. */
export type SettingsPatch<V = SettingsValues> = Partial<{
  [K in SettingKey<V>]: Exclude<V[K], 'off'> | null;
}>;
