# 필름 크루

AI로 영상을 만들 때 작가, 감독, 미술, 편집자의 일을 나눠 맡는 통합 에이전트 스킬입니다. 아이디어에서 시작해도 되고, 이미 있는 대본이나 잘못 나온 영상에서 시작해도 됩니다.

[English](README.en.md)

## 역할

| 역할 | 하는 일 |
| --- | --- |
| [프로듀서](skills/film-crew/roles/producer.md) | 목표, 길이, 예산, 순서 |
| [작가](skills/film-crew/roles/writer.md) | 이야기 구조, 인물의 변화, 대사, 반박 |
| [감독·연출](skills/film-crew/roles/director.md) | 샷, 구도, 카메라, 액션, 연기, 컷 이음 |
| [미술](skills/film-crew/roles/production-design.md) | 인물·의상·소품·장소 기준 그림, 시작 스틸 |
| [지시문](skills/film-crew/roles/prompt-writer.md) | 설계를 모델에 맞는 문장으로 바꾸기 |
| [특수효과·3D](skills/film-crew/roles/vfx.md) | 효과 나누기, 프리비즈, 합성 방법 고르기 |
| [소리](skills/film-crew/roles/sound.md) | 대사, 환경음, 효과음, 음량 |
| [작사](skills/film-crew/roles/lyricist.md) | 한국어 가사, 훅, 박자 자리 |
| [뮤직비디오](skills/film-crew/roles/music-video.md) | 노래의 지도, 유형, 박자에 맞춘 샷과 조립 |
| [편집](skills/film-crew/roles/editor.md) | 컷, 자막, 세로 파생본, 실사 정리 |
| [검수](skills/film-crew/roles/reviewer.md) | 사건, 인물, 이음, 소리 확인 |
| [진단](skills/film-crew/roles/diagnostician.md) | 실패 원인을 찾고 고칠 것 하나 정하기 |
| [발행](skills/film-crew/roles/publisher.md) | 권리, AI 사용 표시, 업로드 전 확인 |

에이전트는 [지도](skills/film-crew/SKILL.md)를 먼저 읽고 지금 필요한 역할 문서만 엽니다.

## 설치

Claude Code에서는 이 저장소의 `skills/film-crew` 폴더를 개인 스킬 폴더에 복사합니다.

```bash
mkdir -p ~/.claude/skills && cp -R skills/film-crew ~/.claude/skills/
```

한 프로젝트에서만 쓰려면 그 프로젝트의 `.claude/skills/`에 복사합니다. `SKILL.md` 형식을 읽는 다른 에이전트에서는 그 에이전트의 스킬 폴더에 같은 방식으로 넣습니다.

## 이렇게 말해 보세요

- 「비 오는 정류장에서 시작하는 30초 세로 단편을 기획해 줘」
- 「이 대본을 샷 카드로 바꿔 줘」
- 「두 사람이 칼을 피하는 장면인데 맞은 것처럼 보여. 원인을 찾아 줘」
- 「이 샷 카드를 Seedance 지시문으로 옮겨 줘」
- 「완성본을 공개해도 되는지 검수해 줘」

## 검사 도구

```bash
python3 skills/film-crew/scripts/check_shots.py skills/film-crew/templates/shots.json
python3 skills/film-crew/scripts/media_check.py final.mp4 --sheet sheet.jpg
```

첫 번째는 샷 카드에서 빈칸, 순간이동한 소품, 맞지 않는 이음, 너무 긴 묶음을 찾습니다. 두 번째는 완성 파일의 트랙 길이, 화소 비율, 무음, 음량을 봅니다. Python 표준 라이브러리만 쓰며 두 번째 도구에는 FFmpeg가 필요합니다.

**검사를 통과했다고 좋은 영상은 아닙니다.** 마지막 판단은 사람이 원래 속도로 보고 합니다.

## 들어 있지 않은 것

- 영상, 이미지, 음성을 직접 만드는 기능과 유료 서비스 연결은 없습니다. 쓰는 생성 도구가 따로 필요합니다.
- 이 스킬이 결과를 얼마나 낫게 하는지 견준 시험은 아직 없습니다. 규칙마다 붙인 표시의 뜻은 [근거와 한계](skills/film-crew/references/evidence.md)에 적었습니다.
- 모델 노트는 2026년 9~12월의 메모입니다. 쓰는 날 공식 문서를 다시 확인하세요.

## 고치기

모델 규칙을 더할 때는 모델과 판, 바꾼 조건, 본 횟수, 날짜를 함께 적어 주세요. 한 번 본 것은 한 번 봤다고 적습니다. 바꾼 뒤에는 아래를 돌립니다.

```bash
python3 tools/check_repo.py && python3 -m unittest discover -s tests
```

[MIT 라이선스](LICENSE)로 공개합니다. 참고한 자료와 그 조건은 [출처](CREDITS.md)에 있습니다.
