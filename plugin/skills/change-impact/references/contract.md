# change-impact/0.1 로컬 분석 규격

JSON의 필드는 다음 예시를 따른다. current와 previous는 기획 문서 묶음, implementation은 개발 코드 묶음이다. previous가 없으면 null. root는 로컬 절대 경로, files는 승인된 상대 경로와 SHA-256 목록이다. requirements는 files에 포함된 REQ 문서 경로다. 미커밋/미추적 문서도 파일 해시로 고정한다.

```json
{
  "profile":"change-impact/0.1",
  "title":"저장 기획 반영 영향",
  "analyst":"분석 주체 · 개발자 확인 전",
  "planningStatus":"draft",
  "current":{"root":"/selected/planning","requirements":"docs/REQ.md","files":[{"path":"docs/REQ.md","sha256":"64자리 실제 해시"}]},
  "previous":null,
  "implementation":{"root":"/selected/development","files":[{"path":"src/save.ts","sha256":"64자리 실제 해시"}]},
  "limits":["서버와 실제 실행은 미검토"],
  "findings":[{
    "id":"save-path",
    "requirementIds":["REQ-001"],
    "title":"저장 응답과 목록 갱신을 연결해야 합니다",
    "assessment":"difference",
    "currentBehavior":"선택한 함수는 배열을 갱신합니다.",
    "neededWork":"서버 저장 응답과 화면 갱신을 연결합니다.",
    "owner":"클라이언트·서버",
    "question":"저장 실패 시 목록 변경을 어떻게 처리하나요?",
    "citations":[
      {"source":"current/docs/REQ.md","start":10,"end":10,"quote":"해당 REQ 본문 줄에서 실제로 읽은 문구"},
      {"source":"implementation/src/save.ts","start":5,"end":5,"quote":"해당 코드 줄에서 실제로 읽은 코드"}
    ],
    "risks":[{"surface":"목록","effect":"저장 실패 후 목록 불일치 가능","reason":"배열을 즉시 갱신하는 경로와 비동기 저장 연결","citationIndexes":[1]}],
    "retest":["저장 실패 후 목록 상태"]
  }]
}
```

assessment는 difference 또는 needs_confirmation. 영향은 실행기에서 candidate로 고정한다. 각 requirementId마다 해당 요구사항 블록 안의 인용 1개 이상과 개발 코드 인용 1개 이상이 필요하다. start/end는 1부터 시작하는 줄 번호, quote는 지정 줄 안에 실제로 포함된 문자열. quote 일치는 분석의 의미 정확성까지 보장하지 않는다.

이전 기획이 있으면 ID별 added/removed/modified/unchanged 문서 변경을 계산한다. 문구 변경이지 의미 확정이 아니다. 현재 기획 항목 전체의 coverage를 생성하며 finding이 없는 항목은 근거 부족이다. 삭제 항목도 이전 기획 인용으로 finding 작성 가능하다.

결과 폴더: request.json, analysis.json, review-request.md, sources/의 선택 파일 사본, 마지막 collection.json. 완료 묶음의 모든 파일 해시를 검증한다. 배포용 정식 서명이나 사람 승인 인증은 아니다. 로컬 경로와 선택 코드 사본을 포함하므로 원격 공유가 자동 허용되는 것은 아니다.

check는 원본 선택 파일 해시와 저장소 HEAD/dirty를 재확인한다. 변경 stale, 접근/Git 확인 불가 unknown. current는 확인 시점의 선택 범위 일치만 뜻한다. 원본 전체의 모든 변경이나 영향 없음 보장은 아니다.


## 선택 파일 입력 준비

prepare 입력 selection.json: title, analyst, planningStatus, limits와 current/previous/implementation을 지정한다. 각 소스는 절대 root와 상대 경로 문자열 배열 files를 받으며 기획 소스에는 requirements도 지정한다. 이전 기준이 없으면 previous=null을 명시한다. 예: current.files=["docs/REQ.md"]. 출력 request.json은 files를 path/sha256 객체 배열로 바꾸며 findings=[]이다.

prepare는 UTF-8 텍스트·경로·중복·크기·요구사항 형식과 읽기 전후 해시를 검사한다. 출력은 입력 repo 밖의 새 파일이어야 하며 기존 파일은 덮어쓰지 않는다. 출력 상태 prepared_not_analyzed는 수집 준비 성공만 뜻한다. 이후 findings를 작성하고 create/verify/check를 실행한다. 소스별 100파일, 파일당 4MiB, 전체 32MiB 제한. 원본 변경 시 다시 준비하고 분석한다.
