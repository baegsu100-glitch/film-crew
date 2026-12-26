#!/usr/bin/env python3
"""샷 카드(shots.json)의 빈칸과 모순을 찾는다. 연출이 좋은지는 판정하지 않는다.

사용: python3 check_shots.py shots.json [--root 참조폴더] [--json]
종료 코드: 0 오류 없음, 1 오류 있음, 2 파일을 읽을 수 없음
"""
import argparse
import json
import re
import sys
from pathlib import Path

TEXT_FIELDS = ("purpose", "startState", "trigger", "action", "visibleChange",
               "endState", "reaction", "screenMap", "light", "sound")
CAMERA_FIELDS = ("height", "distance", "lens", "move", "framing")
SEAMS = {"open", "continuous", "elided", "relocate"}
MODES = {"say", "mutter", "thought", "phone"}
GUARANTEES = {"start-still", "reference", "text"}
SYLLABLES_PER_SECOND = 6.5  # 한국어 대사가 급해지기 시작하는 어림값. 경고에만 쓴다.


def filled(value):
    return isinstance(value, str) and bool(value.strip())


def one_of(value, choices):
    return isinstance(value, str) and value in choices


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


class Report:
    def __init__(self):
        self.errors, self.warnings = [], []

    def error(self, where, message):
        self.errors.append(f"{where}: {message}")

    def warn(self, where, message):
        self.warnings.append(f"{where}: {message}")


def dict_items(value, where, report):
    if not isinstance(value, list):
        report.error(where, "목록이어야 합니다")
        return []
    good = [item for item in value if isinstance(item, dict)]
    if len(good) != len(value):
        report.error(where, "객체가 아닌 항목이 있습니다")
    return good


def registry(plan, key, root, report):
    known = set()
    for item in dict_items(plan.get(key, []), key, report):
        ident = item.get("id")
        if not filled(ident):
            report.error(key, "id가 비었습니다")
            continue
        if ident in known:
            report.error(key, f"id '{ident}'가 겹칩니다")
        known.add(ident)
        refs = item.get("refs")
        if not isinstance(refs, list) or not refs or not all(filled(r) for r in refs):
            report.error(f"{key}.{ident}", "기준 그림(refs)이 없습니다")
        elif root:
            for ref in refs:
                if not (root / ref).is_file():
                    report.error(f"{key}.{ident}", f"기준 그림을 찾을 수 없습니다: {ref}")
    return known


def check_dialogue(shot, where, cast, on_screen, seconds, report):
    spoken = 0
    for number, line in enumerate(dict_items(shot.get("dialogue", []), f"{where}.dialogue", report), 1):
        spot = f"{where}.대사{number}"
        speaker = line.get("speaker")
        if not filled(speaker) or speaker not in cast:
            report.error(spot, f"등록되지 않은 화자입니다: {speaker}")
        elif line.get("mode") in ("say", "mutter") and speaker not in on_screen and not line.get("offscreen"):
            report.error(spot, "화자가 이 샷에 없습니다. cast에 넣거나 offscreen을 true로 하세요")
        if not one_of(line.get("mode"), MODES):
            report.error(spot, f"mode는 {', '.join(sorted(MODES))} 중 하나입니다")
        for field in ("text", "receives", "feels", "voice"):
            if not filled(line.get(field)):
                report.error(spot, f"{field} 칸이 비었습니다")
        listener = line.get("listener")
        if listener and (not isinstance(listener, str) or listener not in cast):
            report.error(spot, f"등록되지 않은 듣는 사람입니다: {listener}")
        if isinstance(line.get("text"), str):
            spoken += len(re.findall(r"[가-힣]", line["text"]))
    if seconds and spoken / seconds > SYLLABLES_PER_SECOND:
        report.warn(where, f"대사가 빠릅니다({spoken}음절 / {seconds}초). 소리 내어 읽어 보세요")


