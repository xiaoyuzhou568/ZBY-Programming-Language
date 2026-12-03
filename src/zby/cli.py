"""Shared text output setup and failure handling for the command-line tools."""
import argparse
import os
import sys
from typing import TextIO

from .diagnostics import Diagnostic, render_diagnostic, render_json


def configure_output() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", newline="\n")
            except (OSError, ValueError):
                pass


def discard_stdout() -> None:
    # Redirect pending buffered bytes so Python cannot retry the failed write
    # at shutdown and replace the CLI exit status with 120.
    with open(os.devnull, "wb") as sink:
        os.dup2(sink.fileno(), sys.stdout.fileno())


def stdout_error(source: object, diagnostic_format: str = "text") -> int:
    discard_stdout()
    diagnostic = Diagnostic("InputError", "无法写入标准输出", str(source))
    rendered = render_json(diagnostic) if diagnostic_format == "json" else render_diagnostic(diagnostic, None)
    print(rendered, file=sys.stderr)
    return 1


class CliArgumentParser(argparse.ArgumentParser):
    diagnostic_format = "text"

    def print_help(self, file: TextIO | None = None) -> None:
        if file is not None:
            super().print_help(file)
            return
        try:
            super().print_help()
            sys.stdout.flush()
        except OSError:
            self.exit(stdout_error(self.prog, self.diagnostic_format))
