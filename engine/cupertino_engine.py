"""
Backward-compatibility facade re-exporting `skills.book_builder`.

Allows existing case book scripts importing `from cupertino_engine import ...`
to keep working seamlessly alongside the skills-first architecture.
"""
from skills.book_builder import *  # noqa: F401, F403
from skills.book_builder import __all__  # noqa: F401
