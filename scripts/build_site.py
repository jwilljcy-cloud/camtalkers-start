#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
캠톡커즈 공식 모집 홈페이지(자동 칼럼 포함) 정적 빌더
================================================
- 의존성 0 (Python 3 표준 라이브러리만 사용)
- 입력:  index.html(홈 템플릿) + columns/posts.json + columns/md/{slug}.md
- 출력:  columns/{slug}.html · columns/index.html · index.html 칼럼 카드(최신 3개)
         · sitemap.xml · robots.txt · assets/column.css · CNAME(커스텀 도메인 시)
- 실행:  python3 scripts/build_site.py
- 검증:  python3 scripts/build_site.py --check   (산출물이 최신인지 검사만 함, 종료코드 0/1)

새 칼럼을 발행할 때는 아래 두 곳만 건드리면 됩니다.
  1) columns/md/{slug}.md   — 본문(마크다운)
  2) columns/posts.json     — 메타데이터 1개 추가
그다음 `python3 scripts/build_site.py` → `git add -A && git commit -m "..." && git push`
(GitHub Actions가 푸시 때마다 빌드를 다시 돌리므로, 소스만 커밋·푸시해도 배포됩니다.)
"""
from __future__ import annotations

import html as html_lib
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

# ────────────────────────────────────────────────────────────────────────────
#  사이트 주소 — 커스텀 도메인으로 전환할 때 이 한 줄만 바꾸면 됩니다.
#    기본: "https://jwilljcy-cloud.github.io/camtalkers-start"
#    전환: "https://start.camtalkers.co.kr"
#  (끝에 / 는 넣지 않습니다. github.io 가 아니면 CNAME 파일이 자동 생성됩니다.)
# ────────────────────────────────────────────────────────────────────────────
SITE_URL = "https://start.camtalkers.co.kr"
# ────────────────────────────────────────────────────────────────────────────

SITE_URL = SITE_URL.rstrip("/")
ROOT = Path(__file__).resolve().parent.parent
COLUMNS_DIR = ROOT / "columns"
MD_DIR = COLUMNS_DIR / "md"
POSTS_JSON = COLUMNS_DIR / "posts.json"
TEMPLATES = ROOT / "scripts" / "templates"
INDEX_HTML = ROOT / "index.html"

SITE_NAME = "캠톡커즈"
AUTHOR_NAME = "캠톡커즈"
AUTHOR_ALT = "캠톡커즈 본사 전담팀"
AUTHOR_TITLE = "캠톡 공식 1위 채용센터 · 본사 직속 1:1 전담 관리"
ORG_ID = "https://camtalkers.co.kr/#organization"
ORG_NAME = "캠톡커즈"
ORG_URL = "https://camtalkers.co.kr/"
CONTACT_KAKAO = "hi2225"
CONTACT_PHONE = "010-6387-7285"
JOIN_URL = "https://link.camtalk.kr/gg/happy"
OPENCHAT_URL = "https://open.kakao.com/o/sM4E7FYi"
KAKAO_CHANNEL_URL = "https://pf.kakao.com/_NKDxjn"

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,80}$")
KINDS = {"COLUMN": "COLUMN", "GUIDE": "GUIDE", "NOTICE": "NOTICE"}
SECTION_LABELS = {"COLUMN": "칼럼", "GUIDE": "활동 가이드", "NOTICE": "공지사항"}

# 자동 발행 안전장치: 공개 사이트에 절대 나오면 안 되는 표현
FORBIDDEN_TERMS = [
    # 본사 공식 금지 문구
    "아이콘네트웍스",
    "개별 상담",
    "얼굴 비공개 가능",
    "월 216만 원",
    "내부 배분율",
    "버건디",
    "실전 노하우",
    "배수제",
    "무점포",
    "영업자료",
    "틱톡",
    "1위 플랫폼",
    "혼자 시작하지 마세요",
    "Field Notes",
    "3.3%",
    "원천징수",
    "2.2%",
    "평일 매일 자동 당일 정산",
    # 김여름 팀장 전용 정보 혼입 금지
    "김여름",
    "010-6496-0644",
    "hi9750",
    "happy9750",
    "yeoreum",
    "yeoreum-avatar",
    "s4h5DZWe",
    "google-site-verification",
    "naver-site-verification",
]
BARE_HEART_RE = re.compile(r"(?<!손)(?<!메가)하트")

HEADERS = {
    "column": "<!-- COLUMNS:START",
    "end": "<!-- COLUMNS:END -->",
}


# ────────────────────────────── 유틸 ──────────────────────────────
def esc(s: str) -> str:
    return html_lib.escape(str(s), quote=True)


def date_dot(d: str) -> str:
    return d.replace("-", ".")


def url_for(path: str) -> str:
    """사이트 루트 기준 경로 → 절대 URL"""
    return f"{SITE_URL}/{path.lstrip('/')}"


# ────────────────────────────── 데이터 ──────────────────────────────
def load_posts() -> list[dict]:
    raw = json.loads(POSTS_JSON.read_text(encoding="utf-8"))
    if isinstance(raw, dict) and "posts" in raw:
        raw = raw["posts"]
    if not isinstance(raw, list):
        raise SystemExit("posts.json 은 글 객체의 배열이어야 합니다.")

    posts: list[dict] = []
    seen: set[str] = set()
    for i, p in enumerate(raw):
        slug = str(p.get("slug", "")).strip()
        if not SLUG_RE.match(slug):
            raise SystemExit(f"posts.json[{i}]: slug 형식 오류: {slug!r} (소문자·숫자·하이픈만)")
        if slug in seen:
            raise SystemExit(f"posts.json[{i}]: slug 중복: {slug}")
        seen.add(slug)

        title = str(p.get("title", "")).strip()
        summary = str(p.get("summary", "")).strip()
        date = str(p.get("date", "")).strip()
        updated = str(p.get("updated", "") or date).strip()
        kind = str(p.get("kind", "COLUMN")).strip().upper()
        if not title:
            raise SystemExit(f"posts.json[{i}] ({slug}): title 이 비었습니다.")
        if not summary:
            raise SystemExit(f"posts.json[{i}] ({slug}): summary 가 비었습니다.")
        if not DATE_RE.match(date) or not DATE_RE.match(updated):
            raise SystemExit(f"posts.json[{i}] ({slug}): date/updated 는 YYYY-MM-DD 형식이어야 합니다.")
        if kind not in KINDS:
            raise SystemExit(f"posts.json[{i}] ({slug}): kind 는 COLUMN 또는 GUIDE 여야 합니다: {kind}")
        if p.get("draft"):
            continue

        md_path = MD_DIR / f"{slug}.md"
        if not md_path.exists():
            raise SystemExit(f"본문 파일이 없습니다: columns/md/{slug}.md")
        md = md_path.read_text(encoding="utf-8")

        keywords = p.get("keywords") or []
        if isinstance(keywords, str):
            keywords = [k.strip() for k in keywords.split(",") if k.strip()]
        faq = p.get("faq") or []
        posts.append(
            {
                "slug": slug,
                "kind": kind,
                "title": title,
                "summary": summary,
                "date": date,
                "updated": updated,
                "keywords": [str(k).strip() for k in keywords if str(k).strip()],
                "faq": [
                    {"q": str(x.get("q", "")).strip(), "a": str(x.get("a", "")).strip()}
                    for x in faq
                    if str(x.get("q", "")).strip() and str(x.get("a", "")).strip()
                ],
                "md": md,
            }
        )

    posts.sort(key=lambda x: (x["date"], x["slug"]))  # 오래된 글 → 최신 글
    kind_counts: dict[str, int] = {}
    for p in posts:
        kind_counts[p["kind"]] = kind_counts.get(p["kind"], 0) + 1
        p["seq"] = kind_counts[p["kind"]]  # 종류별 연재 번호 (COLUMN 01, NOTICE 01 …)
    return posts


VERIFICATION_META_RE = re.compile(
    r'<meta name="(?:google|naver)-site-verification"[^>]*>\s*'
)


def strip_verification_meta(html_text: str) -> str:
    """홈페이지 <head>의 검색엔진 소유확인 메타태그는 금지어 검사에서 제외한다.
    (칼럼 본문·목록 등 나머지 산출물에는 계속 금지어로 적용)"""
    return VERIFICATION_META_RE.sub("", html_text)


def check_forbidden(label: str, text: str) -> list[str]:
    hits: list[str] = []
    for term in FORBIDDEN_TERMS:
        if term in text:
            hits.append(f"{label}: 금지 표현 '{term}'")
    for m in BARE_HEART_RE.finditer(text):
        ctx = text[max(0, m.start() - 10) : m.end() + 10].replace("\n", " ")
        hits.append(f"{label}: 단독 '하트' 금지 — '손하트'/'메가하트'로 표기 ({ctx!r})")
        break
    return hits


# ────────────────────────── 마크다운 렌더러 ──────────────────────────
LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")


def _inline(text: str) -> str:
    t = html_lib.escape(text, quote=False)
    t = re.sub(r"`([^`\n]+)`", r"<code>\1</code>", t)

    def repl_link(m: re.Match) -> str:
        label, url = m.group(1), m.group(2)
        if not re.match(r"^(https?://|mailto:|tel:|#|/|\.\./|[a-z0-9][a-z0-9./-]*\.html)", url):
            return m.group(0)
        ext = ' target="_blank" rel="noopener"' if url.startswith("http") else ""
        return f'<a href="{url}"{ext}>{label}</a>'

    t = LINK_RE.sub(repl_link, t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    # 브랜드 크림슨 선택 강조: ==텍스트== → <span class="em-red">텍스트</span>
    t = re.sub(r"==(.+?)==", r'<span class="em-red">\1</span>', t)
    return t


def render_markdown(md: str) -> tuple[str, list[dict]]:
    lines = md.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out: list[str] = []
    toc: list[dict] = []
    i = 0
    sec = 0
    n = len(lines)

    def is_block_start(s: str) -> bool:
        return bool(
            not s
            or re.match(r"^#{2,3}\s+", s)
            or s.startswith(">")
            or s.startswith("!>")
            or s in ("---", "***")
            or re.match(r"^[-*]\s+", s)
            or re.match(r"^\d+\.\s+", s)
        )

    while i < n:
        line = lines[i].strip()
        if not line:
            i += 1
            continue

        if line in ("---", "***"):
            out.append("<hr>")
            i += 1
            continue

        m = re.match(r"^(#{2,3})\s+(.+)$", line)
        if m:
            level = len(m.group(1))
            sec += 1
            hid = f"sec-{sec}"
            text = m.group(2).strip()
            toc.append({"level": level, "id": hid, "text": text})
            tag = "h2" if level == 2 else "h3"
            out.append(f'<{tag} id="{hid}">{_inline(text)}</{tag}>')
            i += 1
            continue

        # 경고 콜아웃: !> 텍스트 → <blockquote class="warn-callout">
        if line.startswith("!>"):
            buf_w: list[str] = []
            while i < n and lines[i].strip().startswith("!>"):
                content = lines[i].strip()[2:].strip()
                if content:
                    buf_w.append(content)
                i += 1
            out.append(
                '<blockquote class="warn-callout">'
                + "".join(f"<p>{_inline(x)}</p>" for x in buf_w)
                + "</blockquote>"
            )
            continue

        if line.startswith(">"):
            buf: list[list[str]] = [[]]
            while i < n and lines[i].strip().startswith(">"):
                content = lines[i].strip()[1:].strip()
                if content:
                    buf[-1].append(content)
                elif buf[-1]:
                    buf.append([])
                i += 1
            paras = [" ".join(chunk) for chunk in buf if chunk]
            out.append("<blockquote>" + "".join(f"<p>{_inline(p)}</p>" for p in paras) + "</blockquote>")
            continue

        if re.match(r"^[-*]\s+", line):
            items: list[str] = []
            while i < n:
                mm = re.match(r"^[-*]\s+(.+)$", lines[i].strip())
                if not mm:
                    break
                items.append(mm.group(1).strip())
                i += 1
            out.append("<ul>" + "".join(f"<li>{_inline(x)}</li>" for x in items) + "</ul>")
            continue

        if re.match(r"^\d+\.\s+", line):
            items = []
            while i < n:
                mm = re.match(r"^\d+\.\s+(.+)$", lines[i].strip())
                if not mm:
                    break
                items.append(mm.group(1).strip())
                i += 1
            out.append("<ol>" + "".join(f"<li>{_inline(x)}</li>" for x in items) + "</ol>")
            continue

        buf = []
        while i < n and not is_block_start(lines[i].strip()):
            buf.append(lines[i].strip())
            i += 1
        if buf:
            out.append(f"<p>{_inline(' '.join(buf))}</p>")

    return "\n".join(out), toc


def render_toc(toc: list[dict]) -> str:
    if len(toc) < 3:
        return ""
    lis = []
    for item in toc:
        classes = []
        if item["level"] == 3:
            classes.append("toc-sub")
        elif re.match(r"^\d+\.\s", item["text"]):
            classes.append("toc-num")  # 제목에 이미 번호(예: "01.")가 있으면 목차 카운터 숨김
        cls = f' class="{" ".join(classes)}"' if classes else ""
        lis.append(f'      <li{cls}><a href="#{item["id"]}">{esc(item["text"])}</a></li>')
    return (
        '<nav class="art-toc" aria-label="목차">\n'
        '      <p class="art-toc-h">Contents</p>\n'
        "      <ol>\n" + "\n".join(lis) + "\n      </ol>\n"
        "    </nav>"
    )


# ────────────────────────── 카드 · 공통 조각 ──────────────────────────
def card_html(post: dict, href: str, indent: str = "      ") -> str:
    kind_no = f'{post["kind"]} {post["seq"]:02d}'
    return (
        f'{indent}<a class="col-card" href="{esc(href)}">\n'
        f'{indent}  <p class="col-meta"><span class="col-kind">{kind_no}</span>'
        f'<span class="col-date"><time datetime="{post["date"]}">{date_dot(post["date"])}</time></span></p>\n'
        f'{indent}  <h3>{esc(post["title"])}</h3>\n'
        f'{indent}  <p class="col-sum">{esc(post["summary"])}</p>\n'
        f'{indent}  <span class="col-more">읽기<svg class="ic" aria-hidden="true"><use href="#i-arrow"></use></svg></span>\n'
        f"{indent}</a>"
    )


SPRITE = """<svg width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false">
  <symbol id="i-chat" viewBox="0 0 24 24"><path fill="currentColor" d="M12 3C6.5 3 2 6.5 2 10.8c0 2.4 1.4 4.6 3.6 6-.2 1.1-.8 2.4-1.8 3.4 1.9-.1 3.7-.8 5-1.8 1 .3 2.1.5 3.2.5 5.5 0 10-3.5 10-7.9S17.5 3 12 3z"/></symbol>
  <symbol id="i-phone" viewBox="0 0 24 24"><path fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" d="M22 16.92v3a2 2 0 0 1-2.18 2 19.8 19.8 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.12 4.18 2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.12.96.34 1.9.66 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.91.32 1.85.54 2.81.66A2 2 0 0 1 22 16.92z"/></symbol>
  <symbol id="i-arrow" viewBox="0 0 24 24"><path fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="square" d="M4 12h15M13 6l6 6-6 6"/></symbol>
  <symbol id="i-copy" viewBox="0 0 24 24"><rect x="9" y="9" width="11" height="11" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M5 15V5h10" fill="none" stroke="currentColor" stroke-width="1.8"/></symbol>
