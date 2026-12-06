// ─────────────────────────────────────────────────────────────
// site 폴더(사이트 설정 · 점술사 말투)를 검사하고
//   ① 백엔드가 읽는 src/site_data.py 를 만들고
//   ② public/index.html 의 제목 · 카톡 미리보기 문구를 사이트 이름으로 바꿉니다.
//
//   - dev.sh · deploy.sh 실행 시 Cloudflare 도구가 자동으로 실행합니다. (wrangler.jsonc 의 build)
//   - dev.sh 실행 중에 site 폴더 파일을 저장하면 자동으로 다시 실행됩니다.
//   - 직접 실행 : node scripts/build-site.js
// ─────────────────────────────────────────────────────────────

//배포테스트
const fs = require("fs");
const path = require("path");

const ROOT = path.join(__dirname, "..");
const SITE = path.join(ROOT, "site");
const problems = [];

function read(name) {
  const file = path.join(SITE, name);
  if (!fs.existsSync(file)) {
    problems.push(`site/${name} 파일이 없습니다.`);
    return "";
  }
  return fs.readFileSync(file, "utf8").replace(/^﻿/, "");
}

function parseJson(name) {
  const text = read(name);
  if (!text) return null;
  try {
    return JSON.parse(text);
  } catch (err) {
    let where = "";
    const pos = /position (\d+)/.exec(err.message);
    const lc = /line (\d+) column (\d+)/.exec(err.message);
    if (pos) {
      const before = text.slice(0, Number(pos[1]));
      where = ` (${before.split("\n").length}번째 줄 ${before.length - before.lastIndexOf("\n")}번째 칸 근처)`;
    } else if (lc) {
      where = ` (${lc[1]}번째 줄 ${lc[2]}번째 칸 근처)`;
    }
    problems.push(
      `site/${name} JSON 문법 오류${where}\n` +
      `      → 바로 앞 줄 끝의 쉼표(,), 따옴표(")가 빠지거나 남지 않았는지 확인하세요.\n` +
      `      → 마지막 항목 뒤에는 쉼표를 쓰지 않습니다.`
    );
    return null;
  }
}

const isColor = (v) => typeof v === "string" && /^#[0-9a-fA-F]{6}$/.test(v);
const site = parseJson("site.json");
const persona = read("persona.md");

if (site) {
  for (const key of ["site_name", "emoji", "tagline", "fortune_teller", "model", "share_text"]) {
    if (typeof site[key] !== "string" || !site[key].trim()) problems.push(`site.json 의 "${key}" 가 비었습니다.`);
  }
  for (const key of ["primary", "accent", "background"]) {
    if (!isColor(site.theme?.[key])) problems.push(`site.json 의 theme.${key} 는 #a78bfa 처럼 # 과 6자리로 적어 주세요.`);
  }
  const menus = Array.isArray(site.menus) ? site.menus : [];
  if (!menus.length || menus.some((m) => !["today", "tarot", "match"].includes(m))) {
    problems.push(`site.json 의 "menus" 는 "today", "tarot", "match" 중에서 골라 목록으로 적어 주세요.`);
  }
  if (!Array.isArray(site.lucky_items) || site.lucky_items.length < 1) {
    problems.push(`site.json 의 "lucky_items" 에 행운 아이템을 1개 이상 적어 주세요.`);
  } else {
    site.lucky_items.forEach((item, i) => {
      if (!item.name || !item.emoji) problems.push(`lucky_items ${i + 1}번째 : name · emoji 를 채워 주세요.`);
      if (item.url && !/^https:\/\//.test(item.url)) problems.push(`lucky_items ${i + 1}번째 : url 은 https:// 로 시작해야 합니다. (비워 두면 링크 없이 표시)`);
    });
  }
  if (site.site_name && site.site_name.length > 20) problems.push(`site.json 의 "site_name" 은 20자 이하로 적어 주세요.`);
}
if (persona && persona.length > 4000) problems.push("site/persona.md 가 너무 깁니다. (4천 자 이하)");

if (problems.length) {
  console.error("\n✘ site 폴더 파일에 고칠 곳이 있습니다.");
  for (const p of problems) console.error("  · " + p);
  console.error("");
  process.exit(1);
}

function writeIfChanged(file, content) {
  const before = fs.existsSync(file) ? fs.readFileSync(file, "utf8") : "";
  if (before !== content) fs.writeFileSync(file, content);
}

// ① 백엔드용 파이썬 파일
writeIfChanged(path.join(ROOT, "src", "site_data.py"), [
  "# 자동 생성 파일입니다. 직접 고치지 말고 site 폴더의 파일을 고치세요. (scripts/build-site.js)",
  "import json",
  `SITE = json.loads(${JSON.stringify(JSON.stringify(site))})`,
  `PERSONA = ${JSON.stringify(persona)}`,
  "",
].join("\n"));

// ② index.html 의 제목 · 카톡 미리보기 (카톡은 자바스크립트를 실행하지 않아서 파일에 직접 적어야 함)
const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;");
const indexFile = path.join(ROOT, "public", "index.html");
const html = fs.readFileSync(indexFile, "utf8");
const meta = [
  "<!-- SITE-META:START (자동 생성 : site/site.json 을 고치세요) -->",
  `  <title>${esc(site.emoji)} ${esc(site.site_name)}</title>`,
  `  <meta name="description" content="${esc(site.tagline)}" />`,
  `  <meta name="theme-color" content="${esc(site.theme.background)}" />`,
  `  <meta property="og:title" content="${esc(site.emoji)} ${esc(site.site_name)}" />`,
  `  <meta property="og:description" content="${esc(site.tagline)}" />`,
  `  <meta property="og:type" content="website" />`,
  "  <!-- SITE-META:END -->",
].join("\n");
const updated = html.replace(/<!-- SITE-META:START[\s\S]*?SITE-META:END -->/, meta);
if (updated === html && !html.includes(meta)) {
  console.error("✘ public/index.html 에서 SITE-META 표시를 찾지 못했습니다. (지우지 마세요)");
  process.exit(1);
}
writeIfChanged(indexFile, updated);

console.log(`✔ site 폴더 확인 완료 : ${site.emoji} ${site.site_name} · 메뉴 ${site.menus.join(", ")} · 행운 아이템 ${site.lucky_items.length}개`);
