#!/usr/bin/env node
/**
 * 날개(JJ STYLE) 코디북 자동 동기화 & 유튜브 업로드 전 선(先) 배포 도구
 * - 안티그래비티 · 클로드 코드 · 매일 22:00(다음날 10:00분 전일 선업로드) / 17:30 예약 작업 공용 정본
 * - 절대 index.html(2번 실속 플래그십 디자인)을 덮어쓰지 않고 catalog.json + img/ + go/ 만 최신화한다.
 * - 쿠팡 단축링크(link.coupang.com)는 절대 열람/클릭하지 않는다.
 *
 * 사용법:
 *   node "C:\Users\user\Documents\agelesslook\tools\sync_catalog.mjs"          (동기화만)
 *   node "C:\Users\user\Documents\agelesslook\tools\sync_catalog.mjs" --push   (동기화 + git commit & push)
 */
import fs from "node:fs";
import path from "node:path";
import { execFileSync } from "node:child_process";

const AG_DIR = "C:/Users/user/Documents/agelesslook";
const NALGAE_DIR = "D:/날개";
const CATALOG_PATH = path.join(AG_DIR, "catalog.json");
const DATA_JSON_PATH = path.join(AG_DIR, "data.json");
const LOG_PATH = path.join(AG_DIR, "tools", "sync_catalog.log");
const DO_PUSH = process.argv.includes("--push");

function log(msg) {
  const line = `[${new Date().toISOString()}] ${msg}`;
  console.log(line);
  try {
    fs.mkdirSync(path.dirname(LOG_PATH), { recursive: true });
    fs.appendFileSync(LOG_PATH, line + "\n", "utf8");
  } catch (_) {}
}

function unescHtml(s) {
  return String(s || "")
    .replace(/&amp;/g, "&")
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/&quot;/g, '"')
    .trim();
}

function classifyItem(label, fullName) {
  const lbl = String(label || "").toLowerCase();
  const full = String(fullName || "").toLowerCase();
  const rules = [
    ["가방", /(가방|토트백|숄더백|크로스백|호보백|버킷백|클러치|백팩|미니백|에코백|파우치|보스턴백|쇼퍼백|새들백|바게트백|스퀘어백|핸드백|백$|\s백\b)/],
    ["슈즈·부츠", /(부츠|로퍼|스니커즈|운동화|구두|힐|플랫|슈즈|단화|뮬|슬립온|워커|어그|앵클|첼시|메리제인|옥스포드|슬리퍼|샌들)/],
    ["머플러·잡화", /(머플러|목도리|스카프|숄(?!더)|비니|모자|베레모|버킷햇|캡(?!슐)|장갑|글러브|벨트|안경|선글라스|양말|스타킹|브로치|귀걸이|목걸이|반지|헤어|머리끈|핀)/],
    ["팬츠·데님", /(팬츠|바지|슬랙스|데님|청바지|진$|조거|레깅스|치노|코듀로이|와이드|카고|부츠컷|스트레이트|트레이닝|면바지|하의)/],
    ["스커트·원피스", /(스커트|치마|원피스|드레스|점퍼스커트|플리츠|미디스커트|롱스커트)/],
    ["아우터", /(코트|자켓|재킷|패딩|점퍼|블레이저|무스탕|트렌치|아우터|베스트|조끼|퍼자켓|퍼코트|야상|케이프|다운|플리스|뽀글이|집업|블루종|항공점퍼|가죽자켓|트위드자켓|더플코트|하프코트|롱코트|숏코트|누빔)/],
    ["니트·스웨터", /(니트|스웨터|터틀넥|가디건|카디건|풀오버|목폴라|폴라티|케이블니트|브이넥니트|라운드니트|캐시미어|울니트|앙고라)/],
    ["셔츠·탑", /(셔츠|블라우스|티셔츠|맨투맨|후드|탑|나시|이너|남방|긴팔티|반팔티|스트라이프티|폴로|피케|크루넥)/],
  ];
  for (const [catName, rx] of rules) if (rx.test(lbl)) return catName;
  for (const [catName, rx] of rules) if (rx.test(full)) return catName;
  return "패션·코디";
}

