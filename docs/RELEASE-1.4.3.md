# Planning Kit 1.4.3

기준일: 2026-11-30. 1.4.2 대비 화면설계서 템플릿 변경.
소스 커밋: f6605fe. GitHub Release·태그·공개 패키지 업로드는 별도다.

## 화면설계서 프로젝트 개요 페이지 삭제
- designspec 팩 템플릿(`prototype/_template.designspec.html`)에서 프로젝트 개요(`.summary`) 페이지와 스타일을 뺐다. 앞부분은 **표지 → 개정이력 → 정보구조(IA)** 순서다. 개정이력 페이지는 그대로다.
- 개요에만 쓰던 플레이스홀더 13종(`PROJECT_NAME_EN`·`GOAL_ONE_LINE`·`GOAL_1~3`·`PERIOD`·`PHASES`·`DEV_FORM`·`RESOLUTION`·`ENVIRONMENT`·`INTEGRATIONS`·`REQ_SOURCE`·`API_SOURCE`)을 `pack.yaml`·INSTALL·SETUP 에서 뺐다. README·작성 가이드·방법론 문서의 페이지 순서 안내도 맞췄다.

## 표지 아래 흰 줄
- `build-pdf.sh` 는 쪽 높이에 0.4mm 여유를 붙여 렌더한다. 그 여유가 노란 표지 아래에 흰 줄로 보였다. 템플릿 `.cover` 에 인쇄 전용 `outline`(2mm, 배경색)을 둘러 채웠다. 화면 표시·쪽 나눔은 바뀌지 않는다.

## 기존 사용자 적용 주의
- 이미 만든 화면설계서 HTML 은 바뀌지 않는다. 개요 페이지를 빼려면 해당 파일에서 `.summary` 페이지·스타일을 지우고, IA 표·본문의 쪽 번호(`p.N`) 참조를 한 쪽씩 당긴다. 흰 줄은 `.cover` 규칙 아래 `@media print{ .cover{ outline:2mm solid #FAE100; } }` 한 줄로 고친다.
- `check-docs.sh` 출력·`kit.json`·`status.json`·팩 ID 는 1.4.2 와 같다(제품 계약 영향 없음).

## 검증과 배포 범위
- 자동 테스트 전체 통과. 템플릿 PDF 빌드로 표지·개정이력 2쪽, 표지 아래 끝 픽셀이 배경색인 것을 확인했다.
- 1.4.2 → 1.4.3 업그레이드 사용자 파일 보존과 신규 lite/standard/large 를 `tests/verify-upgrade.py` 로 확인했다.
- 운영 프로젝트 적용: 01_AML STR 화면설계서에서 개요 페이지를 지우고 쪽 번호를 맞췄다(01_AML 972ee93).
- 설치 파일: `dist/planning-kit-1.4.3.plugin`. SHA256 은 DEVLOG 1.4.3 릴리스 항목에 적는다(이 문서가 패키지 안에 들어가므로).
