"""ZBY source-level diagnostics for the command line.

Only formats errors already produced by the Lexer, Parser and interpreter.
It does not introduce additional static checks or change the execution order.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import json
import unicodedata

from .tokens import Span


@dataclass(frozen=True, slots=True)
class RelatedLocation:
    message: str
    span: Span


@dataclass(frozen=True, slots=True)
class CallFrame:
    function: str
    span: Span

    def label(self) -> str:
        return f"{self.function}() @ {self.span.start.line}:{self.span.start.column}"


@dataclass(frozen=True, slots=True)
class Diagnostic:
    kind: str
    message: str
    file: str | None = None
    span: Span | None = None
    expected_type: str | None = None
    actual_type: str | None = None
    help: str | None = None
    related: tuple[RelatedLocation, ...] = ()
    call_stack: tuple[CallFrame, ...] = ()
    # Compatibility for Python callers that constructed V0.2 exceptions.
    legacy_range: tuple[int, int, int | None, int | None] | None = None
    legacy_calls: tuple[str, ...] = ()

    @classmethod
    def from_error(cls, error: Exception) -> Diagnostic:
        message = getattr(error, "detail", getattr(error, "reason", None))
        span = getattr(error, "span", None)
        legacy_range = None
        if span is None and hasattr(error, "line") and hasattr(error, "column"):
            legacy_range = (error.line, error.column, getattr(error, "end_line", None),
                            getattr(error, "end_column", None))
        return cls(
            getattr(error, "category", "Error"),
            message if message is not None else str(error),
            getattr(error, "filename", None), span,
            getattr(error, "expected_type", None), getattr(error, "actual_type", None),
            getattr(error, "help", None), getattr(error, "related", ()),
            getattr(error, "frames", ()), legacy_range, getattr(error, "calls", ()),
        )


def escape_control_characters(text: str) -> str:
    """Keep control characters from entering terminal diagnostics as raw text."""
    return "".join(
        f"\\u{ord(char):04X}" if unicodedata.category(char) in {"Cc", "Cs"} else char
        for char in text
    )


def _display_parts(text: str) -> tuple[str, list[int]]:
    """Return display text plus visual offsets for each Unicode code point.

    Reported line/column numbers remain *code-point* based. The caret layout
    accounts for wide East Asian characters, combining marks, and tabs.
    """
    pieces: list[str] = []
    offsets = [0]
    visual_col = 0
    for char in text:
        if char == "\t":
            width = 4 - visual_col % 4
            pieces.append(" " * width)
        elif unicodedata.category(char).startswith("C"):
            replacement = f"\\u{ord(char):04X}" if ord(char) <= 0xFFFF else f"\\U{ord(char):08X}"
            pieces.append(replacement)
            width = len(replacement)
        else:
            pieces.append(char)
            if unicodedata.combining(char):
                width = 0
            else:
                width = 2 if unicodedata.east_asian_width(char) in ("W", "F") else 1
        visual_col += width
        offsets.append(visual_col)
    return "".join(pieces), offsets


def render_diagnostic(error: Diagnostic | Exception,
                      source: str | None,
                      *, max_stack_frames: int = 12) -> str:
    """Format source excerpt/caret, structured type hints and bounded ZBY stack.

    File locations refer to 1-based Unicode-code-point positions, not byte
    offsets or terminal visual cells. A missing/invalid source simply omits
    the excerpt without masking the original diagnostic.
    """
    if max_stack_frames < 1:
        raise ValueError("max_stack_frames must be >= 1")
    diagnostic = error if isinstance(error, Diagnostic) else Diagnostic.from_error(error)
    if diagnostic.span is not None:
        start, end = diagnostic.span.start, diagnostic.span.end
        coordinates = (start.line, start.column, end.line, end.column)
    else:
        coordinates = diagnostic.legacy_range
    prefix = f"{diagnostic.file}:" if diagnostic.file is not None else ""
    if coordinates is not None:
        prefix += f"{coordinates[0]}:{coordinates[1]}:"
    lines = [escape_control_characters(f"{prefix}{' ' if prefix else ''}{diagnostic.kind}: {diagnostic.message}")]
    if source is not None and coordinates is not None:
        line, column, end_line, end_column = coordinates
        # split('\n') is intentional: Unicode U+2028 is not a ZBY source newline.
        source_lines = source.removeprefix("\ufeff").split("\n")
        if 1 <= line <= len(source_lines) and column >= 1:
            lines.extend(_excerpt(source_lines, line, column, end_line, end_column))
    expected, actual = diagnostic.expected_type, diagnostic.actual_type
    if expected is not None and actual is not None:
        lines.extend(escape_control_characters(f"{label}：{value}") for label, value in (
            ("期望类型", expected), ("实际类型", actual),
        ))
    if diagnostic.help:
        lines.append(escape_control_characters(f"提示：{diagnostic.help}"))
    for item in diagnostic.related:
        start = item.span.start
        lines.append(escape_control_characters(f"关联位置 {start.line}:{start.column}：{item.message}"))
    calls = tuple(frame.label() for frame in diagnostic.call_stack) or diagnostic.legacy_calls
    if calls:
        count = len(calls)
        if count > max_stack_frames:
            first_count = min(2, max_stack_frames // 2)
            last_count = max_stack_frames - first_count
            entries = list(calls[:first_count]) + [f"... 省略 {count - max_stack_frames} 层调用 ..."] + list(calls[-last_count:])
        else:
            entries = list(calls)
        lines.append("ZBY 调用路径（外层 → 内层）：")
        lines.extend(f"  {escape_control_characters(entry)}" for entry in entries)
    return "\n".join(lines)


def _excerpt(source_lines: list[str], line: int, column: int,
             end_line: int | None, end_column: int | None) -> list[str]:
    end_line = end_line or line
    last = min(end_line, len(source_lines))
    if last > line and end_column == 1:
        last -= 1  # The exclusive end does not highlight the next line.
    visible = range(line, last + 1) if last - line <= 2 else (line, None, last)
    lines = []
    for number in visible:
        if number is None:
            lines.append("  ...")
            continue
        original = source_lines[number - 1].removesuffix("\r")
        display, offsets = _display_parts(original)
        start = min(column - 1, len(original)) if number == line else 0
        if number < end_line:
            end = len(original)
        else:
            end = min(end_column - 1, len(original)) if end_column is not None else start
        width = max(1, offsets[max(start, end)] - offsets[start])
        label = str(number)
        lines.extend([
            f"  {label} | {display}",
            f"  {' ' * len(label)} | {' ' * offsets[start]}{'^' * min(width, 60)}",
        ])
    return lines


def render_json(diagnostic: Diagnostic) -> str:
    def location(span: Span | None) -> dict:
        return {
            "file": diagnostic.file,
            "start": asdict(span.start) if span is not None else None,
            "end": asdict(span.end) if span is not None else None,
        }

    payload = {
        "schema_version": 1,
        "kind": diagnostic.kind,
        "message": diagnostic.message,
        "source": location(diagnostic.span),
        "expected_type": diagnostic.expected_type,
        "actual_type": diagnostic.actual_type,
        "help": diagnostic.help,
        "related": [{"message": item.message, "source": location(item.span)} for item in diagnostic.related],
        "call_stack": [{"function": frame.function, "source": location(frame.span)} for frame in diagnostic.call_stack],
    }
    # json.dumps escapes C0. Escape raw DEL/C1 as JSON Unicode escapes as well.
    return escape_control_characters(json.dumps(payload, ensure_ascii=False, separators=(",", ":")))


def source_for_diagnostic(path: object) -> str | None:
    """Recover original newlines for the source excerpt without altering errors."""
    try:
        from pathlib import Path
        return Path(path).read_bytes().decode("utf-8", errors="strict")
    except (OSError, UnicodeError):
        return None
