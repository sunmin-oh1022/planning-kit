# DEVLOG — planning-kit 개발 일지

> 이 저장소(킷 자체)의 작업 일지. **배포 페이로드가 아니다** — 프로젝트에 설치되는 빈 템플릿은 `core/DEVLOG.md`.
> v0.6.0 이전에는 이 내용이 `core/DEVLOG.md` 에 있어 신규 프로젝트에 그대로 복사되고 있었다(2026-08-19 분리).

> 내부·일자별 일지. 버전 확정 변경은 `HISTORY.md`, 외부 공유는 `SHARE.md`. (역할 지도: `rules/methodology/README.md`)

## 2026-08-19 — v0.6.0

### 한 일
- **요구사항 분석 → 도메인별 기능 목록 경로 신설.** `requirements-intake` 산출 4가지 → 5가지(⑤ 도메인별 기능 목록, 절차 6단계 신설). FEAT 양식을 화면 단위 → **도메인 → 기능 그룹 2단**으로 재편(초안 모드: 화면 칸 `(미정)` / 확정 모드: SCR ID). `templates.md` ③⁺ 개정, `check-docs.sh` FEAT 가드에 도메인 분할 참조 해석 + 근거 REQ 없는 기능 행 검출 추가.
- **docs 역할 중복 실측 후 1단계 정리.** `core/docs` 17개 + 루트 기록물 6개 + 팩 6종 전수 확인 → 중복 7건 발견. 그중 1·3·4(비기능·범위·KPI)와 일정을 정리했다.
  - `docs/SCHEDULE.md` 신설 — **절대 일자의 단일 진실**. 마일스톤 키는 REQ·INDEX 의 `milestone` 값을 그대로 써서 새 ID 체계를 만들지 않았다.
  - PRD 비기능 표 제거 → REQ 일원화. `_labels.md` 가 **ID 없는 PRD 쪽**을 수치 출처로 지목하던 것을 REQ 로 정정(진실 주장 3곳 → 1곳).
  - ROADMAP 을 순수 진척판으로 — 목표 일자·Out of scope/Backlog 표·KPI 목표 칸·parking lot 제거. 고유 역할은 **진척 판정·의존/블로커·리스크** 셋만.
  - `check-docs.sh` 에 **일정 누출 검사**(warn) 추가. 실측: 운영 프로젝트 34곳 검출, 빈 양식 오탐 0.
- **⚠️ 배포 사고 2건 수정.**
  - `core/DEVLOG.md` 에 킷 저자 기록(2026-06~07)이 담긴 채 배포돼, 세팅하는 모든 프로젝트가 남의 일지를 받고 있었다. 저자 기록을 저장소 루트(이 파일)로 분리하고 core 는 빈 템플릿으로 복원.
  - **더 큰 것 — `kit-install core` 가 기존 프로젝트의 `docs/` 를 통째로 덮어쓰고 있었다.** GlocalAICenter 에 그대로 돌렸다면 요건 223줄·회의록 16건·검토 277줄이 사라진다. 사용자 내용(`docs/`·`ROADMAP`·`CLAUDE`·기록물·`.gitignore`) 보존 / 킷 메커니즘(`rules/`·`scripts/`)만 갱신하도록 정책 분리. 예시 파일(`SCR-001`·`FLOW-001`)은 같은 폴더에 실물이 있으면 넣지 않는다.
- `kit-install migrate <project-dir>` 신설 — 0.5.x → 0.6 전환에서 고칠 곳을 파일·줄 단위로 찾는 **읽기 전용** 진단. 흩어진 오픈 일자를 SCHEDULE 초안 후보로 모아 준다.
- `HISTORY.md` 를 커밋 대상으로 전환(gitignore 해제 + 골격 필수 편입).

### 결정
- **날짜 단일화에 새 ID 체계를 만들지 않았다.** `milestone` 필드(`mvp`·`v1.0`)가 이미 REQ·INDEX 에 있어 그것을 키로 재사용. 새 prefix 를 도입하면 indexing.md 의 네임스페이스 규칙과 충돌하고 마이그레이션 비용만 늘어난다.
- **일정 누출 검사는 fail 이 아니라 warn.** 운영 프로젝트에서 34곳이 잡히는데 fail 로 두면 기존 프로젝트가 한 번에 red 가 되어 검사 자체를 꺼 버리게 된다. 전환은 점진적으로.
- **`schedule-sync` 스킬을 만들지 않기로.** "오픈일 바뀌었어 → 한 행 수정"은 스킬을 부를 일이 아니고, 정말 필요한 건 '다른 곳에 날짜가 새었나'의 상시 확인인데 그건 check-docs 검사가 한다. 스킬 하나를 아꼈다.
- **`migrate` 는 탐지만 하고 고치지 않는다.** 채워 넣은 내용의 판단은 사람 몫(`rules/behavior.md` — 사람=판단 / AI=탐지). 몇 번 돌려도 안전하도록 읽기 전용.
- **docs 3버킷은 2분류가 아니라 3분류.** 사용자 요청은 사업관리/서비스기획설계 2분류였으나 그러면 `REVIEW.md` 가 갈 곳이 없다. 실제로 갈리는 기준은 문서 성격이 아니라 **커밋 정책**이고 그건 셋이다.

