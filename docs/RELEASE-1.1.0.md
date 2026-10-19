# Releasekit Plugin 1.1.0 — 변경·검증 보고

상태: 로컬 배포 후보. 공개 배포·Studio 패키지 해시 승인 등록 전.
기준: Plugin 소스 dbbfd49(1.0.1), 배포 저장소 e917743(1.0.1).
별도로 작업 중인 change-impact/development-report 스킬과 사용자 기록은 포함하지 않는다.

## 완료 범위
1. 개발/배포 기준 형상과 제품 계약 확인.
2. SCR 팝업 양식(진입·필드·버튼·검증·처리 결과·상태), 현행 구현/문서 정의/확인 필요 구분.
3. 신규 작성과 기존 프로젝트 선택적 보완의 분리, 코치/검토/버전/인계 지침 연결.
4. 읽기 전용 팝업 대조 및 배포 검사, PDF 빌드 기록 생성.
5. 기존 프로젝트 보존·설치·Studio 데이터 호환성 검증.
6. 1.1.0 버전/안내/제품 계약 및 배포 후보 패키지 준비.

## 구현
- `core/rules/methodology/popup-spec.md`: 신규 팝업 명세와 공통 동작 기준.
- `packs/designspec/prototype/popup-audit-guide.md`: 대조 절차와 JSON 필드/명령 안내.
- `packs/designspec/prototype/_template.designspec-audit.json`: 사용자가 적용할 때 작성하는 검사 목록 예시.
- `packs/designspec/scripts/check-designspec.py`: 정적 팝업 탐색, SCR/목업 참조·필수 항목·근거 최신성·공통 동작 결과 점검.
- `--release`: 개정이력 버전 행·대조 근거, 원본/동결본, PDF/입력 자산 해시 검사.
- `packs/designspec/scripts/build-designspec.py`: 기존 렌더러를 격리 실행해 새 PDF와 `.build.json` 생성. 기존 출력 덮어쓰기 금지.
- `tools/kit-install`: 팩 재설치 시 안내·병합 설정 보존. 신규 설치에서 같은 팩의 여러 슬롯이 서로 지워지던 문제 수정.
- 기존 `check-docs.sh` 종료코드/요약, JSON·ID·승인 상태의 외부 계약은 유지.

## 검증 결과
- `python3 -m unittest discover -s tests -v`: 28건 통과.
  팝업 누락·중복·끊긴 목업·필수 명세·예시 제외·미확인 구현·변경된 근거·공통 동작 실패·개정이력 정확한 버전·오래된 PDF·다음 버전 정상 차이·읽기 전용 동작·출력 보존·렌더 실패·빌드 중 입력 변경·설치 슬롯 보존 포함.
- `tests/verify-upgrade.py`: lite/standard/large 신규 설치에 6개 팩 설치 및 기존 문서 검사 ALL GREEN.
- 1.0.1로 설치 후 사용자 내용을 넣은 기존 프로젝트: 문서/정책/화면/배포본/baseline/설정 등 35개 보호 파일이 반복 업그레이드 후 바이트 동일. 수정한 공통 UX 규칙은 `.kit-new`로 보류.
- `tests/verify-studio.mjs`: Studio 실제 scanProject/readCoachStatus로 신규 3트랙의 빈 산출물 집계 및 코치 기록, 기존 프로젝트 REQ/POL/SCR 집계 통과.
  검증 대상 Studio: 로컬 1.0.0, HEAD c99f34d의 작업 폴더. 해당 폴더에 별도 미커밋 작업이 있으며 변경하지 않음. Studio 전체 테스트/UI 검증을 의미하지 않음.
- 수정한 SKILL.md 5종: 공식 quick_validate 통과.
- 실제 macOS Chrome + Swift PDFKit 렌더러: 샘플 1페이지 PDF 및 입력/출력/자산 해시 기록 생성 통과.
- 기존 사용자 프로젝트/글로컬 원본에는 설치·수정하지 않음. 보존 검증은 격리된 재현 프로젝트에서 수행.

## 배포 전 남은 절차
Studio 공식 `scripts/check-plugin-compat.mjs`는 승인 목록에 등록된 패키지 SHA-256만 허용한다.
새 후보 실행은 “승인되지 않은 Plugin 패키지 SHA-256”에서 중단됨. 이는 위 데이터 교차 검증과 별도인 배포 승인 게이트다.
최종 배포 패키지의 해시를 검토해 Studio 승인 목록에 등록한 뒤 공식 검증기를 재실행해야 한다.
이번 작업에서 Studio 승인 목록, 공개 GitHub 배포본, 설치된 플러그인 캐시는 변경하지 않는다.

## 제한
- 정적 `<dialog>`/role/data-popup-key 탐색과 명시적으로 기록한 참조가 자동 검사 대상이다.
- 동적/권한별 팝업 전수 조사·명세 내용의 의미·실제 포커스 등은 실행 근거를 갖춘 수동 검토가 필요하다.
- 검사 목록/앵커가 없는 기존 프로젝트는 미확인으로 보고한다. 자동 삽입/정책 변경하지 않는다.
- 입력 폴더 전체 해시를 보수적으로 기록하므로 무관한 파일 변경도 재확인을 요구할 수 있다.
- 외부/상위 폴더 자산은 해시 대상 밖이다. 배포 HTML과 자산을 한 폴더 아래로 모으고 PDF를 육안 검토한다.
- 일상 검사는 보완 안내(종료 0), 배포 검사는 미확인 포함 엄격 판정(종료 1). 전체 프로젝트 전수 통과로 표현하지 않는다.

## 재실행
```sh
python3 -m unittest discover -s tests -v
python3 tools/build-plugin --check
python3 tests/verify-upgrade.py <1.0.1.plugin> <새 임시 폴더> [후보에서 추출한 kit/tools/kit-install]
node tests/verify-studio.mjs <위 임시 폴더> 1.1.0 <Studio 소스 루트>
```
