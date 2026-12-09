"""What kind of file a path names: program code or text (shared by every layer).

The walker reads these suffixes as plain text (sources/), and the claims step
uses them to tell a side that is code from a side that is a paper (D166).
"""

from __future__ import annotations

# Plain text, every one of them: no loader, and split_recursive already breaks
# on the blank lines between functions. Measured on real Go, JS and Python.
CODE_SUFFIXES = frozenset(
    {
        # JavaScript and TypeScript
        ".js",
        ".mjs",
        ".cjs",
        ".jsx",
        ".ts",
        ".tsx",
        # JVM
        ".java",
        ".kt",
        ".kts",
        ".scala",
        ".groovy",
        ".clj",
        # C family
        ".c",
        ".h",
        ".cc",
        ".cpp",
        ".cxx",
        ".hpp",
        ".hh",
        # .NET
        ".cs",
        ".fs",
        # systems
        ".go",
        ".rs",
        ".swift",
        ".zig",
        # scripting
        ".py",
        ".rb",
        ".php",
        ".lua",
        ".pl",
        ".pm",
        ".dart",
        ".ex",
        ".exs",
        ".erl",
        ".hs",
        # data science -- .m is MATLAB or Objective-C, both plain text
        ".r",
        ".jl",
        ".m",
        ".sas",
        # shell and query
        ".sh",
        ".bash",
        ".zsh",
        ".ps1",
        ".sql",
        # web
        ".html",
        ".htm",
        ".css",
        ".scss",
        ".sass",
        ".less",
        ".vue",
        ".svelte",
        # config: this is where a paper's hyperparameters actually live
        ".yaml",
        ".yml",
        ".toml",
        ".ini",
        ".cfg",
    }
)


# A notebook is code in cells: the walker reads it as a document (it has its
# own loader), but a side of notebooks is compared as code, never as a paper.
PROGRAM_SUFFIXES = CODE_SUFFIXES | {".ipynb"}


def is_program(path: str) -> bool:
    """True for a file of program code (or settings), False for text."""
    return path.lower().endswith(tuple(PROGRAM_SUFFIXES))
