// 랜딩제작기 화면 동작
const C = window.CATALOG;
let LIC = {};  // 수강생 인증 상태 (아래 checkLicense)
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (t) => String(t ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

const state = { category: null, theme: "pop", font: "bold", job: null, page: null, files: {} };
const SECTION_NAMES = { hero: "첫 화면", worry: "걱정 · 문제", answer: "해답", features: "번호 카드", compare: "비교",
  proof: "실적 · 후기", audience: "이런 분께", offer: "혜택 · 선물", cta: "마무리 버튼" };
const STAGE = { hero: "기", worry: "승", answer: "전", features: "전", compare: "전", proof: "전", audience: "결", offer: "결", cta: "결" };

/* ---------- 메인 화면 ---------- */
function buildHome() {
  const cats = $("#cats");
  Object.entries(C.categories).forEach(([key, c], i) => {
    const b = document.createElement("button");
    b.className = "cat" + (i === 1 ? " hot" : "");
    b.style.setProperty("--g", c.glow);
    b.innerHTML = `<span>${c.icon} ${esc(c.name)} →</span><small>${esc(c.desc)}</small>`;
    b.onclick = () => openMaker(key);
    cats.appendChild(b);
  });
  // 떠 있는 카드: static/samples 사진 중 무작위로 골라 배치 (파일 이름: 종류__번호.jpg)
  const spots = [
    { l: "3%", t: "10%", r: -8 }, { l: "2%", t: "60%", r: 6 }, { l: "-7%", t: "35%", r: -3, blur: 1 },
    { l: "82%", t: "9%", r: 7 }, { l: "83%", t: "58%", r: -6 }, { l: "93%", t: "33%", r: 4, blur: 1 },
  ];
  // 무작위로 섞되, 서로 다른 종류가 먼저 나오게 (같은 종류가 한 화면에 겹치지 않도록)
  const shuffled = [...window.SAMPLES].sort(() => Math.random() - 0.5);
  const seen = new Set();
  const first = shuffled.filter((n) => { const k = n.split("__")[0]; return seen.has(k) ? false : seen.add(k); });
  const pool = [...first, ...shuffled.filter((n) => !first.includes(n))];
  const floats = $("#floats");
  spots.forEach((sp, i) => {
    const name = pool[i % Math.max(pool.length, 1)];
    if (!name) return;
    const key = name.split("__")[0];
    // 글자가 들어간 완성 카드(-card)는 이름표를 따로 달지 않아요
    const label = name.includes("-card") ? "" : (C.categories[key] || {}).name || "";
    const d = document.createElement("div");
    d.className = "float" + (sp.blur ? " blur" : "");
    d.style.cssText = `left:${sp.l};top:${sp.t};transform:rotate(${sp.r}deg)`;
    d.innerHTML = `<img src="/static/samples/${name}" alt="">${label ? `<span>${esc(label)}</span>` : ""}`;
    floats.appendChild(d);
  });
}

/* ---------- 만들기 화면 ---------- */
function clearForm() {
  $$("#maker input, #maker textarea").forEach((el) => (el.type === "file" ? (el.value = "") : (el.value = "")));
  $("#result").innerHTML = "";
}

function openMaker(key) {
  if (!LIC.ok) { $("#lock").hidden = false; return; }  // 인증 전에는 만들기 화면을 열지 않아요
  state.category = key;
  state.job = null; state.page = null; state.files = {}; state.pendingSlug = "";
  clearForm();
  const c = C.categories[key];
  $("#cat-title").textContent = `${c.icon} ${c.name} 랜딩 만들기`;
  $("#lb-subject").textContent = c.labels.subject;
  $("#lb-features").textContent = c.labels.features;
  $("#lb-offer").textContent = c.labels.offer;
  $("#f-subject").placeholder = c.examples.subject;
  $("#f-tagline").placeholder = c.examples.tagline;
  $("#home").hidden = true; $("#maker").hidden = false;
  buildThemes(); buildSlots(); buildLinks();
  go(1);
}

function showHome(push = true) {
  refreshJobs();
  $("#maker").hidden = true; $("#home").hidden = false; window.scrollTo(0, 0);
  if (push) history.pushState({ view: "home" }, "");
}

function go(n, push = true) {
  if (n >= 3 && !state.page) n = 2;
  $("#home").hidden = true; $("#maker").hidden = false;
  if (push) history.pushState({ view: "maker", step: n }, "");
  $$("[data-panel]").forEach((p) => (p.hidden = p.dataset.panel !== String(n)));
  $$("#steps span").forEach((s) => {
    const k = Number(s.dataset.step);
    s.className = k === n ? "on" : k < n ? "done" : "";
  });
  if (n === 3) { buildEditor(); refreshPreview(); }
  if (n === 4) showLinkSum();
  window.scrollTo(0, 0);
}

function buildThemes() {
  const box = $("#themes"); box.innerHTML = "";
  Object.entries(C.themes).forEach(([key, t]) => {
    const b = document.createElement("button");
    b.className = "theme" + (state.theme === key ? " on" : "");
    const css = t.css;
    b.innerHTML = `<div class="sw"><div style="background:linear-gradient(160deg,${css.bg1},${css.bg2});display:grid;place-items:center;color:${css.ink};font-weight:900;font-size:22px">가나다<br><span style="color:${css.accent}">강조</span></div>
      <div style="background:${css.accent}"></div><div style="background:${css.dark}"></div></div>
      <div class="tx"><b>${esc(t.name)}</b><small>${esc(t.desc)}</small></div>`;
    b.onclick = () => { state.theme = key; buildThemes(); };
    box.appendChild(b);
  });
  const fonts = $("#fonts"); fonts.innerHTML = "";
  Object.entries(C.fonts).forEach(([key, f]) => {
    const b = document.createElement("button");
    b.className = "chip" + (state.font === key ? " on" : "");
    b.textContent = f.name;
    b.onclick = () => { state.font = key; buildThemes(); };
    fonts.appendChild(b);
  });
  const sel = $("#pv-theme"); sel.innerHTML = "";
  Object.entries(C.themes).forEach(([k, t]) => sel.add(new Option(t.name, k, false, k === state.theme)));
}

let pickedSlot = null;
function buildSlots() {
  const box = $("#slots"); box.innerHTML = "";
  Object.entries(C.imageSlots).forEach(([slot, label]) => {
    const el = document.createElement("div");
    el.className = "slot"; el.dataset.slot = slot; el.tabIndex = 0;
    el.innerHTML = `<b>＋</b>${esc(label)}<small class="how">누르고 Ctrl+V · 끌어다 놓기</small>
      <button type="button" class="pick">📁 파일</button><input type="file" accept="image/png,image/jpeg,image/webp">`;
    const input = $("input", el);
    $(".pick", el).onclick = (e) => { e.stopPropagation(); input.click(); };
    input.onchange = () => input.files[0] && setSlotFile(slot, input.files[0]);
    el.onclick = () => pickSlot(slot);
    el.ondragover = (e) => { e.preventDefault(); el.classList.add("drop"); };
    el.ondragleave = () => el.classList.remove("drop");
    el.ondrop = (e) => {
      e.preventDefault(); el.classList.remove("drop");
      const f = [...e.dataTransfer.files].find((x) => x.type.startsWith("image/"));
      if (f) setSlotFile(slot, f);
    };
    box.appendChild(el);
  });
  pickSlot("main");
}

function pickSlot(slot) {
  pickedSlot = slot;
  $$(".slot").forEach((el) => el.classList.toggle("picked", el.dataset.slot === slot));
}

function setSlotFile(slot, f) {
  const el = $(`.slot[data-slot="${slot}"]`);
  if (!el) return;
  state.files[slot] = f;
  el.querySelectorAll("img,.x").forEach((n) => n.remove());
  const img = document.createElement("img"); img.src = URL.createObjectURL(f); el.appendChild(img);
  const x = document.createElement("button"); x.className = "x"; x.textContent = "×"; x.type = "button";
  x.onclick = (e) => { e.stopPropagation(); delete state.files[slot]; img.remove(); x.remove(); $("input", el).value = ""; };
  el.appendChild(x);
  // 다음 빈 칸을 자동으로 골라 두어 연달아 붙여넣기 쉽게
  const next = Object.keys(C.imageSlots).find((k) => !state.files[k]);
  if (next) pickSlot(next);
}

// 화면 어디서든 Ctrl+V 로 사진 붙여넣기 (② 자료 넣기 화면에서)
document.addEventListener("paste", (e) => {
  if ($('[data-panel="2"]').hidden) return;
  const item = [...(e.clipboardData?.items || [])].find((i) => i.type.startsWith("image/"));
  if (!item) return;
  e.preventDefault();
  const blob = item.getAsFile();
  const ext = blob.type.split("/")[1] || "png";
  setSlotFile(pickedSlot || "main", new File([blob], `붙여넣기.${ext}`, { type: blob.type }));
});

function buildLinks() {
  const box = $("#links"); box.innerHTML = "";
  Object.entries(C.linkSlots).forEach(([key, label]) => {
    box.insertAdjacentHTML("beforeend", `<label>${esc(label)}<input data-link="${key}" placeholder="https://"></label>`);
  });
}

function collectInfo() {
  const v = (id) => $("#f-" + id).value.trim();
  return { subject: v("subject"), tagline: v("tagline"), date: v("date"), detail: v("detail"), target: v("target"),
    features: v("features"), offer: v("offer"), proof: v("proof"), tone: v("tone") };
}
function collectLinks() {
  const out = {};
  $$("[data-link]").forEach((i) => { if (i.value.trim()) out[i.dataset.link] = i.value.trim(); });
  return out;
}

async function write(mode) {
  const info = collectInfo();
  if (!info.subject) { alertBox("이름(제목) 칸을 먼저 적어 주세요."); $("#f-subject").focus(); return; }
  const fd = new FormData();
  fd.append("category", state.category); fd.append("mode", mode); fd.append("info", JSON.stringify(info));
  if (state.job) fd.append("job", state.job);
  Object.entries(state.files).forEach(([slot, f]) => fd.append("img_" + slot, f));
  [...$("#f-docs").files].forEach((f) => fd.append("docs", f));
  loading(mode === "ai" ? "AI가 자료를 읽고 기·승·전·결 문구를 쓰고 있어요… (1~2분)" : "예시 문구를 채우는 중…");
  try {
    const r = await fetch("/api/write", { method: "POST", body: fd });
    const j = await r.json();
    if (!j.ok) throw new Error(j.error);
    state.job = j.job; state.page = j.page; state.files = {};
    showCost(mode === "ai" ? j.cost : null);
    $("#sample-note").hidden = mode === "ai";
    if (!$("#f-name").value) $("#f-name").value = info.subject.replace(/\s+/g, "_").slice(0, 30);
    go(3);
  } catch (e) { alertBox(e.message); } finally { loading(false); }
}

/* ---------- 고치기 ---------- */
function linesOf(arr) { return (arr || []).join("\n"); }
function buildEditor() {
  const box = $("#editor"); box.innerHTML = "";
  const slotOpts = ["none", ...Object.keys(C.imageSlots)];
  state.page.sections.forEach((s, i) => {
    const d = document.createElement("div");
    d.className = "sec";
    const field = (key, label, rows) => rows
      ? `<label>${label}<textarea rows="${rows}" data-k="${key}">${esc(s[key])}</textarea></label>`
      : `<label>${label}<input data-k="${key}" value="${esc(s[key])}"></label>`;
    let html = `<div class="sec-h"><span class="tag">${STAGE[s.type]}</span>${i + 1}. ${SECTION_NAMES[s.type]}<span class="sp"></span>
      <button data-act="up">▲</button><button data-act="down">▼</button><button data-act="del">빼기</button></div>`;
    html += field("kicker", "작은 제목") + field("title", "큰 제목 <small>[강조] · 줄바꿈 가능</small>", 2);
    if (["hero", "answer", "proof", "offer", "cta"].includes(s.type)) html += field("sub", "설명", 2);
    if (["worry", "audience", "offer", "proof"].includes(s.type))
      html += `<label>${s.type === "worry" ? "말풍선" : s.type === "proof" ? "후기 한 줄" : "목록"} <small>(한 줄에 하나)</small><textarea rows="3" data-list="items">${esc(linesOf(s.items))}</textarea></label>`;
    if (["answer", "features"].includes(s.type))
      html += `<label>카드 <small>(아이콘 | 제목 | 설명, 한 줄에 하나)</small><textarea rows="4" data-cards>${esc((s.cards || []).map((c) => [c.icon, c.title, c.desc].join(" | ")).join("\n"))}</textarea></label>`;
    if (s.type === "proof")
      html += `<label>큰 숫자 <small>(숫자 | 설명)</small><textarea rows="2" data-stats>${esc((s.stats || []).map((x) => x.value + " | " + x.label).join("\n"))}</textarea></label>`;
    if (s.type === "compare")
      html += field("before_title", "왼쪽 제목") + `<label>왼쪽 목록<textarea rows="3" data-list="before">${esc(linesOf(s.before))}</textarea></label>` +
        field("after_title", "오른쪽 제목") + `<label>오른쪽 목록<textarea rows="3" data-list="after">${esc(linesOf(s.after))}</textarea></label>`;
    if (s.type === "cta") html += field("button", "버튼 글자");
    html += `<label>사진<select data-k="image">${slotOpts.map((o) => `<option value="${o}" ${s.image === o ? "selected" : ""}>${o === "none" ? "사진 없음" : esc(C.imageSlots[o])}</option>`).join("")}</select></label>`;
    d.innerHTML = html;
    d.addEventListener("input", () => { readSection(d, s); schedulePreview(); });
    d.querySelector('[data-act="up"]').onclick = () => move(i, -1);
    d.querySelector('[data-act="down"]').onclick = () => move(i, 1);
    d.querySelector('[data-act="del"]').onclick = () => { state.page.sections.splice(i, 1); buildEditor(); refreshPreview(); };
    box.appendChild(d);
  });
  box.insertAdjacentHTML("beforeend", `<div class="sec"><label>썸네일 큰 문구<input id="th-title" value="${esc(state.page.thumb_title)}"></label>
    <label>썸네일 한 줄<input id="th-sub" value="${esc(state.page.thumb_sub)}"></label></div>`);
  $("#th-title").oninput = (e) => { state.page.thumb_title = e.target.value; schedulePreview(); };
  $("#th-sub").oninput = (e) => { state.page.thumb_sub = e.target.value; schedulePreview(); };
}
function readSection(d, s) {
  $$("[data-k]", d).forEach((el) => (s[el.dataset.k] = el.value));
  $$("[data-list]", d).forEach((el) => (s[el.dataset.list] = el.value.split("\n").map((x) => x.trim()).filter(Boolean)));
  const cards = $("[data-cards]", d);
  if (cards) s.cards = cards.value.split("\n").filter((x) => x.trim()).map((l) => {
    const [icon = "", title = "", desc = ""] = l.split("|").map((x) => x.trim());
    return { icon, title, desc };
  });
  const stats = $("[data-stats]", d);
  if (stats) s.stats = stats.value.split("\n").filter((x) => x.trim()).map((l) => {
    const [value = "", label = ""] = l.split("|").map((x) => x.trim());
    return { value, label };
  });
}
function move(i, dir) {
  const a = state.page.sections, j = i + dir;
  if (j < 0 || j >= a.length) return;
  [a[i], a[j]] = [a[j], a[i]];
  buildEditor(); refreshPreview();
}

let timer;
function schedulePreview() { clearTimeout(timer); timer = setTimeout(refreshPreview, 500); }
async function refreshPreview() {
  saveJob();
  const r = await fetch("/api/preview", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ job: state.job, page: state.page, category: state.category, theme: state.theme, font: state.font, info: collectInfo() }) });
  const frame = $("#pv");
  frame.srcdoc = await r.text();
  frame.onload = () => {
    const h = frame.contentDocument.documentElement.scrollHeight;
    frame.style.height = h + "px";
    frame.parentElement.scrollTop = 0;
  };
}

