// ───────────────────────────────────────────────
// AI 운세 화면 동작
//   입력 → 서버(/api/fortune) → 결과 카드 · 행운 아이템 · 공유
//   닉네임 · 생년월일은 다음 방문 때 편하도록 이 브라우저에만 기억합니다. (서버에는 저장하지 않음)
// ───────────────────────────────────────────────

const $ = (id) => document.getElementById(id);
const MENU = {
  today: { tab: "🌞 오늘의 운세", button: "오늘의 운세 보기", loading: "별의 움직임을 읽는 중…" },
  tarot: { tab: "🃏 타로", button: "카드 한 장 뽑기", loading: "카드를 섞는 중…" },
  match: { tab: "💞 궁합", button: "궁합 보기", loading: "두 사람의 별을 잇는 중…" },
};
let config = null;
let mode = "today";
let last = null; // 마지막 결과

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}
const store = {
  get(key, fallback) { try { return JSON.parse(localStorage.getItem(key)) ?? fallback; } catch { return fallback; } },
  set(key, value) { try { localStorage.setItem(key, JSON.stringify(value)); } catch { /* 저장 못 해도 동작 */ } },
};

// ══════════ 시작 ══════════
async function init() {
  try {
    const res = await fetch("/api/config");
    config = await res.json();
    if (!res.ok) throw new Error(config.error || "설정을 불러오지 못했습니다.");
  } catch (err) {
    showNotice(err.message, true);
    return;
  }
  const root = document.documentElement.style;
  root.setProperty("--primary", config.theme.primary);
  root.setProperty("--accent", config.theme.accent);
  root.setProperty("--bg", config.theme.background);

  $("hero-emoji").textContent = config.emoji;
  $("site-name").textContent = config.site_name;
  $("tagline").textContent = config.tagline;
  const d = new Date(config.today + "T00:00:00");
  $("today-label").textContent = `${d.getMonth() + 1}월 ${d.getDate()}일 ${"일월화수목금토"[d.getDay()]}요일의 운세`;
  if (config.demo) showNotice("기본 운세 모드 : OpenAI 키가 없어 AI 대신 코드가 만든 운세를 보여 줍니다. (.dev.vars 확인)");

  $("tabs").innerHTML = config.menus.map((m) => `<button type="button" data-mode="${m}">${MENU[m].tab}</button>`).join("");
  $("birth").max = $("birth2").max = config.today;

  const saved = store.get("me", {});
  $("nickname").value = saved.nickname || "";
  $("birth").value = saved.birth || "";

  renderShop(null);
  setMode(new URLSearchParams(location.search).get("m") || config.menus[0]);
}

function setMode(next) {
  mode = config.menus.includes(next) ? next : config.menus[0];
  document.querySelectorAll("#tabs button").forEach((b) => b.classList.toggle("on", b.dataset.mode === mode));
  document.querySelectorAll("[data-only]").forEach((el) => (el.hidden = el.dataset.only !== mode));
  $("go").textContent = MENU[mode].button;
  $("result").hidden = true;
}
$("tabs").addEventListener("click", (e) => {
  if (e.target.dataset.mode) setMode(e.target.dataset.mode);
});

// ══════════ 운세 보기 ══════════
$("form").addEventListener("submit", async (e) => {
  e.preventDefault();
  hideNotice();
  const body = {
    mode,
    nickname: $("nickname").value.trim(),
    birth: $("birth").value,
    question: $("question").value.trim(),
    nickname2: $("nickname2").value.trim(),
    birth2: $("birth2").value,
  };
  if (!body.nickname) return showNotice("닉네임을 적어 주세요.", true);
  if (!body.birth) return showNotice("생년월일을 골라 주세요.", true);
  if (mode === "tarot" && body.question.length < 2) return showNotice("타로에게 물어볼 고민을 적어 주세요.", true);
  if (mode === "match" && (!body.nickname2 || !body.birth2)) return showNotice("상대의 닉네임과 생년월일을 적어 주세요.", true);
  store.set("me", { nickname: body.nickname, birth: body.birth });

  $("go").disabled = true;
  $("loading-text").textContent = MENU[mode].loading;
  $("loading").hidden = false;
  const started = Date.now();
  try {
    const res = await fetch("/api/fortune", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.error || "운세를 불러오지 못했어요.");
    await new Promise((r) => setTimeout(r, Math.max(0, 900 - (Date.now() - started)))); // 두근두근 연출
    last = data;
    renderResult(data);
  } catch (err) {
    showNotice(err.message, true);
  } finally {
    $("loading").hidden = true;
    $("go").disabled = false;
  }
});

