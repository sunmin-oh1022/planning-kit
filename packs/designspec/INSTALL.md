# INSTALL — designspec 팩 설치

> 전제: planning-kit **core**가 이미 설치된 프로젝트.
> 소요: 10~20분 (플레이스홀더 치환 포함)

## 설치

```bash
python3 /path/to/planning-kit/kit/tools/kit-install pack designspec <project-dir>
```

파일 복사 · `CLAUDE.md` 슬롯 주입 · 설정 병합까지 이 한 줄이 전부 처리한다. 다시 실행해도 안전하다(같은 팩의 이전 주입 블록을 지우고 다시 넣는다).

확인: `python3 /path/to/planning-kit/kit/tools/kit-install doctor <project-dir>`

## 설치 후 — 사람이 해야 하는 것

### 1. check-docs.sh 는 자동 활성 ✅

core `scripts/check-docs.sh`의 §8("화면설계서 버전 정합")은 `prototype/*.designspec.html`이 존재하면 **자동 실행**. 별도 설치 필요 없음.

빌드 통과 확인:
```bash
bash scripts/check-docs.sh
```

### 2. 템플릿 플레이스홀더 치환 ★

`prototype/_template.designspec.html`의 `{{...}}`를 프로젝트 값으로 치환:

| 플레이스홀더 | 넣을 값 |
| --- | --- |
| `{{PROJECT_NAME}}` / `{{PROJECT_NAME_EN}}` | 프로젝트명 (국문 / 영문) |
| `{{TEAM}}` / `{{AUTHOR}}` | 팀명 / 작성자 |
| `{{BRAND_HTML}}` / `{{ORG}}` / `{{YEAR}}` / `{{SLOGAN}}` | 표지 브랜드 표기 · 조직명 · 연도 · 슬로건 |
| `{{GOAL_ONE_LINE}}` / `{{GOAL_1~3}}` | 목표 한 줄 + 세부 3개 |
| `{{PERIOD}}` / `{{PHASES}}` | 개발 기간 · 단계 |
| `{{DEV_FORM}}` / `{{RESOLUTION}}` / `{{ENVIRONMENT}}` / `{{INTEGRATIONS}}` | 개발 형태 · 기준 해상도 · 환경 · 연계 시스템 |
| `{{REQ_SOURCE}}` / `{{API_SOURCE}}` | 요구사항 출처 · API 연계 출처 |
| `{{YYYY-MM-DD}}` / `{{초기 버전 설명}}` | 개정이력 첫 행 |

잔여 확인:
```bash
grep -o '{{[^}]*}}' prototype/_template.designspec.html | sort -u
```

### 3. 첫 화면설계서 만들기

1. `_template.designspec.html`을 `[DOMAIN] 화면설계서.designspec.html`로 복사 (DOMAIN = USER/ADMIN 등)
2. IA 페이지에 `docs/IA.md`의 해당 도메인 테이블 삽입
3. 화면별 page1(목업 70% + Description 30%)·page2(기본정보 → 액션 정의 → 유효성·메시지 → 상태 매트릭스 → 플로우) 작성
4. 빌드: `bash prototype/build-all.sh v0.1`

### 4. 설치 확인 체크리스트

- [ ] `bash scripts/check-docs.sh` 통과 (§8 포함)
- [ ] CLAUDE.md 두 슬롯이 채워졌다
- [ ] `{{PLACEHOLDER}}` 잔여 0
- [ ] `bash prototype/build-all.sh v0.1` 로 PDF 생성 확인
- [ ] `.baseline/` 디렉터리 생성됨 (첫 release-cut 시 자동)

## 제거

```bash
python3 /path/to/planning-kit/kit/tools/kit-install uninstall designspec <project-dir>
```

파일 삭제 · 슬롯 블록 제거 · 설정 병합분 되돌리기를 수행한다. `docs/` 아래 기록물은 남긴다 — 함께 지우려면 `--purge`(되돌릴 수 없다).