/* ---------- 받기 ---------- */
async function doExport() {
  loading("랜딩 이미지 · 썸네일 · 웹페이지를 만드는 중이에요… (1분 안팎)");
  try {
    const r = await fetch("/api/export", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ job: state.job, page: state.page, category: state.category, theme: state.theme, font: state.font,
        info: collectInfo(), links: collectLinks(), name: $("#f-name").value }) });
    const j = await r.json();
    if (!j.ok) throw new Error(j.error);
    const base = `/jobs/${state.job}/`;
    $("#result").innerHTML = `<div class="big-links">
        <a class="primary" href="${base}${encodeURIComponent(j.zip)}?dl=1">⬇ 전체 한 번에 받기 (zip)</a>
        <a class="ghost" href="${base}${encodeURIComponent(j.files[0])}" target="_blank">🌐 웹페이지 열어 보기</a>
        <button class="ghost" id="btn-folder">📂 완성 파일 폴더 열기</button></div>
      <p class="hint">완성 파일 위치: ${esc(j.folder)}</p>
      <div class="files">${j.files.filter((f) => f.endsWith(".png")).map((f) =>
        `<a href="${base}${encodeURIComponent(f)}?dl=1"><img src="${base}${encodeURIComponent(f)}" alt=""><span>${esc(f)}</span></a>`).join("")}</div>`;
    $("#result").insertAdjacentHTML("afterbegin", `<div class="publish">
        <h3>🌐 바로 쓸 수 있는 웹 링크 만들기 <small>(무료 · 카톡 · 문자 · 인스타에 붙여넣기)</small></h3>
        <div class="row"><label>주소 이름 <small>(선택 · 영문 · 숫자 · - 만)</small><input id="f-slug" placeholder="예) bread-shop-dec"></label>
          <button class="primary" id="btn-publish">🌐 웹 링크 만들기</button></div>
        <div id="pub-out"></div>
        <p class="hint">고친 뒤 다시 [🖼️ 만들기 시작] → [🌐 웹 링크 만들기]를 누르면 <b>같은 주소</b>가 새 내용으로 바뀌어요.</p></div>`);
    $("#btn-publish").onclick = doPublish;
    if (state.pendingSlug) $("#f-slug").value = state.pendingSlug;
    saveJob();
    $("#btn-folder").onclick = () => fetch("/api/open-folder", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ job: state.job }) });
  } catch (e) { $("#result").innerHTML = `<p class="err">${esc(e.message)}</p>`; } finally { loading(false); }
}

