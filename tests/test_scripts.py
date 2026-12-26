import copy
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent / "skills" / "film-crew"
sys.path.insert(0, str(SKILL / "scripts"))
import check_shots  # noqa: E402
import media_check  # noqa: E402

EXAMPLE = json.loads((SKILL / "templates" / "shots.json").read_text(encoding="utf-8"))


class ShotCards(unittest.TestCase):
    def setUp(self):
        self.plan = copy.deepcopy(EXAMPLE)
        self.first, self.second = self.plan["shots"]

    def expect_error(self, text):
        errors = check_shots.check(self.plan).errors
        self.assertTrue(any(text in e for e in errors), errors)

    def test_example_is_clean(self):
        report = check_shots.check(self.plan)
        self.assertEqual((report.errors, report.warnings), ([], []))

    def test_empty_field(self):
        self.second["trigger"] = " "
        self.expect_error("trigger 칸이 비었습니다")

    def test_person_without_reference(self):
        self.plan["cast"][0]["refs"] = []
        self.expect_error("기준 그림")

    def test_essential_shot_backed_by_text_only(self):
        self.first["guaranteedBy"] = "text"
        self.expect_error("글로만 보장")

    def test_prop_teleport_and_reason(self):
        third = copy.deepcopy(self.second)
        third.update(id="S3", seconds=3, seam="elided", dialogue=[])
        self.plan["totalSeconds"] = 12
        third["props"][0]["start"] = "의자 위, 접힘"
        self.plan["shots"].append(third)
        self.expect_error("순간이동")
        third["props"][0]["changeReason"] = "시간이 지나 내려놓았다"
        self.assertEqual(check_shots.check(self.plan).errors, [])

    def test_seam_disagrees_with_location(self):
        self.second["seam"] = "relocate"
        self.expect_error("장소가 그대로")

    def test_total_length(self):
        self.plan["totalSeconds"] = 20
        self.expect_error("totalSeconds")

    def test_essential_must_be_boolean(self):
        self.first["essential"] = "true"
        self.expect_error("essential")

    def test_group_limit_is_required(self):
        del self.plan["maxGroupSeconds"]
        self.expect_error("maxGroupSeconds")

    def test_person_vanishing_in_continuous_seam_warns(self):
        self.second["cast"] = ["stranger"]
        self.assertTrue(any("사라졌습니다" in w for w in check_shots.check(self.plan).warnings))

    def test_group_too_long(self):
        self.plan["maxGroupSeconds"] = 8
        self.expect_error("한도")

    def test_speaker_not_in_shot(self):
        self.second["cast"] = ["mina"]
        self.expect_error("화자가 이 샷에 없습니다")

    def test_fast_dialogue_warns(self):
        self.second["dialogue"][0]["text"] = "가" * 60
        self.assertTrue(any("빠릅니다" in w for w in check_shots.check(self.plan).warnings))

    def test_malformed_input_reports_instead_of_crashing(self):
        for value in (None, 3, "x", [], [1], {"a": 1}):
            for key in list(EXAMPLE):
                plan = copy.deepcopy(EXAMPLE)
                plan[key] = value
                check_shots.check(plan)
            for key in list(EXAMPLE["shots"][1]):
                plan = copy.deepcopy(EXAMPLE)
                plan["shots"][0][key] = value
                plan["shots"][1][key] = value
                check_shots.check(plan)
            for part in ("camera", "dialogue", "props"):
                plan = copy.deepcopy(EXAMPLE)
                target = plan["shots"][1][part]
                target = target if isinstance(target, dict) else target[0]
                for key in target:
                    target[key] = value
                check_shots.check(plan)
        self.assertTrue(check_shots.check([]).errors)

    def test_missing_reference_file(self):
        with tempfile.TemporaryDirectory() as folder:
            errors = check_shots.check(self.plan, Path(folder)).errors
        self.assertTrue(any("찾을 수 없습니다" in e for e in errors))


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "ffmpeg가 없습니다")
class Media(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def make(self, audio="sine=440:duration=2", extra=()):
        path = self.folder / "clip.mp4"
        command = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=320x180:rate=24:duration=2"]
        if audio:
            command += ["-f", "lavfi", "-i", audio]
        subprocess.run([*command, "-pix_fmt", "yuv420p", *extra, str(path)], check=True)
        return path

    def errors(self, path, **options):
        return media_check.inspect(path, **options)[0]["errors"]

    def test_clean_file_and_sheet(self):
        path, sheet = self.make(), self.folder / "sheet.jpg"
        self.assertEqual(media_check.main([str(path), "--sheet", str(sheet), "--json"]), 0)
        self.assertGreater(sheet.stat().st_size, 0)
        self.assertEqual(media_check.main([str(path), "--sheet", str(sheet)]), 2)

    def test_track_length_gap(self):
        self.assertTrue(any("다릅니다" in e for e in self.errors(self.make("sine=440:duration=1"))))

    def test_silence(self):
        path = self.make("anullsrc=duration=2")
        self.assertTrue(any("무음" in e for e in self.errors(path)))
        self.assertEqual(self.errors(path, silent_ok=True), [])

    def test_no_audio_track(self):
        self.assertTrue(any("소리 트랙이 없습니다" in e for e in self.errors(self.make(audio=None))))

    def test_non_square_pixels(self):
        self.assertTrue(any("SAR" in e for e in self.errors(self.make(extra=("-vf", "setsar=404/405:max=1000")))))


if __name__ == "__main__":
    unittest.main()
