"""ZBY Parser errors with stable source-file, line, and column data."""
from dataclasses import dataclass
from .diagnostics import RelatedLocation
from .tokens import Span


@dataclass(eq=False)
class ZbySyntaxError(Exception):
    category = "SyntaxError"
    filename: str
    line: int
    column: int
    reason: str
    span: Span | None = None
    help: str | None = None
    related: tuple[RelatedLocation, ...] = ()

    def __str__(self) -> str:
        return f"{self.filename}:{self.line}:{self.column}: SyntaxError: {self.reason}"


@dataclass(eq=False)
class ZbyParseResourceError(Exception):
    filename: str
    line: int
    column: int
    reason: str
    span: Span | None = None
    category = "ResourceError"

    def __str__(self) -> str:
        return f"{self.filename}:{self.line}:{self.column}: {self.category}: {self.reason}"
