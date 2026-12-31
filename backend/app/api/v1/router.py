"""Aggregate v1 router for all versioned endpoints."""

from fastapi import APIRouter

from app.api.v1 import (
    artists,
    audio,
    caches,
    checks,
    deletion,
    devices,
    events,
    everyones_queue,
    extension,
    files,
    glossary,
    inbox,
    library,
    people,
    remote_extensions,
    reports,
    request_lyrics,
    request_retry,
    requests,
    server_settings,
    settings,
    shared,
    singalong,
    storage,
    tma,
    tma_answers,
    tracks,
    trim,
    usage,
)

router = APIRouter(prefix="/api/v1")
router.include_router(requests.router)
router.include_router(request_lyrics.router)
# /requests/{id}/retry (internal token) and /tma/requests/{id}/retry (initData).
router.include_router(request_retry.router)
router.include_router(audio.router)
# /artists (internal token) and /tma/artists/{id}/about (initData).
router.include_router(artists.router)
router.include_router(caches.router)
router.include_router(checks.internal)
router.include_router(checks.tma)
# /requests/{id}/files (internal token) and /tma/library/delete (initData).
router.include_router(deletion.router)
# /library/scan (internal token) and /tma/library/scan (initData).
router.include_router(library.router)
# /library/import (internal token) and /tma/library/import (administrators).
router.include_router(inbox.router)
# /tma/files/ticket (administrators); /files/… is asked by the gateway only.
router.include_router(files.router)
router.include_router(glossary.router)
# /queue (internal token) and /tma/queue/everyone (initData).
router.include_router(everyones_queue.router)
# access, invitations and people: internal token, and initData below /tma
router.include_router(people.internal)
router.include_router(people.tma)
# /devices (internal token) and /tma/devices, /tma/sign-in, /tma/sign-out
router.include_router(devices.internal)
router.include_router(devices.tma)
router.include_router(events.router)
router.include_router(shared.router)
router.include_router(storage.router)
# /settings (internal token) and /tma/settings (initData).
router.include_router(settings.router)
router.include_router(server_settings.internal)
router.include_router(server_settings.tma)
# /remote-extensions (internal token) and /tma/… (initData).
router.include_router(remote_extensions.router)
# Called by the modules' containers with their own token.
router.include_router(extension.router)
# TMA routes authenticate via initData (NOT X-Internal-Token) — see tma.py.
router.include_router(tma.router)
router.include_router(tma_answers.router)
router.include_router(tracks.router)
# /tma/tracks/{id}/trim, /tma/silence (initData), /requests/{id}/silence (token).
router.include_router(trim.router)
router.include_router(singalong.router)
# /usage (internal token) and /tma/usage (initData).
router.include_router(usage.router)
router.include_router(reports.router)
