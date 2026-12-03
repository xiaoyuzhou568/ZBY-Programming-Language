"""Shared text output setup and failure handling for the command-line tools."""
import argparse
import os
import sys
from typing import TextIO

from .diagnostics import escape_control_characters


def configure_output() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", newline="\n")
            except (OSError, ValueError):
                pass


def stdout_error(source: object) -> int:
    # Redirect pending buffered bytes so Python cannot retry the failed write
    # at shutdown and replace the CLI exit status with 120.
    with open(os.devnull, "wb") as sink:
        os.dup2(sink.fileno(), sys.stdout.fileno())
    print(f"{escape_control_characters(str(source))}: InputError: 无法写入标准输出",
          file=sys.stderr)
    return 1


class CliArgumentParser(argparse.ArgumentParser):
    def print_help(self, file: TextIO | None = None) -> None:
        if file is not None:
            super().print_help(file)
            return
        try:
            super().print_help()
            sys.stdout.flush()
        except OSError:
            self.exit(stdout_error(self.prog))
