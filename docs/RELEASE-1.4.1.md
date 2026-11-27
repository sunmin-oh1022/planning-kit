# Planning Kit 1.4.1

기준일: 2026-11-27. 1.4.0 대비 결정 로그를 기본 문서로 옮기고, 게시처와 무관한 게시 기록을 정했다.
소스 커밋: b667f2d. GitHub Release·태그·공개 패키지 업로드는 별도다.

## 결정 로그가 기본 문서로
- `docs/DECISIONS.md` 를 decision-log 팩에서 core 로 옮겨 모든 트랙(lite·standard·large)에 깐다. core 문서(FEAT·BACKLOG·SCHEDULE·작업 규칙)가 이미 이 파일을 참조하는데 파일은 팩에만 있어, 팩 없이 세팅한 프로젝트에서 참조가 비고 Studio Next 가 첫 할 일로 '기본 문서 없음'을 띄웠다.
- decision-log 팩은 회의록 반영 스킬(`decision-sync`)과 `docs/meetings/` 만 더한다. 팩 ID 는 그대로다.

## 게시 기록 — `docs/PUBLISH-LOG.md`
- 기획 문서를 위키·공유 문서·PDF 전달 등으로 내보낼 때마다 한 줄 남기는 표. 형식은 `rules/behavior.md` §3.8: `| 게시 일시 | 문서 | 게시처 | 링크 | 메모 |`, 일시는 `YYYY-MM-DD HH:mm`(시각을 모르면 날짜만), 문서는 파일 경로 또는 `/` 로 끝나는 폴더.
- 게시는 필수가 아니다. core 에 빈 파일을 깔지 않고 처음 게시할 때 생긴다.
- confluence-sync 팩은 게시에 성공하면 `scripts/publish_log.py` 로 한 줄을 남긴다(dry-run 은 남기지 않는다).
- Studio Next 는 이 기록으로 '게시 뒤 바뀐 문서'를 찾고, 기록이 없으면 공유 단계를 '해당 없음'으로 둔다.

## 기존 사용자 적용 주의
- `kit-install core` 업그레이드는 `docs/DECISIONS.md` 가 없을 때만 새로 깐다. 이미 있는 결정 로그는 덮지 않는다(`docs/` 는 사용자 내용).
- decision-log 팩을 제거해도 `docs/DECISIONS.md` 는 남는다(core 문서).
- `check-docs.sh` 의 DEC 끊긴 참조 문구에서 '(의사결정 로그 팩 필요)'가 빠졌다. 줄 머리·요약·exit code 는 같다.

## 검증과 배포 범위
- 자동 테스트 77건 통과(신규 `tests/test_decisions_and_publish_log.py` 3건).
- 신규 lite/standard/large 설치에 6개 팩을 얹어 `check-docs.sh` ALL GREEN. 1.4.0 → 1.4.1 업그레이드에서 사용자 작성 파일 34개 보존(`tests/verify-upgrade.py dist/planning-kit-1.4.0.plugin`).
- 1.4.0 lite 프로젝트(팩 없음) 업그레이드 시 `DECISIONS.md` 신규 1건, 결정을 적은 decision-log 프로젝트는 업그레이드·팩 재설치 뒤에도 같은 바이트. 둘 다 ALL GREEN.
- Studio 교차 검증: Releasekit Studio(be177ef, `tests/verify-studio.mjs`) 신규 3트랙·업그레이드 집계 통과. Studio Next 2.0.0-alpha.3(ce465d0)은 신규 3트랙에서 빠진 기본 문서 0·첫 할 일 '첫 요건'·공유 단계 '해당 없음', `publish_log.py` 로 한 줄 남긴 뒤 공유 단계 추적.
- 설치 파일: `dist/planning-kit-1.4.1.plugin`, 166개 파일, SHA256 5dd5987964a93529cc606866f1520fedad843fe61d0fcbe7af2b1ff08e951b80. 패키지에 릴리스 문서 전체(`docs/RELEASE-*.md`)를 담는다 — 1.4.0 은 목록에서 빠져 패키지 README 의 변경 내역 링크가 비어 있었다. 이 패키지 안의 설치기로 1.4.0 → 1.4.1 업그레이드·신규 3트랙·Releasekit Studio 교차 검증·Studio Next 판독을 다시 실행해 통과했다.
- 로컬 마켓플레이스 사본(`dist/marketplace/planning-kit`)은 빌드와 함께 1.4.1 로 갱신됐다. 앱 설치·GitHub Release·공개 업로드는 하지 않았다.