// Netlify 새 계정은 새 사이트가 '나만 보기(Private)'로 만들어져서, 다른 사람 · 휴대폰에서는 로그인하라고 나와요.
// 공개 설정은 Netlify 가 프로그램에서 바꾸지 못하게 해 두어서, 처음 한 번 직접 바꾸는 방법을 보여 줘요.
function publicNote(url) {
  const name = String(url).replace(/^https?:\/\//, "").split(".")[0];
  return `<div class="pub-note">📱 <b>휴대폰 · 다른 사람이 열 때 'Netlify 로그인'이 나오면</b> 아직 '나만 보기(Private)' 상태예요. 처음 한 번만 공개로 바꿔 주세요.
    <ol><li><a href="https://app.netlify.com/projects/${esc(name)}/configuration/general#project-visibility" target="_blank" rel="noopener">이 사이트 공개 설정 열기</a> → <b>Edit visibility</b> → <b>Public</b> → <b>Save</b></li>
    <li>앞으로 만드는 사이트도 저절로 공개되게: Netlify 왼쪽 위 팀 이름 → <b>Team settings</b> → <b>General</b> → <b>Visitor access</b> → <b>Default project visibility</b> → <b>Public for new projects</b> → <b>Save</b></li></ol></div>`;
}
async function doPublish() {
  loading("웹 링크를 만드는 중이에요… (30초 안팎)");
  try {
    const r = await fetch("/api/publish", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ job: state.job, slug: $("#f-slug").value, links: collectLinks() }) });
    const j = await r.json();
    if (j.need_token) { pubAfterSave = true; $("#m-netlify").hidden = false; return; }
    if (!j.ok) throw new Error(j.error);
    $("#pub-out").innerHTML = `<div class="pub-url"><a href="${esc(j.url)}" target="_blank" rel="noopener">${esc(j.url)}</a>
      <button class="ghost" id="btn-copy-url">📋 링크 복사</button></div>${publicNote(j.url)}`;
    saveJob();
    $("#btn-copy-url").onclick = (e) => { navigator.clipboard.writeText(j.url); e.target.textContent = "✅ 복사했어요"; };
  } catch (e) { $("#pub-out").innerHTML = `<p class="err">${esc(e.message)}</p>`; } finally { loading(false); }
}
let pubAfterSave = false;
$("#btn-netlify").onclick = async () => {
  const r = await fetch("/api/netlify", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ token: $("#f-netlify").value }) });
  const j = await r.json();
  if (!j.ok) return alertBox(j.error);
  $("#f-netlify").value = ""; $("#m-netlify").hidden = true;
  refreshKey();
  if (pubAfterSave) { pubAfterSave = false; doPublish(); }
};

