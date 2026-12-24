"""Command line interface for srt-shift."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .core import parse_subtitles, render_srt, render_vtt, scale_cues, shift_cues


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="srt-shift",
        description="Shift or re-time SRT/WebVTT subtitles by a fixed offset.",
    )
    parser.add_argument("input", help="input .srt or .vtt file")
    parser.add_argument(
        "--offset",
        type=int,
        default=0,
        help="milliseconds to shift cues by (negative = earlier), e.g. 1500 or -800",
    )
    parser.add_argument(
        "--scale",
        type=float,
        default=None,
        help="scale timestamps by this factor instead (drift correction), e.g. 1.001",
    )
    parser.add_argument(
        "--format",
        choices=["srt", "vtt"],
        default=None,
        help="output format (default: same as input extension)",
    )
    parser.add_argument("-o", "--output", help="output file (default: stdout)")
    args = parser.parse_args(argv)

    path = Path(args.input)
    cues = parse_subtitles(path.read_text(encoding="utf-8-sig"))
    if not cues:
        print(f"no subtitle cues found in {path}", file=sys.stderr)
        return 1
    if args.scale is not None:
        cues = scale_cues(cues, args.scale)
    if args.offset:
        cues = shift_cues(cues, args.offset)

    fmt = args.format or ("vtt" if path.suffix.lower() == ".vtt" else "srt")
    rendered = render_vtt(cues) if fmt == "vtt" else render_srt(cues)
    if args.output:
        Path(args.output).write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
