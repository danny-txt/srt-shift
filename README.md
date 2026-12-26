# srt-shift

Shift or re-time SRT/WebVTT subtitles by a fixed offset.

Captions exported from an editor are often consistently early or late,
or drift after a re-edit. `srt-shift` moves every cue by the same
amount (or scales all timestamps for drift) and handles hour rollovers,
negative results, and SRT <-> WebVTT conversion.

## Install

```bash
pip install .
```

## Usage

```bash
# Captions are 1.5 seconds early: move them later
srt-shift movie.srt --offset 1500 -o movie.fixed.srt

# Captions are 800 ms late: move them earlier
srt-shift movie.srt --offset -800 -o movie.fixed.srt

# Drift correction: stretch all timestamps by 0.1%
srt-shift movie.srt --scale 1.001 -o movie.fixed.srt

# Convert to WebVTT while shifting
srt-shift movie.srt --offset 500 --format vtt -o movie.vtt
```

Cues that would end before `00:00:00,000` are dropped; a cue that
starts before zero but ends after it is clamped to zero. WebVTT
timestamps without hours (`MM:SS.mmm`) are accepted on input.

## Library use

```python
from srt_shift.core import parse_subtitles, shift_cues, render_srt

cues = shift_cues(parse_subtitles(open("movie.srt").read()), 1500)
print(render_srt(cues))
```

## Tests

```bash
python -m unittest discover -s tests -v
```

MIT licensed.