/* ---------- 받기 화면: 들어간 링크 한눈에 ---------- */
function showLinkSum() {
  const links = collectLinks();
  const rows = Object.entries(C.linkSlots).filter(([k]) => links[k])
    .map(([k, l]) => `<li><b>${esc(l.replace(" 링크", ""))}</b> <span>${esc(links[k])}</span></li>`).join("");
  $("#link-sum").innerHTML = rows
    ? `<div>🔗 웹페이지 버튼으로 들어갈 링크<ul>${rows}</ul></div><button class="ghost" id="btn-links">✏️ 링크 고치기</button>`
    : `<div>🔗 아직 넣은 링크가 없어요. 신청 · 카톡 링크를 넣으면 웹페이지에 누르는 버튼이 생겨요.</div><button class="ghost" id="btn-links">＋ 링크 넣기</button>`;
  $("#btn-links").onclick = openLinks;
}
function openLinks() {
  const box = $("#ml-fields"); box.innerHTML = "";
  Object.entries(C.linkSlots).forEach(([key, label]) => {
    const cur = $(`[data-link="${key}"]`).value;
    box.insertAdjacentHTML("beforeend", `<label>${esc(label)}<input data-mlink="${key}" placeholder="https://" value="${esc(cur)}"></label>`);
  });
  $("#m-links").hidden = false;
}
$("#btn-links-save").onclick = () => {
  $$("[data-mlink]").forEach((i) => { $(`[data-link="${i.dataset.mlink}"]`).value = i.value.trim(); });
  $("#m-links").hidden = true;
  showLinkSum(); saveJob();
  const done = $("#btn-publish") ? " 이미 웹 링크를 만들었다면 [🌐 웹 링크 만들기]를 한 번 더 누르세요. 같은 주소에 바로 반영돼요." : "";
  alertBox("링크를 바꿨어요." + done);
};