### 검증
- 운영 프로젝트(GlocalAICenter) **복사본**으로 업그레이드 안전성 확인 — 58개 파일 전수 `cmp`, 변경 0건.
- core + 팩 3종 설치 후 `check-docs.sh` **ALL GREEN**. core 단독의 ✗ 13건은 전부 팩 제공 파일로 기존 동작(회귀 아님).
- 일정 누출 검사: 운영 프로젝트 34곳 검출 / 빈 양식 오탐 0. `migrate` 는 예측했던 낡음(`PRD.md:11` 배경 칸 `2026.8 개소식` — 마일스톤 칸만 갱신되고 배경 칸은 안 됨)을 실제로 잡아냈다.

### 다음 할 일 (승인됐으나 이번에 하지 않은 것)
> 2026-08-19 제안에서 **1단계만 실행**하기로 결정. 아래는 승인 대기가 아니라 **시점 대기**다.

1. **GlocalAICenter 에 v0.6.0 적용** — 원본에 쓰는 작업이라 안전핀 커밋 후 진행.
   ```
   python3 tools/kit-install migrate <프로젝트>   # 진단 (읽기 전용)
   python3 tools/kit-install core    <프로젝트>   # 안전 업그레이드
   ```
   진단이 짚은 할 일 9건(PRD 비기능 표·ROADMAP 목표 일자/범위표/KPI/parking lot·라벨 출처·일정 누출 34곳)을 사람이 판단해 적용.
2. **2단계 — docs 3버킷 폴더 이동.** `docs/spec/`(개발 핸드오프·커밋 필수) · `docs/pm/`(사업관리·커밋하되 핸드오프 아님) · `docs/_log/`(검토 기록·gitignore).
   - 비용 실측: `docs/` 경로 하드코딩 **230건 / 30개 파일** (check-docs.sh 49 · core/README 22 · CLAUDE.md 13 · requirements-intake 11 · spec-verify-loop.js 10 · intent-capture 10 · decision-log/pack.yaml 9 · 나머지 106).
   - 팩 5종 `pack.yaml` 의 `dst` 경로 동반 변경 + 기존 프로젝트 마이그레이션 스크립트 필요.
   - ⚠️ **폴더 이름을 새로 발명하지 말 것.** `glocal-ai-docs` 에 이미 조직 SI 산출물 표준(`0_검토(RE)` `1_관리(MG)` `2_분석(AN)` `3_설계(DE)` `4_구현(IM)` `5_내부검증(VE)` `6_오픈준비(OR)`)이 있다. MG=사업관리, AN·DE=설계로 대응되므로 그 관례에 맞추는 안을 먼저 검토한다.
3. **3단계 — `handoff-commit` 스킬 신설.** `docs/spec/` 만 diff 로 읽고 변경 REQ·SCR·FEAT ID 를 추출해 커밋 메시지·핸드오프 지시문 생성. `pm/` 은 파일명만, `_log/` 는 무시. **토큰 절감은 여기서 실제로 생긴다** — 폴더만 나눠서는 줄지 않는다.
   - 함께: `planning-coach` 상태 수집 버킷 분리(`_log/` 미열람), `planning-start` 3버킷 세팅, `check-docs.sh` 버킷 위반 검사.
4. **남은 중복 2건** (1단계 범위 밖으로 둔 것)
   - 결정(decision)이 물리적으로 4곳에 흩어짐 — 규칙은 정리됐고 **2단계 폴더 이동으로 해소**된다.
   - 진입 문서 4종(`CLAUDE`·`README`·`SETUP`·`사용설명서`) 역할 중복 — 2026-06-24 에 한 번 정리했으나 재발 감시 기계 검사가 없다. 3단계 후보.

## 2026-07-14
- 제품명 **ReleaseKit/릴리스킷/Release Skills → servicekit** 일괄 전환(추적 코드·문서 전체). README·SETUP·사용설명서 헤더, 원페이저(파일명 `releasekit-onepager.html`→`servicekit-onepager.html` 포함), 토큰 스크립트 표시명(RS→SK). gitignore 파일은 제외.
- 결정: 토큰 스크립트의 세션 경로 `-Claude-releasekit` 은 **지우지 않고 `-servicekit` 과 두 경로 합산**으로 보강 — 폴더 개명으로 옛 세션 기록이 옛 경로에 남아 있어, 바꾸면 이력이 끊기기 때문(uuid 중복 제거로 겹침 안전). PDF `starterkit vs releasekit.pdf` 는 시점 비교 아티팩트라 파일명 보존. 두 스크립트 실행해 옛(06-23~24)+신규(07-13~14) 세션 합산 확인.
- 다음 할 일: github.com/sunmin-oh1022/servicekit 로 커밋(이번 세션 미커밋) · 원페이저 UX 리뷰 개선안(숫자 '5' 충돌·진입점·'3종/4종' 명시) 반영.

