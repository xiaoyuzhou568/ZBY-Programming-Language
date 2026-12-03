"""ZBY lexer errors: no host-language traceback exposed by the CLI."""
from __future__ import annotations

from dataclasses import dataclass
from .diagnostics import RelatedLocation
from .tokens import Span


@dataclass(eq=False)
class LexError(Exception):
    category = "LexError"
    filename: str
    line: int
    column: int
    reason: str
    span: Span | None = None
    help: str | None = None
    related: tuple[RelatedLocation, ...] = ()

    def __str__(self) -> str:
        return f"{self.filename}:{self.line}:{self.column}: LexError: {self.reason}"
