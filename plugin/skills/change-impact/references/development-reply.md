# 선택 코드·로그 개발 답변 수집

로컬 전용 수집 도구. Studio의 개발 답변 양식에 선택 코드와 테스트 로그 사본을 첨부한다. 임의 프로젝트의 자동 의미 분석·테스트 실행·서버 계약 검증 도구가 아니다. Planning Kit change-impact 스킬에 포함한다.

## 실행

`node <skill>/scripts/collect-reply.mjs 입력.json 새답변.json`

입력 형식:

```json
{
  "reply": {
    "profile": "impact-reply/0.1",
    "replyId": "Studio 양식의 값 유지",
    "caseId": "Studio 양식의 값 유지",
    "reportId": "Studio 양식의 값 유지",
    "collectionHash": "Studio 양식의 값 유지",
    "findingId": "Studio 양식의 값 유지",
    "author": "답변자",
    "observation": "코드에서 확인한 내용",
    "work": "필요한 작업",
    "risks": "예상 위험 또는 없음",
    "questions": "확인 질문 또는 없음"
  },
  "source": {
    "root": "/absolute/development/repository",
    "component": "client",
    "codeVersion": "확인한 코드 버전",
    "files": [
      {"path": "src/main.js", "kind": "code"},
      {"path": "test-results/result.log", "kind": "test-log"}
    ]
  }
}
```

`reply`에는 Studio에서 복사한 양식 또는 전달 묶음의 `replyTemplate`을 사용한다. 위 예시의 식별자 문자열을 그대로 쓰면 Studio에서 거절된다. `component`는 client/server 중 하나다. 테스트 로그가 없으면 code 항목만 지정한다. 생성된 새답변.json을 같은 협업 건의 ‘개발 답변 파일 접수’로 읽는다.

- 상대 경로로 명시한 UTF-8 텍스트 최대 40파일, 내용 합계 512KiB. 코드 파일 최소 1개.
- 코드 버전은 작성자의 입력(`versionVerification: declared`)이며 Git 형상 자동 검증이 아니다.
- `testExecution: not_executed`: 도구가 테스트를 실행하지 않음. test-log는 제출자가 제공한 사본.
- 파일 내용·SHA-256을 보존하고 수집 종료 전 재대조. Studio에서도 해시와 규격을 확인한다.
- 저장소 밖의 새 파일로만 출력. 기존 출력 덮어쓰기·경로 이탈·심볼릭 링크·중복 파일 거절.
- Studio 답변 접수 파일은 1MiB 이하. 특수문자 JSON 이스케이프로 이 제한을 넘으면 선택 파일을 줄인다.
- 원격 전송·실제 승인·협업 종료 없음. 수집된 사본을 검토 없이 실제 기능 성공으로 해석하지 않는다.

검사: `node --test tools/development-report/test.mjs`.
