#!/usr/bin/env python3
"""완성 영상의 기술 결함을 찾고 살펴볼 그림표를 만든다. 영상이 좋은지는 판정하지 않는다.

사용: python3 media_check.py final.mp4 [--sheet sheet.jpg] [--from 초 --to 초] [--silent-ok] [--json]
종료 코드: 0 오류 없음, 1 오류 있음, 2 실행할 수 없음
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

MAX_TRACK_GAP = 0.1  # 초


def run(command):
    result = subprocess.run(command, capture_output=True, text=True, errors="replace")
    if result.returncode:
        tail = result.stderr.strip().splitlines()[-3:]
        raise RuntimeError(" / ".join(tail) or f"{command[0]} 실행 실패")
    return result


def number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def rate(value):
    try:
        top, bottom = str(value).split("/")
        return float(top) / float(bottom)
    except (ValueError, ZeroDivisionError):
        return None


def probe(path):
    data = json.loads(run(["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-show_format",
                           "-of", "json", str(path)]).stdout)
    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"
                  and not s.get("disposition", {}).get("attached_pic")), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    return video, audio, number(data.get("format", {}).get("duration"))


def loudness(path):
    text = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-map", "0:a:0",
                "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr
    summary = text[text.rfind("Summary:"):]
    level = re.search(r"I:\s+(-?[\d.]+|-inf)\s+LUFS", summary)
    peak = re.search(r"Peak:\s+(-?[\d.]+|-inf)\s+dBFS", summary)
    return tuple(float(m.group(1)) if m and m.group(1) != "-inf" else None for m in (level, peak))


def contact_sheet(path, output, start, end, duration):
    begin, finish = start or 0.0, min(end or duration, duration)
    if finish <= begin:
        raise RuntimeError("--to는 --from보다 뒤여야 합니다")
    step = (finish - begin) / 20
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{begin:.3f}", "-t", f"{finish - begin:.3f}", "-i", str(path),
         "-map", "0:v:0", "-vf", f"fps={1 / step:.6f},scale=320:-2,tile=5x4:padding=4", "-frames:v", "1",
         str(output)])
    return step


def inspect(path, silent_ok=False):
    video, audio, duration = probe(path)
    errors, warnings, facts = [], [], {}
    if not video:
        return {"errors": ["영상 트랙이 없습니다"], "warnings": [], "facts": {}}, duration
    frames, fps = number(video.get("nb_read_frames")), rate(video.get("avg_frame_rate"))
    counted = frames / fps if frames and fps else None
    video_seconds = number(video.get("duration")) or counted or duration
    facts.update(width=video.get("width"), height=video.get("height"), frames=int(frames or 0),
                 fps=round(fps, 3) if fps else None, videoSeconds=video_seconds)
    if not frames:
        errors.append("읽을 수 있는 프레임이 없습니다")
    if video.get("sample_aspect_ratio") not in (None, "1:1", "0:1", "N/A"):
        errors.append(f"화소가 정사각형이 아닙니다(SAR {video['sample_aspect_ratio']}). setsar=1로 다시 내보내세요")
    if video.get("pix_fmt") != "yuv420p":
        warnings.append(f"픽셀 형식이 {video.get('pix_fmt')}입니다. 일부 기기에서 재생되지 않을 수 있습니다")
    if not audio:
        (warnings if silent_ok else errors).append("소리 트랙이 없습니다")
    else:
        audio_seconds = number(audio.get("duration"))
        facts["audioSeconds"] = audio_seconds
        if audio_seconds is None or video_seconds is None:
            warnings.append("트랙 길이를 알 수 없어 영상과 소리의 길이를 견주지 못했습니다")
        elif abs(audio_seconds - video_seconds) > MAX_TRACK_GAP:
            errors.append(f"영상 {video_seconds:.2f}초, 소리 {audio_seconds:.2f}초로 "
                          f"{abs(audio_seconds - video_seconds):.2f}초 다릅니다")
        level, peak = loudness(path)
        facts.update(lufs=level, truePeak=peak)
        if level is None or level <= -69:
            (warnings if silent_ok else errors).append("소리 트랙이 사실상 무음입니다")
        elif peak is not None and peak > -1:
            warnings.append(f"최대 음량이 {peak:.1f} dBTP입니다. 압축 뒤 찌그러질 수 있습니다")
    return {"errors": errors, "warnings": warnings, "facts": facts}, video_seconds or duration


def main(argv=None):
    parser = argparse.ArgumentParser(description="완성 영상의 기술 결함을 찾는다")
    parser.add_argument("video", type=Path)
    parser.add_argument("--sheet", type=Path, help="그림표를 저장할 파일(이미 있으면 멈춘다)")
    parser.add_argument("--from", dest="start", type=float, help="그림표 시작 초")
    parser.add_argument("--to", dest="end", type=float, help="그림표 끝 초")
    parser.add_argument("--silent-ok", action="store_true", help="일부러 소리를 뺀 영상")
    parser.add_argument("--json", action="store_true", help="결과를 JSON으로 낸다")
    args = parser.parse_args(argv)
    missing = [tool for tool in ("ffmpeg", "ffprobe") if not shutil.which(tool)]
    if missing or not args.video.is_file():
        print(f"필요한 도구가 없습니다: {', '.join(missing)}" if missing else f"파일이 없습니다: {args.video}",
              file=sys.stderr)
        return 2
    if args.sheet and args.sheet.exists():
        print(f"이미 있는 파일입니다: {args.sheet}", file=sys.stderr)
        return 2
    try:
        report, duration = inspect(args.video, args.silent_ok)
        if args.sheet and duration:
            report["facts"]["sheetStepSeconds"] = round(
                contact_sheet(args.video, args.sheet, args.start, args.end, duration), 3)
    except (RuntimeError, ValueError) as error:
        print(f"검사할 수 없습니다: {error}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        for key, value in report["facts"].items():
            print(f"{key}: {value}")
        for label, key in (("오류", "errors"), ("경고", "warnings")):
            for message in report[key]:
                print(f"{label}  {message}")
        print("파일 상태만 본 결과입니다. 원래 속도로 소리와 함께 끝까지 보세요.")
    return 1 if report["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
