# 캠톡커즈 공식 모집 홈페이지 (`camtalkers-start`)

캠톡 공식 1위 채용센터 **캠톡커즈** 본사 공식 모집 홈페이지 + 주 4회(월·수·금·일) 자동 칼럼 발행 사이트입니다.
기존 `camtalkers.co.kr`와 김여름 팀장 사이트(`yeoreum.camtalkers.co.kr`), 기존 저장소는 전혀 건드리지 않습니다.

- 라이브(예정): <https://start.camtalkers.co.kr/> (커스텀 도메인 · CNAME → `jwilljcy-cloud.github.io`)
- 연락처: 카카오톡 **hi2225** · 전화 **010-6387-7285** · 오픈채팅 <https://open.kakao.com/o/sM4E7FYi> · 카카오채널 <https://pf.kakao.com/_NKDxjn>
- 공식 가입 링크: <https://link.camtalk.kr/gg/happy> (버튼 `href`로만 연결, 화면에 URL 텍스트 없음)

## 배포 방식 (중요)

- GitHub Pages **Source: Deploy from a branch → `main` / `/ (root)`** 로 배포합니다.
  → `main` 에 커밋·푸시하면 1분 안에 그대로 라이브에 반영됩니다. 별도 Actions 없이 동작합니다.
- `.github/workflows/` 파일은 푸시하지 않습니다(워크플로 템플릿은 `scripts/deploy-pages.workflow.yml` 에 보관만).
- **커밋 전에 반드시 `python3 scripts/build_site.py` 를 실행**해 생성 파일을 함께 커밋해야 합니다.
  (`scripts/publish.sh` 가 빌드→커밋→푸시를 한 번에 합니다.)

## 구조

```
index.html                  홈페이지 (칼럼 최신 3개 카드 영역은 빌드가 자동 생성)
columns/
  posts.json                발행 글 목록(메타데이터). 새 글은 여기에 1개 추가
  md/{slug}.md              본문(마크다운)
  {slug}.html               (자동 생성) 칼럼 상세 페이지 — 직접 수정 금지
  index.html                (자동 생성) 칼럼 목록 아카이브 — 직접 수정 금지
assets/
  favicon.png · logo-96.png · logo-160.png · logo.png   공식 CAMTALKERS 로고
  column.css                (자동 생성) 홈페이지 스타일 + 칼럼 전용 스타일
scripts/
  build_site.py             정적 빌더 (표준 라이브러리만, 의존성 0)
  publish.sh                빌드 + 커밋 + 푸시 헬퍼
  deploy-pages.workflow.yml (보관용) GitHub Actions 워크플로 템플릿
  templates/column.html     칼럼 상세 템플릿
  templates/archive.html    칼럼 목록 템플릿
  templates/article.css     칼럼 전용 추가 스타일
sitemap.xml · robots.txt    (자동 생성)
CNAME                       (자동 생성) SITE_URL 이 github.io 가 아니면 생성
.nojekyll                   GitHub Pages Jekyll 비활성화
```

## 새 칼럼 발행 방법 (주 4회 자동화용 — 딱 2개 파일만)

1. `columns/md/{slug}.md` 에 본문을 쓴다.
   - `slug`: 소문자·숫자·하이픈만, 예 `2027-01-01-first-payout`.
   - 마크다운: `##` 소제목(필수 2개 이상), `###` 소제목, 문단, `-` 목록, `1.` 번호 목록, `> ` 인용, `**굵게**`, `[링크](주소)`, `---` 구분선. HTML 직접 입력은 하지 않는다.
   - 내부 링크는 `../index.html#platform`(수익 구조), `../index.html#payout`(정산·세금), `../index.html#start`(시작 3단계), `../index.html#faq`(Q&A)처럼 쓴다.
2. `columns/posts.json` 배열에 글 1개를 추가한다.
   ```json
   {
     "slug": "2027-01-01-first-payout",
     "kind": "COLUMN",
     "title": "첫 정산, 언제 들어오나요?",
     "summary": "한 줄 요약(검색결과·카드·메타 description에 그대로 노출).",
     "date": "2027-01-01",
     "updated": "2027-01-01",
     "keywords": ["영상채팅 알바", "캠톡 정산"],
     "faq": [
       {"q": "질문", "a": "답변"}
     ]
   }
   ```
   - `kind`: `COLUMN`(칼럼) 또는 `GUIDE`(활동 가이드) — 표시는 `COLUMN 01`, `GUIDE 02`처럼 연재 번호 자동.
   - `faq` 는 선택(있으면 본문 아래 FAQ 섹션 + `FAQPage` JSON-LD 자동 생성).
   - `draft: true` 를 넣으면 발행에서 제외된다.
