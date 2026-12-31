"""The only package allowed to touch ORM sessions: the backend's repository.

All database access for the backend flows through the functions re-exported
here. They live in stores split by entity — :mod:`app.db.requests_store`,
:mod:`app.db.tracks_store`, :mod:`app.db.lyrics_reset_store`,
:mod:`app.db.track_audio_store`, :mod:`app.db.events_store`,
:mod:`app.db.artists_store`, :mod:`app.db.caches_store`,
:mod:`app.db.deletion_store`,
:mod:`app.db.extension_jobs_store`, :mod:`app.db.replacement_store`,
:mod:`app.db.trim_store`, :mod:`app.db.user_settings_store` and others — and
callers use them as ``repository.<name>``. An extension with tables of its own keeps a facade
of the same kind that adds its stores. Callers pass in an ``AsyncSession``;
queries and mutations stay inside the stores.
"""

from __future__ import annotations

from app.db.artists_store import (  # noqa: F401 - re-exported API
    forget_unknown_artist,
    get_artist,
    get_artist_name,
    get_similar_tracks,
    list_artist_biographies,
    list_artist_releases,
    save_artist,
    save_artist_biography,
    save_artist_name,
    save_artist_releases,
    save_similar_tracks,
)
from app.db.caches_store import (  # noqa: F401 - re-exported API
    LYRICS_NOTHING,
    clear_cached_lyrics,
    clear_cached_translations,
    get_cached_lyrics,
    get_cached_translation,
    prune_cached_lyrics,
    save_cached_lyrics,
    save_cached_translation,
)
from app.db.deletion_store import (  # noqa: F401 - re-exported API
    forget_deleted_files,
    get_server_state,
    list_requests_by_ids,
    list_tracks_of_files,
    refresh_request_quality,
    set_server_state,
)
from app.db.devices_store import (  # noqa: F401 - re-exported API
    count_devices,
    delete_device,
    delete_devices_of,
    delete_idle_devices,
    device_of_token,
    list_devices,
    owner_of_device_code,
    replace_device_code,
    touch_device,
    trade_device_code,
)
from app.db.events_store import (  # noqa: F401 - re-exported API
    is_event_processed,
    mark_event_processed,
    prune_processed_events,
)
from app.db.extension_jobs_store import (  # noqa: F401 - re-exported API
    JOB_DONE,
    JOB_FAILED,
    JOB_RUNNING,
    create_extension_job,
    get_extension_job,
    list_extension_jobs,
    list_silent_extension_jobs,
    prune_extension_jobs,
    update_running_extension_job,
)
from app.db.glossary_store import (  # noqa: F401 - re-exported API
    GlossaryArtist,
    TranslatedFile,
    delete_glossary_term,
    list_artist_spellings,
    list_found_lyrics,
    list_glossary_artists,
    list_glossary_terms,
    list_translated_files,
)
from app.db.held_store import (  # noqa: F401 - re-exported API
    forget_held_notification,
    forget_held_notifications,
    hold_notification,
    list_held_notifications,
    list_people_with_held_notifications,
)
from app.db.inbox_store import (  # noqa: F401 - re-exported API
    SeenFile,
    forget_seen_files,
    list_album_files,
    list_seen_files,
    list_seen_paths,
    list_waiting_members,
    remember_seen_files,
)
from app.db.llm_calls_store import (  # noqa: F401 - re-exported API
    add_llm_call,
    llm_cost_of,
    prune_llm_calls,
    sum_llm_calls,
    sum_llm_calls_of_tracks,
)
from app.db.lyrics_edits_store import (  # noqa: F401 - re-exported API
    forget_lyrics_edits,
    list_tracks_with_lyrics_file,
    lyrics_edited_at,
    mark_lyrics_edited,
    move_lyrics_file,
)
from app.db.lyrics_reset_store import (  # noqa: F401 - re-exported API
    LyricsReset,
    can_retry_track,
    commit_lyrics_reset,
    remove_lyrics_files,
    reset_track_for_retry,
    reset_tracks_for_retranslate,
)
from app.db.people_store import (  # noqa: F401 - re-exported API
    create_invitation,
    list_open_invitations,
    list_server_users,
    revoke_invitation,
    save_server_user,
    use_invitation,
)
from app.db.replacement_store import (  # noqa: F401 - re-exported API
    forget_replaced_file,
    list_replaced_files,
    point_rows_at,
)
from app.db.requests_store import (  # noqa: F401 - re-exported API
    create_request,
    delete_requests,
    find_requests_with_resolved_metadata,
    get_request,
    get_request_with_tracks,
    list_child_requests,
    list_queue_requests,
    list_requests_by_statuses,
    list_requests_by_user_statuses,
    list_unfinished_requests_with_tracks,
    update_request_gapless,
    update_request_playlist_meta,
    update_request_quality,
    update_request_resolution,
    update_request_status,
    update_request_telegram_message,
)
from app.db.track_audio_store import (  # noqa: F401 - re-exported API
    list_request_ids_missing_audio,
    reset_tracks_audio_analysis,
    set_track_loudness_range,
    update_track_album_gain,
    update_track_audio,
)
from app.db.tracks_store import (  # noqa: F401 - re-exported API
    count_tracks_with_files,
    count_tracks_with_status,
    get_track_by_number,
    list_track_file_paths,
    set_tracks_wanted,
    track_file_paths_in_use,
    update_track_lyrics_result,
    update_track_lyrics_source,
    update_track_source_language,
    upsert_tracks_from_webhook,
)
from app.db.trim_store import (  # noqa: F401 - re-exported API
    list_silent_tracks,
    list_unmeasured_silence,
    mark_silence,
    record_trim,
    store_silence,
    trim_of,
)
from app.db.usage_store import (  # noqa: F401 - re-exported API
    add_llm_usage,
    count_requests_of,
    list_llm_usage,
)
from app.db.user_settings_store import (  # noqa: F401 - re-exported API
    get_user_settings,
    set_telegram_language,
    update_user_settings,
)
from app.db.weekly_albums_store import (  # noqa: F401 - re-exported API
    get_weekly_album,
    list_weekly_albums,
    mark_weekly_album_announced,
    set_weekly_album,
)