</svg>"""


PAGE_JS = """<script>
(function () {
  var doc = document.documentElement;
  var bar = document.getElementById("progress");
  var dock = document.getElementById("dock");
  var ticking = false;
  function onScroll() {
    ticking = false;
    var y = window.pageYOffset || doc.scrollTop || 0;
    var max = Math.max(1, doc.scrollHeight - window.innerHeight);
    if (bar) bar.style.transform = "scaleX(" + Math.min(1, y / max).toFixed(4) + ")";
    if (dock) dock.classList.toggle("is-on", y > 620);
  }
  function requestScroll() {
    if (!ticking) { ticking = true; window.requestAnimationFrame(onScroll); }
  }
  window.addEventListener("scroll", requestScroll, { passive: true });
  window.addEventListener("resize", requestScroll);
  onScroll();

  function legacyCopy(text) {
    var ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed"; ta.style.top = "0"; ta.style.left = "0";
    ta.style.width = "1px"; ta.style.height = "1px"; ta.style.opacity = "0";
    document.body.appendChild(ta); ta.focus(); ta.select();
    var ok = false;
    try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
    document.body.removeChild(ta);
    return ok;
  }
  Array.prototype.forEach.call(document.querySelectorAll("[data-copytext]"), function (btn) {
    var label = btn.querySelector(".js-label");
    var node = label || btn;
    var orig = node.textContent;
    var timer = null;
    btn.addEventListener("click", function () {
      var ok = legacyCopy(btn.getAttribute("data-copytext") || "");
      btn.classList.toggle("is-done", ok);
      node.textContent = ok ? "복사됐어요 ✓" : (btn.getAttribute("data-copytext") || "");
      if (timer) window.clearTimeout(timer);
      timer = window.setTimeout(function () {
        node.textContent = orig; btn.classList.remove("is-done");
      }, 2200);
    });
  });
})();
</script>"""


FOOTER = """<footer class="ft">
  <div class="ft-in">
    <div class="ft-brand">
      <img class="ft-logo" src="../assets/logo.png" alt="CAMTALKERS 공식 로고" width="44" height="44" decoding="async">
      <div class="ft-txt">
        <p>캠톡커즈 · 대표 조한결 · 4년 연속 업계 1위 (2023~2026) · <a href="https://camtalkers.co.kr" target="_blank" rel="noopener">camtalkers.co.kr</a></p>
        <p class="ft-note">캠톡 공식 1위 채용센터 · 카카오톡 hi2225 · 전화 010-6387-7285 · <a href="https://open.kakao.com/o/sM4E7FYi" target="_blank" rel="noopener">오픈채팅</a> · <a href="https://pf.kakao.com/_NKDxjn" target="_blank" rel="noopener">카카오채널</a></p>
      </div>
    </div>
  </div>
