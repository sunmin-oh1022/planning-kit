# Planning Kit 1.4.2

기준일: 2026-11-27. 1.4.1 대비 제품 표시명 통일과 인덱스 생성기 결함 수정.
소스 커밋: b64f440(제품명), ebba3a4(build-index). GitHub Release·태그·공개 패키지 업로드는 별도다.

## 제품 표시명을 Planning Kit 으로
- 사용자에게 보이는 이름이 Releasekit Plugin(1.0.0 공식) · PlanningKit Plugin · Planning Kit 으로 갈려 있던 것을 **Planning Kit** 하나로 맞췄다. 기술 ID `planning-kit` 과 설치 파일명 `planning-kit.plugin` 은 그대로다.
- 바뀐 곳: 제품 계약(`docs/PRODUCT-CONTRACT.md`) 제목과 §1, 패키지 README 제목, 시작 안내 제목. 지난 릴리스 기록의 옛 이름은 고치지 않는다.

## build-index 가 프로젝트 양식 목차를 덮던 결함
- 구조 선언(`layout`) 프로젝트에서 '## 기능 요건' 절이 없는 도메인 INDEX 는 `| ID |` 로 시작하는 첫 표를 킷 표로 바꿨다. 원문 링크·우선순위만 둔 프로젝트 양식 목차(01_AML 의 RA)까지 바뀌어 칸이 사라졌다.
- 이제 머리글이 킷 양식(`| ID | 제목 | 도메인 | 상태 | …`)과 같은 표만 바꾼다. 그런 표가 없는 INDEX 는 `!` 로 알리고 건드리지 않는다.

## 기존 사용자 적용 주의
- 제품 계약 제목이 `# Planning Kit ↔ Releasekit Studio 제품 계약` 으로 바뀌었다. Releasekit Studio 의 호환성 검사(`scripts/check-plugin-compat.mjs`)는 0740bb9 부터 새 제목과 옛 제목을 모두 받는다. 그 이전 Studio 로 이 패키지를 검사하면 "제품 계약이 배포 파일에 없습니다" 로 실패한다.
- `check-docs.sh` 출력·`kit.json`·`status.json`·팩 ID 는 1.4.1 과 같다.

## 검증과 배포 범위
- 자동 테스트 전체 통과(신규 `test_6_build_index_leaves_project_format_index` 포함).
- 1.4.1 → 1.4.2 업그레이드에서 사용자 작성 파일 34개 보존, 신규 lite/standard/large 통과(`tests/verify-upgrade.py dist/planning-kit-1.4.1.plugin`).
- Releasekit Studio(0740bb9) `tests/verify-studio.mjs` 신규 3트랙·업그레이드 집계 통과. Studio Next(211c128) 신규 3트랙 판독 경고 0, 첫 할 일 '요구사항이 아직 없습니다'.
- 운영 프로젝트 적용: 01_AML 을 1.3.1 → 1.4.1 로 올리며 이 결함을 발견해, 수정된 `build-index.sh` 로 도메인 INDEX 5개를 다시 그리고 RA 목차는 그대로 두었다(01_AML d952abb). `check-docs.sh` ALL GREEN.
- 설치 파일: `dist/planning-kit-1.4.2.plugin`, 167개 파일, SHA256 f74765ece5e59e31ce2c7bc3e418a81eada3ce94606bdcbb7d4fe1759a985e9b. 이 패키지 안의 설치기로 업그레이드·신규 3트랙·Releasekit Studio 교차 검증을 다시 실행해 통과했다.
- 로컬 마켓플레이스 사본(`dist/marketplace/planning-kit`)은 빌드와 함께 1.4.2 로 갱신됐다. 앱 설치·GitHub Release·공개 업로드는 하지 않았다.
