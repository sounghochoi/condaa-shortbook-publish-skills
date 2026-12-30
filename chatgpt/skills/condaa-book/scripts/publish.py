#!/usr/bin/env python3
"""대화로 완성한 책 한 권을 아나 콘다에 출간한다.

    python3 publish.py --login                   # 브라우저에서 콘다 로그인으로 연결(API 키 없이)
    python3 publish.py --me                      # 연결 확인: 저자, 기본 가격, 남은 토큰, 최근에 낸 책
    python3 publish.py book.json --check         # 형식 검사(보내지 않음)
    python3 publish.py book.json --send          # 출간하고 주소를 알려 준다
    python3 publish.py changes.json --update     # 이미 낸 책을 고쳐 다시 출간한다(changes.json 에 book 과 바꿀 항목만)
    python3 publish.py --guide [figures|edit]    # 책 쓰기 안내(서버에서 받는다)
    python3 publish.py --read <책 주소> [글 번호]  # 낸 책의 목차, 또는 글 하나의 본문

그림: cover.image_path 에 표지 파일 경로를, 본문에는 ![설명](그림파일경로 "캡션") 처럼 내 컴퓨터의 파일 경로를 적으면 스크립트가 올려서 넣는다.

연결: --login 이면 브라우저가 열리고, 콘다에 로그인해 "연결하기"를 누르면 끝난다(연결 정보는 스킬 폴더의 login.json).
API 키: 사람이 옆에 없는 자동화에는 https://ana.condaa.com/keys/ 에서 만든 cnd_… 값을 환경 변수 CONDAA_API_KEY 에 넣거나,
스킬 폴더의 key.env 에 CONDAA_API_KEY=cnd_… 한 줄로 넣는다. 값은 출력하지 않는다. 표준 라이브러리만 쓴다.
"""
import base64
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HOSTS = {"condaa": "https://ana.condaa.com"}
KEY_NAME = "condaa_api_key"
SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FILES = [os.path.join(SKILL_DIR, "key.env"), os.path.join(SKILL_DIR, ".env"), ".env"]
CATEGORIES = ["소설ㆍ시ㆍ에세이ㆍ자기계발", "인문ㆍ역사ㆍ문화ㆍ예술", "경제ㆍ경영ㆍ정치ㆍ사회", "과학ㆍ컴퓨터ㆍ기술ㆍ공학",
              "가정ㆍ육아ㆍ건강ㆍ요리", "여행ㆍ스포츠ㆍ실용ㆍ종교", "취업ㆍ수험서ㆍ외국어ㆍ기타"]
PRICES = (100, 1000)
PIECE_MIN, PIECE_MAX, BOOK_MAX, PIECES_MAX = 20, 40000, 200000, 60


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
    """API 키가 있으면 그것을, 없으면 --login 으로 받아 둔 연결을 쓴다."""
    names = [KEY_NAME]
    for n in names:
        for var in (n, n.upper()):
            if os.environ.get(var):
                return os.environ[var].strip(), "환경 변수"
        v, where = _env_file_value(n)
        if v:
            return v, where
    tok = login_token(env)
    if tok:
        return tok, "콘다 로그인"
    return "", ""


def no_key(env):
    return ("아직 콘다에 연결되지 않았어요. 아래 둘 중 하나로 연결해 주세요.\n"
            "  1) python3 publish.py --login  : 브라우저가 열리면 콘다에 로그인하고 \"연결하기\"를 누릅니다.\n"
            "  2) https://ana.condaa.com/keys/ 에서 API 키를 만들어 환경 변수 CONDAA_API_KEY 나 스킬 폴더의 key.env 에 CONDAA_API_KEY=cnd_… 로 넣습니다.")


# ---- 콘다 로그인으로 연결(--login). 브라우저에서 사용자가 직접 허락하고, 이 스크립트는 그 결과만 받아 둔다 ----
LOGIN_FILE = os.path.join(SKILL_DIR, "login.json")
LOGIN_WAIT = 300


