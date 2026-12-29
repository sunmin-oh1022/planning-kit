# Planning Kit 1.5.0

기준일: 2026-12-29. 1.4.4 대비 automation-hooks 팩 1.0.0 → 1.1.0, designspec 팩 1.1.0 → 1.2.0, core 규칙 4곳.
운영 프로젝트(여러 도메인·여러 세션)에서 다듬어진 작업 방식을 킷으로 되돌려 넣었다.
소스 커밋·SHA256 은 DEVLOG 1.5.0 릴리스 항목에 적는다(이 문서가 패키지 안에 들어가므로). GitHub Release·태그·공개 패키지 업로드는 별도다.

## 여러 세션 빌드 가드 (automation-hooks 1.1.0)
- 한 폴더에서 세션 여러 개가 같은 빌드 결과를 번갈아 다시 쓰는 일을 막는다. 규칙은 `rules/methodology/parallel-sessions.md` — **원본만 고치고, 빌드는 한 세션이 몰아서.**
- `bash scripts/build-owner.sh claim|release|status` 로 빌드 담당 세션을 등록·해제·확인한다. 담당 세션 프로세스가 끝나면 등록은 풀린 것으로 본다.
- 등록이 있으면 `.claude/hooks/build-guard.py`(PreToolUse·Bash)가 다른 세션의 빌드 실행을 막는다. 읽기·검색·편집과 `--check` 실행은 막지 않는다. **등록이 없으면 아무것도 막지 않는다** — 혼자 작업하는 프로젝트는 달라지는 것이 없다.
- 막을 명령은 `.claude/build-guard.json` 의 `block`(정규식)이 정한다. 기본값은 킷의 화면설계서 빌드(`prototype/build-all.sh`·`build-pdf.sh`·`scripts/build-designspec.py`)뿐이라, 프로젝트의 프로토타입 빌드·화면 검사 명령은 직접 추가한다.
- 담당이 아닌 세션은 빌드 대기열(기본 `prototype/BUILD-QUEUE.md`)에 '빌드·확인 필요' 보고를 남긴다.

## 화면설계서 쪽 번호와 다시 만드는 시점 (designspec 1.2.0)
- `scripts/designspec-pagenum.py` 가 모든 쪽 오른쪽 아래에 `p. N / 전체`를 넣는다. 표지가 1쪽이다. 여러 번 실행해도 결과가 같고, 쪽을 넣거나 뺀 뒤 다시 실행하면 번호를 다시 매긴다.
- `--check` 는 고치지 않고 확인만 한다(파일을 주지 않으면 `prototype/` 아래 라이브 화면설계서 전부). 빠졌거나 어긋나면 종료 1.
- 동결본(`_vX.Y.html`)·`.baseline/`·`_template` 은 고치지 않는다.
- HTML 주석 안의 예시 쪽은 세지 않는다. 문서가 이미 `<div class="pageno">N / 전체</div>` 로 쪽 번호를 쓰고 있으면 그 형식을 유지한 채 번호만 다시 매긴다(두 번 찍히지 않는다).
- `rules/methodology/designspec.md` 에 '쪽 번호 — 필수'와 '다시 만드는 시점 — 요청할 때만'을 추가했다. 문서·프로토타입 수정 중에 화면설계서를 같이 다시 만들지 않고, 프로토타입에서 화면·팝업 id 를 바꾼 변경은 '알려진 미반영'에 id 와 함께 적는다.
- 절차 A(버전 업데이트)에 동기화 기록 단계와 쪽 번호 확인 항목을 넣었다(`change-management.md`, `designspec-version-update` 스킬).

## core 규칙
- **동기화 기록**(`behavior.md` 3.5, `templates.md` ⑤): 탐색 수정으로 쌓인 미반영을 docs 에 옮기는 회차마다 `docs/SSOT-SYNC-YYYY-MM-DD.md` 한 장을 남긴다 — 범위·방법·제외, 근거별 반영 표(결과는 반영·이미 반영·영향 없음·보류 네 가지), 프로토타입이 결정과 다른 곳, 남은 미결, 검사 결과.
- **화면 검사 시점**(`behavior.md` §4): 프로토타입 화면 검사는 공유·게시 직전과 사용자가 요청할 때만 돌린다. 화면을 바꾸면 그 검사 기대값은 같은 커밋에서 고친다. 돌리지 않은 검사를 확인한 것으로 적지 않는다. 문서 정합성 검사(`check-docs.sh`)는 해당하지 않는다.
- **밖으로 내보내는 문서**(`behavior.md` 3.8): 정해진 것만 싣고 미결은 따로 둔다.

## 기존 사용자 적용 주의
- **automation-hooks 를 이미 설치한 프로젝트**: 팩을 다시 설치하면 새 파일 4개는 들어오지만, 이미 설치된 팩의 `.claude/settings.json` 병합분과 `CLAUDE.md` 안내 줄은 보존되므로 **빌드 가드가 훅으로 등록되지 않는다.** `kit-install uninstall automation-hooks` 뒤 다시 설치하거나, `.claude/settings.json` 의 `hooks.PreToolUse` 에 팩 `.claude/settings.snippet.json` 의 `build-guard.py` 항목을 손으로 추가한다. 등록하지 않아도 기존 훅 3종은 그대로 동작한다.
- **이미 만든 화면설계서**: 쪽 번호는 자동으로 들어가지 않는다. `python3 scripts/designspec-pagenum.py "prototype/[D] 화면설계서.designspec.html"` 로 넣는다. `check-docs.sh` 는 쪽 번호를 보지 않으므로 넣지 않아도 실패하지 않는다. 이미 배포해 동결한 버전의 라이브에는 넣지 않고, 릴리스 컷으로 다음 버전 라인을 연 뒤에 넣는다(라이브와 동결본이 달라지면 컷 검증이 실패한다).
- `behavior.md`·`templates.md`·`designspec.md`·`change-management.md` 를 프로젝트에서 고쳐 쓴 경우 업그레이드가 덮지 않고 `.kit-new` 로 보류한다. 차이는 `kit-install doctor` 로 확인한다.
- `check-docs.sh` 출력·`kit.json`·`status.json`·팩 ID·문서 구조는 1.4.4 와 같다(제품 계약 영향 없음). `docs/SSOT-SYNC-*.md` 는 Studio 집계 대상이 아니다.

## 미룬 것
- 화면 유형 대장·유형별 패턴 검사, 기획공통기준서 생성 장(`planning-baseline` 과 대조 필요), 프로토타입 실화면 캡처 기반 화면설계서 생성, Q&A 시트·위키 게시·주간보고 규칙은 이번에 넣지 않았다.