def check(plan, root=None):
    report = Report()
    if not isinstance(plan, dict):
        report.error("파일", "맨 바깥은 객체여야 합니다")
        return report
    for field in ("title", "spine", "aspect", "style"):
        if not filled(plan.get(field)):
            report.error("작품", f"{field} 칸이 비었습니다")
    cast = registry(plan, "cast", root, report)
    locations = registry(plan, "locations", root, report)
    props = registry(plan, "props", root, report)
    shots = dict_items(plan.get("shots"), "shots", report)
    if not shots:
        report.error("shots", "샷이 없습니다")

    seen, group_seconds, closed_groups = set(), {}, set()
    prop_state, cameras, previous = {}, [], None
    for index, shot in enumerate(shots):
        ident = shot.get("id")
        where = ident if filled(ident) else f"{index + 1}번째 샷"
        if not filled(ident):
            report.error(where, "id가 비었습니다")
        elif ident in seen:
            report.error(where, "id가 겹칩니다")
        seen.add(where)

        for field in TEXT_FIELDS:
            if not filled(shot.get(field)):
                report.error(where, f"{field} 칸이 비었습니다")
        acceptance = shot.get("acceptance")
        if not isinstance(acceptance, list) or not acceptance or not all(filled(a) for a in acceptance):
            report.error(where, "acceptance에 확인할 것이 하나 이상 필요합니다")

        seconds = shot.get("seconds")
        if not is_number(seconds) or not 0 < seconds < float("inf"):
            report.error(where, "seconds는 0보다 큰 숫자여야 합니다")
            seconds = 0
        group = shot.get("group")
        if not filled(group):
            report.error(where, "group 칸이 비었습니다")
        else:
            if group in closed_groups:
                report.error(where, f"묶음 {group}이 중간에 끊겼다가 다시 나옵니다")
            if previous and filled(previous.get("group")) and previous["group"] != group:
                closed_groups.add(previous["group"])
            group_seconds[group] = group_seconds.get(group, 0) + seconds

        camera = shot.get("camera")
        camera = camera if isinstance(camera, dict) else {}
        for field in CAMERA_FIELDS:
            if not filled(camera.get(field)):
                report.error(where, f"camera.{field} 칸이 비었습니다")
        cameras.append((where, tuple(str(camera.get(f, "")).strip() for f in ("height", "distance", "lens"))))

        location = shot.get("location")
        if not filled(location) or location not in locations:
            report.error(where, f"등록되지 않은 장소입니다: {location}")
        on_screen = shot.get("cast", [])
        if not isinstance(on_screen, list) or not all(isinstance(p, str) for p in on_screen):
            report.error(where, "cast는 id 목록이어야 합니다")
            on_screen = []
        for person in on_screen:
            if person not in cast:
                report.error(where, f"등록되지 않은 인물입니다: {person}")

        guarantee = shot.get("guaranteedBy")
        if not one_of(guarantee, GUARANTEES):
            report.error(where, f"guaranteedBy는 {', '.join(sorted(GUARANTEES))} 중 하나입니다")
        if not isinstance(shot.get("essential"), bool):
            report.error(where, "essential은 true나 false여야 합니다")
        if shot.get("essential") is True and guarantee == "text":
            report.error(where, "이야기가 기대는 샷인데 글로만 보장합니다. 시작 스틸이나 참조를 준비하세요")

        seam = shot.get("seam")
        if not one_of(seam, SEAMS):
            report.error(where, f"seam은 {', '.join(sorted(SEAMS))} 중 하나입니다")
        elif (index == 0) != (seam == "open"):
            report.error(where, "open은 첫 샷에만, 첫 샷에는 open만 씁니다")
        elif previous:
            same = previous.get("location") == location
            if seam in ("continuous", "elided") and not same:
                report.error(where, f"장소가 바뀌었는데 이음이 {seam}입니다")
            if seam == "relocate" and same:
                report.error(where, "장소가 그대로인데 이음이 relocate입니다")

        present = set()
        for prop in dict_items(shot.get("props", []), f"{where}.props", report):
            name = prop.get("id")
            if not filled(name) or name not in props:
                report.error(where, f"등록되지 않은 소품입니다: {name}")
                continue
            present.add(name)
            start, end = prop.get("start"), prop.get("end")
            if not filled(start) or not filled(end):
                report.error(where, f"소품 {name}의 start와 end가 필요합니다")
                continue
            if name in prop_state and prop_state[name] .split() != start.split() and not filled(prop.get("changeReason")):
                report.error(where, f"소품 {name}이 순간이동합니다: 앞 끝 '{prop_state[name]}' → 시작 '{start}'. "
                                    "맞추거나 changeReason을 적으세요")
            prop_state[name] = end
        if previous and seam == "continuous":
            earlier = previous.get("cast")
            for person in earlier if isinstance(earlier, list) else []:
                if isinstance(person, str) and person not in on_screen:
                    report.warn(where, f"바로 이어지는 샷인데 인물 {person}이 카드에서 사라졌습니다")
            listed = previous.get("props", [])
            before = {p["id"] for p in listed if isinstance(p, dict) and filled(p.get("id"))} \
                if isinstance(listed, list) else set()
            for name in sorted(before - present):
                report.warn(where, f"바로 이어지는 샷인데 소품 {name}이 카드에서 사라졌습니다")

        check_dialogue(shot, where, cast, on_screen, seconds, report)
        previous = shot

    total_seconds, planned = plan.get("totalSeconds"), sum(group_seconds.values())
    if not is_number(total_seconds) or total_seconds <= 0:
        report.error("작품", "totalSeconds는 0보다 큰 숫자여야 합니다")
    elif abs(total_seconds - planned) > 0.05:
        report.error("작품", f"샷 길이의 합 {planned:g}초가 totalSeconds {total_seconds:g}초와 다릅니다")
    limit = plan.get("maxGroupSeconds")
    if not is_number(limit) or limit <= 0:
        report.error("작품", "maxGroupSeconds는 0보다 큰 숫자여야 합니다")
    else:
        for group, total in group_seconds.items():
            if total > limit + 1e-6:
                report.error(group, f"묶음 길이 {total:g}초가 한도 {limit:g}초를 넘습니다")
    for first, second, third in zip(cameras, cameras[1:], cameras[2:]):
        if all(first[1]) and first[1] == second[1] == third[1]:
            report.warn(third[0], "세 샷 연속으로 카메라 높이·거리·렌즈가 같습니다")
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description="샷 카드의 빈칸과 모순을 찾는다")
    parser.add_argument("plan", type=Path)
    parser.add_argument("--root", type=Path, help="기준 그림 경로의 시작 폴더. 주면 파일이 있는지도 본다")
    parser.add_argument("--json", action="store_true", help="결과를 JSON으로 낸다")
    args = parser.parse_args(argv)
    try:
        plan = json.loads(args.plan.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        print(f"읽을 수 없습니다: {error}", file=sys.stderr)
        return 2
    report = check(plan, args.root)
    if args.json:
        print(json.dumps({"errors": report.errors, "warnings": report.warnings}, ensure_ascii=False, indent=2))
    else:
        for message in report.errors:
            print(f"오류  {message}")
        for message in report.warnings:
            print(f"경고  {message}")
        print(f"오류 {len(report.errors)} · 경고 {len(report.warnings)}. 빈칸과 모순만 본 결과입니다.")
    return 1 if report.errors else 0


if __name__ == "__main__":
    sys.exit(main())
