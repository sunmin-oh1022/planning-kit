# service-manual — 서비스 매뉴얼 선택팩

core에 기본 포함하지 않는다. 기존 화면설계서 팩 없이도 실제 화면과 명세를 입력받아 사용할 수 있다. 기술 ID는 `service-manual`, 팩 버전은 1.1.0, 최초 포함 플러그인은 1.2.0이다.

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

## 받은 스크린샷으로 작성 (1.1.0)
화면이 개발·운영 서버에만 있고 담당자가 직접 찍은 캡처를 받은 경우에 쓴다. `capture-manual.cjs` 대신 `prepare-screenshots.py`가 자르기·개인정보 모자이크·배지 좌표를 처리하고 같은 근거 필드(source·해시·capture_id)를 기록한다. Pillow가 필요하다(`pip install pillow`). 빌드기는 그대로 표준 라이브러리만 쓴다.
```sh
python3 scripts/prepare-screenshots.py --audit manual-work/screenshots      # 중복·폭이 다른 캡처 사전 점검
python3 scripts/prepare-screenshots.py manual-work/config.json manual-work/screenshot-plan.json prepared.json
python3 scripts/build-manual.py manual-work/prepared.json --out outputs/manual-review-01
```
- 계획 파일 예시: `manual-kit/screenshot-plan.example.json`. 좌표는 1배율 px, `scale`은 캡처 배율(레티나 2), `max_width`는 저장 폭 상한이다.
- `crop`: 자를 영역. `redact`: 자르기 전에 모자이크할 영역(자른 범위에 닿지 않으면 오류). `marks`: 요소를 감쌀 `box` 또는 번호만 찍을 `point`. 번호는 1부터 순서대로.
- 원본 캡처·기존 이미지·기존 설정은 덮어쓰지 않는다. 출력 설정 이름은 설정 폴더 기준이다.
- inventory는 selector 대신 `region`(화면 영역 설명)과 원본 캡처 경로를 `source`로 쓸 수 있다.
- `--audit`이 알려 주는 "같은 바이트"·"폭이 다름" 파일은 중복이거나 일부만 잘린 캡처일 수 있으니 열어 보고 쓸지 정한다.

## 마무리 페이지·배포용 단일 파일 (1.1.0)
- `closing: true` 또는 `closing: {"title": "감사합니다", "message": "…"}`로 마지막 쪽을 추가한다. 표지와 같은 양식이며 목차·검색 결과에는 넣지 않는다. 생략하면 만들지 않는다.
- 페이지 id로 `cover`·`contents`·`search`·`result`·`closing`은 쓸 수 없다(도구 모음·표지와 겹침).
- 메일·메신저·공유 폴더로 전달할 때는 CSS·JS·이미지를 넣은 HTML 한 장으로 묶는다. 빌드 결과는 읽기만 하며, 내용이 바뀌면 다시 빌드한 뒤 다시 묶는다.
```sh
python3 scripts/bundle-manual.py outputs/manual-review-01 "deliver/[USER] 콘솔 이용 가이드.html"
```

## 산출·업데이트
HTML/CSS/JS/assets/build.json 전체를 함께 배포한다. 서브셋 캡처는 설정에 해당 페이지/이미지만 남겨 실행한다. 기존 산출물은 보관하고 새 디렉터리에 생성한다. 생성기 출력은 직접 편집하지 말고 설정·공통 템플릿을 수정한다. 폰트는 OS 기본 폰트를 사용하며 고객 폰트는 사용 권한 확인 후 프로젝트별로 추가한다.
PDF는 브라우저 인쇄로 생성할 수 있으나 자동 PDF 검증/원본 서비스 동작 검증은 이 팩의 자동 검사 범위 밖이다.

## 표지·탐색 설정
- `brand_label`: 상단 브랜드 문자열. 기본값은 서비스명 / 콘솔명.
- `cover_summary`: 표지 메뉴 요약. 생략하면 그룹명을 모아 표시.
- `manual_selection_url`: 매뉴얼 선택 링크. 상대 경로나 `#contents` 같은 문서 내 링크만 사용하며 기본값은 `#contents`. 다른 파일로 연결하면 그 파일도 함께 전달한다.
기본 인덱스는 메뉴명과 관련 기능 링크를 나란히 배치한 행 목록이다. 표지와 도구 모음을 포함한 기본 외형은 `rules/methodology/service-manual.md`의 회귀 기준으로 확인한다. 사용자에게 이미 승인받은 콘솔 간 디자인을 임의로 축약하지 않는다.

화면용 매뉴얼은 도구 모음 → 표지 → 메뉴별 목차 행 → 본문으로 구성한다. 메뉴별 행이 목차 역할을 하므로 별도 목록형 목차 페이지를 중복 생성하지 않는다. 상단 목차 링크와 기본 #contents 링크는 목차 영역으로 이동한다. 표지는 1페이지, 본문은 2페이지부터 연속 번호를 매긴다. 행 디자인·검색·링크는 유지하고, 인쇄 시 목차는 숨긴다. 인쇄용 목차는 별도 요청이 있을 때 페이지 번호를 포함해 구성한다.

목차 링크는 그룹명과 중복되는 접두어를 줄인다. 본문 제목은 유지하며, 필요한 경우 페이지 설정의 `nav_title`로 짧은 목차명만 지정한다. 현재 항목 강조와 키보드 포커스를 유지한다.

제품 소개형 표지: `cover_layout: "product"`, `cover_page_id`(기존 본문 페이지 ID), `cover_intro`, `cover_caption`을 선택 설정한다. 해당 본문 캡처를 그대로 사용하고 기본 표지는 설정하지 않은 경우 유지한다.

텍스트 중심 표지는 `cover_layout: "text"`로 설정한다. 화면 이미지를 배치하지 않고 `cover_intro`를 넓은 화면에서 한 줄로 표시한다. 모바일에서는 줄바꿈을 허용한다.

텍스트 표지의 소개 문구는 `cover_intro`를 생략하면 표시하지 않는다. `cover_show_cta: false`이면 표지의 목차 이동 버튼을 표시하지 않는다.

페이지 `layout`: `standard`(기본) 또는 `balanced`(설명 폭 확대). 단계 `emphasize_action: true`는 보통 굵기 보라색 강조. `numbered: false`인 안내는 내부 사유 `unnumbered_reason` 필수. 번호 설명과 화면 배지는 양방향으로 검증하며, 번호는 1부터 연속이어야 한다.

스크린샷은 그레이 배경 패널의 안쪽 영역에서 가로·세로 가운데 정렬한다. 원본 비율을 유지하고 늘이거나 잘라 채우지 않는다. 복수 캡처는 연결 안내를 포함한 전체 묶음을 가운데 정렬한다. 배지·테두리는 실제 표시 이미지의 좌우 및 상하 여백을 반영하여 동일한 위치를 가리켜야 한다. 세로형·가로형 캡처와 화면 폭 변경 후에도 이 기준을 확인한다.
