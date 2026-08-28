---
tags:
  - planning-kit
  - 구조
  - 계약
---
# Studio 인계 계약

> **현재 단일 진실:** [`docs/PRODUCT-CONTRACT.md`](../../docs/PRODUCT-CONTRACT.md).
> 이 노트는 v0.5.0~v0.5.1에 확정한 두 JSON 파일의 배경을 남긴다. 제품명·문서 구조·팩 ID·검증 출력·릴리스 영향도는 위 제품 계약에서만 갱신한다.

## 설계 원칙
**읽는 쪽이 플러그인 설치 경로를 뒤지지 않는다. 프로젝트 폴더만 읽으면 된다.** 제품 표시명은 Releasekit Plugin, 기술 ID는 `planning-kit`이다.

## 두 파일
| 파일 | 쓰는 주체 | 단위 | 커밋 |
| --- | --- | --- | --- |
| `.planning/kit.json` | `kit-install` | 설치 시점 | ✅ 공유 |
| `.planning/status.json` | `planning-coach` **하나만** | 브리핑 직후·세션 종료 시 | ❌ 로컬 전용 |

## kit.json — 구성 기록
어떤 킷 버전·어떤 팩으로 세팅됐는지. `core`가 만들고 `pack`이 누적. **각 명령이 성공한 뒤에만** 기록하므로 부분 성공도 사실대로 남는다. → [[프로젝트가 자기 구성을 기록한다]]

## status.json — 브리핑 기록
코치가 방금 말한 **지금 단계 · 다음 할 일 · 지금 할 수 있는 것**. 외부 도구가 이걸 읽어 **코치와 같은 말**을 표시한다.

주요 필드:
- `stage` — `definition` / `requirements` / `screens` / `prototype` / `delivery`. 코치의 **결정 트리와 짝**.
- `nextAction.userText` + `why` — 인계 버튼 라벨이자 다음 턴 입력. **명령형 완성 문장** → [[인계 문구는 명령형 완성 문장으로]]
- `canDoNow[]` — 최대 3개
- `openDecisions` · `session.summary` · `plugin.version`(kit.json에서 읽음)

## 불변식 4가지
1. 쓰는 주체는 **planning-coach 하나**.
2. 형식은 **스크립트가 보장**(지시문 아님) → [[형식은 지시문이 아니라 스크립트로 강제한다]]
3. **원자적 교체** — 읽는 쪽이 반쪽 파일을 보지 않는다.
4. **없어도 동작한다** — 상대는 자체 판정으로 폴백. 기록 실패는 사용자 흐름을 막지 않는다.

## 관련
[[gitignore 디렉터리 제외는 예외를 무효화한다]] · [[기록 파일 역할 지도]]
