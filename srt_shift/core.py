"""Parse, shift, and re-emit SRT/VTT subtitles.

The common creator problem this solves: captions exported from an editor
are consistently early or late by a fixed amount, or drift because the
video was re-timed.  Shifting every cue by hand is miserable; shifting
them with a regex breaks on hour rollovers and negative results.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# Hours are optional: WebVTT allows MM:SS.mmm timestamps, and short
# clips are commonly exported that way.
_TS = re.compile(
    r"(?:(?P<h>\d{1,2}):)?(?P<m>\d{2,}):(?P<s>\d{2})[,.](?P<ms>\d{3})"
)
_CUE = re.compile(
    r"(?P<start>(?:\d{1,2}:)?\d{2,}:\d{2}[,.]\d{3})\s*-->\s*"
    r"(?P<end>(?:\d{1,2}:)?\d{2,}:\d{2}[,.]\d{3})(?P<settings>[^\n]*)"
)


@dataclass
class Cue:
    start_ms: int
    end_ms: int
    text: str
    settings: str = ""


def parse_timestamp(value: str) -> int:
    m = _TS.fullmatch(value.strip())
    if not m:
        raise ValueError(f"invalid timestamp: {value!r}")
    minutes, seconds = int(m["m"]), int(m["s"])
    # Seconds are always 00-59. Minutes are 00-59 when hours are given;
    # without hours (WebVTT MM:SS.mmm) they may run past 59.
    if seconds >= 60 or (m["h"] is not None and minutes >= 60):
        raise ValueError(f"invalid timestamp: {value!r}")
    return (
        int(m["h"] or 0) * 3_600_000
        + minutes * 60_000
        + seconds * 1_000
        + int(m["ms"])
    )


def format_timestamp(ms: int, separator: str = ",") -> str:
    if ms < 0:
        raise ValueError("timestamp cannot be negative")
    hours, rem = divmod(ms, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    seconds, millis = divmod(rem, 1_000)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}{separator}{millis:03d}"


def parse_subtitles(content: str) -> list[Cue]:
    """Parse SRT or WebVTT content into cues, ignoring cue numbers/headers."""
    cues: list[Cue] = []
    # Strip a UTF-8 BOM so library callers get the same behaviour as the
    # CLI (which reads with utf-8-sig).
    content = content.lstrip("\ufeff")
    blocks = re.split(r"\n\s*\n", content.replace("\r\n", "\n").strip())
    for block in blocks:
        lines = [line for line in block.split("\n")]
        for i, line in enumerate(lines):
            m = _CUE.match(line.strip())
            if m:
                text = "\n".join(lines[i + 1 :]).strip()
                cues.append(
                    Cue(
                        start_ms=parse_timestamp(m["start"]),
                        end_ms=parse_timestamp(m["end"]),
                        text=text,
                        settings=m["settings"].strip(),
                    )
                )
                break
    return cues


def shift_cues(
    cues: list[Cue], offset_ms: int, *, drop_negative: bool = True
) -> list[Cue]:
    """Shift every cue by ``offset_ms`` (may be negative).

    Cues that would end at or before 0 are dropped when ``drop_negative``
    is true; cues that start before 0 but end after it are clamped to 0,
    matching what video players do with partially-visible first cues.
    """
    shifted: list[Cue] = []
    for cue in cues:
        start = cue.start_ms + offset_ms
        end = cue.end_ms + offset_ms
        if end <= 0:
            if drop_negative:
                continue
            raise ValueError("cue would end before 00:00:00,000")
        shifted.append(
            Cue(max(start, 0), end, cue.text, cue.settings)
        )
    return shifted


def scale_cues(cues: list[Cue], factor: float) -> list[Cue]:
    """Scale all timestamps by ``factor`` (drift correction)."""
    if factor <= 0:
        raise ValueError("factor must be positive")
    return [
        Cue(round(c.start_ms * factor), round(c.end_ms * factor), c.text, c.settings)
        for c in cues
    ]


def render_srt(cues: list[Cue]) -> str:
    parts = []
    for i, cue in enumerate(cues, 1):
        parts.append(
            f"{i}\n{format_timestamp(cue.start_ms)} --> "
            f"{format_timestamp(cue.end_ms)}\n{cue.text}\n"
        )
    return "\n".join(parts)


def render_vtt(cues: list[Cue]) -> str:
    parts = ["WEBVTT\n"]
    for cue in cues:
        settings = f" {cue.settings}" if cue.settings else ""
        parts.append(
            f"{format_timestamp(cue.start_ms, '.')} --> "
            f"{format_timestamp(cue.end_ms, '.')}{settings}\n{cue.text}\n"
        )
    return "\n".join(parts)
