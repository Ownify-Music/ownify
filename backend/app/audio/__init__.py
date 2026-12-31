"""Audio polish domain: loudness measurement, ReplayGain 2.0
tag writing, and gapless playback verification.

The cardinal rule of this domain: audio streams are NEVER re-encoded or
sample-modified — all outputs are metadata (tags inside files, columns in
the database).
"""