function ensureGoHtml(goRel, shortLink, label) {
  const fullPath = path.join(AG_DIR, goRel);
  if (fs.existsSync(fullPath) || !shortLink || !/^https?:\/\//i.test(shortLink)) return false;
  fs.mkdirSync(path.dirname(fullPath), { recursive: true });
  const safeUrl = shortLink.replace(/"/g, "&quot;");
  const safeLabel = unescHtml(label || "상품 보기").replace(/</g, "&lt;");
  const html = `<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <meta name="referrer" content="no-referrer" />
  <meta http-equiv="refresh" content="0;url=${safeUrl}" />
  <title>${safeLabel} — 날개 JJ STYLE</title>
  <script>location.replace(${JSON.stringify(shortLink)});</script>
</head>
<body><p><a href="${safeUrl}" rel="noopener sponsored">쿠팡 상품으로 이동 중...</a></p></body>
</html>`;
  fs.writeFileSync(fullPath, html, "utf8");
  return true;
}

function findLookLinksJson(lookDir) {
  const candidates = [];
  const tmpDir = path.join(lookDir, "tmp");
  for (const dir of [tmpDir, lookDir]) {
    if (!fs.existsSync(dir)) continue;
    for (const f of fs.readdirSync(dir)) {
      if (/^links.*\.json$/i.test(f)) candidates.push(path.join(dir, f));
    }
  }
  return candidates;
}

function findCoverStill(lookDir) {
  const dirs = [lookDir, path.join(lookDir, "cuts"), path.join(lookDir, "stills"), path.join(lookDir, "img")];
  for (const d of dirs) {
    if (!fs.existsSync(d)) continue;
    const imgs = fs.readdirSync(d)
      .filter((f) => /\.(jpe?g|png|webp)$/i.test(f) && !/thumb_grid|sheet|banner/i.test(f))
      .sort();
    if (imgs.length) return path.join(d, imgs[0]);
  }
  return null;
}

function parseLinksFromLookDir(lookNo, lookDir) {
  const jsonFiles = findLookLinksJson(lookDir);
  if (!jsonFiles.length) return null;

  const rawItems = [];
  for (const jf of jsonFiles) {
    try {
      const parsed = JSON.parse(fs.readFileSync(jf, "utf8"));
      const arr = Array.isArray(parsed) ? parsed : (parsed.items || parsed.links || []);
      for (const x of arr) if (x && typeof x === "object") rawItems.push(x);
    } catch (_) {}
  }
  if (!rawItems.length) return null;

  const items = [];
  let idx = 0;
  for (const x of rawItems) {
    const shortLink = String(x.shortLink || x.shortUrl || x.url || x.link || "").trim();
    const img = String(x.img492 || x.rawImg || x.img || x.image || x.productImage || "").trim();
    const price = Number(String(x.salesPrice || x.price || x.productPrice || 0).replace(/[^0-9]/g, "")) || 0;
    const label = unescHtml(x.label || x.short || x.item || x.name || x.productName || "");
    const fullName = unescHtml(x.fullName || x.productName || x.title || label);
    if (!label && !fullName) continue;

    idx++;
    const goRel = `go/${lookNo}-${idx}.html`;
    ensureGoHtml(goRel, shortLink, label || fullName);

    // 코디 글자: group/outfit 칸이 없으면 key("053-01a")의 장면 번호로 붙인다(01→A, 02→B …). 12/14 회장 지시 — 없으면 전부 A 한 묶음이 됐음.
    const cutNo = Number((String(x.key || "").match(/^\d{3}-(\d{2})[a-z]/i) || [])[1] || 0);
    const cutGroup = cutNo >= 1 && cutNo <= 26 ? String.fromCharCode(64 + cutNo) : "";
    const group = String(x.group || x.outfit || cutGroup || "A").replace(/[^A-Za-z0-9]/g, "").slice(0, 2) || "A";
    items.push({
      group,
      groupTitle: unescHtml(x.groupTitle || ""),
      label: label || fullName.slice(0, 28),
      fullName: fullName || label,
      category: classifyItem(label, fullName),
      goHref: goRel,
      img: /^https?:\/\//i.test(img) ? img : "",
      price,
    });
  }
  return items.length ? items : null;
}

function main() {
  if (!fs.existsSync(CATALOG_PATH)) {
    log("ERROR: catalog.json not found!");
    process.exit(1);
  }
  const catalog = JSON.parse(fs.readFileSync(CATALOG_PATH, "utf8"));
  const byNo = new Map((catalog.looks || []).map((l) => [String(l.lookNo).padStart(3, "0"), l]));

  let addedLooks = 0;
  let updatedLooks = 0;

  // 1. Sync any YouTube videoIds from agelesslook/data.json (if updated by sync_nalgae_linkpage.mjs)
  if (fs.existsSync(DATA_JSON_PATH)) {
    try {
      const agData = JSON.parse(fs.readFileSync(DATA_JSON_PATH, "utf8"));
      const arr = Array.isArray(agData) ? agData : (agData.videos || agData.looks || agData.projects || []);
      for (const row of arr) {
        const no = String(row.lookNo || row.projectLookNo || row.no || "").replace(/[^0-9]/g, "").padStart(3, "0");
        if (!no || no === "000") continue;
        const existing = byNo.get(no);
        const vid = row.videoId || (row.yt && String(row.yt).match(/([A-Za-z0-9_-]{11})/)?.[1]) || "";
        if (existing && vid && existing.videoId !== vid) {
          existing.videoId = vid;
          existing.upcoming = false;
          updatedLooks++;
        }
      }
    } catch (_) {}
  }

  // 2. Scan D:\날개\LOOK* for any brand-new LOOKs (e.g., LOOK052, LOOK053...)
  if (fs.existsSync(NALGAE_DIR)) {
    const dirs = fs.readdirSync(NALGAE_DIR, { withFileTypes: true })
      .filter((d) => d.isDirectory() && /^LOOK\d{3}$/i.test(d.name))
      .map((d) => d.name)
      .sort();

    for (const dirName of dirs) {
      const lookNo = dirName.replace(/^LOOK/i, "").padStart(3, "0");
      const lookDir = path.join(NALGAE_DIR, dirName);
      const existing = byNo.get(lookNo);

      // Auto-ingest new LOOKs not yet in catalog.json, OR backfill missing prices if any item has price === 0
      const needsPriceBackfill = existing && existing.items && existing.items.length > 0 && existing.items.every((it) => !it.price || it.price <= 0);
      if (existing && existing.items && existing.items.length > 0 && !needsPriceBackfill) continue;

      const parsedItems = parseLinksFromLookDir(lookNo, lookDir);
      if (!parsedItems || !parsedItems.length) continue;

      if (needsPriceBackfill) {
        const byGo = new Map(parsedItems.map((p) => [p.goHref, p]));
        let filled = 0;
        for (const it of existing.items) {
          const m = byGo.get(it.goHref);
          if (m && m.price > 0) { it.price = m.price; filled++; }
        }
        if (filled > 0) {
          updatedLooks++;
          log(`BACKFILLED PRICES: LOOK ${lookNo} (${filled}/${existing.items.length} items)`);
        }
        continue;
      }

      // Ensure cover image exists in agelesslook/img/look-NNN.jpg
      const heroRel = `img/look-${lookNo}.jpg`;
      const heroAbs = path.join(AG_DIR, heroRel);
      if (!fs.existsSync(heroAbs)) {
        const still = findCoverStill(lookDir);
        if (still) fs.copyFileSync(still, heroAbs);
      }

      // Extract title / videoId if meta.json or title.txt exists
      let title = `날개 LOOK No.${lookNo} 데일리 코디 모음`;
      let videoId = "";
      for (const mf of ["meta.json", "upload.json", "info.json"]) {
        const mp = path.join(lookDir, mf);
        if (fs.existsSync(mp)) {
          try {
            const m = JSON.parse(fs.readFileSync(mp, "utf8"));
            if (m.title) title = unescHtml(m.title);
            if (m.videoId) videoId = String(m.videoId);
          } catch (_) {}
        }
      }

      const newLook = {
        lookNo,
        domId: `look${lookNo}`,
        isFeature: true,
        videoId,
        date: new Date().toISOString().slice(0, 10),
        publishAt: "",
        upcoming: false,
        heroImg: heroRel,
        heroAlt: title,
        title,
        cutCount: parsedItems.length,
        items: parsedItems,
      };
      byNo.set(lookNo, newLook);
      addedLooks++;
      log(`NEW LOOK INGESTED: LOOK ${lookNo} (${parsedItems.length} items)`);
    }
  }

  // 3. 영상 속 주인공 상품(LOOKNNN/hero.json, '옷 하나로 여러 벌' 편)을 카드 맨 위에 크게 보이게 연결
  for (const [no, look] of byNo) {
    const dir = path.join(NALGAE_DIR, `LOOK${no}`);
    if (look.hero || !fs.existsSync(path.join(dir, "hero.json"))) continue;
    try {
      const h = JSON.parse(fs.readFileSync(path.join(dir, "hero.json"), "utf8"));
      const raw = JSON.parse(fs.readFileSync(path.join(dir, "tmp", `links_${no}.json`), "utf8"));
      const link = (Array.isArray(raw) ? raw.find((x) => x.key === h.key) : raw[h.key])?.shortLink;
      const it = link && look.items.find((x) => fs.readFileSync(path.join(AG_DIR, x.goHref), "utf8").includes(`"${link}"`));
      if (!it) { log(`WARN hero LOOK ${no}: ${h.key} 상품이 카드에 없음`); continue; }
      look.hero = { goHref: it.goHref, item: h.item };
      updatedLooks++;
      log(`HERO ITEM: LOOK ${no} -> ${it.goHref} (${h.item})`);
    } catch (e) { log(`WARN hero LOOK ${no}: ${e.message}`); }
  }

  const sortedLooks = [...byNo.values()].sort((a, b) => Number(b.lookNo) - Number(a.lookNo));
  const totalLinks = sortedLooks.reduce((s, l) => s + (l.items ? l.items.length : 0), 0);

  if (addedLooks > 0 || updatedLooks > 0) {
    catalog.generatedAt = new Date().toISOString();
    catalog.totalLooks = sortedLooks.length;
    catalog.totalLinks = totalLinks;
    catalog.looks = sortedLooks;
    fs.writeFileSync(CATALOG_PATH, JSON.stringify(catalog), "utf8");
    log(`catalog.json updated: ${sortedLooks.length} LOOKs, ${totalLinks} links (added=${addedLooks}, updated=${updatedLooks})`);
  } else {
    log(`No new LOOK changes detected (${sortedLooks.length} LOOKs, ${totalLinks} links up to date).`);
  }

  if (DO_PUSH) {
    const status = execFileSync("git", ["-C", AG_DIR, "status", "--porcelain", "catalog.json", "img/", "go/", "tools/sync_catalog.mjs"], { encoding: "utf8" }).trim();
    if (!status) {
      log("Git clean for catalog/img/go — nothing to push.");
      return;
    }
    execFileSync("git", ["-C", AG_DIR, "add", "catalog.json", "img/", "go/", "tools/sync_catalog.mjs"], { stdio: "inherit" });
    execFileSync("git", ["-C", AG_DIR, "commit", "-m", `자동 동기화: 날개 코디북 최신 반영 (${sortedLooks.length} LOOKs · ${totalLinks}종)`], { stdio: "inherit" });
    execFileSync("git", ["-C", AG_DIR, "push", "origin", "main"], { stdio: "inherit" });
    log("GitHub Pages push complete -> https://zipsori82.github.io/jjstyle/");
  }
}

main();
