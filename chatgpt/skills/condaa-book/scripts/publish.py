#!/usr/bin/env python3
"""대화로 완성한 책 한 권을 아나 콘다에 출간한다.

    python3 publish.py --me                      # 연결 확인: 저자, 기본 가격, 남은 토큰, 최근에 낸 책
    python3 publish.py book.json --check         # 형식 검사(보내지 않음)
    python3 publish.py book.json --send          # 출간하고 주소를 알려 준다
    python3 publish.py changes.json --update     # 이미 낸 책을 고쳐 다시 출간한다(changes.json 에 book 과 바꿀 항목만)

API 키: https://ana.condaa.com/keys/ 에서 만든 cnd_… 값을 환경 변수 CONDAA_API_KEY 에 넣거나,
스킬 폴더의 key.env 에 CONDAA_API_KEY=cnd_… 한 줄로 넣는다. 값은 출력하지 않는다. 표준 라이브러리만 쓴다.
"""
import base64
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

HOSTS = {"condaa": "https://ana.condaa.com"}
KEY_NAME = "condaa_api_key"
SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FILES = [os.path.join(SKILL_DIR, "key.env"), os.path.join(SKILL_DIR, ".env"), ".env"]
CATEGORIES = ["소설ㆍ시ㆍ에세이ㆍ자기계발", "인문ㆍ역사ㆍ문화ㆍ예술", "경제ㆍ경영ㆍ정치ㆍ사회", "과학ㆍ컴퓨터ㆍ기술ㆍ공학",
              "가정ㆍ육아ㆍ건강ㆍ요리", "여행ㆍ스포츠ㆍ실용ㆍ종교", "취업ㆍ수험서ㆍ외국어ㆍ기타"]
PRICES = (100, 1000)
PIECE_MIN, PIECE_MAX, BOOK_MAX = 300, 20000, 200000