## 2026-07-13
- 외부 `norman-ux` 스킬을 `ux-review` 로 이름 바꿔 `.claude/skills/` 에 머지 — Norman을 "이론 #1"로 보존하고 SKILL.md는 이론 중립 방법론으로, references/는 이론 라이브러리(`norman-*` 접두사 + `_index.md`)로 재편. 배포 부산물(.zip/.plugin/.DS_Store) 제외, 권한 600→644 정상화. 원본 폴더 삭제.
- 결정: 스킬 이름을 이론가(norman) 대신 도메인(`ux-review`)으로 잡음 — UX 이론을 계속 추가해도 스킬명·트리거·rules/ux 경계가 안 바뀌게(체크리스트는 이론가별이 아니라 UX 차원별이라 새 이론은 인용만 덧붙음). rules/ux 가 참조만 하고 비어 있던 `ux-flow-review` 자리를 이 스킬 리뷰 모드(개념 층+플로우 층)로 연결(참조 4곳 치환).
- `ux-review` 로 `releasekit-onepager.html`(신규자 안내용) 리뷰 → 개인용 `docs/UX-REVIEW.md` 신설·gitignore 격리(공유 금지). 적용 권장: 숫자 '5' 충돌 해소·진입점 한 줄·'3종/4종' 이름 명시.
- 다음 할 일: 제품명 **ReleaseKit → servicekit** 일괄 변경(범위 확정 후) · 원페이저 리뷰 개선안 반영 · 이번 머지 커밋.

## 2026-06-24
- `spec-verify-loop` 검증 루프 신설 — 도메인/버전 사이클 후 멀티에이전트 교차검증(기계검증+7축 병렬 탐지+적대적 환각 제거→docs/REVIEW.md 누적). Workflow(`.claude/workflows/spec-verify-loop.js`) + 스킬 + AGENTS/methodology/check-docs.sh 등록.
- 결정: 보완은 **탐지·제안만, docs 자동수정 없음**(releasekit "사람=판단/AI=탐지" 경계 준수). 빌드 중 args가 JSON 문자열로 오는 케이스 발견 → 방어 파싱 추가.
- 스모크 테스트(USER, normal): 실제 결함 1건 확정(POL-001이 glossary 닉네임 2–12자 복제 = 단일 진실 위반) → REVIEW.md 기록.
- 다음 할 일: POL-001 단일 진실 위반 수정(범위는 glossary만 보유). 필요 시 🟢 경미 항목 자동 보정 루프로 확장 검토.
- 진입 문서 4종(AGENTS·README·SETUP·사용설명서) 역할 중복 정리 — 단일 진실 배정: Phase 0 빠른 시작=README, 스킬 목록·트리거=AGENTS. SETUP §1은 README로 위임하며 README↔SETUP 순환 참조 제거, SETUP §4 스킬 표(spec-verify-loop 누락 상태)를 AGENTS 가리키는 한 줄로 교체. 사용설명서의 끊긴 참조 `releasekit_workprocess.html`(실존 안 함) 삭제. check-docs.sh ALL GREEN 유지.

## YYYY-MM-DD
- 환경 셋업 체크리스트 완료 (Phase 0)
- (작업 내용 / 결정 / 다음 할 일)

## 2026-09-22 — 영향 분석 입력 준비 연결
- change-impact 스킬에 prepare CLI와 사용 계약 추가. 협업 저장소의 검증 실행부 및 3개 파일 해시 출처 갱신. 설치 캐시 직접 수정 없음.

- v1.2.0 후보: service-manual 선택팩과 작성 스킬, 실제 화면 캡처·HTML 생성·근거 및 배치 검증 추가. 35 tests PASS, 신규 3트랙·기존 재설치 보존 확인. Studio 선택 UI·공식 승인은 후속.


## 2026-10-19 · iOS 매뉴얼 및 미배포 후보

Planning Kit 1.2.3-rc.1 후보 정리: 매뉴얼 재생성 설정, 표지/목차/CSS, 번호↔배지 검사, 네이티브 캡처 근거 규칙. 전체 51 tests PASS. Vocabia iOS 24쪽·40배지 매뉴얼 생성, 재생성 일치. dist/candidates에만 패키지 준비. 공개 배포/푸시/설치 캐시 갱신 없음.


### 2026-10-19 · 매뉴얼 스크린샷 중앙 정렬
그레이 패널 안 가로·세로 중앙 정렬을 공통 CSS와 스킬에 반영. 배지·테두리의 상하 오프셋 보정, 세로/가로/좁은 화면 회귀 검사 및 전체 51 tests PASS. Vocabia centered 출력 24페이지 재생성 동일성 확인. 기존 출력 보존, 1.2.3-rc.1 후보만 갱신, 공개 배포 없음.


## 2026-10-26 · Planning Kit 1.3.0 통합 준비

