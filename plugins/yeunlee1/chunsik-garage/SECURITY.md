# Security policy / 보안 정책

## Reporting a vulnerability

Please report a security problem privately. Open the **Security** tab of this repository and choose **Report a vulnerability**. Do not put the details in a public issue.

We will answer in the private report. A fix goes out in the next release, and the release notes say what it fixed.

## Supported versions

Only the latest release on the `main` branch gets security fixes. To update, follow the update steps in the README.

## What the program touches

- The program and the report page make no network requests. They read your local Claude Code, Codex, and Gemini CLI records and settings, and the ChatGPT or Claude.ai export files you add, on your PC. The role practice page makes no network requests either.
- The practical exam (pilot, Claude Code or Codex on Windows 11) is the only exception, step by step through dialog boxes the program opens itself. After the first, the settings check asks the tool that will take the exam: Codex for its version, settings, and managed policy, or Claude Code for its version and sign-in status, along with whether this PC has a managed policy for it. Codex may contact OpenAI, and Claude Code may contact Anthropic, with your usual sign-in; no model is called. After the second, the exam runs that tool, which talks to its provider, runs model-written code with your account permissions, and uses your quota. Programs it starts separately may keep running after cancellation or timeout.
- The program never prints the value of an API key or token it finds in your settings. It prints only where the key is written.
- The tune-up changes only the items you approve, writes a record first, and can undo each change.

---

## 취약점 알리기

보안 문제는 비공개로 알려 주세요. 이 저장소의 **Security** 탭에서 **Report a vulnerability**를 고르면 됩니다. 자세한 내용을 공개 이슈에 적지 마세요.

답은 비공개 신고 안에서 드립니다. 고친 것은 다음 배포에 담고, 배포 안내에 무엇을 고쳤는지 적습니다.

## 지원하는 버전

`main` 브랜치의 최신 배포만 보안 수정을 받습니다. 업데이트는 README의 업데이트 방법을 따릅니다.

## 프로그램이 건드리는 것

- 프로그램과 결과 화면은 네트워크로 요청을 보내지 않습니다. 내 PC에 있는 Claude Code, Codex, Gemini CLI의 기록과 설정, 직접 넣은 ChatGPT·Claude.ai 내보내기 파일을 읽습니다. 직군 시험 화면도 네트워크로 요청을 보내지 않습니다.
- 실전 시험(시범, Windows 11의 Claude Code나 Codex)만 예외이고, 프로그램이 직접 띄우는 확인창을 단계마다 승인할 때만 그렇습니다. 첫 확인창 뒤의 셋팅 확인은 시험을 볼 도구에 묻습니다. Codex에는 버전·셋팅·관리 정책을, Claude Code에는 버전과 로그인 상태를 묻고 PC에 Claude Code 관리 정책이 있는지 봅니다. 이때 Codex는 OpenAI에, Claude Code는 Anthropic에 평소 로그인으로 접속할 수 있습니다. 모델은 부르지 않습니다. 둘째 확인창 뒤의 시험은 그 도구를 실행하고, 도구는 제공자와 통신하며 모델이 만든 코드를 내 계정 권한으로 실행하고 사용량이 듭니다. 따로 시작된 프로그램은 취소하거나 시간이 다 돼도 계속 돌 수 있습니다.
- 설정에서 찾은 API 키나 토큰의 값은 내놓지 않습니다. 어디에 적혀 있는지만 내놓습니다.
- 정비는 승인한 것만 바꾸고, 기록을 먼저 남기고, 하나씩 되돌릴 수 있습니다.