// ══════════ 결과 그리기 ══════════
function renderResult(r) {
  const f = r.facts, t = r.text;
  const who = `
    <div class="who">
      <span class="chip">${esc(r.nickname)}</span>
      <span class="chip">${f.animal.emoji} ${esc(f.animal.name)}띠</span>
      <span class="chip">${f.sign.emoji} ${esc(f.sign.name)}</span>
    </div>`;
  let body = "";

  if (r.mode === "today") {
    const s = f.scores;
    body = `
      ${who}
      <h2 class="headline">${esc(t.headline)}</h2>
      <div class="score-big" style="--p:${s["총운"]}"><b>${s["총운"]}<small>총운</small></b></div>
      <p class="summary">${esc(t.summary)}</p>
      <div class="rows">${t.details.filter((d) => d.category !== "총운").map((d) => `
        <div class="row">
          <div class="row-top"><span>${esc(d.category)}</span><span>${s[d.category]}점</span></div>
          <div class="bar"><i data-w="${s[d.category]}"></i></div>
          <p>${esc(d.text)}</p>
        </div>`).join("")}</div>
      <div class="lucky">
        <div>행운의 색<b><span class="swatch" style="background:${esc(f.lucky.color_hex)}"></span>${esc(f.lucky.color)}</b></div>
        <div>행운의 숫자<b>${f.lucky.number}</b></div>
        <div>행운의 방향<b>${esc(f.lucky.direction)}</b></div>
      </div>
      <p class="advice">🐾 ${esc(t.advice)}</p>`;
  } else if (r.mode === "tarot") {
    const c = f.card;
    body = `
      ${who}
      <div class="tarot-card"><div class="tarot-inner">
        <div class="tarot-face ${c.upright ? "" : "reversed"}"><div><div class="emoji">${c.emoji}</div><b>${esc(c.name)}</b><br><small>${esc(c.position)}</small></div></div>
        <div class="tarot-back">✦</div>
      </div></div>
      <h2 class="headline">${esc(t.headline)}</h2>
      <div class="block"><h3>🃏 카드의 메시지 · ${esc(c.keywords)}</h3><p>${esc(t.card_message)}</p></div>
      <div class="block"><h3>💬 고민에 대한 답</h3><p>${esc(t.answer)}</p></div>
      <p class="advice">✨ ${esc(t.advice)}</p>`;
  } else {
    const m = f.match;
    body = `
      <div class="who">
        <span class="chip">${esc(r.nickname)} ${m.a.animal.emoji} ${m.a.sign.emoji}</span>
        <span class="chip">💞</span>
        <span class="chip">${esc(r.nickname2)} ${m.b.animal.emoji} ${m.b.sign.emoji}</span>
      </div>
      <h2 class="headline">${esc(t.headline)}</h2>
      <div class="score-big" style="--p:${m.score}"><b>${m.score}<small>궁합</small></b></div>
      <p class="summary">${esc(t.summary)}</p>
      <div class="who">${m.notes.map((n) => `<span class="chip">${esc(n)}</span>`).join("")}</div>
      <div class="block"><h3>👍 잘 맞는 점</h3><p>${esc(t.good)}</p></div>
      <div class="block"><h3>⚠️ 조심할 점</h3><p>${esc(t.careful)}</p></div>
      <p class="advice">💡 ${esc(t.tip)}</p>`;
  }

  $("result").innerHTML = `
    <article class="result-card">
      ${body}
      <div class="meta">${r.ai ? `${esc(config.fortune_teller)} · ${esc(r.model)}${r.cached ? " · 저장된 운세" : ` · ${r.seconds}초 · ${r.tokens.toLocaleString()} 토큰`}` : "기본 운세"}</div>
    </article>
    <div class="result-actions">
      <button type="button" class="ghost" id="save-img">🖼️ 이미지로 저장</button>
      <button type="button" class="ghost" id="share">📤 친구에게 공유</button>
    </div>`;
  $("result").hidden = false;
  requestAnimationFrame(() => document.querySelectorAll(".bar i").forEach((i) => (i.style.width = i.dataset.w + "%")));
  $("save-img").addEventListener("click", saveImage);
  $("share").addEventListener("click", share);
  renderShop(r.lucky_item);
  $("result").scrollIntoView({ behavior: "smooth", block: "start" });
}