카카오 AML 세션의 planning-baseline 스킬과 service-manual 1.2.3-rc.1 개선사항을 1.3.0으로 통합. 코드블록 예시 통계 오류 수정. 전체 58 tests, 신규 설치·doctor·문서 점검·기존 사용자 파일 35개 보존·Studio 호환성 통과. dist/candidates/1.3.0에만 패키징하며 공개 배포·푸시·설치 캐시·마켓플레이스 갱신은 보류.

### 2026-10-26 · 1.3.0 로컬 설치 및 소스 커밋
Codex plugin add로 1.3.0 설치·활성화, 설치 파일 161개와 후보 패키지의 바이트 일치 확인. 사용자 요청으로 1.3.0 관련 소스를 main에 커밋·푸시한다. 별도 GitHub Release·태그·공개 설치 패키지 업로드는 수행하지 않는다.

- 2026-10-28: planning-baseline 공통 디자인·문구 및 발행 전 보존 검증을 프로젝트 확정안 기준으로 반영. 제목/설계서 버전은 설정화, 과거 버전과 내부 이력 유지.

- 2026-11-02: 통합 기획 기준서 공통 규칙 반영 — GNB·메뉴 시작선/본문 경계 정렬, 업무명 별칭·코드 검색 보존, 현재 버전 단일 HTML 갱신·명시적 버전업/동결. 원본·생성기·검증·평가 사례 동기화.

- 2026-11-02: 기준서 GNB 범용 기본값을 kakao-AML의 1410px 중앙 컨테이너·좌측30/28px·우측16px로 정정. 화면 왼쪽 고정형과 구분하고 동일 viewport 좌표 비교 규칙 추가.

## 2026-11-02 · 1.3.1 변경 이력 및 소스 커밋
기준서 작업본·동결 규칙, GNB/메뉴 정렬·검색·표시 검증을 릴리스 문서로 정리. 전체 62 tests PASS. 전달 패키지 162개 파일과 설치본 일치 확인. 1.3.1 변경만 커밋·푸시하며 별도 기존 문서 작업과 전달 패키지는 보존.

## 2026-11-25 · 도메인 우선 구조를 킷 표준의 두 번째 형식으로 (Studio 요청 4번)

### 한 일
- `.planning/kit.json` 의 `layout` 선언(Studio 와 같은 계약 v1)을 읽는 `core/scripts/kit_layout.py` 신설. 기준서 스킬에는 같은 내용의 사본을 두고 테스트로 동일성을 본다.
- `kit-install` 이 kit.json 을 다시 쓸 때 관리하지 않는 키(`layout` 등)를 보존한다. 종전에는 알려진 키만 남겨 손으로 적은 선언이 업그레이드 한 번에 사라졌다. `doctor` 가 선언 판독 결과·계약 오류를 보여 준다.
- `check-docs.sh` · `build-index.sh` · `build_baseline.py` 가 선언을 읽는다 — 도메인 폴더(`docs/{DOMAIN}`)별 INDEX 동기화, 도메인 우선 ID(`STR-REQ-001`), 도메인별 BACKLOG·SCHEDULE·DECISIONS·FEAT, `referenceOnly` 제외. 선언이 없으면 종전 경로 그대로.
- `indexing.md` §1.5 두 번째 형식 신설.
- 덤으로 잡은 결함 2건: ① check-docs FEAT 가드의 `… | grep -q` 가 pipefail 아래 SIGPIPE 로 실패해, 결정 로그에 있는 DEC 를 끊긴 참조로 잡고 있었다(Glocal 사본 68건 오판, 실행마다 67~68건으로 흔들림). ② 기준서가 제목에 id 를 달지 않아 문서 안 `#앵커` 링크가 있으면 검증에서 실패했다 — 문서 id 로 범위를 둔 제목 id 를 단다.

### 결정
- kit.json 은 관리 키 외에는 **내용 검사 없이** 보존한다. 계약 검사는 읽는 쪽(kit_layout.py · Studio)이 한다 — 쓰는 쪽이 모르는 키를 지우면 다음 계약 확장 때 같은 사고가 난다.
- 도메인 우선 INDEX 에 기능/비기능 절이 없으면 `| ID |` 첫 표를 교체한다(01_AML 의 도메인 INDEX 모양). 링크 칸은 킷 형식(앵커 포함)으로 통일 — 01_AML 이 킷 build-index 로 돌아오면 링크 칸과 빈 라벨 표기(`—`→`-`)만 바뀐다.
- 기준서 수치는 종전처럼 "언급된 고유 ID" 로 센다. 도메인 우선 화면·흐름은 파일명이 그 문법의 ID 인 것만 센다(루트의 옛 `SCR-001.md` 이동 안내 제외).

