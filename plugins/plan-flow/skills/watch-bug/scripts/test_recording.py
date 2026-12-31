import json, os, pathlib, subprocess, sys, tempfile, unittest

SCRIPT = pathlib.Path(__file__).with_name("recording.py")


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)


def flip(path, size="180x320", seconds=4, sound=None):
    """Black for the first half, white for the second."""
    half = seconds / 2
    args = ["-f", "lavfi", "-i", f"color=black:s={size}:r=30:d={half}",
            "-f", "lavfi", "-i", f"color=white:s={size}:r=30:d={half}"]
    graph, maps = "[0][1]concat=n=2:v=1[v]", ["-map", "[v]"]
    if sound:
        args += ["-f", "lavfi", "-i", f"sine=frequency=440:duration={seconds}"]
        graph += f";[2]volume='between(t,{sound[0]},{sound[1]})':eval=frame[a]"
        maps += ["-map", "[a]"]
    ffmpeg(*args, "-filter_complex", graph, *maps, "-pix_fmt", "yuv420p", str(path))


class Recording(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = pathlib.Path(self.tmp.name)
        self.video = self.dir / "bug.mp4"
        self.out = self.dir / "out"

    def tearDown(self):
        self.tmp.cleanup()

    def call(self, command, *args, video=None, env=None):
        return subprocess.run([sys.executable, str(SCRIPT), command, str(video or self.video), str(self.out), *args],
                              capture_output=True, text=True, env=env)

    def ok(self, *args, **kwargs):
        r = self.call(*args, **kwargs)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def brightness(self, sheet, index, columns, tile=(180, 320), gap=8):
        x = (index % columns) * (tile[0] + gap) + tile[0] // 2
        y = (index // columns) * (tile[1] + gap) + tile[1] // 2
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", sheet, "-vf", f"format=gray,crop=1:1:{x}:{y}",
                              "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
        return raw[0]

    def test_overview_lists_every_second_and_the_change(self):
        flip(self.video)
        r = self.ok("overview")
        self.assertEqual((r["video"]["width"], r["video"]["height"], r["columns"]), (180, 320, 7))
        self.assertEqual([t for s in r["sheets"] for t in s["times"]], [0, 1, 2, 3, 4])
        self.assertEqual(len(r["changes"]), 1)
        self.assertAlmostEqual(r["changes"][0]["from"], 2.0, delta=0.05)
        self.assertFalse(r["reduced"])
        self.assertTrue(pathlib.Path(r["sheets"][0]["file"]).is_absolute())

    def test_labels_match_the_frame_shown(self):
        flip(self.video)
        r = self.ok("zoom", "--from", "1.5", "--to", "2.5", "--fps", "10")
        sheet = r["sheets"][0]
        for i, time in enumerate(sheet["times"]):
            shown = self.brightness(sheet["file"], i, r["columns"])
            self.assertEqual(shown > 128, time >= 2.0, f"tile {i} labelled {time}")

    def test_long_recording_stays_within_three_sheets(self):
        flip(self.video, size="320x180", seconds=60)
        r = self.ok("overview")
        self.assertEqual((len(r["sheets"]), r["columns"], r["reduced"]), (3, 3, True))
        self.assertGreater(r["sheets"][-1]["times"][-1], 57)

    def test_wide_zoom_is_thinned_and_says_so(self):
        flip(self.video, seconds=10)
        r = self.ok("zoom", "--from", "0", "--to", "10", "--fps", "30")
        self.assertTrue(r["reduced"])
        self.assertLessEqual(len(r["sheets"]), 2)
        self.assertGreater(r["sheets"][-1]["times"][-1], 9)

    def test_no_audio_track(self):
        flip(self.video)
        r = self.ok("overview")
        self.assertEqual((r["video"]["audio"], r["sound"], r["sound_seconds"]), (False, [], 0))

    def test_sound_is_located(self):
        flip(self.video, sound=(1, 2))
        r = self.ok("overview")
        self.assertEqual(len(r["sound"]), 1)
        self.assertAlmostEqual(r["sound"][0][0], 1, delta=0.1)
        self.assertAlmostEqual(r["sound"][0][1], 2, delta=0.1)

    def test_silent_track_has_no_sound(self):
        flip(self.video, sound=(9, 9.5))
        r = self.ok("overview")
        self.assertEqual((r["video"]["audio"], r["sound"]), (True, []))

    def test_name_with_narrow_space_typed_with_a_plain_one(self):
        flip(self.dir / "Recording at 2.11.32\u202fPM.mp4")
        r = self.ok("frame", "--at", "1", video=self.dir / "Recording at 2.11.32 PM.mp4")
        self.assertTrue(pathlib.Path(r["file"]).is_file())

    def test_shell_escaped_path(self):
        flip(self.dir / "my bug (1).mp4")
        self.ok("frame", "--at", "1", video=str(self.dir) + r"/my\ bug\ \(1\).mp4")

    def test_frame_at_the_very_end(self):
        flip(self.video)
        self.assertTrue(pathlib.Path(self.ok("frame", "--at", "4")["file"]).is_file())

    def test_rerun_leaves_no_stale_sheet(self):
        flip(self.video)
        self.ok("overview")
        stale = self.out / "overview-3.png"
        stale.write_bytes(b"old")
        r = self.ok("overview")
        self.assertEqual((len(r["sheets"]), stale.exists()), (1, False))

    def test_unusable_input_is_refused(self):
        flip(self.video)
        text = self.dir / "notes.mp4"
        text.write_text("not a video")
        for video, args, reason in ((self.dir / "gone.mp4", ("overview",), "no such file"),
                                    (text, ("overview",), "not a video"),
                                    (self.video, ("zoom", "--from", "3", "--to", "3"), "empty range"),
                                    (self.video, ("frame", "--at", "99"), "outside the recording")):
            with self.subTest(reason=reason):
                r = self.call(*args, video=video)
                self.assertEqual((r.returncode, r.stdout), (2, ""))
                self.assertIn(reason, r.stderr)

    def test_missing_ffmpeg_is_named(self):
        self.video.write_bytes(b"")
        r = self.call("overview", env={**os.environ, "PATH": str(self.dir)})
        self.assertEqual(r.returncode, 3)
        self.assertIn("brew install ffmpeg", r.stderr)

    def test_playlist_cannot_open_another_file(self):
        flip(self.dir / "private.ts")
        for name, text in (("bug.m3u8", "#EXTM3U\n#EXT-X-TARGETDURATION:4\n#EXTINF:4,\n%s\n#EXT-X-ENDLIST\n"),
                           ("bug.ffconcat", "ffconcat version 1.0\nfile private.ts\nduration 4\n")):
            with self.subTest(name=name):
                playlist = self.dir / name
                playlist.write_text(text % (self.dir / "private.ts") if "%s" in text else text)
                for args in (("overview",), ("frame", "--at", "1")):
                    r = self.call(*args, video=playlist)
                    self.assertEqual((r.returncode, r.stdout), (2, ""))
                    self.assertIn("not a video", r.stderr)

    def test_name_is_never_a_protocol_or_an_option(self):
        flip(self.video)
        for name in ("http:x.mp4", "concat:bug.mp4", "-report"):
            with self.subTest(name=name):
                (self.dir / name).write_bytes(self.video.read_bytes())
                before = set(self.dir.iterdir()) | {self.out}
                r = subprocess.run([sys.executable, str(SCRIPT), "frame", "--at", "1", "--", name, str(self.out)],
                                   capture_output=True, text=True, cwd=self.dir)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(set(self.dir.iterdir()) - before, set())

    def test_shell_syntax_in_a_name_is_plain_text(self):
        name = "a$(touch PWNED)`touch PWNED`;touch PWNED;'.mp4"
        flip(self.dir / name)
        r = subprocess.run([sys.executable, str(SCRIPT), "overview", name, str(self.out)],
                           capture_output=True, text=True, cwd=self.dir)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse((self.dir / "PWNED").exists())

    def test_metadata_cannot_forge_times_or_sound(self):
        flip(self.dir / "plain.mp4", sound=(9, 9.5))
        for forged in ("n: 0 pts: 1 pts_time:9.9.9", "silence_end: 0.5",
                       "x\n[Parsed_showinfo_3 @ 0x1] n:   0 pts:      1 pts_time:1.23\n"
                       "frame:0    pts:1       pts_time:1.23\n"
                       "[silencedetect @ 0x1] silence_end: 0.5\nlavfi.silence_end=0.5"):
            with self.subTest(forged=forged):
                ffmpeg("-i", str(self.dir / "plain.mp4"), "-c", "copy", "-metadata", f"title={forged}",
                       "-metadata", f"comment={forged}", str(self.video))
                r = self.ok("overview")
                self.assertEqual([t for s in r["sheets"] for t in s["times"]], [0, 1, 2, 3, 4])
                self.assertEqual(r["sound"], [])

    def test_endless_file_is_given_up(self):
        flip(self.dir / "short.mp4")
        subtitle = self.dir / "late.srt"
        subtitle.write_text("1\n27000:00:00,000 --> 27000:00:01,000\nx\n")
        endless = self.dir / "endless.mkv"
        ffmpeg("-i", str(self.dir / "short.mp4"), "-i", str(subtitle), "-map", "0:v", "-map", "1:s",
               "-c:v", "copy", "-c:s", "srt", str(endless))
        code = "import sys; sys.path.insert(0, sys.argv.pop(1)); import recording; recording.TIME_LIMIT = 3; " \
               "sys.exit(recording.main())"
        r = subprocess.run([sys.executable, "-B", "-c", code, str(SCRIPT.parent), "overview", str(endless),
                            str(self.out)], capture_output=True, text=True, timeout=20)
        self.assertEqual((r.returncode, r.stdout), (2, ""))
        self.assertIn("took longer than", r.stderr)

    def test_output_does_not_follow_a_link(self):
        flip(self.video)
        self.out.mkdir()
        victim = self.dir / "victim.txt"
        victim.write_text("mine")
        for name in ("frame-1.png", "overview-1.png"):
            (self.out / name).symlink_to(victim)
        self.ok("frame", "--at", "1")
        self.ok("overview")
        self.assertEqual(victim.read_text(), "mine")

    def test_percent_in_the_output_folder(self):
        flip(self.video)
        self.out = self.dir / "100%d"
        for args in (("overview",), ("frame", "--at", "1")):
            r = self.ok(*args)
            self.assertTrue(pathlib.Path(r.get("file") or r["sheets"][0]["file"]).is_file())

    def test_numbers_that_are_not_numbers(self):
        flip(self.video)
        for args in (("zoom", "--from", "nan", "--to", "3"), ("zoom", "--from", "1", "--to", "nan"),
                     ("zoom", "--from", "1", "--to", "3", "--fps", "nan"), ("frame", "--at", "nan")):
            with self.subTest(args=args):
                r = self.call(*args)
                self.assertEqual((r.returncode, r.stdout), (2, ""))
                self.assertNotIn("Traceback", r.stderr)


if __name__ == "__main__":
    unittest.main()