def _env_file_value(name):
    for f in ENV_FILES:
        p = os.path.expanduser(f)
        if not os.path.isfile(p):
            continue
        for line in open(p, encoding="utf-8", errors="ignore"):
            m = re.match(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$", line)
            if m and m.group(1).lower() == name:
                v = m.group(2).strip().strip("'\"")
                if v:
                    return v, p
    return "", ""


def find_key(env):
    names = [KEY_NAME]
    for n in names:
        for var in (n, n.upper()):
            if os.environ.get(var):
                return os.environ[var].strip(), "환경 변수"
        v, where = _env_file_value(n)
        if v:
            return v, where
    return "", ""


def no_key(env):
    return ("API 키가 아직 없어요. https://ana.condaa.com/keys/ 에서 API 키를 만든 뒤 "
            "환경 변수 CONDAA_API_KEY 에 넣거나, 스킬 폴더의 key.env 에 CONDAA_API_KEY=cnd_… 한 줄로 넣어 주세요.")


def which_env(args):
    return "condaa"


def call(env, key, path, data=None, timeout=90):
    req = urllib.request.Request(HOSTS[env] + path, data=(json.dumps(data, ensure_ascii=False).encode("utf-8") if data is not None else None),
                                 method="POST" if data is not None else "GET",
                                 headers={"Authorization": "Bearer " + key, "Content-Type": "application/json; charset=utf-8", "User-Agent": "condaa-book-skill/3"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            status, text = r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        status, text = e.code, e.read().decode("utf-8", "replace")
    except (urllib.error.URLError, OSError) as e:   # 대화창의 실행 환경이 바깥 접속을 막아 둔 경우가 많다
        return 0, {"ok": False, "code": "no_network", "message": f"{HOSTS[env]} 에 닿지 못했어요({str(getattr(e, 'reason', e))[:80]}). 이 실행 환경에서 바깥 접속이 막혀 있을 수 있어요"}
    try:
        return status, json.loads(text)
    except ValueError:
        return status, {"ok": False, "code": "bad_response", "message": text[:200]}


def normalize(book):
    """옛 모양(author 가 글자, author_intro 따로)도 받아 서버가 받는 모양으로 맞춘다. 표지 그림 파일이 있으면 읽어 넣는다."""
    b = dict(book)
    a = b.get("author")
    if isinstance(a, str):
        b["author"] = {"name": a, "intro": b.pop("author_intro", "") or ""}
    elif not isinstance(a, dict):
        b["author"] = {}
    b.pop("author_intro", None)
    cover = dict(b.get("cover") or {})
    path = cover.pop("image_path", "") or b.pop("cover_image_path", "")
    if path:
        with open(os.path.expanduser(path), "rb") as f:
            cover["image_base64"] = base64.b64encode(f.read()).decode("ascii")
    b["cover"] = cover
    b.setdefault("client", "claude-skill")
    return b


def check(b):
    """서버와 같은 규칙으로 미리 본다(서버가 다시 검사한다)."""
    errs = []
    title = str(b.get("title") or "").strip()
    if not title or len(title) > 60:
        errs.append("title: 제목은 1~60자")
    ab = str(b.get("abstract") or "").strip()
    if not 100 <= len(ab) <= 3000:
        errs.append("abstract: 소개글은 100~3,000자")
    if isinstance(b.get("price_con"), str) and b["price_con"].replace(",", "").strip().isdigit():
        b["price_con"] = int(b["price_con"].replace(",", "").strip())
    if b.get("price_con") not in PRICES + (None, ""):
        errs.append("price_con: 100 또는 1000(비워 두면 지난 책과 같은 가격)")
    if b.get("category") not in CATEGORIES:
        errs.append("category: 다음 중 하나를 글자 그대로 — " + " / ".join(CATEGORIES))
    tags = [t for t in (b.get("tags") or []) if str(t).strip()]
    if not 2 <= len(tags) <= 8:
        errs.append("tags: 해시태그는 2~8개")
    pieces = b.get("pieces") or []
    kinds = [p.get("type", "chapter") for p in pieces]
    if kinds.count("chapter") < 1 or kinds.count("prologue") > 1 or kinds.count("epilogue") > 1:
        errs.append("pieces: 장(chapter)은 하나 이상, 프롤로그·에필로그는 하나씩까지")
    if ("prologue" in kinds and kinds[0] != "prologue") or ("epilogue" in kinds and kinds[-1] != "epilogue"):
        errs.append("pieces: 프롤로그는 맨 앞, 에필로그는 맨 뒤")
    total, toc, n = 0, [], 0
    for i, p in enumerate(pieces, 1):
        t = str(p.get("title") or "").strip(); md = str(p.get("markdown") or "").strip()
        if not t:
            errs.append(f"pieces[{i}].title: 제목이 없어요")
        if not PIECE_MIN <= len(md) <= PIECE_MAX:
            errs.append(f"pieces[{i}].markdown: {PIECE_MIN:,}~{PIECE_MAX:,}자(지금 {len(md):,}자)")
        total += len(md)
        k = p.get("type", "chapter")
        if k == "chapter":
            n += 1; toc.append(f"{n}. {t}")
        else:
            toc.append(("프롤로그 · " if k == "prologue" else "에필로그 · ") + t)
    if total > BOOK_MAX:
        errs.append(f"본문 전체는 {BOOK_MAX:,}자까지(지금 {total:,}자)")
    a = b.get("author") or {}
    summary = {"제목": title, "가격": f"{b.get('price_con')}콘" if b.get("price_con") else "지난 책과 같은 가격", "분류": b.get("category"), "해시태그": tags, "조각": len(pieces), "본문 글자 수": total,
               "저자": a.get("name") or "지난 책과 같은 저자",
               "표지": "보낸 그림" if (b.get("cover") or {}).get("image_base64") else "아나가 그림(토큰이 모자라면 기본 표지)", "목차": toc}
    return errs, summary


def show(d):
    extra = []
    if "tokens_left" in d:
        extra.append(f"남은 토큰 {d['tokens_left']:,}")
    if "books_left_today" in d:
        extra.append(f"오늘 남은 권수 {d['books_left_today']}")
    return (" · " + " · ".join(extra)) if extra else ""


def main():
    args = sys.argv[1:]
    env = which_env(args)
    path = next((a for a in args if not a.startswith("--")), "")
    if "--me" in args:
        key, where = find_key(env)
        if not key:
            print(no_key(env)); return 2
        status, d = call(env, key, "/api/book/me", timeout=30)
        if status != 200 or not d.get("ok"):
            print(f"연결 실패: HTTP {status} {d.get('message', '')}")
            if status == 404:
                print("서버에서 원고 창구를 찾지 못했어요. 잠시 뒤 다시 해 주세요.")
            return 1
        print(f"연결됨: {d['nickname']}{show(d)}" + ("" if d.get("enabled") else " · 이 계정에는 아직 열리지 않았어요"))
        names = [p["name"] for p in d.get("author_profiles") or []]
        da, dp = d.get("default_author") or "", d.get("default_price_con")
        print("저자명: " + (", ".join(n + ("(기본)" if n == da else "") for n in names) if names else "아직 없음 → 첫 책에 저자명과 저자 소개를 함께 보낸다"))
        print("가격: " + (f"기본 {dp:,}콘(지난 책과 같게). 바꾸려면 price_con 에 100 또는 1000" if dp else "아직 정한 적 없음 → 첫 책에 100콘 또는 1,000콘을 정한다"))
        for bk in d.get("recent_books") or []:
            print(f"최근 책: {bk['title']} · {bk['price_con']:,}콘 · {bk['url']}")
        return 0
    if not path:
        print(__doc__); return 2
    book = normalize(json.load(open(path, encoding="utf-8")))
    if "--update" in args:
        return update(env, book)
    errs, summary = check(book)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if errs:
        print("\n고칠 것:"); [print(" -", e) for e in errs]; return 1
    if "--send" not in args:
        print("\n형식 검사 통과. --send 로 출간한다."); return 0
    key, _where = find_key(env)
    if not key:
        print("\n" + no_key(env)); return 2
    book.setdefault("request_id", "skill-" + str(abs(hash(json.dumps(book, ensure_ascii=False, sort_keys=True))))[:16])
    status, d = call(env, key, "/api/book", book)
    if status == 404:
        print("\n서버에서 원고 창구를 찾지 못했어요. 잠시 뒤 다시 해 주세요."); return 1
    if not d.get("ok"):
        print(f"\n받지 않았어요: [{d.get('code')}] {d.get('message')}" + (f" (항목: {d['field']})" if d.get("field") else "") + show(d)); return 1
    return wait(env, key, d)


def update(env, book):
    """이미 낸 책을 고친다. book(출간 주소)과 바꿀 항목만 보낸다."""
    if not book.get("book"):
        print("고칠 책의 주소를 book 에 넣어 주세요(예: https://condaa.com/product/each/12345)"); return 1
    key, _where = find_key(env)
    if not key:
        print(no_key(env)); return 2
    book.pop("client", None)
    if not (book.get("author") or {}):
        book.pop("author", None)
    if not (book.get("cover") or {}):
        book.pop("cover", None)
    status, d = call(env, key, "/api/book/update", book)
    if not d.get("ok"):
        print(f"고치지 못했어요: [{d.get('code')}] {d.get('message')}" + (f" (항목: {d['field']})" if d.get("field") else "") + show(d)); return 1
    return wait(env, key, d, "수정본 출간 완료")


def wait(env, key, d, done="출간 완료"):
    job = d.get("job_id")
    first_notes = list(d.get("notes") or [])
    for _ in range(60):   # 표지를 그리고 조판하는 데 30초~2분쯤
        if d.get("status") != "working":
            break
        time.sleep(6)
        status, d = call(env, key, f"/api/book/{job}", timeout=30)
    if d.get("status") == "published":
        cover = {"received": "보낸 그림", "drawn": "아나가 그림", "typography": "기본 표지"}.get(d.get("cover"), d.get("cover") or "")
        cover = cover if cover != "kept" else "그대로"
        print(f"\n{done}: {d['url']}\n《{d.get('title', '')}》 · {d.get('author', '')} · {d.get('price_con', 0):,}콘 · 표지: {cover}{show(d)}\n아나에서 직접 고치기: {d['edit_url']}")
        if d.get("cover_url"):
            print("표지 그림: " + d["cover_url"])
        if d.get("more"):
            print("함께 권할 것:")
            for m in d["more"]:
                print(f" - {m['title']}: {m['text']} {m['url']}")
        if d.get("updated"):
            ko = {"title": "제목", "abstract": "소개글", "tags": "해시태그", "category": "분류", "price": "가격", "pieces": "본문", "author": "저자", "cover": "표지"}
            print("바뀐 것: " + ", ".join(ko.get(x, x) for x in d["updated"]))
        seen = []
        for n in first_notes + list(d.get("notes") or []):
            if n not in seen:
                seen.append(n); print("알림:", n)
        return 0
    if d.get("status") == "working":
        print(f"\n아직 만드는 중이에요. 조금 뒤 아나에서 확인하세요: {d.get('edit_url')}"); return 0
    print(f"\n만들지 못했어요: {d.get('message', '')}\n아나에서 확인: {d.get('edit_url', '')}"); return 1


if __name__ == "__main__":
    sys.exit(main())