def _http(url, data=None, form=False, timeout=30):
    body, headers = None, {"Accept": "application/json", "User-Agent": "condaa-book-skill"}
    if data is not None:
        if form:
            body = urllib.parse.urlencode(data).encode(); headers["Content-Type"] = "application/x-www-form-urlencoded"
        else:
            body = json.dumps(data).encode(); headers["Content-Type"] = "application/json"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=body, headers=headers), timeout=timeout) as r:
            return r.status, json.loads(r.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8") or "{}")
        except ValueError:
            return e.code, {}
    except (urllib.error.URLError, OSError, ValueError) as e:
        return 0, {"error": str(getattr(e, "reason", e))[:120]}


def _save_login(d):
    fd = os.open(LOGIN_FILE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(d, f)


def _load_login():
    try:
        return json.load(open(LOGIN_FILE, encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def login_token(env):
    """받아 둔 연결에서 쓸 수 있는 값을 꺼낸다. 시간이 다 되었으면 새로 받아 온다."""
    d = _load_login()
    if not d.get("access_token") or d.get("host") != HOSTS[env]:
        return ""
    if d.get("expires_at", 0) - 120 > time.time():
        return d["access_token"]
    if not d.get("refresh_token"):
        return ""
    status, out = _http(HOSTS[env] + "/oauth/token", {"grant_type": "refresh_token", "refresh_token": d["refresh_token"], "client_id": d.get("client_id", "")}, form=True)
    if status != 200 or not out.get("access_token"):
        return ""
    d.update(access_token=out["access_token"], refresh_token=out.get("refresh_token", d["refresh_token"]), expires_at=time.time() + int(out.get("expires_in", 3600)))
    _save_login(d)
    return d["access_token"]


def login(env, open_browser=True):
    import hashlib, http.server, secrets, threading, webbrowser
    base, got = HOSTS[env], {}

    class Back(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            u = urllib.parse.urlsplit(self.path)
            if u.path != "/callback":
                self.send_response(404); self.end_headers(); return
            got.update({k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()})
            ok = "code" in got
            msg = "콘다에 연결됐어요. 이 창을 닫고 돌아가세요." if ok else "연결을 취소했어요. 이 창을 닫아도 됩니다."
            page = f'<!doctype html><html lang="ko"><meta charset="utf-8"><title>콘다</title><body style="font-family:system-ui,sans-serif;display:grid;place-items:center;min-height:100vh;margin:0"><p>{msg}</p></body></html>'.encode("utf-8")
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.send_header("Content-Length", str(len(page))); self.end_headers(); self.wfile.write(page)

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 0), Back)
    redirect = f"http://127.0.0.1:{srv.server_address[1]}/callback"
    status, reg = _http(base + "/oauth/register", {"client_name": "Condaa book skill", "redirect_uris": [redirect]})
    if status not in (200, 201) or not reg.get("client_id"):
        srv.server_close(); print(f"연결을 시작하지 못했어요(HTTP {status}). 잠시 뒤 다시 해 주세요."); return 1
    verifier, state = secrets.token_urlsafe(64), secrets.token_urlsafe(24)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    url = base + "/oauth/authorize?" + urllib.parse.urlencode({"response_type": "code", "client_id": reg["client_id"], "redirect_uri": redirect, "code_challenge": challenge,
                                                             "code_challenge_method": "S256", "state": state, "scope": "book", "resource": base + "/mcp"})
    print("브라우저에서 콘다에 로그인하고 \"연결하기\"를 눌러 주세요. 창이 열리지 않으면 아래 주소를 직접 여세요.\n\n  " + url + "\n", flush=True)
    if open_browser:
        try:
            webbrowser.open(url)
        except Exception:
            pass
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    end = time.time() + LOGIN_WAIT
    while not got and time.time() < end:
        time.sleep(0.3)
    srv.shutdown(); srv.server_close()
    if not got:
        print("기다리는 시간이 지났어요. --login 을 다시 실행해 주세요."); return 1
    if got.get("state") != state or "code" not in got:
        print("연결하지 않았어요." + (f" ({got.get('error')})" if got.get("error") else "")); return 1
    status, out = _http(base + "/oauth/token", {"grant_type": "authorization_code", "code": got["code"], "client_id": reg["client_id"], "redirect_uri": redirect, "code_verifier": verifier}, form=True)
    if status != 200 or not out.get("access_token"):
        print(f"연결을 마치지 못했어요(HTTP {status} {out.get('error', '')}). --login 을 다시 실행해 주세요."); return 1
    _save_login({"host": base, "client_id": reg["client_id"], "access_token": out["access_token"], "refresh_token": out.get("refresh_token", ""), "expires_at": time.time() + int(out.get("expires_in", 3600))})
    print("콘다에 연결됐어요. --me 로 확인할 수 있어요. 연결을 끊으려면 --logout, 또는 https://ana.condaa.com/keys/ 의 \"연결된 앱\"에서 끊습니다.")
    return 0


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
        cover["_path"] = os.path.expanduser(path)   # 보낼 때 올린다(attach)
    b["cover"] = cover
    b.setdefault("client", "claude-skill")
    return b


def put_file(url, path):
    """올리는 주소에 그림 파일을 그대로 보낸다. 반환 (성공 여부, 글)."""
    try:
        with open(path, "rb") as f:
            raw = f.read()
        req = urllib.request.Request(url, data=raw, method="PUT", headers={"Content-Type": "application/octet-stream", "User-Agent": "condaa-book-skill/4"})
        with urllib.request.urlopen(req, timeout=120) as r:
            return True, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        try:
            return False, json.loads(e.read().decode("utf-8", "replace")).get("message", f"HTTP {e.code}")
        except ValueError:
            return False, f"HTTP {e.code}"
    except (urllib.error.URLError, OSError) as e:
        return False, str(getattr(e, "reason", e))[:120]


_LOCAL_IMG = re.compile(r'(!\[[^\]\n]*\]\(\s*)([^\s)"]+)')


def attach(env, key, b):
    """내 컴퓨터의 그림 파일을 콘다에 올리고 원고의 자리를 바꾼다: 표지(cover.image_path)와 본문의 ![설명](파일경로). 반환: 알릴 글 목록."""
    said = []
    cover = b.get("cover") or {}
    path = cover.pop("_path", "")
    if path:
        if not os.path.isfile(path):
            said.append(f"표지 파일을 찾지 못했어요: {path} (표지 없이 보냅니다. 콘다가 그려요)")
        else:
            status, d = call(env, key, "/api/book/cover", {}, timeout=30)
            ok, msg = put_file(d["upload_url"], path) if d.get("ok") else (False, d.get("message", ""))
            if ok:
                cover["upload_id"] = d["upload_id"]
            elif os.path.getsize(path) <= 3 * 1024 * 1024:   # 올리는 길이 막혀 있으면 글자로 바꿔 보낸다(3MB 까지)
                with open(path, "rb") as f:
                    cover["image_base64"] = base64.b64encode(f.read()).decode("ascii")
            else:
                said.append(f"표지 그림을 올리지 못했어요({msg}). 표지 없이 보냅니다")
    done = {}

    def one(m):
        ref = m.group(2)
        if re.match(r"(?i)(https?:|condaa-image:|ana-img:|image:|data:|#)", ref):
            return m.group(0)
        p = os.path.expanduser(urllib.parse.unquote(ref))
        if not os.path.isfile(p):
            return m.group(0)
        if ref not in done:
            status, d = call(env, key, "/api/book/image", {}, timeout=30)
            ok, msg = put_file(d["upload_url"], p) if d.get("ok") else (False, d.get("message", ""))
            done[ref] = "condaa-image:" + d["image_id"] if ok else ""
            if not ok:
                said.append(f"본문 그림을 올리지 못했어요: {ref} ({msg})")
        return m.group(1) + done[ref] if done[ref] else m.group(0)
    for key_name in ("pieces", "chapters", "piece_edits"):
        for pc in b.get(key_name) or []:
            for f in ("markdown", "text", "replace"):
                if isinstance(pc, dict) and isinstance(pc.get(f), str) and "](" in pc[f]:
                    pc[f] = _LOCAL_IMG.sub(one, pc[f])
    return said


def check(b):
    """보내기 전에 크게 어긋난 것만 미리 본다. 자세한 검사는 서버가 하고, 맞지 않으면 무엇을 고칠지 알려 준다."""
    errs = []
    title = str(b.get("title") or "").strip()
    if not title or len(title) > 60:
        errs.append("title: 제목은 1~60자")
    ab = str(b.get("abstract") or "").strip()
    if not 30 <= len(ab) <= 3000:
        errs.append("abstract: 소개글은 30~3,000자")
    if isinstance(b.get("price_con"), str) and b["price_con"].replace(",", "").strip().isdigit():
        b["price_con"] = int(b["price_con"].replace(",", "").strip())
    if b.get("price_con") not in PRICES + (None, ""):
        errs.append("price_con: 100 또는 1000(비워 두면 지난 책과 같은 가격)")
    tags = [t for t in (b.get("tags") or []) if str(t).strip()]
    if not tags:
        errs.append("tags: 해시태그를 하나 이상(3~5개 권장)")
    pieces = b.get("pieces") or b.get("chapters") or []
    if not pieces:
        errs.append("pieces: 책에 실을 글이 없어요")
    if len(pieces) > PIECES_MAX:
        errs.append(f"pieces: 글은 {PIECES_MAX}개까지(지금 {len(pieces)}개)")
    total, toc, n = 0, [], 0
    for i, p in enumerate(pieces, 1):
        t = str(p.get("title") or "").strip(); md = str(p.get("markdown") or p.get("text") or "").strip()
        if not t:
            errs.append(f"pieces[{i}].title: 제목이 없어요")
        if not PIECE_MIN <= len(md) <= PIECE_MAX:
            errs.append(f"pieces[{i}].markdown: {PIECE_MIN:,}~{PIECE_MAX:,}자(지금 {len(md):,}자)")
        total += len(md)
        k = p.get("type", "chapter")
        if k == "prologue" and i == 1:
            toc.append("앞글 · " + t)
        elif k == "epilogue" and i == len(pieces):
            toc.append("맺음글 · " + t)
        else:
            n += 1; toc.append(f"{n}. {t}")
    if total > BOOK_MAX:
        errs.append(f"본문 전체는 {BOOK_MAX:,}자까지(지금 {total:,}자)")
    a = b.get("author") or {}
    cov = b.get("cover") or {}
    summary = {"제목": title, "가격": f"{b.get('price_con')}콘" if b.get("price_con") else "지난 책과 같은 가격", "분류": b.get("category"), "해시태그": tags, "글": len(pieces), "본문 글자 수": total,
               "저자": a.get("name") or "지난 책과 같은 저자",
               "표지": "보낸 그림" if (cov.get("image_base64") or cov.get("url") or cov.get("_path") or cov.get("upload_id")) else "콘다가 그림(토큰이 모자라면 기본 표지)", "목차": toc}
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
    if "--login" in args:
        return login(env, open_browser="--no-browser" not in args)
    if "--logout" in args:
        try:
            os.remove(LOGIN_FILE); print("이 컴퓨터의 연결 정보를 지웠어요.")
        except OSError:
            print("지울 연결 정보가 없어요.")
        return 0
    if "--guide" in args:   # 책 쓰기 안내는 서버에서 받는다(늘 최신). --guide figures: 표·수식·그림, --guide edit: 낸 책 고치기
        topic = path if path in ("figures", "edit") else ""
        try:
            with urllib.request.urlopen(urllib.request.Request(HOSTS[env] + "/api/book/guide" + (f"?topic={topic}" if topic else ""), headers={"User-Agent": "condaa-book-skill/4"}), timeout=30) as r:
                print(r.read().decode("utf-8", "replace")); return 0
        except urllib.error.HTTPError as e:
            print(f"서버가 안내를 주지 않았어요(HTTP {e.code}). 잠시 뒤 다시 해 주세요."); return 1
        except (urllib.error.URLError, OSError) as e:
            print(f"안내를 받아 오지 못했어요({str(getattr(e, 'reason', e))[:80]}). 실행 환경의 바깥 접속 허용 목록에 ana.condaa.com 을 넣어 주세요."); return 1
    if "--read" in args:   # 낸 책의 목차(글 번호·제목·글자 수·hash), 글 번호를 붙이면 그 글의 본문
        key, where = find_key(env)
        if not key:
            print(no_key(env)); return 2
        rest = [a for a in args if not a.startswith("--")]
        if not rest:
            print("책 주소를 적어 주세요: --read https://condaa.com/product/each/12345 [글 번호]"); return 2
        q = "book=" + urllib.parse.quote(rest[0], safe="") + (f"&piece={int(rest[1])}" if len(rest) > 1 and rest[1].isdigit() else "")
        status, d = call(env, key, "/api/book/read?" + q, timeout=60)
        print(json.dumps(d, ensure_ascii=False, indent=2)); return 0 if d.get("ok") else 1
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
        an = d.get("author_notes") or {}
        if an.get("intro"):
            print("저자 소개: " + an["intro"].replace("\n", " ")[:800])
        if an.get("memo"):
            print("저자 메모(글투 참고): " + an["memo"].replace("\n", " ")[:2000])
        for bk in d.get("recent_books") or []:
            print(f"최근 책: {bk['title']} · {bk['price_con']:,}콘 · {bk['url']}")
        return 0
    if not path:
        print(__doc__); return 2
    try:
        book = normalize(json.load(open(path, encoding="utf-8")))
    except OSError:
        print(f"파일을 찾지 못했어요: {path}"); return 2
    except ValueError as e:
        print(f"JSON 형식이 맞지 않아요: {path} ({e})"); return 2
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
    book.setdefault("request_id", "skill-" + hashlib.sha256(json.dumps(book, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:20])   # 같은 원고를 다시 보내도 책이 두 권 생기지 않게
    said = attach(env, key, book)
    status, d = call(env, key, "/api/book", book, timeout=180)
    if status == 0:
        print("\n" + d.get("message", "") + "\n보내는 중에 끊겼다면 책이 이미 만들어지고 있을 수 있어요. 같은 파일로 --send 를 한 번 더 하면 그 책을 이어서 확인합니다(책이 두 권 생기지 않아요)."); return 1
    if status == 404:
        print("\n서버에서 원고 창구를 찾지 못했어요. 잠시 뒤 다시 해 주세요."); return 1
    if not d.get("ok"):
        print(f"\n받지 않았어요: [{d.get('code')}] {d.get('message')}" + (f" (항목: {d['field']})" if d.get("field") else "") + show(d)); return 1
    d["notes"] = said + list(d.get("notes") or [])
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
    cover = book.get("cover") or {}
    if cover.get("image_path"):
        cover["_path"] = os.path.expanduser(cover.pop("image_path"))
    said = attach(env, key, book)
    status, d = call(env, key, "/api/book/update", book, timeout=180)
    if not d.get("ok"):
        print(f"고치지 못했어요: [{d.get('code')}] {d.get('message')}" + (f" (항목: {d['field']})" if d.get("field") else "") + show(d)); return 1
    d["notes"] = said + list(d.get("notes") or [])
    return wait(env, key, d, "수정본 출간 완료")


def wait(env, key, d, done="출간 완료"):
    job = d.get("job_id")
    first_notes = list(d.get("notes") or [])
    for _ in range(60):   # 표지를 그리고 조판하는 데 30초~2분쯤
        if d.get("status") != "working":
            break
        time.sleep(6)
        status, nd = call(env, key, f"/api/book/{job}", timeout=30)
        if status == 200 and nd.get("ok"):   # 확인 요청이 한 번 끊기거나 잠깐 막혀도(429·5xx) 책은 만들어지고 있다: 계속 기다린다
            d = nd
    if d.get("status") == "published":
        cover = {"received": "보낸 그림", "drawn": "아나가 그림", "typography": "기본 표지"}.get(d.get("cover"), d.get("cover") or "")
        cover = cover if cover != "kept" else "그대로"
        print(f"\n{done}: {d['url']}\n《{d.get('title', '')}》 · {d.get('author', '')} · {d.get('price_con', 0):,}콘 · 표지: {cover}{show(d)}\n아나에서 직접 고치기: {d['edit_url']}")
        if d.get("cover_url"):
            print("표지 그림: " + d["cover_url"])
        if d.get("pieces"):   # 다음에 고칠 때 쓴다: 저장해 둔 원고의 글과 hash 가 같으면 지금 책과 같은 글이다
            print("글 hash: " + ", ".join(f"{x.get('index')}:{x.get('hash')}" for x in d["pieces"]))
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