// ══════════ 오늘의 행운 아이템 (제휴 링크를 넣을 수 있음) ══════════
function renderShop(todayItem) {
  const items = config.lucky_items || [];
  if (!items.length) return;
  $("shop-items").innerHTML = items.map((it) => {
    const isToday = todayItem && todayItem.name === it.name;
    const inner = `
      <span class="ico">${esc(it.emoji)}</span>
      <span>${isToday ? `<span class="badge">오늘 나의 행운 아이템</span>` : ""}<b>${esc(it.name)}</b><small>${esc(it.desc || "")}</small></span>
      ${it.url ? `<span class="buy">보러 가기</span>` : ""}`;
    return it.url
      ? `<a class="item ${isToday ? "today" : ""}" href="${esc(it.url)}" target="_blank" rel="sponsored noopener">${inner}</a>`
      : `<div class="item ${isToday ? "today" : ""}">${inner}</div>`;
  }).join("");
  $("affiliate-notice").textContent = items.some((it) => it.url) ? config.affiliate_notice || "" : "";
  $("lucky-shop").hidden = false;
}

// ══════════ 공유 ══════════
async function share() {
  const url = location.origin + "/" + (mode !== "today" ? `?m=${mode}` : "");
  const data = { title: `${config.emoji} ${config.site_name}`, text: config.share_text, url };
  if (navigator.share) {
    try { await navigator.share(data); return; } catch { /* 취소하면 아래로 */ }
  }
  copy(`${config.share_text}\n${url}`, "공유 문구를 복사했어요. 카톡에 붙여 넣으세요");
}
async function copy(text, message) {
  try {
    await navigator.clipboard.writeText(text);
    toast(message);
  } catch {
    toast("복사하지 못했어요. 주소창에서 직접 복사해 주세요");
  }
}
$("copy-btn").addEventListener("click", () => copy(location.origin + "/", "링크를 복사했어요"));
$("qr-btn").addEventListener("click", () => {
  const url = location.origin + "/";
  $("qr-url").textContent = url + (["localhost", "127.0.0.1"].includes(location.hostname) ? "\n(내 컴퓨터 주소라 휴대폰에서는 안 열려요. 배포 후 QR을 띄우세요)" : "");
  if (window.qrcode) {
    const qr = qrcode(0, "M");
    qr.addData(url);
    qr.make();
    $("qr").innerHTML = qr.createSvgTag({ cellSize: 6, margin: 1, scalable: true });
  }
  $("qr-modal").hidden = false;
});
$("qr-close").addEventListener("click", () => ($("qr-modal").hidden = true));
$("qr-modal").addEventListener("click", (e) => { if (e.target.id === "qr-modal") $("qr-modal").hidden = true; });