/* ---------- 공통 ---------- */
function loading(msg) { $("#loading").hidden = !msg; if (msg) $("#loading-msg").textContent = msg; }
function alertBox(msg) {
  const m = document.createElement("div");
  m.className = "modal";
  m.innerHTML = `<div class="mbox"><p>${esc(msg)}</p><div class="actions"><button class="primary">확인</button></div></div>`;
  m.querySelector("button").onclick = () => m.remove();
  document.body.appendChild(m);
}
async function refreshKey() {
  const j = await (await fetch("/api/config")).json();
  $("#key-state").textContent = j.hasKey ? "✅" : "";
  $("#net-state").textContent = j.hasNetlify ? "✅" : "";
  $("#net-state2").textContent = j.hasNetlify ? "✅ 열쇠 저장됨" : "";
  $("#usage").textContent = j.totalUsd ? `💰 지금까지 AI 사용 비용: 약 ${j.totalKrw.toLocaleString()}원 ($${j.totalUsd})` : "";
}

const won = (n) => Number(n).toLocaleString();
function showCost(cost) {
  const el = $("#cost-line");
  if (!cost) { el.hidden = true; return; }
  el.hidden = false;
  el.textContent = `💰 이번 AI 문구 비용: 약 ${won(cost.krw)}원 ($${cost.usd}) · 지금까지 총 약 ${won(cost.totalKrw)}원 ($${cost.totalUsd}) ` +
    "— 1달러 1,450원 기준 예상치예요. 실제 청구는 Claude 콘솔에서 확인하세요.";
  refreshKey();
}

