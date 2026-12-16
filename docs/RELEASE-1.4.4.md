# Planning Kit 1.4.4

기준일: 2026-12-16. 1.4.3 대비 service-manual 팩 1.0.0 → 1.1.0.
소스 커밋: 62a34dc. GitHub Release·태그·공개 패키지 업로드는 별도다.

## 받은 스크린샷으로 매뉴얼 작성
- 화면이 개발·운영 서버에만 있어 담당자가 찍어 준 캡처를 받은 경우를 지원한다. `scripts/prepare-screenshots.py` 가 계획 파일(`manual-kit/screenshot-plan.example.json`)대로 자르기 전 개인정보 모자이크, 자르기, 배지 좌표(요소를 감싸는 `box` 또는 번호만 찍는 `point`) 변환을 하고, 원본 해시·capture_id 를 담은 **새** config 를 만든다. 빌드는 기존 `build-manual.py` 그대로다.
- `--audit <폴더>` 로 바이트가 같은 중복과 폭이 다른(일부만 잘린) 캡처를 미리 알려 준다.
- 원본 캡처·기존 이미지·기존 설정은 덮어쓰지 않는다. 자른 범위 밖 배지, 자른 범위에 닿지 않는 모자이크, 1부터 이어지지 않는 번호는 오류다.
- Pillow 가 필요하다(`pip install pillow`). `build-manual.py` 는 계속 표준 라이브러리만 쓴다.

## 마무리 페이지·단일 파일·검사
- `closing: true` 또는 `closing: {"title", "message"}` 로 마지막 "감사합니다" 쪽을 추가한다. 기본은 없음이며, 목차·검색 결과에 넣지 않고 쪽수에 반영한다.
- `scripts/bundle-manual.py` 가 빌드 결과를 CSS·JS·이미지를 넣은 HTML 한 장으로 묶는다(전달용 사본, 같은 이름 파일 거부).
- 페이지 id `cover`·`contents`·`search`·`result`·`closing` 은 도구 모음·표지와 겹쳐 오류로 막는다.
- inventory 항목은 `selector` 대신 `region`(화면 영역 설명)을 쓸 수 있다(받은 캡처에는 selector 가 없다).
- `manual.js`: 크기 0인 배지(point)는 점선 상자를 그리지 않고 번호만 표시한다.

## 작성 기준·스킬
- `rules/methodology/service-manual.md` 에 받은 캡처 기준(모자이크 대상, 팝업 배경·자른 경계 확인, 테스트 데이터 자르기), 수정 요청 반영 시 함정(페이지 삭제 시 연결 문장, 제목 변경 시 `nav_title`, 콘솔 간 동기화), 전달 기준을 추가했다. service-manual SKILL 1.4.0.

## 기존 사용자 적용 주의
- 기존 config·빌드 결과는 그대로 동작한다(새 필드는 모두 선택). `closing` 을 켜면 전체 쪽수가 1 늘어난다.
- 페이지 id 로 위 예약어를 쓰던 config 는 검사에서 막히므로 id 를 바꾼다.
- `check-docs.sh` 출력·`kit.json`·`status.json`·팩 ID 는 1.4.3 과 같다(제품 계약 영향 없음).

## 검증과 배포 범위
- 자동 테스트 전체 통과(service-manual 34: 기존 21 + 신규 13). runtime smoke 통과.
- 실제 콘솔 캡처 1장으로 audit → prepare → check → build(마무리 쪽) → bundle → 브라우저 렌더까지 확인했다.
- 1.4.3 → 1.4.4 업그레이드 사용자 파일 보존과 신규 lite/standard/large 를 `tests/verify-upgrade.py` 로 확인했다.
- 설치 파일: `dist/planning-kit-1.4.4.plugin`. SHA256 은 DEVLOG 1.4.4 릴리스 항목에 적는다(이 문서가 패키지 안에 들어가므로).