### 검증
- 신규 `tests/test_kit_layout.py` 12건 포함 전체 테스트 통과.
- 회귀(선언 없음, 사본): GlocalAICenter·Studio project_sample·01_AML 의 check-docs·build-index 출력이 종전과 같다. 차이는 Glocal 의 위 ① 오판 68건이 사라진 것뿐(155→87). 기준서 수치도 Glocal 에서 종전과 같다.
- 01_AML 사본에 선언을 넣고: 도메인 INDEX 5개 동기화 ✓, 요건 STR 27·KYC 20·RBA 15·ICS 7·SYS 7(Studio 실측과 일치), 기준서 요건 76·화면 19·흐름 6·기능 81. 업그레이드 모의 시 선언 보존, 프로젝트가 고친 두 스크립트는 `.kit-new` 로 보류.
- 01_AML 실제 지적(사본에서 나옴, 프로젝트 쪽 판단): `KYC/FEAT.md` 파생 선언 헤더 없음, `KYC-REQ-073·074` 참조(통합 전 ID로 보임).

### 다음 할 일
- 버전 올림·패키징·배포는 하지 않았다(1.4.0 후보).
- 배포 후 01_AML: kit.json 에 `layout` 선언 → `kit-install core` → `.kit-new` 로 스크립트 되돌림 → `build-index.sh --write` 로 링크 칸 갱신. 원본 작업이라 사용자 확인 후.

### 2026-11-25 · 루트 기본 문서 정리 — CHECKLIST·SHARE 제거
- 근거: 실제 킷 프로젝트 6곳 대조. CHECKLIST 는 6곳 모두 체크 0개(내용도 Core/App 분리 등 코드 프로젝트 기준). SHARE 는 Glocal 만 초기(2026-06)에 쓰고 멈췄고, 나머지는 빈 양식·한 줄 복사본. HISTORY(01_AML·Glocal 실사용)·DEVLOG 는 유지.
- 신규 세팅에 두 파일을 깔지 않는다. Phase 0 은 `rules/methodology/README.md` 요약으로, 외부 공지는 `docs/RELEASE.md` 로 옮겼다. check-docs 필수 골격·gitignore·역할 지도·안내 문구·DEVLOG 훅·build-plugin 검증에서 함께 뺐다.
- 기존 프로젝트 파일은 지우지 않는다. `kit-install core` 가 "더 이상 쓰지 않는 문서"로 알리고, 기준선 기록에서 빼서 사용자가 지워도 doctor 가 '사라진 킷 파일'로 오판하지 않게 했다(`RETIRED_FILES`).
- 검증: 신규 설치 ALL GREEN, 01_AML 사본 업그레이드 시 두 파일 보존+안내+기준선 제거, Glocal 사본 check-docs 차이는 `✓ CHECKLIST.md` 한 줄, verify-upgrade(1.3.1 → 현재) PASS, 전체 테스트 통과.
- 남은 후보(이번엔 안 함): GUIDE·SETUP 은 프로젝트마다 복사되는 킷 사용설명서이고, README 는 킷 소개가 프로젝트 README 로 그대로 남는 곳이 있다.

### 2026-11-25 · 1.4.0 릴리스
- 영향도 판정 **교차 검증 필요**(kit.json `layout` 추가·관리 외 키 보존, check-docs 출력 변화). Studio 수정 없음(be177ef 까지 구조 선언 판독 구현). 근거는 docs/PRODUCT-CONTRACT.md §6·docs/RELEASE-1.4.0.md.
- 패키지 163개 파일, 패키지 안 설치기로 1.3.1 업그레이드 35개 보존·신규 3트랙 ALL GREEN·verify-studio 통과.
- 1.1.0 시절 남은 문서 수정 정리: README-github 이력에 1.1.0~1.2.2 를 바로 넣고, 시작-안내의 '1.1 업데이트 적용' 절을 버전 공통 '업데이트 적용' 절로 바꿨다. 같은 파일이 NFD·NFC 두 이름으로 추적되던 중복 기록(NFD)을 뺐다.

### 2026-11-27 · 결정 로그 core 이동, 게시 기록(PUBLISH-LOG) 신설 — Studio Next 첫날 경험
- 계기: 신규 세팅 프로젝트를 Studio Next 로 열면 lite·large(decision-log 미설치)에서 '기본 문서 없음 — DECISIONS' 가 첫 할 일로 떴다. core 문서(FEAT·BACKLOG·SCHEDULE·behavior)는 이미 DECISIONS.md 를 참조하는데 파일은 팩에만 있었다.
- `docs/DECISIONS.md` 를 decision-log 팩 → core 로 옮겼다(모든 트랙). 팩은 decision-sync 스킬과 meetings/ 만 더한다. 기존 프로젝트는 `kit-install core` 업그레이드에서 없을 때만 새로 받는다(docs/ 는 사용자 내용 — 덮지 않음).
- 게시 기록 `docs/PUBLISH-LOG.md` 형식을 `rules/behavior.md` §3.8 로 정했다. 게시처 무관(Confluence·Notion·메일…), **게시하는 프로젝트만** — core 에 빈 파일을 깔지 않고 처음 게시할 때 생긴다. confluence-sync 는 게시 성공 시 `scripts/publish_log.py` 로 한 줄을 남긴다(dry-run 제외).
- Studio Next 짝 변경: 킷 표시(.planning/kit.json)+REQ.md 만 있는 새 프로젝트 인식, 첫 요건 할 일, 기울임 예시 ID 를 끊긴 참조에서 제외, PUBLISH-LOG 판독, 기록 없으면 공유 단계 '해당 없음'.
- 검증: 전체 테스트 77건 통과(신규 3건), 신규 standard+confluence-sync doctor·check-docs ALL GREEN, publish_log 로 한 줄 남긴 뒤 Studio 스캔에서 공유 단계 partial·게시 뒤 변경 0.

