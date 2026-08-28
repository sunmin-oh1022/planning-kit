# planning-kit — 설치 결정 가이드

> "우리 프로젝트는 core만 필요? core + designspec? 풀스택?" 을 3분 안에 정하는 가이드.

> 제품 형상·Releasekit Studio 연동·Plugin 릴리스 영향도 판정은 [`PRODUCT-CONTRACT.md`](./PRODUCT-CONTRACT.md)를 따른다.

## 1. 항상 설치 — `core`

기획 방법론(5대 원리·6 Phase)·9개 문서 템플릿·기본 규칙·정합성 스크립트. planning-kit을 쓰는 이상 core는 무조건 설치.

## 2. 팩 선택 — 3가지 프로파일

### Profile A · 최소 (`core`만)
- 소규모 개인 프로젝트, 아이디어 검증 단계
- 화면설계서·PDF 배포·훅 자동화 모두 불필요
- 결과: docs 템플릿과 방법론만 얻고 자유롭게 진행

### Profile B · 실무 표준 (`core` + `designspec` + `spec-verify`)
- 팀 프로젝트, 화면설계서 v0.1 → v0.3 반복 배포
- 마감 전 문서 셀프 검토 자동화 필요
- 대부분의 실전 프로젝트가 여기에 해당

### Profile C · 풀스택 (`core` + 팩 전부)
- 훅으로 위험 동작을 기계 강제
- Confluence 위키 연동
- 이론 기반 UX 리뷰까지 자동화
- 대규모·규제 산업·품질 요구가 높은 프로젝트

## 3. 결정 트리 (질문 6개로 확정)

```
1. 화면설계서를 PDF로 반복 배포하나?
   Yes → designspec 팩
   No  → skip

2. 문서 마감 전 셀프 검토를 도구로 돌리고 싶나?
   Yes → spec-verify 팩
   No  → skip (수동으로 Phase 2 프롬프트 사용)

3. UX 검토에 이론(Norman·UCSD 등) 근거가 필요하나?
   Yes → ux-review 팩
   No  → skip

4. 위험 동작(버전 라벨 블랭킷 치환·동결본 변경 등)을 기계로 막고 싶나?
   Yes → automation-hooks 팩 (designspec 팩과 함께 쓸 때 실효 최대)
   No  → skip

5. Confluence 위키에 문서를 동기화하나?
   Yes → confluence-sync 팩
   No  → skip

6. 요건이 200개+ 또는 도메인이 3개+ 예상되나?
   Yes → core에 이미 포함된 rules/methodology/indexing.md 를 조기에 읽기
   No  → 소·중규모 ID 체계로 시작 (REQ-### → SCR-### → TC-###)
```

## 4. 팩 상세 명세

→ [`PACKS.md`](./PACKS.md)

## 5. 설치 후 확인

```bash
# core만 설치했을 때
bash scripts/check-docs.sh           # §1~7 실행, §8은 자동 스킵

# core + designspec 설치했을 때
bash scripts/check-docs.sh           # §1~8 모두 실행 (prototype 감지)
bash prototype/build-all.sh v0.1     # PDF 빌드

# core + spec-verify 설치했을 때
# .claude/skills/spec-self-review 트리거 → docs/REVIEW.md 생성
```