3. 빌드 → 커밋 → 푸시:
   ```bash
   bash scripts/publish.sh "칼럼: {제목}"
   # 또는 직접:
   python3 scripts/build_site.py
   git add -A && git commit -m "칼럼: {제목}" && git push origin main
   ```
   - `python3 scripts/build_site.py --check` 로 산출물이 최신인지 검사할 수 있다(0=최신).

## 자동 발행 안전장치 (빌드가 차단하는 표현)

`build_site.py` 는 아래 표현이 본문·메타·생성 페이지·CSS 에 있으면 빌드를 실패시킵니다.

- 본사 금지 문구: `아이콘네트웍스`, `개별 상담`, `얼굴 비공개 가능`, `월 216만 원`, `내부 배분율`, `버건디`, `실전 노하우`, `배수제`, `무점포`, `영업자료`, `틱톡`, `1위 플랫폼`, `혼자 시작하지 마세요`, `Field Notes`, `3.3%`, `원천징수`, `2.2%`, `평일 매일 자동 당일 정산`
- 김여름 팀장 전용 정보 혼입 금지: `김여름`, `010-6496-0644`, `hi9750`, `happy9750`, `yeoreum`, `yeoreum-avatar`, `s4h5DZWe`, `google-site-verification`, `naver-site-verification`
- 단독 `하트` (반드시 `손하트` / `메가하트`)

### 발행에 쓸 수 있는 검증 팩트 (이 값만 사용)

- 기본 시급 **54,000원** (1분 900원 · 10분 9,000원 · 1시간 54,000원), 첫날부터 동일
- **등급제** 최대 시급 **162,000원** (분당 2,700원, 2026년 8월 1일 시행 · 전월 실적 기준)
- 가입비·교육비·수수료 **0원**, 출금(환급) 수수료 0원, 만 원 단위 정산
- 정산: **모든 수익은 당일 지급(평일 기준)** — 오전 9시 캐시 회수 → 오전 11시~12시 일괄 입금
- 세금: **세금 전액 지원** (본인 추가 부담 없음 · 상세 표기 최소화)
- **수익 6갈래**
  1. 영상통화 (60분 54,000~162,000원)
  2. 유료 사진
  3. 유료 영상
  4. 팬 후원 — 손하트 40원 · 꽃다발 120원 · 다이아반지 400원 · 궁전 1,200원 · 메가하트 1개당 3,600원
  5. 매일 랭킹 이벤트 (매일 1~5위 15명에게 1인당 1만~8만 원 · 매일 0~24시 집계 · 오전 6시 순위 공개)
  6. 위클리 스포트라이트 (매주 여성 부문 총상금 100만 캐시 · 득표 비율 배분)
- 실적: 2023~2026년 **4년 연속 업계 1위**, 활동 크리에이터 2,000명+, 누적 정산 100억 원+,
  13년 역사의 플랫폼 캠톡, 캠톡 연 매출 220억 원+
- 시작 3단계: 공식 가입 링크 `https://link.camtalk.kr/gg/happy` → 등록 양식(성함·닉네임·가입전화번호·UID)을 카카오톡 `hi2225` 또는 오픈채팅으로 전송 → 본사 전담팀 확인 후 당일 활동·지급
- 연락처: 카카오톡 **hi2225** · 전화 **010-6387-7285** · 오픈채팅 **https://open.kakao.com/o/sM4E7FYi** · 카카오채널 **https://pf.kakao.com/_NKDxjn**
- 문구: `시작부터 성공까지 함께합니다.` / `수수료 0원! 절대 받지 않습니다.` / `의무 시간 없음 · 위약금 없음 · 언제든 중단 가능` / `※ 실제 수익은 활동 시간·성과·등급에 따라 다릅니다.`

## 커스텀 도메인 (`start.camtalkers.co.kr`)

1. `scripts/build_site.py` 의 `SITE_URL` 한 줄을 바꾼다.
   ```python
   SITE_URL = "https://start.camtalkers.co.kr"
   ```
2. `python3 scripts/build_site.py` 실행 → `CNAME` 파일 자동 생성 + canonical·og:url·JSON-LD·sitemap·robots 모두 새 주소로 갱신 → 커밋·푸시.
3. GitHub 저장소 **Settings → Pages → Custom domain** 에 `start.camtalkers.co.kr` 입력(또는 CNAME 자동 인식) 후 Save.
4. 도메인 DNS 관리 콘솔에서 CNAME 레코드 1줄 추가:
   - 호스트: `start`  →  값: `jwilljcy-cloud.github.io`
5. **Enforce HTTPS** 체크.

## GitHub Pages 설정

- Settings → Pages → **Source: Deploy from a branch** → Branch **`main`**, folder **`/ (root)`** → Save
- 배포 확인: `curl -I https://start.camtalkers.co.kr/`
