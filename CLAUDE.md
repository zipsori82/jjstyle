# agelesslook (https://zipsori82.github.io/jjstyle/) 정본 운영 규칙

> **⚡ 2026-12-14 회장님 영구 지시 (안티그래비티 · 클로드 코드 양쪽 공통 필수 규칙)**

1. **새 플래그십 디자인(`index.html` + `catalog.json`) 보호**:
   - `index.html`은 2026-12-14 독립 검사관 **92점 합격** 2번 실속 플래그십 디자인(첫 화면 대표 착장 + 핵심 5종 실물 사진·가격 + 48편 1,121종 파인더 + 파리/밀라노/노르딕 3테마)이다.
   - **옛 스크립트(`build_linkpage.mjs` 등)로 `index.html`을 덮어쓰는 행위를 절대 금지한다.** 새 LOOK 추가는 반드시 `catalog.json`(+ `img/look-NNN.jpg` + `go/NNN-X.html`)에만 반영한다.

2. **유튜브 업로드 전 홈페이지 선(先) 업로드 의무 (안티그래비티 · 클로드 코드 공통)**:
   - 안티그래비티든 클로드 코드든 **어느 쪽이 날개 쇼츠(10:00 · 18:00)를 업로드하든, 반드시 유튜브 업로드 직전에 아래 명령 1줄을 먼저 실행해 홈페이지를 먼저 업데이트·푸시**한다:
     ```bash
     node "C:\Users\user\Documents\agelesslook\tools\sync_catalog.mjs" --push
     ```
   - `sync_catalog.mjs`가 `D:\날개\LOOK*`의 `tmp\links_*.json`에서 새 편 실물 상품 사진·가격·카테고리를 자동 추출하고 `img/look-NNN.jpg`·`go/NNN-X.html`을 보충해 `catalog.json`에 채운 뒤 GitHub Pages(`https://zipsori82.github.io/jjstyle/`)에 푸시한다(쿠팡 단축링크 클릭 0회).

3. **매일 자동 채움 예약 작업 (보조 안전망)**:
   - Windows 예약 작업 **`NalgaeJJStyleCatalogAutoSync`** 가 매일 **`22:00`**(다음날 `10:00` 공개분 전일 저녁 10시 선업로드) · **`17:30`**(당일 `18:00` 공개분 30분 전)에 `sync_catalog.mjs --push`를 자동 실행한다.
