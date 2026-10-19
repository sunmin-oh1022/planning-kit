# service-manual — 서비스 매뉴얼 선택팩

core에 기본 포함하지 않는다. 기존 화면설계서 팩 없이도 실제 화면과 명세를 입력받아 사용할 수 있다. 기술 ID는 `service-manual`, 팩 버전은 1.0.0, 최초 포함 플러그인은 1.2.0이다.

## 설치
```sh
python3 <kit>/tools/kit-install pack service-manual <project>
```
설정 예시를 **복사**해 `manual-work/config.json`을 만든다. 원본 HTML과 캡처도 이 작업 폴더 아래에 둔다. 사용자 문서와 outputs는 팩이 소유하지 않으며 재설치/제거 시 보존한다. 프로젝트 진입점이 AGENTS.md이면 rule-index/skills에 설치된 가이드 경로를 연결한다(현재 설치기 슬롯은 CLAUDE.md 기준).

## 실행
Python 3.10+, Node.js, 설치된 Playwright와 Chromium이 필요하다. Python 빌드는 추가 패키지가 없다. 캡처 도구는 로컬 HTML만 사용하고 네트워크 요청을 차단한다. 실제 서비스는 별도 승인된 브라우저 도구로 캡처하고 같은 근거 필드를 기록한다.
```sh
node scripts/capture-manual.cjs manual-work/config.json manual-work/capture-plan.json captured.json
python3 scripts/build-manual.py manual-work/captured.json --check
python3 scripts/build-manual.py manual-work/captured.json --out outputs/manual-review-01
node scripts/check-manual-layout.cjs outputs/manual-review-01/index.html
```
`captured.json`은 원본 설정 폴더 기준 출력이다. 기존 출력/이미지는 덮어쓰지 않는다. 로컬 런타임이 별도 위치이면 `MANUAL_PLAYWRIGHT_MODULE`과 `MANUAL_CHROME` 환경변수로 지정한다. 플러그인에 개인 절대경로를 기록하지 않는다.
설정/캡처 계획 스키마는 `manual-kit/config.example.json`, `manual-kit/capture-plan.example.json` 참조. screenshot의 marks는 이미지 기준 0~1 좌표다. capture_id·source_sha256·image_sha256은 캡처 도구가 기록한다. 입력과 출력 해시는 build.json에 보존된다. 캡처 후 원본 변경 시 재캡처한다.

## 산출·업데이트
HTML/CSS/JS/assets/build.json 전체를 함께 배포한다. 서브셋 캡처는 설정에 해당 페이지/이미지만 남겨 실행한다. 기존 산출물은 보관하고 새 디렉터리에 생성한다. 생성기 출력은 직접 편집하지 말고 설정·공통 템플릿을 수정한다. 폰트는 OS 기본 폰트를 사용하며 고객 폰트는 사용 권한 확인 후 프로젝트별로 추가한다.
PDF는 브라우저 인쇄로 생성할 수 있으나 자동 PDF 검증/원본 서비스 동작 검증은 이 팩의 자동 검사 범위 밖이다.

## 표지·탐색 설정
- `brand_label`: 상단 브랜드 문자열. 기본값은 서비스명 / 콘솔명.
- `cover_summary`: 표지 메뉴 요약. 생략하면 그룹명을 모아 표시.
- `manual_selection_url`: 매뉴얼 선택 링크. 상대 경로나 `#contents` 같은 문서 내 링크만 사용하며 기본값은 `#contents`. 다른 파일로 연결하면 그 파일도 함께 전달한다.
기본 인덱스는 번호 배지·이동 화살표가 있는 3열 카드(모바일 1열)다. 표지와 도구 모음을 포함한 기본 외형은 `rules/methodology/service-manual.md`의 회귀 기준으로 확인한다. 사용자에게 이미 승인받은 콘솔 간 디자인을 임의로 축약하지 않는다.

인덱스 카드는 표지와 목차 사이에 배치한다: 도구 모음 → 표지 → 인덱스 카드 → 목차 → 본문. 카드 디자인·검색·링크는 유지하고, 인쇄 시 카드를 숨겨 페이지 번호는 바꾸지 않는다.
