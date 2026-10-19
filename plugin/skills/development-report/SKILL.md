---
name: development-report
description: >
  Planning Kit의 로컬 Python 로그인 정책 샘플에서 코드·테스트 근거를 수집해 Studio 접수용 개발 보고를 만든다.
  "개발 보고 만들어줘", "로그인 샘플 구현 보고", "수정 후 재보고" 요청에 사용한다.
  현재 python-auth-sample 어댑터만 지원하며 임의 서비스 코드 분석이나 작업 지시서 작성은 대상이 아니다.
---

# 로컬 개발 보고

이 SKILL.md가 있는 디렉터리를 기준으로 scripts/와 references/를 찾는다. 설치 위치나 사용자 작업 폴더를 하드코딩하지 않는다. [입력 규격](references/request.md)을 읽고 요청 JSON을 준비한다.

## 입력 확인

- 협업 건에서 고정한 기획 baseline.json, 개발자가 지정한 샘플 Git 루트, server/client, 보고 책임자, 보고 ID·개정, 출력 폴더가 필요하다. 대화나 기존 보고로 확인할 수 있는 값을 다시 묻지 않는다. 누락된 필수 값만 질문한다.
- 최초 보고 ID는 기존 보고가 없는 경우에만 생성한다. 재보고는 이전 report.json의 ID를 유지하고 개정을 올린다. 협업 건의 요청 기준과 이전 보고 기준이 다르면 요청 기준으로 수집한다.
- Python 3.11 이상, Git, macOS/POSIX 환경을 사용한다. 지원 어댑터는 python-auth-sample이며 server의 policy.py/test_policy.py, client의 display.py/test_display.py만 지원한다. 제3자 임의 코드를 샘플로 가장하거나 fixture 값을 변경해 우회하지 않는다. 다른 어댑터는 지원하지 않음을 실행 전에 안내한다.
- 원본 저장소가 깨끗한 commit 상태여야 한다. 미커밋 변경 때문에 실패하면 변경 내용을 알리고 멈춘다. 자동 커밋·stash·코드 수정을 하지 않는다.
- 테스트는 신뢰하는 자체 샘플에만 실행한다. 기존 사용자 지시가 테스트 실행을 포함하면 그대로 진행하고, 실행하지 않기로 했다면 run_tests=false로 보존한다. 이 실행기는 임의 코드용 보안 sandbox가 아니다.

## 실행과 결과

요청 JSON은 코드 저장소 밖에 만들고 출력은 입력 저장소 밖의 존재하지 않는 새 폴더로 지정한다. 경로는 실제 절대 경로로 해석한다. 기존 출력은 덮어쓰지 않는다.

```sh
python3 "<skill>/scripts/collect_sample.py" "<request.json>" --adapter python-auth-sample --output "<new-output>"
```

종료 코드와 JSON status를 함께 확인한다. completed만 보고 생성 성공이며 테스트 통과·구현 완료·합의가 아니다. summary.test_runs, dependencies, review_state를 확인해 실패·미실행·미확인 사항을 함께 설명한다. 실패 시 오류와 필요한 조치를 알리고 실패 폴더를 Studio에 접수하도록 안내하지 않는다.

성공하면 보고 폴더, 보고 ID·개정, 영역, 기획 기준, 테스트 결과를 알려준다. Studio의 해당 협업 건에서 **개발 보고 접수**로 이 폴더를 선택하고 보고가 모이면 비교하도록 안내한다. 보고 폴더 내부의 report.json 하나만 선택하지 않는다. 접수는 사용자가 선택한 협업 건에 연결되며 이 스킬이 자동 제출하거나 협업 건 ID를 보고에 추가하지 않는다.

원본 최신성을 다시 확인해야 할 때만 실행한다.

```sh
python3 "<skill>/scripts/report.py" check "<bundle>" --repo "<repo>" --baseline "<baseline.json>"
```

이 결과도 확인 시점의 상태다. 원격 게시·인증·사람 승인·코드 수정은 수행하지 않는다.
