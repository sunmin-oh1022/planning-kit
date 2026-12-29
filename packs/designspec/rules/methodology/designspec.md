# designspec.md — 화면설계서 제작 방법론 (rules측 진입점)

> 화면설계서(`*.designspec.html` → PDF)는 docs(SSOT)를 시각화한 **파생물**이다.
> 제작 컨벤션의 단일 진실 = [`prototype/designspec-guide.md`](../../prototype/designspec-guide.md) (재사용 킷, 레이아웃·CSS 고정값·빌드 상세).
> 본 문서는 **rules측 진입점** — '언제·어떤 순서로·어떤 규율로' 만드는가. 상세 제작법은 가이드로.

## 1. 산출물 관계 (단일 진실)
```
프로토타입(동작 검토)  →  docs(SSOT)  →  화면설계서(파생물)
   먼저 바뀔 수 있음      단일 진실        docs를 시각화
```
- **프로토타입** = 탐색·검토용 동작 HTML. 화면별 단위(`[D] 프로토타입_vX.Y.html`).
- **docs** = REQ·IA·POL·glossary·SCR·TC·FLOW. 모든 사실의 단일 진실.
- **화면설계서** = 도메인 멀티페이지(`[D] 화면설계서.designspec.html` → `_vX.Y.pdf`). docs를 mockup·정의·IA·권한표·용어로 시각화.

**핵심 규칙: 프로토타입에서 화면설계서로 바로 가지 않는다.** 새 요건·용어·정책은 반드시 docs를 경유한다([change-management.md](./change-management.md) 절차 A).

## 2. 문서 구조 (페이지 순서 — 가이드 §2 단일 진실)
표지 → **개정 이력(★기획자 직접 관리)** → IA → 공통 정의(권한·표시·메시지) → 화면별 2페이지.
- 화면 page1 = 목업 70% + Description 30%(번호 뱃지 ❶~ 1:1).
- 화면 page2 = 표준 5섹션 고정 순서: 기본 정보 → 컴포넌트 액션 정의 → 유효성·메시지 정의 → 상태 매트릭스 → 플로우.

### 쪽 번호 — 필수 (1.2)
- 모든 쪽 오른쪽 아래에 `p. N / 전체`를 보인다. 표지를 포함해 첫 쪽이 1이고, IA 표·개정 이력의 쪽 참조(`p.N`)와 같은 번호다.
- 손으로 적지 않는다. `python3 scripts/designspec-pagenum.py "prototype/[D] 화면설계서.designspec.html"` 이 넣는다. 쪽을 넣거나 뺀 뒤에는 다시 실행한다(여러 번 실행해도 결과가 같다).
- 확인: `python3 scripts/designspec-pagenum.py --check` — 라이브 화면설계서 전부를 보고, 번호가 빠졌거나 어긋나면 종료 1. PDF 빌드 직전에 확인한다.
- 이미 `<div class="pageno">N / 전체</div>` 로 쪽 번호를 넣어 쓰던 화면설계서는 그 형식을 유지한다 — 도구가 번호만 다시 매기고 두 번 찍지 않는다.
- 동결본(`_vX.Y.html`)·`.baseline/` 은 고치지 않는다. 이미 배포한 버전에는 번호를 소급해 넣지 않는다 — 릴리스 컷 전에 라이브에 넣으면 라이브와 동결본이 달라져 컷 검증(md5)이 실패한다. 다음 버전 라인을 연 뒤에 넣는다.

### 다시 만드는 시점 — 요청할 때만 (1.2)
- 화면설계서와 그 PDF는 **문서·프로토타입 수정 작업 중에 같이 다시 만들지 않는다.** 프로토타입 수정과 docs 동기화를 마친 뒤 기획자가 따로 요청할 때 만든다([change-management.md](./change-management.md) 작업 리듬 §4 트랙 2).
- 그 전에 검사가 "화면설계서가 낡았다"는 이유로만 실패하면 다시 만들지 않고 **의도한 실패로 보고한다.**
- 하위 에이전트·다른 세션에 일을 나눌 때도 "화면설계서는 건드리지 않는다"를 함께 전한다.
- 오래 두었다 다시 만들면 프로토타입의 화면 id·예시 데이터가 그사이 바뀌어 어긋남이 한꺼번에 나온다. 프로토타입에서 화면·팝업의 id 를 바꾸거나 지운 변경은 '알려진 미반영'에 **id 와 함께** 적어 둔다.

## 3. 버전·형상 관리 (★ 본 방법론의 핵심 규율)
화면설계서는 버전을 타는 배포 산출물이다. 두 작업을 **혼동하지 않는다**:

| 작업 | 무엇 | 스킬 | 규칙 |
| --- | --- | --- | --- |
| **절차 A · 버전 업데이트** | docs 동기화 후 화면설계서 파생 | `designspec-version-update` | [change-management.md](./change-management.md) 절차 A |
| **절차 B · 릴리스 컷** | 배포 후 다음 버전 라인 분기·동결 | `release-cut` | 절차 B + `scripts/release-cut.sh` |

### ⚠️ 버전 라벨 치환 규칙 (블랭킷 치환 금지)
designspec의 `vX.Y`를 일괄 치환하면 역사 기록·화면 상태가 깨진다. **올릴 3종**(커버 칩·푸터 토큰·프로토타입 참조)과 **보존 4종**(상태 칩 `vX.Y · 개정`·인라인 역사 기록·파생 출처 주석·개정 이력 표)을 구분한다. 상세는 [change-management.md](./change-management.md).

## 4. 자동화·검증
- 버전 라인 개시: `bash scripts/release-cut.sh <DOMAIN> <from> <to>`
- PDF 빌드: `bash prototype/build-all.sh vX.Y`
- 쪽 번호: `python3 scripts/designspec-pagenum.py [--check] [FILE…]`
- 정합성: `bash scripts/check-docs.sh` §8(화면설계서 버전 정합 — baseline 무결성·버전 라벨 정합)

## 5. 사람 / AI 경계
- 사람(기획자) = 개정 이력 표 행, 실제 개정 화면의 상태 칩, 카피·콘텐츠, 푸터 날짜 확정, 배포 결정.
- AI = docs 동기화, 라벨 치환(3종 한정), 동결·baseline 검증, PDF 빌드, 정합성 검증.

## 참고
- 제작 컨벤션 상세(레이아웃·CSS·빌드) → [`prototype/designspec-guide.md`](../../prototype/designspec-guide.md)
- 파일명·버전 매핑(프로토타입 ↔ 화면설계서) → [`prototype/README.md`](../../prototype/README.md)
- 형상 관리 절차 A/B → [change-management.md](./change-management.md)

## 1.1 팝업·배포 검사
팝업 원본 명세는 `rules/methodology/popup-spec.md`, 대조와 검사 실행은
`prototype/popup-audit-guide.md`를 따른다. 팝업마다 목업과 상세 명세를 연결한다.
복잡한 팝업은 화면과 같은 목업/상세 페이지를 추가하고 단순 확인창은 부모 화면에 인라인으로
정의할 수 있다. 어느 쪽이든 진입·필드(N/A 가능)·버튼·검증·결과·상태와 근거가 필요하다.
일상 검사와 배포 준비 검사는 분리하며 기존 문서의 자동 변환은 하지 않는다.