### 2026-11-27 · 1.4.1 릴리스
- 영향도 판정 **교차 검증 필요**(DECISIONS core 이동, 선택 문서 PUBLISH-LOG 형식 추가). Releasekit Studio 수정 없음, Studio Next 는 alpha.3 에서 판독 추가. 근거는 docs/PRODUCT-CONTRACT.md §3.3·§6·docs/RELEASE-1.4.1.md.

## 2026-11-27 · 사용자-facing 제품명을 Planning Kit 으로 통일
- 표기가 셋으로 갈려 있었다: Releasekit Plugin(1.0.0 공식·계약·빌드 검사·Studio 문구) · PlanningKit Plugin(plugin/README 본문·루트 README·1.2.x 노트) · Planning Kit(1.2.3~ 노트·세미나 가이드·Studio 일부). 최근 쓰임과 기술 ID `planning-kit` 에 맞춰 **Planning Kit** 으로 정했다. "기획 코치"는 이름이 아니라 역할 설명으로 남긴다.
- 바꾼 곳: 제품 계약 §1(변경일·옛 이름 기록 원칙 포함), build-plugin 계약 제목 검사, plugin/README·README-github 제목, 시작-안내 제목과 낡은 "1.0.1" 안내, 루트 README, obsidian 계약 노트.
- 고치지 않은 곳: 지난 릴리스 노트·변경 이력·DEVLOG 의 옛 이름(그때의 사실), 루트 README 의 2026-08-29 상태 절.
- 남은 일: Releasekit Studio 화면 문구("Releasekit Plugin 1.x로 세팅된 프로젝트" 등)는 Studio 저장소 작업.

## 2026-11-27 · build-index 가 프로젝트 양식 목차를 덮던 결함
- 01_AML 에 1.4.1 을 적용하다 발견. 구조 선언 프로젝트에서 '## 기능 요건' 절이 없는 INDEX 는 `| ID |` 로 시작하는 첫 표를 킷 표로 바꿨는데, RA 처럼 원문 링크·우선순위만 둔 목차까지 바꿔 칸이 사라졌다(적용 직후 되돌림, 원본 손실 없음).
- 이제 머리글이 킷 양식과 같은 표만 바꾸고, 다른 양식만 있는 INDEX 는 `!` 로 알리고 건드리지 않는다. 테스트 `test_6_build_index_leaves_project_format_index`.

### 2026-11-27 · 1.4.2 릴리스
- 제품명 통일(b64f440)과 build-index 수정(ebba3a4)을 1.4.2 로 묶었다. 영향도 교차 검증 필요 — 계약 제목을 Studio 호환성 검사가 보므로. Studio 는 0740bb9 부터 두 제목을 받아 수정 없음.
- 패키지 167개 파일, 패키지 안 설치기로 1.4.1 업그레이드 34개 보존·신규 3트랙·verify-studio 통과.

## 2026-11-27 · Studio 교차 검증을 Studio Next 기준으로
- 옛 Releasekit Studio 를 더 이상 업데이트하지 않기로 해, `tests/verify-studio.mjs` 를 Studio Next 의 `core/scan.mjs` 로 다시 썼다. 신규 3트랙(산출물 0·기본 문서·첫 할 일·코치 기록), 업그레이드 프로젝트(REQ·POL·SCR), 구조 선언(layout) 판독을 계약 기준으로 본다.
- 처음 돌리자 Studio Next 가 킷 예시 SCR-001·FLOW-001 을 산출물로 세는 계약 차이(§3.3)가 나왔다. Studio Next 에서 고쳤다(옛 Studio 와 같은 '채우지 않은 예시' 판정).
- 제품 계약 §5 체크리스트에 실행 방법과 기준 변경을 적었다.