// ══════════ 결과 이미지 저장 (인스타 스토리 · 카톡 공유용) ══════════
async function saveImage() {
  if (!last) return;
  await document.fonts.ready;
  const W = 1080, H = 1350, c = document.createElement("canvas");
  c.width = W; c.height = H;
  const g = c.getContext("2d");
  const grad = g.createLinearGradient(0, 0, W, H);
  grad.addColorStop(0, config.theme.primary);
  grad.addColorStop(1, config.theme.background);
  g.fillStyle = grad; g.fillRect(0, 0, W, H);
  g.fillStyle = "rgba(255,255,255,.08)"; roundRect(g, 60, 60, W - 120, H - 120, 48); g.fill();

  const font = (size, weight = 700) => `${weight} ${size}px "Noto Sans KR", sans-serif`;
  g.textAlign = "center"; g.fillStyle = "#fff";
  g.font = font(44, 900); g.fillText(`${config.emoji} ${config.site_name}`, W / 2, 170);
  g.font = font(34, 500); g.fillStyle = "rgba(255,255,255,.8)";
  const f = last.facts, t = last.text;
  const who = last.mode === "match" ? `${last.nickname} 💞 ${last.nickname2}` : `${last.nickname} · ${f.animal.name}띠 · ${f.sign.name}`;
  g.fillText(who, W / 2, 235);
  g.fillStyle = config.theme.accent; g.font = font(58, 900);
  let y = wrap(g, t.headline, W / 2, 340, W - 220, 72);

  if (last.mode === "today") {
    g.font = font(150, 900); g.fillStyle = "#fff"; g.fillText(f.scores["총운"], W / 2, y + 170); g.font = font(32, 500); g.fillText("오늘의 총운", W / 2, y + 220);
    y += 290;
    for (const cat of ["금전운", "연애운", "건강운", "직장운"]) {
      g.textAlign = "left"; g.font = font(34); g.fillStyle = "#fff"; g.fillText(cat, 160, y);
      g.fillStyle = "rgba(255,255,255,.15)"; roundRect(g, 340, y - 24, 480, 22, 11); g.fill();
      g.fillStyle = config.theme.accent; roundRect(g, 340, y - 24, 480 * f.scores[cat] / 100, 22, 11); g.fill();
      g.textAlign = "right"; g.fillStyle = "#fff"; g.fillText(f.scores[cat], 920, y);
      y += 78;
    }
    g.textAlign = "center"; g.font = font(34, 500); g.fillStyle = "rgba(255,255,255,.85)";
    g.fillText(`행운의 색 ${f.lucky.color} · 숫자 ${f.lucky.number} · ${f.lucky.direction}`, W / 2, y + 30);
    g.font = font(36, 700); g.fillStyle = config.theme.accent; wrap(g, t.advice, W / 2, y + 120, W - 240, 52);
  } else if (last.mode === "tarot") {
    g.font = font(200, 400); g.fillText(f.card.emoji, W / 2, y + 230);
    g.font = font(52, 900); g.fillStyle = "#fff"; g.fillText(`${f.card.name} · ${f.card.position}`, W / 2, y + 330);
    g.font = font(36, 500); g.fillStyle = "rgba(255,255,255,.85)"; wrap(g, t.advice, W / 2, y + 420, W - 240, 52);
  } else {
    g.font = font(190, 900); g.fillStyle = "#fff"; g.fillText(f.match.score, W / 2, y + 210); g.font = font(36, 500); g.fillText("궁합 점수", W / 2, y + 265);
    g.font = font(36, 500); g.fillStyle = "rgba(255,255,255,.85)"; wrap(g, t.summary, W / 2, y + 360, W - 240, 52);
  }
  g.textAlign = "center"; g.font = font(30, 500); g.fillStyle = "rgba(255,255,255,.7)";
  g.fillText(location.host, W / 2, H - 110);

  const a = document.createElement("a");
  a.download = `${config.site_name}-${last.mode}.png`;
  a.href = c.toDataURL("image/png");
  a.click();
  toast("이미지를 저장했어요. 인스타 스토리에 올려 보세요");
}
function roundRect(g, x, y, w, h, r) {
  g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r);
  g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath();
}
function wrap(g, text, x, y, maxWidth, lineHeight) {
  let line = "";
  for (const ch of String(text)) {
    if (g.measureText(line + ch).width > maxWidth) { g.fillText(line, x, y); line = ch; y += lineHeight; }
    else line += ch;
  }
  g.fillText(line, x, y);
  return y;
}

function showNotice(message, isError = false) {
  $("notice").textContent = message;
  $("notice").className = "notice" + (isError ? " error" : "");
  $("notice").hidden = false;
  $("notice").scrollIntoView({ behavior: "smooth", block: "center" });
}
function hideNotice() { $("notice").hidden = true; }
function toast(message) {
  $("toast").textContent = message;
  $("toast").hidden = false;
  clearTimeout(toast.t);
  toast.t = setTimeout(() => ($("toast").hidden = true), 2200);
}

init();
