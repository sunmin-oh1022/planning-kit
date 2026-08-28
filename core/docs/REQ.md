# REQ — 요구사항 정의서  [③ 가이드]

> 기능·비기능 요건을 우선순위와 함께. 화면·정책·테스트와 ID로 추적.
> 우선순위 = MoSCoW: Must / Should / Could / Won't(이번 제외)
> **규모가 커지면(REQ 50개+) 도메인 분할로 전환 — 가이드: `rules/methodology/indexing.md`**

## 어디에 무엇이 있나
| 단계 | 사용 위치 |
| --- | --- |
| 소규모 (REQ ≤ 50, 단일 `REQ-###`) | 본 파일의 표를 그대로 사용 |
| 중간 (REQ 50~200) | 본 파일 표 + 항목마다 `### REQ-###` 헤더 규약 도입 → INDEX.md 손 유지 |
| 대규모 (REQ 200+) | 도메인별 분할 (`domains/{도메인}/REQ.md`) + 마스터 [INDEX.md](./INDEX.md) + 라벨 사전 `_labels.md` |

분할 시점·임계값은 `rules/methodology/indexing.md` § 3 참조. 본 파일은 어느 시점에든 **진입 가이드** 로 남는다.

## 항목 헤더 규약 (필수 — INDEX 자동화의 전제)
본문에 항목을 추가할 때 다음 헤더 + 메타 라인을 둔다:
```markdown
### REQ-001 — 키워드 검색
- status: approved · priority: must · milestone: mvp · owner: @sunmin
- labels: #performance
- related: SCR-001, POL-001, TC-001
- 수용: 검색어가 2자 이상인 경우, 시스템은 0.3초 이내에 결과 목록을 노출해야 한다.
- 수용: 검색 결과가 0건인 경우, 시스템은 빈 상태 안내와 추천 검색어를 표시해야 한다.
```
- `status`: draft / reviewed / approved / implementing / done / deprecated
- `labels`: `_labels.md` 에 등록된 것만
- `related`: 연결된 SCR·POL·TC ID (공백 후 쉼표 구분)
- **`수용:` — 수용 기준. 항목마다 최소 1줄.** 문형은 `[조건]인 경우, 시스템은 [동작]해야 한다.`
  (또는 `[선행조건]이면, 시스템은 …`) — 규칙과 이유는 `rules/methodology/templates.md` ★ 수용 기준 문형.
  이 줄이 곧 TC 의 Given–When–Then 이 된다. `scripts/check-docs.sh` 가 문형 이탈을 경고한다.

## 기능 요건 — 본문 표 (소·중규모)
| 요건 ID | 구분 | 요구사항명 | 상세 | 우선순위 | 상태 | 마일스톤 | 관련 화면·정책 | 검증(TC) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
|  |  |  |  |  |  |  |  |  |

작성 예시(아래는 실제 요건으로 집계되지 않는 코드블록이다):
```markdown
| REQ-001 | 기능 | 키워드 검색 | 키워드 2자+ 입력 시 0.3초 내 결과 노출 | must | approved | mvp | SCR-001 / POL-001 | TC-001 |

### REQ-001 — 키워드 검색
- status: approved · priority: must · milestone: mvp · owner: @owner
- labels: #performance
- related: SCR-001, POL-001, TC-001
- 수용: 검색어가 2자 이상인 경우, 시스템은 0.3초 이내에 결과 목록을 노출해야 한다.
- 상세: *키워드 2자+ 입력 시 0.3초 내 결과 노출. glossary의 '키워드' 정의를 따른다.*
```

## 비기능 요건
> ★ **비기능 요건의 단일 진실은 여기다.** `PRD.md` 는 분류 체크만 하고 값을 갖지 않는다.
> 성능·접근성·보안 수치를 PRD 에 다시 적지 않는다 — ID 없는 사본이 되어 TC 추적이 끊긴다.

| 요건 ID | 구분 | 요구사항명 | 상세 | 우선순위 | 상태 | 마일스톤 | 관련 화면·정책 | 검증(TC) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
|  |  |  |  |  |  |  |  |  |

작성 예시:
```markdown
| REQ-101 | 접근성 | 스크린리더 지원 | 모든 셀이 의미 있는 순서로 읽힘 | must | approved | mvp | (전역) | TC-102 |

### REQ-101 — 스크린리더 지원
- status: approved · priority: must · milestone: mvp · owner: @owner
- labels: #accessibility
- related: TC-102
- 수용: 스크린리더가 켜진 상태이면, 시스템은 결과 카드의 상품명·가격·평점을 그 순서로 읽히도록 라벨을 제공해야 한다.
```

> '관련 화면·정책'이 비어 있으면 그 요건은 아직 화면/정책 미정 — 마감 전 채운다.
> 본 파일의 모든 항목은 [INDEX.md](./INDEX.md) 에 한 줄씩 미러되어야 한다.

## 확인 이력
> 발주처·이해관계자에게 물은 것과 받은 답을 **회신 즉시** 한 줄씩 쌓는다.
> 요건이 왜 지금 모습이 됐는지의 근거이자, 변경 사유서의 원본이다.
> 절차: `requirements-intake` 스킬 §4.3. 미회신 질문은 여기 적지 않는다(질문 목록에 남긴다).

### YYYY-MM-DD (회차·출처)
- Q: *(질문)* → A: *(받은 답)*. 근거: *(정의서 위치 / 회신 경로)*
  → 반영: *(고친 REQ ID)*