/* ---------- 사진 한 장으로 자동 완성 ---------- */
const quickFiles = [];
function addQuick(files) {
  files.filter((f) => f.type.startsWith("image/")).forEach((f) => { if (quickFiles.length < 4) quickFiles.push(f); });
  const box = $("#q-thumbs"); box.innerHTML = "";
  quickFiles.forEach((f, i) => {
    const d = document.createElement("div");
    d.innerHTML = `<img src="${URL.createObjectURL(f)}" alt=""><button type="button">×</button>`;
    d.querySelector("button").onclick = () => { quickFiles.splice(i, 1); addQuick([]); };
    box.appendChild(d);
  });
}
$("#q-drop").onclick = () => $("#q-file").click();
$("#q-file").onchange = (e) => { addQuick([...e.target.files]); e.target.value = ""; };
$("#q-drop").ondragover = (e) => { e.preventDefault(); $("#q-drop").classList.add("drop"); };
$("#q-drop").ondragleave = () => $("#q-drop").classList.remove("drop");
$("#q-drop").ondrop = (e) => { e.preventDefault(); $("#q-drop").classList.remove("drop"); addQuick([...e.dataTransfer.files]); };
document.addEventListener("paste", (e) => {
  if ($("#m-quick").hidden) return;
  const files = [...(e.clipboardData?.items || [])].filter((i) => i.type.startsWith("image/")).map((i) => i.getAsFile());
  if (files.length) { e.preventDefault(); addQuick(files.map((b) => new File([b], "붙여넣기." + (b.type.split("/")[1] || "png"), { type: b.type }))); }
});
Object.entries(C.themes).forEach(([k, t]) => $("#q-theme").add(new Option(t.name, k)));
async function runQuick(mode) {
  if (!quickFiles.length) return alertBox("사진을 한 장 이상 넣어 주세요.");
  const fd = new FormData();
  quickFiles.forEach((f) => fd.append("photos", f));
  fd.append("memo", $("#q-memo").value);
  fd.append("category", $("#q-cat").value);
  fd.append("mode", mode);
  loading(mode === "ai" ? "AI가 사진을 보고 랜딩 종류와 문구를 정하고 있어요… (1~2분)" : "내 사진으로 미리보기를 만드는 중…");
  try {
    const r = await fetch("/api/quick", { method: "POST", body: fd });
    const j = await r.json();
    if (!j.ok) throw new Error(j.error);
    const memo = $("#q-memo").value;
    $("#m-quick").hidden = true;
    openMaker(j.page.category);
    state.theme = $("#q-theme").value; buildThemes();
    state.job = j.job; state.page = j.page;
    $("#f-subject").value = j.page.subject; $("#f-tagline").value = j.page.tagline;
    if (mode !== "ai") $("#f-detail").value = memo;  // 나중에 AI로 채울 때 메모도 함께 읽어요
    $("#f-name").value = j.page.subject.replace(/\s+/g, "_").slice(0, 30);
    $$("[data-qlink]").forEach((q) => {  // 빠른 모드에서 넣은 링크를 ② 자료 넣기 칸으로 옮겨요
      const t = $(`[data-link="${q.dataset.qlink}"]`); if (t) t.value = q.value.trim(); q.value = "";
    });
    quickFiles.length = 0; addQuick([]); $("#q-memo").value = "";
    go(3);
    showCost(j.cost);
    $("#sample-note").hidden = mode === "ai";
  } catch (e) { alertBox(e.message); } finally { loading(false); }
}
Object.entries(C.linkSlots).forEach(([key, label]) => {
  $("#q-links").insertAdjacentHTML("beforeend", `<label>${esc(label)}<input data-qlink="${key}" placeholder="https://"></label>`);
});
$("#q-go").onclick = () => runQuick("ai");
$("#q-preview").onclick = () => runQuick("sample");
$("#btn-ai-fill").onclick = () => write("ai");
Object.entries(C.categories).forEach(([k, c]) => {
  const o = document.createElement("option"); o.value = k; o.textContent = `${c.icon} ${c.name}`; $("#q-cat").appendChild(o);
});