</footer>

<!-- 모바일 하단 고정 도크 (스크롤 후 노출) -->
<div class="dock" id="dock">
  <a class="dock-btn dock-kakao" href="https://open.kakao.com/o/sM4E7FYi" target="_blank" rel="noopener" aria-label="카카오톡 오픈채팅 바로가기">
    <svg class="ic" aria-hidden="true"><use href="#i-chat"></use></svg>
    <span>오픈채팅</span>
  </a>
  <a class="dock-btn dock-go" href="https://link.camtalk.kr/gg/happy" target="_blank" rel="noopener">바로 가입하기</a>
</div>"""


HEADER = """<header class="hd">
  <div class="hd-in">
    <a class="hd-brand" href="../index.html" aria-label="CAMTALKERS · 캠톡 공식 1위 채용센터 — 홈으로">
      <img class="hd-logo" src="../assets/logo-96.png" alt="" width="34" height="34" decoding="async">
      <span class="hd-word">
        <span class="hd-en">CAMTALKERS</span>
        <span class="hd-ko">캠톡 공식 1위 채용센터</span>
      </span>
    </a>
    <a class="hd-cta" href="https://open.kakao.com/o/sM4E7FYi" target="_blank" rel="noopener" aria-label="카카오톡 오픈채팅으로 바로 상담">
      <svg class="ic" aria-hidden="true"><use href="#i-chat"></use></svg>
      <span>오픈채팅 상담</span>
    </a>
  </div>
  <div class="progress" id="progress" aria-hidden="true"></div>
