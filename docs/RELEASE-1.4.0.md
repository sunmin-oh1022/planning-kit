# Planning Kit 1.4.0

기준일: 2026-11-25. 1.3.1 대비 도메인 우선 구조 지원과 루트 기본 문서 정리.
소스 커밋: be47800(구조 선언), dee0fcd(루트 문서 정리). GitHub Release·태그·공개 패키지 업로드는 별도다.

## 도메인 우선 구조 — `.planning/kit.json` 의 `layout`
- 도메인이 앞에 오는 ID(`STR-REQ-001`)와 도메인 폴더(`docs/{DOMAIN}/`)를 킷 표준의 두 번째 형식으로 받는다. 형식은 선언으로 정하고 문서 모양으로 추정하지 않는다. 방법론: `rules/methodology/indexing.md` §1.5.
- 계약 v1은 Releasekit Studio 와 같다(`version`·`id.order` 필수, `domains.root`·`domains.codes`·`prototypeRoots`·`referenceOnly` 선택). 선언이 계약에 맞지 않으면 전체를 킷 표준으로 읽고 오류를 보고한다.
- `check-docs.sh`: 도메인 INDEX별 동기화, 선언 순서의 ID 포맷·중복·TC→REQ·FEAT 참조, 도메인별 BACKLOG·SCHEDULE·DECISIONS. 참조 전용 경로의 ID는 산출물로 세지 않는다.
- `build-index.sh [DOMAIN] [--write]`: 도메인 INDEX를 그 도메인 본문에서 다시 그린다.
- 통합 기획 기준서: 도메인 폴더 문서를 함께 묶고 표지 수치를 선언 순서로 센다. 문서 안 `#앵커` 링크가 실제로 이동한다(제목에 문서 범위 id).
- `kit-install`: kit.json 을 다시 쓸 때 관리하지 않는 키를 보존한다(종전에는 손으로 적은 `layout` 이 업그레이드 때 사라졌다). `doctor` 가 구조 선언 판독 결과를 보여 준다.
- 선언이 없는 프로젝트는 종전과 같이 동작한다.

## 루트 기본 문서 정리
- 신규 세팅에 `CHECKLIST.md`·`SHARE.md` 를 깔지 않는다. 실제 킷 프로젝트 6곳 중 CHECKLIST 를 체크한 곳이 없었고, SHARE 는 `docs/RELEASE.md`·`HISTORY.md` 와 역할이 겹쳤다. Phase 0 은 `rules/methodology/README.md`, 외부 공지는 `docs/RELEASE.md` 로 옮겼다.
- 기존 프로젝트 파일은 지우지 않는다. 업그레이드 때 "더 이상 쓰지 않는 문서"로 안내하고 기준선 기록에서 뺀다.

## 결함 수정
- `check-docs.sh` FEAT 가드가 결정 로그에 있는 DEC 를 끊긴 참조로 잡던 오판(pipefail 아래 `grep -q` 의 SIGPIPE). 운영 프로젝트 사본에서 68건이 사라졌다.

## 기존 사용자 적용 주의
- `check-docs.sh` 출력에서 `✓ CHECKLIST.md` 줄이 빠지고, 위 오판으로 실패하던 항목이 통과로 바뀐다. 실패 수가 줄어드는 방향이다.
- 프로젝트가 직접 고친 `check-docs.sh`·`build-index.sh` 는 종전처럼 덮지 않고 `.kit-new` 로 둔다. 도메인 우선 구조를 위해 스크립트를 고쳐 쓴 프로젝트는 `layout` 을 선언한 뒤 킷 것으로 되돌리면 된다. 되돌리면 도메인 INDEX 의 파일 링크 칸이 앵커 포함 형식이 되고 빈 라벨 표기가 `—` 에서 `-` 로 바뀐다.

## 검증과 배포 범위
- 자동 테스트 전체 통과(신규 `tests/test_kit_layout.py` 12건 포함).
- 신규 lite/standard/large 설치 `doctor`·`check-docs.sh` ALL GREEN. 1.3.1 → 1.4.0 업그레이드에서 사용자 작성 파일 35개 보존(`tests/verify-upgrade.py`).
- Studio 교차 검증(`tests/verify-studio.mjs`, Studio be177ef): 신규 3트랙·기존 업그레이드 집계 통과. 도메인 우선 프로젝트 사본에서 kit-install 이 보존한 `layout` 을 Studio 가 1순위로 읽음(요건 76·화면 19, 기준서 수치와 일치).
- 선언이 없는 운영 프로젝트 사본 3개(GlocalAICenter·Studio project_sample·01_AML)의 check-docs·build-index 출력과 기준서 수치가 종전과 같음(위 오판 해소와 CHECKLIST 줄 제외).
- 설치 파일: `dist/planning-kit-1.4.0.plugin`, 163개 파일, SHA256 d36f195055fba4a8e4a89b1951f19741ef83d4b7a1e46c965649e6b516ea98e5. 이 패키지 안의 설치기로 1.3.1 → 1.4.0 업그레이드·신규 3트랙·Studio 교차 검증을 다시 실행해 통과했다.
- 로컬 마켓플레이스 사본(`dist/marketplace/planning-kit`)은 빌드와 함께 1.4.0 으로 갱신됐다. 앱 설치·GitHub Release·공개 업로드는 하지 않았다.
