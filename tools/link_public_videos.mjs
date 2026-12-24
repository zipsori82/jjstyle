#!/usr/bin/env node
/**
 * 공개된 날개 유튜브 영상을 코디북 카드에 연결한다 (2026-12-24 회장 "빠지면 안 돼, 자동으로").
 * - 유튜브 업로드 목록에서 공개(public)됐고 설명란에 jjstyle/#lookNNN 이 있는 영상 → 빈 videoId 를 채움.
 * - 화면이 읽는 catalog.json 과 기록용 data.json 을 함께 고친다. 예약(비공개) 영상은 채우지 않는다.
 * - 이미 연결된 편은 바꾸지 않는다. 같은 편을 가리키는 공개 영상이 둘이면 채우지 않고 알린다.
 * - 부르는 곳: shopping-shorts/tools/nalgae_publish_comments.mjs (예약 작업 NalgaePublishComments, 공개 10분 뒤)
 * 사용법: node tools/link_public_videos.mjs [--push] [--pages 3]     (--push 없으면 무엇을 채울지만 보여 줌)
 */
import fs from "node:fs";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { fileURLToPath, pathToFileURL } from "node:url";

const DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const SS = "C:/Users/user/Documents/shopping-shorts";
const UPLOADS = "UUGKHXsTHufGykfb7ytr0s2g";
const FILES = ["catalog.json", "data.json"];
const PUSH = process.argv.includes("--push");
const pi = process.argv.indexOf("--pages");
const PAGES = pi > 0 ? Number(process.argv[pi + 1]) : 1;
const git = (...a) => execFileSync("git", ["-C", DIR, ...a], { encoding: "utf8" }).trim();
const read = (f) => JSON.parse(fs.readFileSync(path.join(DIR, f), "utf8"));

const { loadSettings } = await import(pathToFileURL(`${SS}/lib/store.mjs`).href);
const { nalgaeToken } = await import(pathToFileURL(`${SS}/tools/nalgae_token.mjs`).href);
const tok = await nalgaeToken(await loadSettings());
const api = async (u) => {
  const r = await fetch(`https://www.googleapis.com/youtube/v3/${u}`, { headers: { Authorization: `Bearer ${tok}` } });
  const d = await r.json();
  if (!r.ok) throw new Error(`${r.status} ${d.error?.message || ""}`);
  return d;
};

const found = new Map(); // "066" -> [공개 영상 id]
for (let i = 0, page = ""; i < PAGES; i++) {
  const pl = await api(`playlistItems?part=contentDetails&playlistId=${UPLOADS}&maxResults=50${page ? `&pageToken=${page}` : ""}`);
  const ids = (pl.items || []).map((x) => x.contentDetails.videoId).join(",");
  if (ids) for (const v of (await api(`videos?part=status,snippet&id=${ids}`)).items || []) {
    const no = (v.snippet.description || "").match(/jjstyle\/#look(\d{3})/)?.[1];
    if (no && v.status.privacyStatus === "public") found.set(no, [...(found.get(no) || []), v.id]);
  }
  page = pl.nextPageToken;
  if (!page) break;
}

// 다른 작업이 고치는 중이면 섞이지 않게 이번에는 넘김(다음 차례에 다시 함)
if (PUSH && git("status", "--porcelain", "--", ...FILES)) { console.log("✗ 코디북 자료에 저장 안 된 수정이 있어 이번에는 넘김"); process.exit(1); }

const catalog = read("catalog.json"), data = read("data.json");
const linked = new Set();
let conflict = 0;
const fill = (row, no) => {
  if (row.videoId || !found.has(no)) return;
  if (found.get(no).length > 1) { conflict++; console.log(`✗ LOOK${no} 공개 영상이 둘 이상: ${found.get(no).join(", ")}`); return; }
  row.videoId = found.get(no)[0];
  row.upcoming = false;
  if ("privacy" in row) row.privacy = "public";
  linked.add(no);
};
for (const l of catalog.looks) fill(l, String(l.lookNo).padStart(3, "0"));
for (const v of data.videos) if (v.projectLookNo) fill(v, String(v.projectLookNo).padStart(3, "0"));

const list = [...linked].sort();
console.log(`연결할 편 ${list.length}: ${list.join(" ") || "없음"}`);
console.log(`아직 빈 편: ${catalog.looks.filter((l) => !l.videoId).map((l) => l.lookNo).join(" ") || "없음"}`);
if (PUSH && list.length) {
  catalog.generatedAt = data.updatedAt = new Date().toISOString();
  fs.writeFileSync(path.join(DIR, "catalog.json"), JSON.stringify(catalog), "utf8");
  fs.writeFileSync(path.join(DIR, "data.json"), JSON.stringify(data, null, 1) + "\n", "utf8");
  git("commit", "-m", `공개된 영상 연결: LOOK ${list.join("·")}`, "--", ...FILES);
}
// 앞서 푸시가 실패해 남은 것도 함께 올림
if (PUSH && git("rev-list", "--count", "origin/main..HEAD") !== "0") { git("push", "origin", "main"); console.log("✓ 사이트에 올림"); }
if (conflict) process.exitCode = 1;
