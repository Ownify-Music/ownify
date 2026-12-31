"""Remote extensions: modules that are containers and describe themselves.

A container answers ``GET /manifest`` with its texts, settings, actions and
wanted events (:mod:`app.remote.protocol`); the core draws the buttons and
settings, starts the actions and keeps their state. A container that is
down, slow or wrong never delays the core.
"""