document.addEventListener("click", (e) => {
  const open = e.target.closest("[data-open]");
  if (open) $("#m-" + open.dataset.open).hidden = false;
  if (e.target.closest("[data-close]")) e.target.closest(".modal").hidden = true;
  const g = e.target.closest("[data-goto]");
  if (g) go(Number(g.dataset.goto));
});
$("#go-home").onclick = () => showHome();
$("#go-back").onclick = () => history.back();
/* ---------- 하던 작업 이어서 하기 (작업마다 자동 저장 · 최근 10개) ---------- */
let saveTimer = null;
function saveJob() {
  if (!state.job || !state.category || !state.page) return;
  clearTimeout(saveTimer);
  saveTimer = setTimeout(() => fetch("/api/job/save", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ job: state.job, category: state.category, theme: state.theme, font: state.font, page: state.page,
      info: collectInfo(), links: collectLinks(), name: $("#f-name").value, slug: ($("#f-slug") || {}).value || "" }) })
    .then(refreshJobs).catch(() => {}), 600);
}
async function refreshJobs() {
  try {
    const j = await (await fetch("/api/jobs")).json();
    const list = j.jobs || [];
    $("#resume").hidden = !list.length;
    $("#resume-n").textContent = list.length ? `(${list.length})` : "";
    const when = (t) => new Date(t * 1000).toLocaleString("ko-KR", { month: "numeric", day: "numeric", hour: "2-digit", minute: "2-digit" });
    $("#jobs").innerHTML = list.map((x) => `<div class="job" data-job="${x.job}" role="button" tabindex="0">
        ${x.thumb ? `<img class="jt" src="${esc(x.thumb)}?t=${Math.round(x.updated)}" alt="">` : `<div class="jt ph">${esc(x.icon)}</div>`}
        <div class="jb"><b>${esc(x.title)}</b><small>${esc(x.category)} · ${when(x.updated)}${x.exported ? " · 이미지 완성" : ""}</small>
        ${x.url ? `<small class="u">🌐 ${esc(x.url.replace("https://", ""))}</small>` : ""}</div>
        <button class="del" type="button" data-del="${x.job}">🗑 지우기</button></div>`).join("")
      || `<p class="hint">아직 저장된 작업이 없어요. 문구를 한 번 만들면 여기에 저장돼요.</p>`;
  } catch (e) {}
}
$("#resume").onclick = () => { refreshJobs(); $("#m-jobs").hidden = false; };
$("#jobs").onclick = async (e) => {
  const del = e.target.closest("[data-del]");
  if (del) {
    e.stopPropagation();
    if (!confirm("이 작업을 지울까요? 만든 이미지 파일도 함께 지워져요. (웹 링크 주소는 Netlify 에 그대로 남아요)")) return;
    await fetch(`/api/job/${del.dataset.del}/delete`, { method: "POST" });
    if (state.job === del.dataset.del) state.job = null;
    return refreshJobs();
  }
  const card = e.target.closest("[data-job]");
  if (card) resumeJob(card.dataset.job);
};
async function resumeJob(job) {
  const j = await (await fetch(`/api/job/${job}`)).json();
  if (!j.ok) return alertBox(j.error);
  $("#m-jobs").hidden = true;
  openMaker(j.category);
  state.job = job; state.page = j.page; state.theme = j.theme || "pop"; state.font = j.font || "bold";
  buildThemes();
  Object.entries(j.info || {}).forEach(([k, v]) => { const el = $("#f-" + k); if (el) el.value = v || ""; });
  Object.entries(j.links || {}).forEach(([k, v]) => { const el = $(`[data-link="${k}"]`); if (el) el.value = v || ""; });
  $("#f-name").value = j.name || "";
  // 저장된 사진은 칸에 보여 주기만 (새 사진을 넣으면 바뀌어요)
  Object.entries(j.photos || {}).forEach(([slot, url]) => {
    const el = $(`.slot[data-slot="${slot}"]`); if (!el) return;
    const img = document.createElement("img"); img.src = url; el.appendChild(img); el.classList.add("saved");
    $(".how", el).textContent = "저장된 사진 · 바꾸려면 새 사진 넣기";
  });
  go(3);
  if (j.url) alertBox(`이 작업은 웹 링크가 있어요.\n${j.url}\n\n고친 뒤 ④ 받기에서 [만들기 시작] → [웹 링크 만들기]를 누르면 같은 주소로 바뀌어요.`);
  state.pendingSlug = j.slug || "";
}
refreshJobs();
$("#go-new").onclick = () => {
  const m = document.createElement("div");
  m.className = "modal";
  m.innerHTML = `<div class="mbox"><h3>＋ 새로 시작할까요?</h3><p>지금 넣은 자료와 문구가 화면에서 지워져요.<br>이미 받은 파일은 작업파일 폴더에 그대로 남아 있어요.</p>
    <div class="actions"><button class="ghost">취소</button><button class="primary">새로 시작</button></div></div>`;
  m.querySelector(".ghost").onclick = () => m.remove();
  m.querySelector(".primary").onclick = () => {
    m.remove();
    state.category = null; state.job = null; state.page = null; state.files = {};
    clearForm(); state.pendingSlug = ""; showHome(); refreshJobs();
  };
  document.body.appendChild(m);
};
window.addEventListener("popstate", (e) => {
  const st = e.state || { view: "home" };
  if (st.view === "maker" && state.category) go(st.step, false);
  else showHome(false);
});
history.replaceState({ view: "home" }, "");
$("#btn-sample").onclick = () => write("sample");
$("#btn-ai").onclick = () => write("ai");
$("#btn-export").onclick = doExport;
$("#pv-theme").onchange = (e) => { state.theme = e.target.value; buildThemes(); refreshPreview(); };
$("#btn-key").onclick = async () => {
  const r = await fetch("/api/config", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ api_key: $("#f-key").value }) });
  const j = await r.json();
  if (!j.ok) return alertBox(j.error);
  $("#f-key").value = ""; $("#m-key").hidden = true; refreshKey();
};

