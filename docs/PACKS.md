# PACKS.md — 팩 카탈로그

> 각 팩의 상세 설치·의존성·주입 슬롯 명세. 팩은 `core/`에만 의존하고, 서로 의존하지 않는다.

## designspec

**목적** — 화면설계서(HTML → PDF) 파이프라인 + 형상관리(절차 A: 버전 업데이트 · 절차 B: 릴리스 컷).

**설치되는 것**
- `rules/methodology/change-management.md` · `designspec.md`
- `.claude/skills/release-cut/` · `.claude/skills/designspec-version-update/`
- `prototype/` (템플릿·build-*.sh·화면설계서-가이드.md)
- `scripts/release-cut.sh` · `scripts/designspec-pagenum.py`(쪽 번호 넣기·확인, 1.2.0~)

**주입 슬롯** (core 파일에 다음이 추가됨)
- `CLAUDE.md` → `PACK-SLOT:rule-index`에 designspec.md 링크 추가
- `CLAUDE.md` → `PACK-SLOT:skills`에 스킬 2종 목록 추가

**활성화 자동 감지** — `core/scripts/check-docs.sh`의 §8("화면설계서 버전 정합")은 `prototype/*.designspec.html`이 존재하면 자동 실행. 팩 설치가 곧 활성화.

## spec-verify

**목적** — 마감 전 문서 셀프 검토 자동화. 단일 패스(spec-self-review) + 멀티에이전트 교차검증(spec-verify-loop) + 의도 캡처(intent-capture).

**설치되는 것**
- `.claude/skills/spec-self-review/` · `spec-verify-loop/` · `intent-capture/`
- `.claude/workflows/spec-verify-loop.js`
- `docs/REVIEW.md` (검토 기록 템플릿)

**주입 슬롯**
- `CLAUDE.md` → `PACK-SLOT:skills`에 스킬 3종 목록 추가

## ux-review

**목적** — 화면·플로우에 이론 기반(Norman·UCSD·감성디자인) UX 검토.

**설치되는 것**
- `.claude/skills/ux-review/` (SKILL.md + references/*)
- `docs/UX-REVIEW.md` (개인 로그 템플릿 — .gitignored)

**주입 슬롯**
- `CLAUDE.md` → `PACK-SLOT:skills`에 ux-review 스킬 추가
- `core/rules/ux.md`의 "마감 전 사용성 점검" 행을 이 스킬 링크로 교체

**의존** — `core/rules/ux/flows/`가 있어야 플로우 층 리뷰 활성.

## decision-log

**목적** — 의사결정 상태의 단일 진실 유지. 회의록·일정 변경·논의 기록(원본)과 결정 상태(로그)를 분리해, 결정이 났는데 산출물이 낡는 문제를 차단.

**설치되는 것**
- `docs/DECISIONS.md` (결정 로그 템플릿 — ID·상태·P·내부/외부·결정권자·기한·근거)
- `docs/meetings/README.md` (회의록 불변 원본 보관 규칙 — `YYYY-MM-DD_제목.md`)
- `.claude/skills/decision-sync/` (회의록 → 로그 동기화 스킬)

**주입 슬롯**
- `CLAUDE.md` → `PACK-SLOT:skills`에 decision-sync 스킬 추가

**운영 원칙** — 회의록마다 추적표를 두지 않는다(빈 표 방치 방지). 소비자(대시보드·보고서)는 DECISIONS.md 한 파일만 읽는다. `ROADMAP.md` §6은 이 로그의 미러로 강등.

**권장 연동** — `spec-verify`의 REVIEW.md에서 나온 🔴 결정 필요 항목도 DECISIONS.md에 등재(REVIEW=발견 기록, DECISIONS=상태). 팩 간 직접 의존은 없음.

## automation-hooks

**목적** — 위험 동작 차단·여러 세션 빌드 가드·자동 정합성 검증·DEVLOG 유도를 훅으로 강제.

**설치되는 것**
- `.claude/hooks/pre-danger-guard.py` · `post-edit-check.py` · `stop-devlog.py` · `build-guard.py`(1.1.0~)
- `.claude/build-guard.json`(막을 빌드 명령) · `scripts/build-owner.sh`(빌드 담당 등록) · `rules/methodology/parallel-sessions.md` (1.1.0~)
- `.claude/settings.json`에 훅 배선 (기존 파일 있으면 병합)

**주입 슬롯**
- `CLAUDE.md` → `PACK-SLOT:hooks`에 훅 4종 설명 추가
- `CLAUDE.md` → `PACK-SLOT:rule-index`에 parallel-sessions.md 링크 추가

**주의** — `pre-danger-guard.py`는 designspec 팩의 형상관리 불변식(동결본·`.baseline/` 보호)을 검사. designspec 팩이 없어도 동작하지만 실효성은 designspec 팩과 함께일 때 최대.

## confluence-sync

**목적** — 로컬 docs를 Confluence 위키에 동기화.

**설치되는 것**
- `scripts/sync.sh` · `sync_confluence.py` · `requirements.txt`
- `.env.confluence.example`

**주입 슬롯** — 없음 (독립 유틸)

**주의** — Python + `confluence-python-lib` 필요. `.env.confluence.local`에 API 토큰 설정 필요.

---

## 팩 간 의존 매트릭스

| ↓의존 · 의존→ | core | designspec | spec-verify | decision-log | ux-review | hooks | confluence |
| --- | :-: | :-: | :-: | :-: | :-: | :-: | :-: |
| designspec | ✅ | — | | | | (권장) | |
| spec-verify | ✅ | | — | (권장) | | | |
| decision-log | ✅ | | | — | | | |
| ux-review | ✅ | | | | — | | |
| automation-hooks | ✅ | | | | | — | |
| confluence-sync | ✅ | | | | | | — |

**원칙**: 팩은 core에만 의존. 팩끼리는 서로 몰라야 함(권장 연동은 core 문서에서 안내).