## 2026-11-30 · 화면설계서 프로젝트 개요 페이지 삭제
- 사용자 결정: 화면설계서에 프로젝트 개요(summary) 페이지를 쓰지 않는다. 템플릿에서 .summary 페이지·스타일을 지우고, 개요에만 있던 플레이스홀더 13종(PROJECT_NAME_EN·GOAL_*·PERIOD·PHASES·DEV_FORM·RESOLUTION·ENVIRONMENT·INTEGRATIONS·REQ_SOURCE·API_SOURCE)을 pack.yaml·INSTALL·SETUP 에서 뺐다. 페이지 순서 안내는 '표지 → 개정이력 → IA …'.
- 같은 날 시도한 dkt 표지 교체와 (오해로 진행한) 개정이력 페이지 삭제는 사용자 요청으로 되돌렸다. README 의 지난 산출물 기록(10p·14p)은 그때의 사실이라 그대로.
- 같은 날: 표지 아래 흰 줄 수정 — build-pdf.sh 가 쪽 높이에 0.4mm 여유를 붙여 노란 표지 아래가 흰 줄로 보였다. 템플릿 .cover 에 인쇄 전용 outline(2mm, 배경색)을 둘러 채움. 레이아웃·쪽 나눔 영향 없음.

### 2026-11-30 · 1.4.3 릴리스
- 화면설계서 개요 페이지 삭제·표지 흰 줄 수정(f6605fe)을 1.4.3 으로 묶었다. 제품 계약 영향 없음(designspec 템플릿·안내만).
- 패키지 168개 파일(RELEASE-1.4.3.md 추가), `dist/planning-kit-1.4.3.plugin` SHA256 a43970fe861382ffbbbadd899659b43626c577b1cc77ef2404b5fc029f1d8958. 패키지 안 설치기로 1.4.2 업그레이드 34개 보존·신규 3트랙 통과, 업그레이드 후 템플릿에 개요 페이지 없음.

## 2026-12-16 · service-manual 팩 1.1.0 — 받은 스크린샷으로 작성
- 계기: 실제 프로젝트에서 사용자·관리자 콘솔 매뉴얼 2권을 '담당자가 개발 서버에서 찍어 준 캡처'로 만든 방식을 팩에 되돌려 넣음(사용자 요청 · 기존 팩 보강 선택).
- `scripts/prepare-screenshots.py` 신규: 받은 캡처를 1배율 좌표로 자르기·모자이크(자르기 전)·배지(box/point)→0~1 marks, 원본 해시·capture_id 기록한 새 config 생성. `--audit` 로 중복 바이트·폭이 다른(일부만 잘린) 파일 사전 점검. Pillow 필요(빌드기는 표준 라이브러리 유지). 원본·기존 출력 덮어쓰기 거부, 자른 범위 밖 mark·닿지 않는 redact·번호 불연속은 오류.
- `scripts/bundle-manual.py` 신규: 빌드 결과를 CSS·JS·이미지 내장 단일 HTML로 묶음(전달용 사본, 기존 파일 거부).
- `build-manual.py`: `closing`(마무리 '감사합니다' 쪽, 기본 없음·목차 제외·쪽수 반영), 예약 페이지 id(cover·contents·search·result·closing) 검사, inventory `region`(selector 대신 화면 영역) 허용. `manual.js`: 크기 0 mark(point)는 점선 상자 숨김.
- 문서: README·INSTALL·manual-kit/README 사용법, rules/methodology 에 받은 캡처 기준(개인정보 모자이크 대상·배경/경계 확인·테스트 데이터 자르기)·수정 요청 반영 시 함정(페이지 삭제 연결 문장, 제목 변경 시 nav_title, 콘솔 간 동기화)·전달 기준, SKILL.md(팩·plugin 동일) 1.4.0.
- 검증: test_service_manual 34(기존 21 + 신규 13), 전체 91 통과, runtime smoke 통과. 실제 캡처 1장으로 audit→prepare→check→build→bundle→렌더 확인(점/상자 배지·마무리 쪽).
- 릴리스(플러그인 버전·dist)·커밋은 하지 않음.

### 2026-12-16 · 1.4.4 릴리스
- service-manual 팩 1.1.0(62a34dc — 받은 스크린샷 작성·마무리 쪽·단일 파일 묶기)을 1.4.4 로 묶었다. 제품 계약 영향 없음(팩 ID·kit.json·status.json·check-docs 출력 동일, 매뉴얼 config 선택 필드만 추가).
- 패키지 172개 파일(RELEASE-1.4.4.md·신규 스크립트 2·예시 1 추가), `dist/planning-kit-1.4.4.plugin` SHA256 33df918ef55f207dc3af3aaa140d8e7e64d4c7e84cf9d46999c5e13735cc5b70. 패키지 안 설치기로 1.4.3 업그레이드 34개 보존·신규 3트랙 통과. 1.4.3 으로 설치한 service-manual 팩을 1.4.4 로 재설치 시 사용자 config 보존·신규 스크립트 설치·SKILL/작성 기준 갱신 확인.

