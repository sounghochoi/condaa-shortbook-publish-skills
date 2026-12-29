<div align="center">

# 콘다 숏북 · Condaa Shortbook

**AI 와 나눈 대화, 읽고 흘려보내지 마세요. 책으로 남겨 두세요.**

Don't let a good conversation with ChatGPT or Claude scroll away.<br>
Say one sentence and it becomes a finished short e-book, published on [condaa.com](https://condaa.com).

[![License: MIT](https://img.shields.io/badge/license-MIT-0B7A5C.svg)](LICENSE)
[![MCP](https://img.shields.io/badge/MCP-Streamable%20HTTP-0B7A5C.svg)](https://ana.condaa.com/keys/docs/#mcp)
[![Claude](https://img.shields.io/badge/Claude-plugin%20%2B%20skill-33333B.svg)](#claude)
[![ChatGPT](https://img.shields.io/badge/ChatGPT-skill-33333B.svg)](#chatgpt)
[![Python](https://img.shields.io/badge/python-3.8%2B-33333B.svg)](skills/condaa-book/scripts/publish.py)

[시작하기](#시작하기) · [API 키 받기](#api-키-받기) · [Claude](#claude) · [Claude Code · Codex](#claude-code--codex) · [ChatGPT](#chatgpt) · [개발 문서](https://ana.condaa.com/keys/docs/)

</div>

---

## 대화가 책이 됩니다

ChatGPT, Claude 와 나눈 대화에는 오래 고민한 생각, 정리된 지식, 다시 꺼내 보고 싶은 답이 들어 있습니다. 그런데 대화창을 닫으면 다시 찾기 어렵습니다.

이 스킬을 설치해 두고 대화 끝에 한마디만 하세요.

> **"지금까지 대화 내용을 책으로 출간해 줘"**

그러면 AI 가 그 대화를 재료로 책 한 권을 새로 쓰고, 콘다에 바로 출간합니다.

- **다시 보기 좋습니다.** 흩어진 문답이 목차와 장이 있는 한 권으로 정리됩니다. 내 책은 언제든 다시 펼쳐 읽을 수 있습니다.
- **내 이름으로 나갑니다.** 처음부터 끝까지 저자의 이름으로, 저자의 목소리로 쓴 책입니다.
- **팔리면 수익이 됩니다.** 출간과 동시에 판매 페이지가 열리고, 판매되면 정산금을 받습니다.
- **손댈 것이 없습니다.** 표지, 목차, 조판, 판매 페이지는 콘다의 책 제작 서비스 **아나**가 만듭니다. 보통 30초에서 2분이면 출간 주소가 나옵니다.
- **말로 고칩니다.** "제목 바꿔 줘", "3장을 더 쉽게 써 줘"처럼 말하면 수정본이 다시 출간됩니다.

이렇게 나오는 책을 **숏북(Shortbook)** 이라고 부릅니다. 콘다의 짧은 전자책으로, 글로 된 숏폼이라고 보면 됩니다. 스마트폰에서 바로 펼쳐 끝까지 읽을 수 있습니다.

## 시작하기

쓰는 곳에 맞는 방법 하나를 고르면 됩니다. 콘다 계정이 필요하고, 책을 내려면 크리에이터로 등록되어 있어야 합니다.

| 쓰는 곳 | 방법 | 필요한 것 |
|---|---|---|
| Claude (웹 · 데스크톱 · 모바일) | [커넥터](#claude) | 콘다 로그인 |
| Claude Code · Codex | [MCP 서버 또는 스킬](#claude-code--codex) | 콘다 로그인 |
| ChatGPT | [스킬](#chatgpt) | API 키 |
| 직접 만든 프로그램 · 자동화 | [REST API](https://ana.condaa.com/keys/docs/#rest) | API 키 |

## API 키 받기

Claude 와 Claude Code, Codex 는 콘다 로그인만으로 연결되므로 이 단계가 필요 없습니다. 브라우저를 띄울 수 없는 자동화나 ChatGPT 스킬, REST API 로 쓸 때만 API 키를 받습니다.

1. **콘다에 가입하고 로그인합니다.** https://condaa.com/login
2. **크리에이터로 등록합니다.** https://condaa.com/creator/join?next=ana
   이미 크리에이터라면 건너뜁니다. 저자명과 저자 소개를 넣어 두면 책에 그대로 쓰입니다.
3. **API 키 화면을 엽니다.** https://ana.condaa.com/keys/
   아나 왼쪽 메뉴의 **API 키**와 같은 화면입니다. 로그인하지 않았다면 로그인 화면을 거쳐 이 화면으로 돌아옵니다.
4. **키를 만듭니다.** "키 생성" 아래 **키 이름** 칸에 쓰는 곳을 알아볼 이름(예: `집 컴퓨터 Claude`)을 넣고 **키 생성** 단추를 누릅니다.
5. **키를 복사합니다.** 화면 위쪽에 `cnd_` 로 시작하는 44자 키와 **복사** 단추가 나타납니다. 이 값은 지금 한 번만 보입니다. 화면을 벗어나면 다시 볼 수 없으니 바로 복사합니다.
6. **키를 넣어 둡니다.** 아래 둘 중 하나면 됩니다.
   - 환경 변수: `export CONDAA_API_KEY=cnd_...`
   - 스킬 폴더의 `key.env` 파일에 한 줄: `CONDAA_API_KEY=cnd_...`
7. **연결을 확인합니다.**
   ```bash
   python3 ~/.claude/skills/condaa-book/scripts/publish.py --me
   ```
   저자명, 기본 가격, 최근에 낸 책이 나오면 준비가 끝났습니다. 스크립트 없이 확인하려면 다음과 같습니다.
   ```bash
   curl -H "Authorization: Bearer $CONDAA_API_KEY" https://ana.condaa.com/api/book/me
   ```

알아 둘 것

- 키는 계정마다 5개까지 만들 수 있습니다. 쓰는 곳마다 따로 만들어 두면 관리하기 쉽습니다.
- 키를 잃어버렸거나 노출된 것 같으면 같은 화면의 "내 API 키" 목록에서 삭제하고 새로 만듭니다.
- 키는 비밀번호처럼 다룹니다. 대화창이나 저장소에 붙여 넣지 않습니다.

## Claude

콘다 로그인만으로 연결합니다. API 키는 필요하지 않습니다.

1. Claude **설정 › 커넥터 › 사용자 지정 커넥터 추가**
2. 주소에 아래 값을 넣고 연결합니다.
   ```
   https://ana.condaa.com/mcp
   ```
3. 콘다 로그인 화면에서 로그인하고 **연결하기**를 누릅니다.
4. 대화창에서 "이 대화를 콘다에 책으로 내 줘"라고 합니다.

커넥터와 스킬을 한 번에 넣으려면 플러그인으로 설치합니다.

```
/plugin marketplace add sounghochoi/condaa-shortbook-publish-skills
/plugin install condaa@condaa
```

연결한 앱은 [아나 › API 키](https://ana.condaa.com/keys/)의 **연결된 앱**에서 언제든 끊을 수 있습니다.

## Claude Code · Codex

API 키 없이 콘다 로그인으로 연결합니다. 둘 중 편한 쪽을 고르세요.

### 방법 1. MCP 서버로 연결 (명령 한 줄)

```bash
claude mcp add --transport http condaa https://ana.condaa.com/mcp
```

Claude Code 에서 `/mcp` 를 열어 `condaa` 를 고르면 브라우저가 열립니다. 콘다에 로그인하고 **연결하기**를 누르면 끝납니다. 이제 "지금까지 대화 내용을 콘다에 책으로 출간해 줘"라고 하면 됩니다.

### 방법 2. 스킬로 설치

1. 스킬을 내려받아 스킬 폴더에 넣습니다.
   ```bash
   git clone https://github.com/sounghochoi/condaa-shortbook-publish-skills.git
   cp -r condaa-shortbook-publish-skills/skills/condaa-book ~/.claude/skills/
   ```
2. 콘다에 연결합니다. 브라우저가 열리면 콘다에 로그인하고 **연결하기**를 누릅니다.
   ```bash
   python3 ~/.claude/skills/condaa-book/scripts/publish.py --login
   ```
3. 연결을 확인합니다. 저자명, 기본 가격, 최근에 낸 책이 나오면 준비가 끝났습니다.
   ```bash
   python3 ~/.claude/skills/condaa-book/scripts/publish.py --me
   ```
4. "지금까지 대화 내용을 콘다에 책으로 출간해 줘"라고 합니다.

스크립트는 파이썬 3 표준 라이브러리만 씁니다. 따로 설치할 것이 없습니다. 연결 정보는 스킬 폴더의 `login.json` 에 이 컴퓨터에서만 읽을 수 있게 저장됩니다.

| 명령 | 하는 일 |
|---|---|
| `publish.py --login` | 브라우저에서 콘다 로그인으로 연결 |
| `publish.py --logout` | 이 컴퓨터의 연결 정보 지우기 |
| `publish.py --me` | 연결 확인 |
| `publish.py book.json --check` | 형식 검사. 보내지 않습니다 |
| `publish.py book.json --send` | 출간 |
| `publish.py changes.json --update` | 낸 책 고치기 |

브라우저를 띄울 수 없는 서버나 자동화에서는 [API 키](#api-키-받기)를 씁니다. 환경 변수 `CONDAA_API_KEY` 가 있으면 그것을 먼저 씁니다.

## ChatGPT

[`chatgpt`](chatgpt) 폴더를 통째로 묶어(zip) ChatGPT 에 올립니다. 스킬 폴더의 `key.env` 에 API 키를 넣어 둡니다. 표지는 ChatGPT 가 그려서 함께 보냅니다.

## 책은 이렇게 만들어집니다

| | |
|---|---|
| **구성** | 프롤로그, 본문 5장, 에필로그가 기본입니다. 원하는 구성이 있으면 그대로 따릅니다 |
| **분량** | 장마다 3,500~5,000자를 권합니다. 책의 성격에 따라 달라도 됩니다 |
| **목소리** | 처음부터 끝까지 저자의 이름으로, 저자의 목소리로 나갑니다 |
| **가격** | 100콘 또는 1,000콘. 첫 책에서 한 번 고르면 다음부터 같은 가격으로 나갑니다 |
| **표지** | 직접 만들어 보내거나, 비워 두면 아나가 그립니다 |
| **한도** | 하루 10권까지 출간, 고치기는 하루 30번 |
| **비용** | 원고를 보내고 출간하는 데는 비용이 들지 않습니다. 아나가 표지를 그릴 때만 아나 토큰을 씁니다 |

책 형식과 오류 코드는 [개발 문서](https://ana.condaa.com/keys/docs/)에 있습니다.

## 저장소 구성

```
.
├── claude-plugin/          Claude 플러그인: 커넥터 + 스킬 (콘다 로그인)
│   ├── .claude-plugin/plugin.json
│   ├── .mcp.json
│   └── skills/condaa-book/SKILL.md
├── skills/condaa-book/     Claude Code · Codex 용 스킬 (API 키)
│   ├── SKILL.md
│   ├── key.env.example
│   └── scripts/publish.py
├── chatgpt/                ChatGPT 용 스킬 (API 키)
│   ├── plugin.json
│   └── skills/condaa-book/
└── .claude-plugin/marketplace.json
```

## 보안

- API 키는 비밀번호처럼 다룹니다. 대화창에 붙여 넣거나 저장소에 올리지 않습니다. `key.env` 는 `.gitignore` 에 들어 있습니다.
- 키와 연결로 할 수 있는 일은 내 계정으로 숏북을 내고, 이렇게 낸 숏북을 고치는 것입니다. 로그인, 결제, 정산에는 쓰이지 않습니다.
- 로그인으로 연결한 앱은 [아나 › API 키](https://ana.condaa.com/keys/)의 **연결된 앱**에서 언제든 끊을 수 있습니다.
- 노출된 것 같으면 [아나 › API 키](https://ana.condaa.com/keys/)에서 그 키를 삭제하고 새로 만듭니다.
- 출간하는 글의 저작권과 내용에 대한 책임은 계정 주인에게 있습니다.

## 문의

- 개발 문서: https://ana.condaa.com/keys/docs/
- 버그와 제안: 이 저장소의 [Issues](../../issues)
- 콘다: https://condaa.com

## 라이선스

[MIT](LICENSE) © 2026 Condaa
