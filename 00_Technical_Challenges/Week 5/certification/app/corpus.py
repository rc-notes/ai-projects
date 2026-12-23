"""Load the gym's member guide and cut it into section-aware chunks.

The guide is structured: the long text file is organised in chapters
("Chapter 7: The Science of Sleep"), and each short Markdown file in sections
("## Hydration"). A chunk never crosses a section boundary, and each chunk
starts with its section title, so a chunk read on its own still says what it
is about. Long sections are packed paragraph by paragraph up to MAX_CHARS.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

MAX_CHARS = 900
_CHAPTER = re.compile(r"^(Chapter \d+: .+|PART \d+: .+)$")


@dataclass(frozen=True)
class Chunk:
    id: str       # e.g. "member_wellness_guide#12"
    source: str   # the file stem, e.g. "member_wellness_guide"
    section: str  # the section title the chunk sits under
    text: str     # the section title, then the chunk's paragraphs


def _sections_txt(text: str) -> list[tuple[str, str]]:
    """Split the long guide at its chapter lines."""
    sections, title, body = [], "The Personal Wellness Guide", []
    for line in text.splitlines():
        if _CHAPTER.match(line.strip()):
            if "\n".join(body).strip():
                sections.append((title, "\n".join(body).strip()))
            title, body = line.strip(), []
        else:
            body.append(line)
    if "\n".join(body).strip():
        sections.append((title, "\n".join(body).strip()))
    return sections


def _sections_md(text: str) -> list[tuple[str, str]]:
    """Split a Markdown file at its ## headings, keeping the # title as a prefix."""
    doc_title = next((l[2:].strip() for l in text.splitlines() if l.startswith("# ")), "")
    sections, title, body = [], doc_title, []
    for line in text.splitlines():
        if line.startswith("# "):
            continue
        if line.startswith("## "):
            if "\n".join(body).strip():
                sections.append((title, "\n".join(body).strip()))
            title, body = f"{doc_title} - {line[3:].strip()}", []
        else:
            body.append(line)
    if "\n".join(body).strip():
        sections.append((title, "\n".join(body).strip()))
    return sections


def _pack(paragraphs: list[str]) -> list[str]:
    """Greedily pack paragraphs into pieces of at most MAX_CHARS (a longer paragraph stands alone)."""
    pieces, buf = [], ""
    for p in paragraphs:
        if buf and len(buf) + 2 + len(p) > MAX_CHARS:
            pieces.append(buf)
            buf = p
        else:
            buf = f"{buf}\n\n{p}" if buf else p
    if buf:
        pieces.append(buf)
    return pieces


def load_chunks(guide_dir: Path) -> list[Chunk]:
    """Every chunk of every .txt and .md file in ``guide_dir``, in a stable order."""
    files = sorted(p for p in guide_dir.iterdir() if p.suffix in (".txt", ".md"))
    if not files:
        raise FileNotFoundError(f"no .txt or .md files in {guide_dir}")
    chunks: list[Chunk] = []
    for path in files:
        text = path.read_text(encoding="utf-8")
        sections = _sections_md(text) if path.suffix == ".md" else _sections_txt(text)
        n = 0
        for title, body in sections:
            paragraphs = [p.strip() for p in body.split("\n\n") if p.strip()]
            for piece in _pack(paragraphs):
                chunks.append(Chunk(f"{path.stem}#{n}", path.stem, title, f"{title}\n\n{piece}"))
                n += 1
    return chunks
