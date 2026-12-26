import unittest

from srt_shift.core import (
    format_timestamp,
    parse_subtitles,
    parse_timestamp,
    render_srt,
    render_vtt,
    scale_cues,
    shift_cues,
)

SAMPLE = """1
00:00:01,000 --> 00:00:03,500
Hello world

2
00:59:59,500 --> 01:00:02,000
Hour rollover
"""


class TimestampTest(unittest.TestCase):
    def test_round_trip(self):
        self.assertEqual(parse_timestamp("01:02:03,456"), 3_723_456)
        self.assertEqual(format_timestamp(3_723_456), "01:02:03,456")
        self.assertEqual(format_timestamp(3_723_456, "."), "01:02:03.456")

    def test_invalid(self):
        with self.assertRaises(ValueError):
            parse_timestamp("not a time")
        with self.assertRaises(ValueError):
            parse_timestamp("00:00:60,000")
        with self.assertRaises(ValueError):
            parse_timestamp("00:60:00,000")

    def test_no_hours_webvtt_timestamp(self):
        # WebVTT allows MM:SS.mmm; minutes may run past 59 without hours.
        self.assertEqual(parse_timestamp("01:03.500"), 63_500)
        self.assertEqual(parse_timestamp("90:00.000"), 5_400_000)
        cues = parse_subtitles(
            "WEBVTT\n\n00:01.000 --> 00:03.500 align:center\nHi\n"
        )
        self.assertEqual(len(cues), 1)
        self.assertEqual((cues[0].start_ms, cues[0].end_ms), (1000, 3500))
        self.assertEqual(cues[0].settings, "align:center")

    def test_bom_is_ignored(self):
        cues = parse_subtitles("\ufeff" + SAMPLE)
        self.assertEqual(len(cues), 2)


class ShiftTest(unittest.TestCase):
    def test_shift_forward_across_hour(self):
        cues = shift_cues(parse_subtitles(SAMPLE), 1500)
        self.assertEqual(cues[0].start_ms, 2500)
        self.assertEqual(format_timestamp(cues[1].start_ms), "01:00:01,000")

    def test_shift_backwards_clamps_and_drops(self):
        cues = shift_cues(parse_subtitles(SAMPLE), -2000)
        # First cue starts before 0 but ends after it: clamped, kept.
        self.assertEqual(cues[0].start_ms, 0)
        self.assertEqual(cues[0].end_ms, 1500)
        cues = shift_cues(parse_subtitles(SAMPLE), -4000)
        # First cue now ends before 0: dropped.
        self.assertEqual(len(cues), 1)

    def test_scale(self):
        cues = scale_cues(parse_subtitles(SAMPLE), 2.0)
        self.assertEqual(cues[0].end_ms, 7000)
        with self.assertRaises(ValueError):
            scale_cues(cues, 0)

    def test_render_vtt(self):
        out = render_vtt(parse_subtitles(SAMPLE))
        self.assertTrue(out.startswith("WEBVTT"))
        self.assertIn("00:00:01.000 --> 00:00:03.500", out)

    def test_render_srt_renumbers(self):
        cues = shift_cues(parse_subtitles(SAMPLE), -4000)
        self.assertTrue(render_srt(cues).startswith("1\n00:59:55,500"))


if __name__ == "__main__":
    unittest.main()