/* ---------- 수강생 인증 (강사님 발급기 · 컴퓨터마다) ---------- */
async function checkLicense() {
  try { LIC = await (await fetch("/api/license")).json(); } catch (e) { return; }
  $("#lic-device").textContent = LIC.device || "";
  $("#lock").hidden = !!LIC.ok;
  $("#lic-err").textContent = LIC.error || "";
  $("#lic-who").textContent = LIC.ok ? `✔ ${LIC.name}님` + (LIC.expires ? ` (~${LIC.expires})` : "") : "";
  if (LIC.ok) { refreshKey(); refreshJobs(); }
}
$("#lic-copy").onclick = (e) => { navigator.clipboard.writeText($("#lic-device").textContent); e.target.textContent = "✅ 복사했어요"; };
$("#lic-go").onclick = async () => {
  const r = await fetch("/api/license", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ key: $("#lic-key").value }) });
  const j = await r.json();
  if (!r.ok) { $("#lic-err").textContent = j.error; return; }
  $("#lic-key").value = "";
  checkLicense();
};
// 강사님이 사용을 멈추면(정지 명단) 켜 둔 화면도 잠그고, 다시 허용되면 저절로 풀기
setInterval(async () => {
  try {
    const j = await (await fetch("/api/license")).json();
    if (j.ok !== !!LIC.ok || (!j.ok && j.error !== LIC.error)) checkLicense();
  } catch (e) {}
}, 30000);

buildHome();
checkLicense();
