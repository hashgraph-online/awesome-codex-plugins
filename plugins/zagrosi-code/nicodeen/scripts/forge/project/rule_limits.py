"""The levels a rule may have, the stages that check it, and how many rules and how much lesson text one call gives."""

from __future__ import annotations

# Each file stays small enough to read and edit whole: retire, merge or move entries before adding to a full one.
LESSON_ENTRIES = 30
LESSON_BYTES = 12_000
# DEC-002: the most `lessons select` loads at once, what one full file holds.
LESSON_BUDGET = LESSON_BYTES

LEVELS = ("MUST", "MUST NOT", "SHOULD", "SHOULD NOT")

STAGES = ("plan", "finish")
DEFAULT_LIMIT, MAX_LIMIT = 8, 50
