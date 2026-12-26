#!/usr/bin/env python3
"""저장소 검사: 스킬 머리말, 깨진 링크와 앵커, 지도에서 닿지 않는 문서, 스킬 밖으로 나가는 링크."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "film-crew"
LINK = re.compile(r"\]\(([^)\s]+)\)")


def anchors(path):
    found = set()
    for title in re.findall(r"^#+ (.+)$", path.read_text(encoding="utf-8"), re.M):
        found.add(re.sub(r"[^\w\- ]", "", title.strip().lower()).replace(" ", "-"))
    return found


def main():
    problems, graph = [], {}
    head = re.match(r"---\n(.*?)\n---\n", (SKILL / "SKILL.md").read_text(encoding="utf-8"), re.S)
    meta = dict(re.findall(r"^([a-z-]+): (.+)$", head.group(1), re.M)) if head else {}
    if meta.get("name") != SKILL.name:
        problems.append("SKILL.md: name이 폴더 이름과 다릅니다")
    if not 0 < len(meta.get("description", "")) <= 1024:
        problems.append("SKILL.md: description은 1~1024자여야 합니다")
    if ": " in meta.get("description", ""):
        problems.append("SKILL.md: description의 「: 」가 YAML을 깨뜨립니다")

    for path in sorted(ROOT.rglob("*.md")):
        if ".git" in path.relative_to(ROOT).parts:
            continue
        name, graph[path] = path.relative_to(ROOT), set()
        text = re.sub(r"```.*?```", "", path.read_text(encoding="utf-8"), flags=re.S)
        for link in LINK.findall(text):
            if re.match(r"[a-z]+:", link):
                continue
            file, _, anchor = link.partition("#")
            target = (path.parent / file).resolve() if file else path
            if not target.exists():
                problems.append(f"{name}: 깨진 링크 {link}")
                continue
            if SKILL in path.parents and target != SKILL and SKILL not in target.parents:
                problems.append(f"{name}: 스킬 폴더 밖을 가리킵니다 {link}")
            if anchor and target.suffix == ".md" and anchor not in anchors(target):
                problems.append(f"{name}: 없는 절 {link}")
            graph[path].add(target)

    reached, queue = set(), [SKILL / "SKILL.md"]
    while queue:
        path = queue.pop()
        if path not in reached:
            reached.add(path)
            queue.extend(graph.get(path, ()))
    for path in sorted(SKILL.rglob("*.md")):
        if path not in reached:
            problems.append(f"{path.relative_to(ROOT)}: SKILL.md에서 닿을 수 없습니다")

    print("\n".join(problems) if problems else f"문서 {len(graph)}개 이상 없음")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