</header>"""


CTA = """<section class="final" id="cta" aria-labelledby="cta-title">
  <div class="final-in">
    <div class="final-rule" aria-hidden="true"></div>
    <h2 class="final-quote" id="cta-title">혼자 고민할 시간에,<br>한 번 편하게 물어보세요.<span class="final-sub">캠톡커즈 본사 전담팀이 가입부터 정산까지 1:1로 함께합니다.</span></h2>
    <div class="final-sig">
      <span class="nm">캠톡커즈</span>
      <span class="sg">시작부터 성공까지 함께합니다.</span>
    </div>
    <div class="final-btns">
      <a class="btn btn-red" href="https://open.kakao.com/o/sM4E7FYi" target="_blank" rel="noopener">
        <svg class="ic" aria-hidden="true"><use href="#i-chat"></use></svg>
        <span>오픈채팅으로 상담하기</span>
      </a>
      <a class="btn btn-line" href="https://link.camtalk.kr/gg/happy" target="_blank" rel="noopener">
        <span>공식 가입 링크 열기</span>
      </a>
      <button class="btn btn-line" type="button" data-copytext="hi2225" aria-label="카카오톡 아이디 hi2225 복사">
        <svg class="ic" aria-hidden="true"><use href="#i-chat"></use></svg>
        <span class="js-label">카톡 hi2225 복사</span>
      </button>
      <a class="btn btn-line" href="tel:01063877285">
        <svg class="ic" aria-hidden="true"><use href="#i-phone"></use></svg>
        <span>전화 010-6387-7285</span>
      </a>
    </div>
  </div>