## 2026-12-29 · 운영 프로젝트에서 다듬어진 작업 방식 되돌려 넣기 — 1.5.0 준비
- 계기: 여러 도메인·여러 세션으로 운영 중인 프로젝트(01_AML) 세션이 킷에 없는 형상을 후보 13건으로 정리해 보냈고, 킷 1.4.4 와 대조해 5건(병렬 세션 빌드 가드 · 동기화 기록 · 화면설계서 쪽 번호와 다시 만드는 시점 · 화면 검사 시점 · 공유 문서에는 정해진 것만)을 사용자 승인으로 채택했다. 운영 프로젝트 파일은 읽기만 했다.
- automation-hooks 1.1.0: `build-guard.py`(PreToolUse·Bash) · `scripts/build-owner.sh` · `.claude/build-guard.json` · `rules/methodology/parallel-sessions.md`. 운영 프로젝트의 훅은 빌드 스크립트 이름이 정규식에 박혀 있어, 막을 명령을 설정 파일(`block`)로 뺐다. 기본값은 킷의 화면설계서 빌드뿐. 등록이 없으면 통과. 차단 방식은 기존 훅과 같은 exit 2 + stderr.
- designspec 1.2.0: `scripts/designspec-pagenum.py`(넣기·`--check`). 운영 프로젝트는 node 모듈이었으나 킷 designspec 스크립트가 파이썬 표준 라이브러리라 그쪽으로 옮겼다. 규칙·절차 A 체크리스트·스킬에 쪽 번호 확인과 동기화 기록 단계 추가.
- core: `behavior.md` 3.5(동기화 기록)·3.8(정해진 것만 싣는다)·§4(화면 검사 시점), `templates.md` ⑤ 동기화 기록 양식.

### 결정
- **`check-docs.sh` 는 건드리지 않았다.** 쪽 번호 검사를 §8 에 넣으면 기존 화면설계서가 있는 프로젝트가 업그레이드 즉시 실패하고, 출력이 바뀌어 제품 계약 교차 검증 대상이 된다. 도구 자체의 `--check` 와 절차 A 체크리스트로 둔다 → 영향 없음 판정.
- **쪽 번호를 빌드에 끼우지 않았다.** `build-designspec.py` 는 "문서를 고치지 않는다"가 계약이다. 번호 넣기는 사람이 부르는 별도 명령.
- **이미 설치된 automation-hooks 에 훅을 자동 등록하지 않았다.** 설치기는 설치된 팩의 settings 병합분·안내 줄을 보존한다(1.1.0 결정). 그 정책을 바꾸지 않고 INSTALL·릴리스 문서에 제거 후 재설치를 안내했다.
- 미룬 것: 화면 유형 대장, 공통기준서 생성 장(planning-baseline 대조 선행), 캡처 기반 설계서 생성, Q&A 시트·위키·주간보고 규칙.

### 검증에서 나온 것
- 템플릿 사본에 돌리자 **주석 안 예시 쪽까지 번호가 매겨져** 전체 쪽수가 틀렸다(6쪽으로 셈, 실제 2쪽). 주석 구간을 건너뛰게 고침.
- GlocalAICenter 화면설계서 복사본 3종을 렌더하자 **번호가 두 번 찍혔다** — 이 프로젝트는 이미 `<div class="pageno">N / 전체</div>` 를 손으로 넣어 쓰고 있었다. 그 형식이 있으면 유지한 채 번호만 다시 매기고 `--check` 도 인정하게 고침. 복사본 3종(11·24·37쪽) `--check` 통과, 다시 실행해도 바이트 동일. 원본은 건드리지 않았다.
- 전체 108 tests 통과(신규 17: build-guard 9, pagenum 8). `build-plugin --check` 178개 파일. `verify-upgrade.py` 1.4.4 → 1.5.0 사용자 파일 34개 보존·신규 3트랙 ALL GREEN. 업그레이드본은 훅 파일은 들어오고 settings 등록은 안 됨(안내대로), 제거 후 재설치하면 등록됨을 확인. 설치본에서 담당 등록 → 다른 세션 빌드 차단(exit 2)·담당 세션 통과·해제 확인.
- 확인하지 못한 것: 훅이 받는 `session_id` 와 `build-owner.sh` 가 쓰는 `CLAUDE_CODE_SESSION_ID` 가 같은 값인지는 운영 프로젝트의 사용 실적에 기대며 이번에 실제 두 세션으로 재현하지 않았다. Cowork 처럼 이 환경 변수가 없는 곳에서는 `claim` 이 등록을 거절한다.
- 패키징(dist)·커밋은 하지 않음.

### 2026-12-29 · 1.5.0 릴리스
- 여러 세션 빌드 가드·화면설계서 쪽 번호·동기화 기록(9b30b95 — automation-hooks 1.1.0, designspec 1.2.0, core 규칙)을 1.5.0 으로 묶었다. 제품 계약 영향 없음(팩 ID·kit.json·status.json·check-docs 출력 동일).
- 패키지 178개 파일(RELEASE-1.5.0.md·훅 1·설정 1·스크립트 2·규칙 문서 1 추가), `dist/planning-kit-1.5.0.plugin` SHA256 1ee6c982b9e562ae5387789a3601a727e1e82560d6d8b05f31e032204f5cab50. 패키지 안 설치기로 1.4.4 업그레이드 34개 보존·신규 3트랙 통과, 신규 설치본에 빌드 가드 훅·쪽 번호 도구 설치 확인. 전체 108 tests 통과.
