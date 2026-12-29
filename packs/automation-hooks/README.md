# packs/automation-hooks — 훅 자동화 팩

> boundaries.md #5("반드시 지킬 규칙은 기계 강제와 짝짓는다")의 실행체. 네 개 훅으로 위험 동작 차단·여러 세션 빌드 가드·정합성 자동 검증·DEVLOG 유도.

## 이 팩이 필요한 경우

- 규칙만 문서로 두면 지나쳐지므로 기계로 강제하고 싶다
- 편집 직후 정합성 검증(`check-docs.sh`)을 자동으로 돌리고 싶다
- 세션 끝에 DEVLOG 안 남기고 나가는 걸 막고 싶다
- 한 폴더에서 세션 여러 개를 돌리는데 빌드 결과를 서로 덮어쓴다

## 무엇이 들어 있나

| 훅 | 언제 | 무엇을 |
| --- | --- | --- |
| `pre-danger-guard.py` | Bash·Edit·Write 직전 | 버전 라벨 블랭킷 치환·동결본 변경·`.baseline/` 직접 손질·광범위 `rm -rf` 차단 |
| `build-guard.py` | Bash 직전 | 빌드 담당이 등록돼 있으면 다른 세션의 빌드 실행 차단. 등록이 없으면 통과 |
| `post-edit-check.py` | Edit·Write 직후 | `docs/**.md`·라이브 designspec 편집이면 `check-docs.sh` 실행 (FAIL 시 경고) |
| `stop-devlog.py` | 세션 종료 시 | 문서 편집 세션인데 오늘자 DEVLOG 항목 없으면 한 번 막음 |

## 여러 세션 빌드 가드 (1.1.0)

한 폴더에서 세션 여러 개가 같은 빌드 결과를 번갈아 다시 쓰는 일을 막는다. 규칙은 설치되는 `rules/methodology/parallel-sessions.md`.

- 빌드를 맡을 세션에서 `bash scripts/build-owner.sh claim`, 끝나면 `release`, 확인은 `status`.
- 다른 세션은 원본만 고치고 빌드 대기열(기본 `prototype/BUILD-QUEUE.md`)에 보고를 남긴다.
- 막을 명령은 `.claude/build-guard.json` 의 `block`(정규식)에 적는다. 기본값은 킷의 화면설계서 빌드뿐이므로 **프로젝트의 프로토타입 빌드·화면 검사 명령을 추가해야** 그 명령이 막힌다.
- 등록하지 않으면 훅은 아무것도 막지 않는다.

## designspec 팩과의 관계

`pre-danger-guard.py`는 designspec 팩의 형상관리 불변식(동결본 `_vX.Y.{html,pdf}` · `.baseline/`)을 검사한다. designspec 팩 없이도 훅은 동작(다른 위험 동작만 감지)하지만, **designspec 팩과 함께 쓸 때 실효 최대**.

## 설치

→ [`INSTALL.md`](./INSTALL.md)
