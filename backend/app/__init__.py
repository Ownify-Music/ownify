"""The backend of Ownify."""

from app.core.untrusted_files import limit_tag_compression

# before anything reads a file of the library
limit_tag_compression()
