---
name: condaa-book
description: 지금 나눈 대화를 바탕으로 숏북(콘다의 짧은 전자책) 한 권을 완성해 콘다(condaa.com)에 바로 출간한다. 표지, 목차, 조판, 판매 페이지까지 한 번에 만들어진다. "이 대화를 콘다에 책으로 내 줘", "콘다에 출간해 줘", "이 내용으로 책 만들어 줘", "방금 낸 책 제목 바꿔 줘", "condaa book" 같은 요청에 사용.
---

# 대화를 책으로: 콘다 출간

지금 대화를 재료로 책 한 권을 써서 콘다(condaa.com)에 바로 출간합니다. 조판, 목차, 판매 페이지는 콘다가 만들고 출간 주소가 바로 나옵니다.

스크립트는 이 스킬 폴더의 `scripts/publish.py` 입니다.

## 먼저 안내를 읽는다

책 쓰는 법은 콘다 서버에 있습니다. 늘 최신 안내를 받아 그대로 따릅니다.

```
python3 scripts/publish.py --guide
```

- 본문에 표, 수식, 도형, 그림, 참고문헌을 넣을 때: `python3 scripts/publish.py --guide figures`
- 낸 책을 고칠 때: `python3 scripts/publish.py --guide edit`

안내에 나오는 도구 이름은 이 스킬에서 아래와 같습니다.

| 안내의 이름 | 이 스킬에서 |
|---|---|
| `condaa_me` | `python3 scripts/publish.py --me` |
| `condaa_publish_book` | `book.json` 을 쓰고 `python3 scripts/publish.py book.json --send` |
| `condaa_update_book` | `changes.json` 을 쓰고 `python3 scripts/publish.py changes.json --update` |
| `condaa_get_status` | 스크립트가 끝날 때까지 알아서 확인한다 |
| `condaa_get_book` | `python3 scripts/publish.py --read <책 주소> [글 번호]` |
| 표지 그림(`condaa_cover_upload`, `cover_file`) | 만든 파일의 경로를 `cover.image_path` 에 넣는다(스크립트가 올린다). 주소가 있으면 `cover.url` |
| 본문 그림(`condaa_image_upload`, `image_files`) | 본문에 `![설명](그림파일경로 "캡션")` 처럼 파일 경로를 적는다(스크립트가 올려서 넣는다). 주소가 있으면 `![설명](https://… "캡션")` |

## book.json

```json
{
  "title": "책 제목",
  "abstract": "판매 페이지 소개글",
  "price_con": 100,
  "category": "소설ㆍ시ㆍ에세이ㆍ자기계발",
  "tags": ["핵심낱말", "셋에서", "다섯"],
  "author": {"name": "저자명"},
  "pieces": [
    {"type": "prologue", "title": "앞글 제목", "markdown": "본문"},
    {"title": "글 제목", "markdown": "본문"},
    {"type": "epilogue", "title": "맺음글 제목", "markdown": "본문"}
  ],
  "cover": {"image_path": "cover.png"}
}
```

- 글의 수와 길이는 책에 맞게 정합니다. 앞글과 맺음글은 없어도 됩니다.
- `price_con`, `author` 를 비우면 지난 책과 같습니다. 첫 책이면 가격(100콘 / 1,000콘)을 한 번 묻습니다.
- `cover` 를 비우면 콘다가 책에 맞는 표지를 그립니다(저자의 아나 토큰 사용). 분위기는 `cover.instruction` 에.
- 보내기 전에 `--check` 로 미리 볼 수 있습니다. 맞지 않는 것은 서버가 무엇을 고칠지 알려 주니 고쳐서 다시 보냅니다.
- 보낸 `book.json` 은 대화가 끝나도 남는 곳에 둡니다. 고칠 때 씁니다.

## 낸 책 고치기

`changes.json` 에 책 주소와 바꿀 것만 넣습니다.

```json
{"book": "https://condaa.com/product/each/12345", "title": "새 제목", "cover": {"image_path": "cover2.png"}}
```

```
python3 scripts/publish.py changes.json --update
```

자세한 법은 `--guide edit` 에 있습니다.

## 콘다에 연결하기

- **콘다 로그인으로 연결**: `python3 scripts/publish.py --login` 을 실행하면 브라우저가 열립니다. 사용자가 콘다에 로그인하고 "연결하기"를 누르면 끝납니다. 스크립트가 주소를 출력하니, 브라우저가 열리지 않으면 그 주소를 사용자에게 전합니다.
- **API 키로 연결**: 브라우저를 띄울 수 없는 환경에서는 `https://ana.condaa.com/keys/` 에서 만든 키(`cnd_` 로 시작)를 환경 변수 `CONDAA_API_KEY` 나 스킬 폴더의 `key.env` 에 넣습니다(`key.env.example` 참고).
- 연결되지 않았으면 스크립트가 방법을 알려 줍니다. 그 안내를 사용자에게 전합니다.
- **연결 정보와 키 값은 스크립트만 읽습니다.** 화면과 대화에는 이름까지만 씁니다.

## 서버 응답

| code | 뜻 | 다음 |
|---|---|---|
| `price_required` | 첫 책인데 가격이 없음 | 100콘 / 1,000콘을 고르게 한다 |
| `author_required` | 저자명이 없거나 새 저자명에 소개가 없음 | 저자명과 소개를 받아 다시 보낸다 |
| `invalid_field` | 형식이 맞지 않음(`field` 가 어느 칸인지, `message` 가 고칠 것) | 고쳐서 다시 보낸다 |
| `no_change` | 고칠 내용이 없음 | 바꿀 항목을 넣어 다시 보낸다 |
| `busy` | 그 책을 지금 만드는 중 | 잠시 뒤 다시 보낸다 |
| `daily_limit` | 오늘 낼 수 있는 권수를 다 씀 | 내일 다시 |
| `unauthorized` | API 키가 없거나 삭제된 키 | 아나의 API 키 메뉴에서 새로 만들어 넣는다 |
| `no_network` | 서버에 닿지 못함 | 실행 환경의 바깥 접속 허용 목록에 `ana.condaa.com` 을 넣는다 |
| `stale` | 고치려는 글이 그사이 바뀜 | `--read` 로 지금 글을 다시 받아 고친다 |
| `rate_limited` | 요청이 너무 잦음 | 잠시 뒤 다시 |
| `paused`, `not_allowed` | 지금은 이 기능을 쓸 수 없음 | `message` 를 사용자에게 전한다 |

같은 책을 두 번 보내면 새로 만들지 않고 먼저 낸 책의 주소가 돌아옵니다.