</section>"""


# ────────────────────────── JSON-LD ──────────────────────────
def org_node() -> dict:
    return {
        "@type": "Organization",
        "@id": ORG_ID,
        "name": ORG_NAME,
        "alternateName": "캠톡 공식 1위 채용센터",
        "url": ORG_URL,
        "logo": {"@type": "ImageObject", "url": url_for("assets/logo.png")},
        "slogan": "시작부터 성공까지 함께합니다.",
        "contactPoint": {
            "@type": "ContactPoint",
            "contactType": "상담",
            "telephone": "+82-10-6387-7285",
            "availableLanguage": "ko",
        },
        "sameAs": [OPENCHAT_URL, KAKAO_CHANNEL_URL],
    }


def website_node() -> dict:
    return {
        "@type": "WebSite",
        "@id": f"{SITE_URL}/#website",
        "name": SITE_NAME,
        "alternateName": "캠톡 공식 1위 채용센터",
        "url": f"{SITE_URL}/",
        "inLanguage": "ko-KR",
        "publisher": {"@id": ORG_ID},
    }


def jsonld_script(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2)


# ────────────────────────── 칼럼 상세 페이지 ──────────────────────────
def render_column(post: dict, posts: list[dict], template: str) -> str:
    canonical = url_for(f'columns/{post["slug"]}.html')
    body_html, toc = render_markdown(post["md"])
    toc_html = render_toc(toc)

    # FAQ 섹션
    faq_html = ""
    if post["faq"]:
        items = "\n".join(
            '      <details class="faq-item">\n'
            f'        <summary>{esc(x["q"])}</summary>\n'
            f'        <p class="faq-a">{esc(x["a"])}</p>\n'
            "      </details>"
            for x in post["faq"]
        )
        faq_html = (
            '<section class="art-faq" aria-labelledby="faq-title">\n'
            '      <h2 id="faq-title">자주 묻는 질문</h2>\n'
            f'      <div class="faq-list">\n{items}\n      </div>\n'
            "    </section>"
        )

    # 관련 칼럼
    others = [p for p in posts if p["slug"] != post["slug"]]
    others.sort(key=lambda x: (x["kind"] != post["kind"], -int(x["date"].replace("-", "")), x["slug"]))
    others = others[:3]
    if others:
        cards = "\n".join(card_html(p, f'{p["slug"]}.html') for p in others)
        related_html = (
            '<section class="sec gray art-related" aria-labelledby="rel-title">\n'
            '  <div class="sec-in">\n'
            '    <h2 class="rel-h" id="rel-title">다른 칼럼 &amp; 활동 가이드</h2>\n'
            '    <div class="col-grid">\n'
            f"{cards}\n"
            "    </div>\n"
            '    <p class="col-foot"><a href="index.html">칼럼 전체 보기</a></p>\n'
            "  </div>\n"
            "</section>"
        )
    else:
        related_html = (
            '<section class="sec gray art-related" aria-labelledby="rel-title">\n'
            '  <div class="sec-in">\n'
            '    <h2 class="rel-h" id="rel-title">다음 칼럼도 이어집니다</h2>\n'
            '    <p class="sec-lede">새 칼럼과 활동 가이드는 칼럼 목록과 홈페이지에 차례로 올라갑니다.</p>\n'
            '    <p class="col-foot"><a href="index.html">칼럼 목록 보기</a> · <a href="../index.html#column">홈페이지 칼럼 섹션</a></p>\n'
            "  </div>\n"
            "</section>"
        )

    graph = [
        org_node(),
        website_node(),
        {
            "@type": "Article",
            "@id": f"{canonical}#article",
            "headline": post["title"],
            "description": post["summary"],
            "datePublished": post["date"],
            "dateModified": post["updated"],
            "inLanguage": "ko-KR",
            "articleSection": SECTION_LABELS.get(post["kind"], "활동 가이드"),
            "keywords": ", ".join(post["keywords"]),
            "wordCount": len(post["md"].split()),
            "author": {"@id": ORG_ID},
            "publisher": {"@id": ORG_ID},
            "isPartOf": {"@id": f"{SITE_URL}/#website"},
            "mainEntityOfPage": {"@type": "WebPage", "@id": canonical},
            "image": url_for("assets/logo.png"),
        },
        {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "홈", "item": f"{SITE_URL}/"},
                {"@type": "ListItem", "position": 2, "name": "칼럼 & 활동 가이드", "item": url_for("columns/index.html")},
                {"@type": "ListItem", "position": 3, "name": post["title"], "item": canonical},
            ],
        },
    ]
    if post["faq"]:
        graph.append(
            {
                "@type": "FAQPage",
                "@id": f"{canonical}#faq",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": x["q"],
                        "acceptedAnswer": {"@type": "Answer", "text": x["a"]},
                    }
                    for x in post["faq"]
                ],
            }
        )
    jsonld = jsonld_script({"@context": "https://schema.org", "@graph": graph})

    repl = {
        "TITLE": esc(post["title"]),
        "DESCRIPTION": esc(post["summary"]),
        "SUMMARY": esc(post["summary"]),
        "CANONICAL": canonical,
        "SITE_URL": SITE_URL,
        "DATE_ISO": post["date"],
        "UPDATED_ISO": post["updated"],
        "DATE_DOT": date_dot(post["date"]),
        "SECTION": SECTION_LABELS.get(post["kind"], "활동 가이드"),
        "KIND_NO": f'{post["kind"]} {post["seq"]:02d}',
        "TOC": toc_html,
        "BODY": body_html,
        "FAQ": faq_html,
        "RELATED": related_html,
        "JSONLD": jsonld,
        "SPRITE": SPRITE,
        "HEADER": HEADER,
        "CTA": CTA,
        "FOOTER": FOOTER,
        "JS": PAGE_JS,
    }
    out = template
    for k, v in repl.items():
        out = out.replace("{{" + k + "}}", v)
    return out


# ────────────────────────── 칼럼 목록(아카이브) ──────────────────────────
def render_archive(posts: list[dict], template: str) -> str:
    canonical = url_for("columns/index.html")
    latest = list(reversed(posts))  # 최신순
    cards = "\n".join(card_html(p, f'{p["slug"]}.html', indent="        ") for p in latest)
    lastmod = max((p["updated"] for p in posts), default="2026-12-29")

    graph = [
        org_node(),
        website_node(),
        {
            "@type": "CollectionPage",
            "@id": f"{canonical}#page",
            "url": canonical,
            "name": "캠톡커즈의 칼럼 & 활동 가이드",
            "description": "캠톡커즈가 직접 쓰는 캠톡·캠톡커 시작 가이드와 칼럼 아카이브.",
            "inLanguage": "ko-KR",
            "isPartOf": {"@id": f"{SITE_URL}/#website"},
            "about": {"@id": ORG_ID},
            "hasPart": [
                {
                    "@type": "Article",
                    "headline": p["title"],
                    "url": url_for("columns/" + p["slug"] + ".html"),
                    "datePublished": p["date"],
                }
                for p in latest
            ],
        },
        {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "홈", "item": f"{SITE_URL}/"},
                {"@type": "ListItem", "position": 2, "name": "칼럼 & 활동 가이드", "item": canonical},
            ],
        },
    ]
    repl = {
        "CANONICAL": canonical,
        "SITE_URL": SITE_URL,
        "LASTMOD": lastmod,
        "COUNT": str(len(latest)),
        "LIST": cards,
        "JSONLD": jsonld_script({"@context": "https://schema.org", "@graph": graph}),
        "SPRITE": SPRITE,
        "HEADER": HEADER,
        "CTA": CTA,
        "FOOTER": FOOTER,
        "JS": PAGE_JS,
    }
    out = template
    for k, v in repl.items():
        out = out.replace("{{" + k + "}}", v)
    return out


# ────────────────────────── 홈페이지 갱신 ──────────────────────────
def update_homepage(html: str, posts: list[dict]) -> str:
    # 1) 칼럼 카드 (최신 3개)
    latest = list(reversed(posts))[:3]
    cards = "\n".join(card_html(p, f'{SITE_URL}/columns/{p["slug"]}.html') for p in latest)
    pat = re.compile(r"(<!-- COLUMNS:START[^>]*-->).*?(<!-- COLUMNS:END -->)", re.S)
    if not pat.search(html):
        raise SystemExit("index.html 에 <!-- COLUMNS:START --> / <!-- COLUMNS:END --> 마커가 없습니다.")
    html = pat.sub(lambda m: m.group(1) + "\n" + cards + "\n    " + m.group(2), html, count=1)

    # 2) canonical
    canonical_tag = f'<link rel="canonical" href="{SITE_URL}/">'
    if '<link rel="canonical"' in html:
        html = re.sub(r'<link rel="canonical" href="[^"]*">', canonical_tag, html, count=1)
    else:
        html = re.sub(r'(<meta name="description"[^>]*>)', r"\1\n" + canonical_tag, html, count=1)

    # 3) og:url · og:image
    html = re.sub(r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{SITE_URL}/">', html, count=1)
    og_image_tag = f'<meta property="og:image" content="{url_for("assets/logo.png")}">'
    if 'property="og:image"' in html:
        html = re.sub(r'<meta property="og:image" content="[^"]*">', og_image_tag, html, count=1)
    else:
        html = re.sub(
            r'(<meta property="og:url" content="[^"]*">)',
            lambda m: m.group(1) + "\n" + og_image_tag,
            html,
            count=1,
        )

    # 4) JSON-LD 안의 홈페이지 주소 갱신 (Person · WebPage · FAQPage)
    pat = re.compile(r'(<script type="application/ld\+json">\s*)(\{.*?\})(\s*</script>)', re.S)
    m = pat.search(html)
    if m:
        data = json.loads(m.group(2))
        for node in data.get("@graph", []):
            t = node.get("@type")
            if t == "WebSite":
                node["@id"] = f"{SITE_URL}/#website"
                node["url"] = f"{SITE_URL}/"
            elif t == "WebPage":
                node["@id"] = f"{SITE_URL}/#webpage"
                node["url"] = f"{SITE_URL}/"
                node["isPartOf"] = {"@id": f"{SITE_URL}/#website"}
                node["about"] = {"@id": ORG_ID}
            elif t == "FAQPage":
                node["@id"] = f"{SITE_URL}/#faq"
        new_json = json.dumps(data, ensure_ascii=False, indent=2)
        html = html[: m.start(2)] + new_json + html[m.end(2) :]
    return html


# ────────────────────────── sitemap · robots · CNAME ──────────────────────────
def render_sitemap(posts: list[dict]) -> str:
    lastmod = max((p["updated"] for p in posts), default="2026-12-29")
    rows = [
        f"  <url>\n    <loc>{SITE_URL}/</loc>\n    <lastmod>{lastmod}</lastmod>\n    <changefreq>weekly</changefreq>\n    <priority>1.0</priority>\n  </url>",
        f"  <url>\n    <loc>{url_for('columns/index.html')}</loc>\n    <lastmod>{lastmod}</lastmod>\n    <changefreq>weekly</changefreq>\n    <priority>0.8</priority>\n  </url>",
    ]
    for p in reversed(posts):  # 최신 글부터
        loc = url_for("columns/" + p["slug"] + ".html")
        rows.append(
            f"  <url>\n    <loc>{loc}</loc>\n    <lastmod>{p['updated']}</lastmod>\n    <changefreq>monthly</changefreq>\n    <priority>0.7</priority>\n  </url>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(rows)
        + "\n</urlset>\n"
    )


def render_robots() -> str:
    return f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n"


def render_cname() -> str | None:
    host = urlparse(SITE_URL).netloc
    if host.endswith(".github.io"):
        return None
    return host + "\n"


# ────────────────────────── 메인 ──────────────────────────
def main() -> int:
    check_only = "--check" in sys.argv[1:]
    posts = load_posts()
    template_column = (TEMPLATES / "column.html").read_text(encoding="utf-8")
    template_archive = (TEMPLATES / "archive.html").read_text(encoding="utf-8")
    article_css = (TEMPLATES / "article.css").read_text(encoding="utf-8")

    errors = check_forbidden("index.html", strip_verification_meta(INDEX_HTML.read_text(encoding="utf-8")))
    for p in posts:
        errors += check_forbidden(f'columns/md/{p["slug"]}.md', p["md"])
        errors += check_forbidden(f'columns/posts.json ({p["slug"]})', json.dumps(
            {k: p[k] for k in ("title", "summary", "keywords", "faq")}, ensure_ascii=False
        ))

    # 홈페이지
    home = INDEX_HTML.read_text(encoding="utf-8")
    new_home = update_homepage(home, posts)

    # 칼럼 상세
    column_files: dict[Path, str] = {}
    for p in posts:
        page = render_column(p, posts, template_column)
        column_files[COLUMNS_DIR / f'{p["slug"]}.html'] = page
        errors += check_forbidden(f'columns/{p["slug"]}.html', page)

    # 칼럼 목록
    archive_page = render_archive(posts, template_archive)
    column_files[COLUMNS_DIR / "index.html"] = archive_page
    errors += check_forbidden("columns/index.html", archive_page)
    errors += check_forbidden("index.html(생성)", strip_verification_meta(new_home))

    # assets/column.css = 홈페이지 인라인 <style> + 칼럼 전용 스타일
    m = re.search(r"<style>(.*?)</style>", new_home, re.S)
    css = (m.group(1).strip() + "\n\n" + article_css.strip() + "\n") if m else article_css

    # sitemap · robots · CNAME
    sitemap = render_sitemap(posts)
    robots = render_robots()
    cname = render_cname()

    planned: dict[Path, str] = {
        INDEX_HTML: new_home,
        ROOT / "assets" / "column.css": css,
        ROOT / "sitemap.xml": sitemap,
        ROOT / "robots.txt": robots,
        ROOT / ".nojekyll": "",
        **column_files,
    }

    if errors:
        print("✗ 발행 차단 — 아래 표현을 고친 뒤 다시 실행하세요:", file=sys.stderr)
        for e in errors:
            print("  -", e, file=sys.stderr)
        return 1

    if check_only:
        stale = [str(p.relative_to(ROOT)) for p, content in planned.items()
                 if not p.exists() or p.read_text(encoding="utf-8") != content]
        cname_path = ROOT / "CNAME"
        if cname is None and cname_path.exists():
            stale.append("CNAME(있어야 하지 않음)")
        if cname is not None and (not cname_path.exists() or cname_path.read_text(encoding="utf-8") != cname):
            stale.append("CNAME")
        if stale:
            print("✗ 빌드 산출물이 최신이 아닙니다: " + ", ".join(stale), file=sys.stderr)
            return 1
        print(f"✓ 최신 상태입니다. 글 {len(posts)}편 · {SITE_URL}")
        return 0

    for path, content in planned.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    cname_path = ROOT / "CNAME"
    if cname is not None:
        cname_path.write_text(cname, encoding="utf-8")
    elif cname_path.exists():
        cname_path.unlink()

    print(f"✓ 빌드 완료 — 글 {len(posts)}편 · {SITE_URL}")
    print(f"  · columns/: {', '.join(p['slug'] + '.html' for p in reversed(posts))}")
    print("  · index.html 칼럼 카드 최신 3개 · sitemap.xml · robots.txt · assets/column.css")
    if cname:
        print(f"  · CNAME → {cname.strip()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
