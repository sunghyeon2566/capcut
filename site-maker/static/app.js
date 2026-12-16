// 웹사이트제작기 화면 동작
const C = window.CATALOG;
let LIC = {};  // 수강생 인증 상태 (아래 checkLicense)
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (t) => String(t ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const post = async (url, body) => {
  const r = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) });
  let j = {};
  try { j = await r.json(); } catch (e) {}
  if (r.status === 403 && j.license) checkLicense();
  return { ok: r.ok && j.ok !== false, ...j };
};

const blankAnswers = () => ({ topic: "", goals: [], title: "", personality: "professional", palette: "professional:0",
  font: "professional:0", contact: {}, info: {} });
const state = { job: null, answers: blankAnswers(), pages: ["home"], pagesTouched: false, site: null, sample: false,
  photos: {}, slug: "", url: "", step: 1, pvFile: "index.html" };

/* ---------- 메인 화면 ---------- */
function buildHome() {
  const chips = (box, onPick) => {
    box.innerHTML = "";
    C.topics.forEach((t) => {
      const b = document.createElement("button");
      b.textContent = t; b.onclick = () => onPick(t, b);
      box.appendChild(b);
    });
  };
  chips($("#home-topics"), (t) => startNew(t));
  chips($("#topics"), (t) => { $("#f-topic").value = t; setTopic(); go(2); });
  // 떠 있는 카드 (랜딩제작기와 같은 사진)
  const spots = [
    { l: "3%", t: "10%", r: -8 }, { l: "2%", t: "60%", r: 6 }, { l: "-7%", t: "35%", r: -3, blur: 1 },
    { l: "82%", t: "9%", r: 7 }, { l: "83%", t: "58%", r: -6 }, { l: "93%", t: "33%", r: 4, blur: 1 },
  ];
  const shuffled = [...window.SAMPLES].sort(() => Math.random() - 0.5);
  const seen = new Set();
  const first = shuffled.filter((n) => { const k = n.split("__")[0]; return seen.has(k) ? false : seen.add(k); });
  const pool = [...first, ...shuffled.filter((n) => !first.includes(n))];
  spots.forEach((sp, i) => {
    const name = pool[i % Math.max(pool.length, 1)];
    if (!name) return;
    const d = document.createElement("div");
    d.className = "float" + (sp.blur ? " blur" : "");
    d.style.cssText = `left:${sp.l};top:${sp.t};transform:rotate(${sp.r}deg)`;
    d.innerHTML = `<img src="/static/samples/${name}" alt="">`;
    $("#floats").appendChild(d);
  });
}

function startNew(topic = "") {
  if (!LIC.ok) { $("#lock").hidden = false; return; }
  Object.assign(state, { job: null, answers: blankAnswers(), pages: ["home"], pagesTouched: false, site: null,
    sample: false, photos: {}, slug: "", url: "", pvFile: "index.html" });
  fillAll();
  if (topic) { $("#f-topic").value = topic; setTopic(); go(2); } else go(1);
}

function showHome(push = true) {
  refreshJobs();
  $("#maker").hidden = true; $("#home").hidden = false; window.scrollTo(0, 0);
  if (push) history.pushState({ view: "home" }, "");
}

function go(n, push = true) {
  if (n >= 8 && !state.site) n = 7;
  state.step = n;
  $("#home").hidden = true; $("#maker").hidden = false;
  if (push) history.pushState({ view: "maker", step: n }, "");
  $$("[data-panel]").forEach((p) => (p.hidden = p.dataset.panel !== String(n)));
  $$("#steps span").forEach((s) => {
    const k = Number(s.dataset.step);
    s.className = k === n ? "on" : k < n ? "done" : "";
  });
  if (n === 4) buildPages();
  if (n === 5) buildPalettes();
  if (n === 6) buildFonts();
  if (n === 8) openEditor();
  if (n === 9) showPublish();
  window.scrollTo(0, 0);
}

/* ---------- ① 주제 ---------- */
function setTopic() {
  state.answers.topic = $("#f-topic").value.trim();
  $$("#topics button").forEach((b) => b.classList.toggle("on", b.textContent === state.answers.topic));
  saveJob();
}
$("#f-topic").oninput = setTopic;
$("#f-topic").onkeydown = (e) => { if (e.key === "Enter") $("#topic-go").click(); };
$("#topic-x").onclick = () => { $("#f-topic").value = ""; setTopic(); $("#f-topic").focus(); };
$("#topic-go").onclick = () => {
  if (!$("#f-topic").value.trim()) { $("#f-topic").focus(); return alertBox("주제를 적거나 아래에서 골라 주세요."); }
  setTopic(); go(2);
};

/* ---------- ② 목적 ---------- */
function buildGoals() {
  const box = $("#goals"); box.innerHTML = "";
  Object.entries(C.goals).forEach(([k, g]) => {
    const on = state.answers.goals.includes(k);
    const l = document.createElement("label");
    l.className = "check" + (on ? " on" : "");
    l.innerHTML = `<input type="checkbox" ${on ? "checked" : ""}> ${esc(g.name)}`;
    $("input", l).onchange = (e) => {
      const set = new Set(state.answers.goals);
      e.target.checked ? set.add(k) : set.delete(k);
      state.answers.goals = Object.keys(C.goals).filter((x) => set.has(x));
      l.classList.toggle("on", e.target.checked);
      saveJob();
    };
    box.appendChild(l);
  });
}

/* ---------- ③ 제목 · 성격 ---------- */
$("#f-title").oninput = () => {
  state.answers.title = $("#f-title").value;
  $("#title-n").textContent = 100 - $("#f-title").value.length;
  saveJob();
};
function setPersonality(k) {
  const a = state.answers;
  // 색상 · 글꼴을 아직 이 성격의 추천으로 두고 있었다면 함께 바꿔요
  if (a.palette.split(":")[0] === a.personality) a.palette = k + ":0";
  if (a.font.split(":")[0] === a.personality) a.font = k + ":0";
  a.personality = k;
}
function buildPersons() {
  const box = $("#persons"); box.innerHTML = "";
  Object.entries(C.personalities).forEach(([k, p]) => {
    const b = document.createElement("button");
    b.className = "tile" + (state.answers.personality === k ? " on" : "");
    b.innerHTML = `${esc(p.name)}<small>${esc(p.desc)}</small>`;
    b.onclick = () => { setPersonality(k); buildPersons(); saveJob(); };
    box.appendChild(b);
  });
}

/* ---------- ④ 페이지 ---------- */
function recommended() {
  const rec = new Set();
  state.answers.goals.forEach((g) => (C.goals[g]?.pages || []).forEach((p) => rec.add(p)));
  if (!rec.size) ["about", "contact"].forEach((p) => rec.add(p));
  return rec;
}
function buildPages() {
  const rec = recommended();
  if (!state.pagesTouched && !state.site) {  // 직접 고르기 전까지는 목적에 맞춰 추천대로
    state.pages = ["home", ...Object.keys(C.pages).filter((k) => k !== "home" && rec.has(k))];
  }
  const box = $("#pages"); box.innerHTML = "";
  Object.entries(C.pages).forEach(([k, p]) => {
    const on = state.pages.includes(k);
    const l = document.createElement("label");
    l.className = "check" + (on ? " on" : "");
    l.innerHTML = p.required ? `${esc(p.name)} <span class="req">필수</span>`
      : `<input type="checkbox" ${on ? "checked" : ""}> ${esc(p.name)}${rec.has(k) ? '<span class="rec">추천</span>' : ""}`;
    const input = $("input", l);
    if (input) input.onchange = (e) => {
      state.pagesTouched = true;
      const set = new Set(state.pages);
      e.target.checked ? set.add(k) : set.delete(k);
      state.pages = Object.keys(C.pages).filter((x) => set.has(x));
      l.classList.toggle("on", e.target.checked);
      saveJob();
    };
    box.appendChild(l);
  });
}

/* ---------- ⑤ 색상 · ⑥ 글꼴 (고른 성격을 맨 위에 '추천'으로) ---------- */
function groupsFirst() {
  const mine = state.answers.personality;
  return [mine, ...Object.keys(C.personalities).filter((k) => k !== mine)];
}
const swatch = (cols) => cols.map((c) => `<i style="background:${c}"></i>`).join("");
function buildPalettes() {
  const box = $("#palettes"); box.innerHTML = "";
  groupsFirst().forEach((g, gi) => {
    const sec = document.createElement("div");
    sec.className = "group";
    sec.innerHTML = `<div class="group-h">${esc(C.personalities[g].name)}${gi === 0 ? '<span class="badge">추천</span>' : ""}</div><div class="pals"></div>`;
    C.palettes[g].forEach((cols, i) => {
      const ref = `${g}:${i}`;
      const b = document.createElement("button");
      b.className = "pal" + (state.answers.palette === ref ? " on" : "");
      b.innerHTML = `<div class="sw">${swatch(cols)}</div>`;
      b.onclick = () => { state.answers.palette = ref; $$(".pal").forEach((x) => x.classList.remove("on")); b.classList.add("on"); saveJob(); };
      $(".pals", sec).appendChild(b);
    });
    box.appendChild(sec);
  });
}
const fontCss = (f) => `"${f}", "Noto Sans KR", sans-serif`;
function buildFonts() {
  const box = $("#fonts"); box.innerHTML = "";
  groupsFirst().forEach((g, gi) => {
    const sec = document.createElement("div");
    sec.className = "group";
    sec.innerHTML = `<div class="group-h">${esc(C.personalities[g].name)}${gi === 0 ? '<span class="badge">추천</span>' : ""}</div><div class="fonts-g"></div>`;
    C.fontPairs[g].forEach((f, i) => {
      const ref = `${g}:${i}`;
      const b = document.createElement("button");
      b.className = "fnt" + (state.answers.font === ref ? " on" : "");
      b.innerHTML = `<b style='font-family:${fontCss(f.head)}'>제목 요소</b><span style='font-family:${fontCss(f.body)}'>내 단락입니다.</span><small>${esc(f.head)} + ${esc(f.body)}</small>`;
      b.onclick = () => { state.answers.font = ref; $$(".fnt").forEach((x) => x.classList.remove("on")); b.classList.add("on"); saveJob(); };
      $(".fonts-g", sec).appendChild(b);
    });
    box.appendChild(sec);
  });
}

/* ---------- ⑦ 자료 · 사진 · 연락처 ---------- */
const INFO = ["about", "items", "proof", "extra"];
function buildContact() {
  const box = $("#contact"); box.innerHTML = "";
  const ph = { phone: "010-0000-0000", email: "hello@example.com", address: "서울시 ○○구 ○○로 00", hours: "평일 10:00~19:00",
    kakao: "https://open.kakao.com/…", apply: "https://forms.gle/… 또는 스토어 주소", instagram: "https://instagram.com/…",
    youtube: "https://youtube.com/@…", blog: "https://blog.naver.com/…" };
  Object.entries(C.contact).forEach(([k, label]) => {
    const l = document.createElement("label");
    l.innerHTML = `${esc(label)}<input data-c="${k}" placeholder="${esc(ph[k] || "")}">`;
    box.appendChild(l);
  });
}
document.addEventListener("input", (e) => {
  const c = e.target.dataset?.c;
  if (c) { state.answers.contact[c] = e.target.value.trim(); saveJob(); }
  if (e.target.id?.startsWith("i-")) { state.answers.info[e.target.id.slice(2)] = e.target.value; saveJob(); }
});

async function ensureJob() {
  if (state.job) return state.job;
  const j = await post("/api/job/new");
  if (!j.ok) throw new Error(j.error || "작업을 만들지 못했어요.");
  state.job = j.job;
  return j.job;
}

let pickedSlot = "p1";
function buildSlots() {
  const make = (box, slots) => {
    box.innerHTML = "";
    slots.forEach((slot) => {
      const el = document.createElement("div");
      el.className = "slot"; el.dataset.slot = slot; el.tabIndex = 0;
      const label = slot === "logo" ? "로고" : slot === "p1" ? "1 · 대표 사진" : `${slot.slice(1)}`;
      el.innerHTML = `<b>＋</b>${label}<small class="how">Ctrl+V · 끌어다 놓기</small>
        <button type="button" class="pick">📁 파일</button><input type="file" accept="image/png,image/jpeg,image/webp">`;
      const input = $("input", el);
      $(".pick", el).onclick = (e) => { e.stopPropagation(); input.click(); };
      input.onchange = () => { input.files[0] && setSlotFile(slot, input.files[0]); input.value = ""; };
      el.onclick = () => pickSlot(slot);
      el.ondragover = (e) => { e.preventDefault(); el.classList.add("drop"); };
      el.ondragleave = () => el.classList.remove("drop");
      el.ondrop = (e) => {
        e.preventDefault(); el.classList.remove("drop");
        const files = [...e.dataTransfer.files].filter((x) => x.type.startsWith("image/"));
        if (slot === "logo") { files[0] && setSlotFile(slot, files[0]); return; }
        // 여러 장을 한꺼번에 놓으면 빈 칸부터 차례로
        let n = Number(slot.slice(1));
        files.forEach((f, i) => { if (i === 0) return setSlotFile(slot, f); const s = nextEmpty(n); if (s) { n = Number(s.slice(1)); setSlotFile(s, f); } });
      };
      box.appendChild(el);
      showSlot(slot);
    });
  };
  make($("#slots"), Array.from({ length: C.maxPhotos }, (_, i) => `p${i + 1}`));
  make($("#logo-slot"), ["logo"]);
  pickSlot("p1");
}
function nextEmpty(after = 0) {
  for (let i = 1; i <= C.maxPhotos; i++) { const s = `p${i}`; if (i > after && !state.photos[s] && !pending.has(s)) return s; }
  return null;
}
const pending = new Set();
function showSlot(slot) {
  const el = $(`.slot[data-slot="${slot}"]`);
  if (!el) return;
  const url = state.photos[slot];
  $("img", el)?.remove(); $(".x", el)?.remove();
  if (url) {
    el.insertAdjacentHTML("afterbegin", `<img src="${esc(url)}" alt="">`);
    const x = document.createElement("button");
    x.className = "x"; x.textContent = "✕"; x.title = "빼기";
    x.onclick = async (e) => { e.stopPropagation(); await post(`/api/photo/${state.job}/delete`, { slot }); delete state.photos[slot]; showSlot(slot); reloadPreview(); };
    el.appendChild(x);
  }
}
function pickSlot(slot) { pickedSlot = slot; $$(".slot").forEach((s) => s.classList.toggle("picked", s.dataset.slot === slot)); }
async function setSlotFile(slot, file) {
  if (!/^image\/(png|jpeg|webp|gif)$/.test(file.type)) return alertBox("사진 파일(jpg · png · webp)만 넣을 수 있어요.");
  pending.add(slot);
  try {
    await ensureJob();
    const fd = new FormData(); fd.append("slot", slot); fd.append("file", file);
    const r = await fetch(`/api/photo/${state.job}`, { method: "POST", body: fd });
    const j = await r.json();
    if (!j.ok) return alertBox(j.error || "사진을 넣지 못했어요.");
    state.photos[slot] = j.url; showSlot(slot);
    if (slot !== "logo") { const s = nextEmpty(Number(slot.slice(1))); if (s) pickSlot(s); }
  } finally { pending.delete(slot); }
}
document.addEventListener("paste", (e) => {
  if (state.step !== 7 || $("#maker").hidden) return;
  const files = [...(e.clipboardData?.files || [])].filter((f) => f.type.startsWith("image/"));
  if (!files.length) return;
  e.preventDefault();
  let slot = pickedSlot;
  files.forEach((f, i) => { if (i > 0) slot = nextEmpty(Number(slot.slice(1)) || 0); if (slot) setSlotFile(slot, f); });
});

async function generate(mode) {
  if (!state.answers.topic && !state.answers.title) { go(1); return alertBox("먼저 ① 주제를 적어 주세요."); }
  if (mode === "ai") {
    const cfg = await (await fetch("/api/config")).json();
    if (!cfg.hasKey) { $("#m-key").hidden = false; return alertBox("먼저 🔑 내 API 키를 넣어 주세요. (키 없이 보려면 👀 무료 미리보기)"); }
    if (state.site && !state.sample && !confirm("이미 만든 문구를 AI가 새로 써요. 직접 고친 글자는 사라져요. 계속할까요?")) return;
  }
  try { await ensureJob(); } catch (e) { return alertBox(e.message); }
  loading(mode === "ai" ? `AI가 ${state.pages.length}개 페이지의 문구를 쓰고 있어요… (1~3분)` : "예시 문구로 사이트를 만들고 있어요…");
  const j = await post("/api/generate", { job: state.job, mode, answers: state.answers, pages: state.pages });
  loading(null);
  if (!j.ok) { if (j.need_key) $("#m-key").hidden = false; return alertBox(j.error || "문구를 만들지 못했어요."); }
  state.site = j.site; state.sample = j.sample; state.pvFile = "index.html";
  showCost(j.cost);
  refreshKey();
  go(8);
}
$("#btn-sample").onclick = () => generate("sample");
$("#btn-ai").onclick = () => generate("ai");
$("#btn-ai-fill").onclick = () => generate("ai");

/* ---------- ⑧ 고치기 · 미리보기 ---------- */
const PAGE_FILE = { home: "index.html", about: "about.html", courses: "courses.html", services: "services.html", shop: "shop.html",
  gallery: "gallery.html", blog: "blog.html", reviews: "reviews.html", faq: "faq.html", booking: "booking.html", contact: "contact.html" };

async function syncPages() {
  // ④에서 페이지를 넣거나 뺐으면: 고친 페이지는 그대로 두고, 새 페이지만 예시 문구로 채워요
  const have = state.site.pages.map((p) => p.key).join();
  const want = state.pages.join();
  if (have === want) return;
  const j = await post("/api/generate", { job: state.job, mode: "sync", answers: state.answers, pages: state.pages });
  if (j.ok) state.site = j.site;
}

async function openEditor() {
  $("#sample-note").hidden = !state.sample;
  await syncPages();
  if (!state.site.pages.some((p) => PAGE_FILE[p.key] === state.pvFile)) state.pvFile = "index.html";
  buildTabs(); buildDesign();
  await saveNow();
  reloadPreview();
}

function buildTabs() {
  const box = $("#page-tabs"); box.innerHTML = "";
  state.site.pages.forEach((p, i) => {
    const d = document.createElement("div");
    d.className = "ptab" + (PAGE_FILE[p.key] === state.pvFile ? " on" : "");
    d.innerHTML = `<button>${i + 1}</button><input value="${esc(p.nav)}" title="메뉴에 보이는 이름">`;
    $("button", d).onclick = () => { state.pvFile = PAGE_FILE[p.key]; buildTabs(); reloadPreview(); };
    $("input", d).oninput = (e) => { p.nav = e.target.value; saveJob(); schedulePreview(); };
    box.appendChild(d);
  });
  const cur = state.site.pages.find((p) => PAGE_FILE[p.key] === state.pvFile);
  $("#pv-title").textContent = `미리보기 · ${cur ? cur.nav : ""}  (글자를 눌러 바로 고치세요)`;
}

function buildDesign() {
  const sp = $("#d-person"); sp.innerHTML = "";
  Object.entries(C.personalities).forEach(([k, p]) => sp.add(new Option(p.name, k, false, k === state.answers.personality)));
  sp.onchange = () => { setPersonality(sp.value); buildDesign(); designChanged(); };
  const pal = $("#d-pal"); pal.innerHTML = "";
  groupsFirst().forEach((g) => C.palettes[g].forEach((cols, i) => {
    const ref = `${g}:${i}`;
    const b = document.createElement("button");
    b.className = state.answers.palette === ref ? "on" : "";
    b.title = C.personalities[g].name;
    b.innerHTML = swatch(cols);
    b.onclick = () => { state.answers.palette = ref; buildDesign(); designChanged(); };
    pal.appendChild(b);
  }));
  const sf = $("#d-font"); sf.innerHTML = "";
  groupsFirst().forEach((g) => C.fontPairs[g].forEach((f, i) => {
    const ref = `${g}:${i}`;
    sf.add(new Option(`${C.personalities[g].name} · ${f.head} + ${f.body}`, ref, false, ref === state.answers.font));
  }));
  sf.onchange = () => { state.answers.font = sf.value; designChanged(); };
}
async function designChanged() { await saveNow(); reloadPreview(); }

let pvScroll = 0;
function reloadPreview(keepScroll = false) {
  if (!state.job || !state.site || $("#maker").hidden || state.step !== 8) return;
  const f = $("#pv");
  try { pvScroll = keepScroll ? f.contentWindow.scrollY : 0; } catch (e) { pvScroll = 0; }
  f.src = `/preview/${state.job}/${state.pvFile}?edit=1&t=${Date.now()}`;
}
let pvTimer = null;
function schedulePreview() { clearTimeout(pvTimer); pvTimer = setTimeout(async () => { await saveNow(); reloadPreview(true); }, 700); }
$("#pv").onload = () => { try { if (pvScroll) $("#pv").contentWindow.scrollTo(0, pvScroll); } catch (e) {} };
$("#pv-pc").onclick = () => { $("#pv-box").classList.remove("mobile"); $("#pv-pc").classList.add("on"); $("#pv-mo").classList.remove("on"); };
$("#pv-mo").onclick = () => { $("#pv-box").classList.add("mobile"); $("#pv-mo").classList.add("on"); $("#pv-pc").classList.remove("on"); };

function setPath(obj, path, value) {
  const keys = path.split(".");
  let o = obj;
  for (let i = 0; i < keys.length - 1; i++) { o = o?.[/^\d+$/.test(keys[i]) ? Number(keys[i]) : keys[i]]; if (!o) return; }
  o[keys[keys.length - 1]] = value;
}

// 미리보기(사이트) 안에서 보내는 알림: 글자 고침 · 섹션 단추 · 페이지 이동
window.addEventListener("message", async (e) => {
  const m = e.data;
  if (!m || !m.fromSite || !state.site) return;
  const page = state.site.pages[m.page];
  if (m.type === "loaded") {
    const p = state.site.pages.find((x) => x.key === m.key);
    if (p && PAGE_FILE[p.key] !== state.pvFile) { state.pvFile = PAGE_FILE[p.key]; buildTabs(); }
    return;
  }
  if (!page) return;
  if (m.type === "edit") {
    if (m.path === "@name") state.site.site.name = m.value;
    else if (m.path === "@footer") state.site.site.footer = m.value;
    else setPath(page, m.path, m.value);
    saveJob();
    return;
  }
  if (m.type === "sec") {
    const secs = page.sections;
    const i = Number(m.s);
    if (m.act === "img") return pickImage(m.s === "hero" ? page.hero : secs[i]);
    if (m.act === "up" && i > 0) [secs[i - 1], secs[i]] = [secs[i], secs[i - 1]];
    if (m.act === "down" && i < secs.length - 1) [secs[i + 1], secs[i]] = [secs[i], secs[i + 1]];
    if (m.act === "del") { if (!confirm("이 섹션을 지울까요?")) return; secs.splice(i, 1); }
    if (m.act === "add") secs[i].items.push({ title: "새 항목", desc: "설명을 적어 주세요", meta: "", price: "" });
    await saveNow(); reloadPreview(true);
  }
});

function pickImage(target) {
  const box = $("#img-pick"); box.innerHTML = "";
  const add = (slot, html) => {
    const b = document.createElement("button");
    b.className = (target.image || "none") === slot ? "on" : "";
    b.innerHTML = html;
    b.onclick = async () => { target.image = slot; $("#m-img").hidden = true; await saveNow(); reloadPreview(true); };
    box.appendChild(b);
  };
  add("none", "사진 없음");
  Object.entries(state.photos).filter(([k]) => k !== "logo").forEach(([k, u]) => add(k, `<img src="${esc(u)}" alt="">`));
  $("#m-img").hidden = false;
}

/* ---------- ⑨ 완성 · 웹 링크 ---------- */
function showPublish() {
  $("#f-slug").value = state.slug || "";
  $("#btn-zip").href = `/api/download/${state.job}`;
  showUrl();
}
// Netlify 새 계정은 새 사이트가 '나만 보기(Private)'로 만들어져서, 다른 사람 · 휴대폰에서는 로그인하라고 나와요.
// 공개 설정은 Netlify 가 프로그램에서 바꾸지 못하게 해 두어서, 처음 한 번 직접 바꾸는 방법을 보여 줘요.
function publicNote(url) {
  const name = String(url).replace(/^https?:\/\//, "").split(".")[0];
  return `<div class="pub-note">📱 <b>휴대폰 · 다른 사람이 열 때 'Netlify 로그인'이 나오면</b> 아직 '나만 보기(Private)' 상태예요. 처음 한 번만 공개로 바꿔 주세요.
    <ol><li><a href="https://app.netlify.com/projects/${esc(name)}/configuration/general#project-visibility" target="_blank" rel="noopener">이 사이트 공개 설정 열기</a> → <b>Edit visibility</b> → <b>Public</b> → <b>Save</b></li>
    <li>앞으로 만드는 사이트도 저절로 공개되게: Netlify 왼쪽 위 팀 이름 → <b>Team settings</b> → <b>General</b> → <b>Visitor access</b> → <b>Default project visibility</b> → <b>Public for new projects</b> → <b>Save</b></li></ol></div>`;
}
function showUrl() {
  $("#pub-result").innerHTML = state.url ? `<div class="pub-url">🔗 <a href="${esc(state.url)}" target="_blank" rel="noopener">${esc(state.url)}</a>
    <button class="ghost small" id="copy-url">📋 주소 복사</button></div>
    <p class="hint">고친 뒤 다시 [🌐 웹 링크 만들기]를 누르면 같은 주소가 새 내용으로 바뀌어요. (반영까지 몇 초 걸려요)</p>${publicNote(state.url)}` : "";
  const c = $("#copy-url");
  if (c) c.onclick = () => { navigator.clipboard.writeText(state.url); c.textContent = "✅ 복사했어요"; };
}
$("#f-slug").oninput = () => { state.slug = $("#f-slug").value.trim(); saveJob(); };
$("#btn-publish").onclick = async () => {
  await saveNow();
  loading("웹 링크를 만들고 있어요… (10~40초)");
  const j = await post("/api/publish", { job: state.job, slug: state.slug });
  loading(null);
  if (!j.ok) { if (j.need_token) { pubAfterSave = true; $("#m-netlify").hidden = false; return; } return alertBox(j.error || "웹 링크를 만들지 못했어요."); }
  state.url = j.url; showUrl(); refreshJobs();
};
let pubAfterSave = false;
$("#btn-netlify").onclick = async () => {
  const j = await post("/api/netlify", { token: $("#f-netlify").value });
  if (!j.ok) return alertBox(j.error);
  $("#f-netlify").value = ""; $("#m-netlify").hidden = true;
  refreshKey();
  if (pubAfterSave) { pubAfterSave = false; $("#btn-publish").click(); }
};

/* ---------- 저장 · 하던 작업 이어서 하기 ---------- */
let saveTimer = null;
function saveJob() {
  if (!state.job || !state.site) return;
  clearTimeout(saveTimer);
  saveTimer = setTimeout(saveNow, 600);
}
async function saveNow() {
  clearTimeout(saveTimer);
  if (!state.job || !state.site) return;
  await post("/api/job/save", { job: state.job, answers: state.answers, pages: state.pages, site: state.site, slug: state.slug, sample: state.sample });
}

async function refreshJobs() {
  let j = { jobs: [] };
  try { j = await (await fetch("/api/jobs")).json(); } catch (e) {}
  const jobs = j.jobs || [];
  $("#resume").hidden = !jobs.length;
  $("#resume-n").textContent = jobs.length ? `(${jobs.length})` : "";
  const when = (t) => new Date(t * 1000).toLocaleString("ko-KR", { month: "numeric", day: "numeric", hour: "2-digit", minute: "2-digit" });
  $("#jobs").innerHTML = jobs.map((x) => `<div class="job" data-job="${x.job}">
      ${x.thumb ? `<img class="jt" src="${esc(x.thumb)}" alt="">` : `<div class="jt ph">🌐</div>`}
      <div class="jb"><b>${esc(x.title || "제목 없음")}</b><small>${esc(x.topic)} · 페이지 ${x.pages}개 · ${when(x.updated)}</small>
      ${x.url ? `<small class="u">🔗 ${esc(x.url)}</small>` : ""}</div>
      <button class="del" data-del="${x.job}">🗑 지우기</button></div>`).join("") || '<p class="hint">아직 저장된 작업이 없어요.</p>';
}
$("#resume").onclick = () => { refreshJobs(); $("#m-jobs").hidden = false; };
$("#jobs").onclick = async (e) => {
  const del = e.target.closest("[data-del]");
  if (del) {
    e.stopPropagation();
    if (!confirm("이 작업을 지울까요? (만든 웹 링크 주소는 Netlify 에 그대로 남아요)")) return;
    await post(`/api/job/${del.dataset.del}/delete`);
    return refreshJobs();
  }
  const card = e.target.closest("[data-job]");
  if (card) resumeJob(card.dataset.job);
};
async function resumeJob(job) {
  if (!LIC.ok) { $("#lock").hidden = false; return; }
  const j = await (await fetch(`/api/job/${job}`)).json();
  if (!j.ok) return alertBox(j.error || "작업을 열지 못했어요.");
  Object.assign(state, { job, answers: { ...blankAnswers(), ...j.answers }, pages: j.pages || ["home"], pagesTouched: true,
    site: j.site, sample: !!j.sample, photos: j.photos || {}, slug: j.slug || "", url: j.url || "", pvFile: "index.html" });
  $("#m-jobs").hidden = true;
  fillAll();
  showCost(null);
  go(8);
}

// 상태 → 모든 단계 화면 채우기 (새로 시작 · 이어서 하기)
function fillAll() {
  const a = state.answers;
  $("#f-topic").value = a.topic || "";
  $$("#topics button").forEach((b) => b.classList.toggle("on", b.textContent === a.topic));
  $("#f-title").value = a.title || ""; $("#title-n").textContent = 100 - (a.title || "").length;
  INFO.forEach((k) => ($(`#i-${k}`).value = a.info?.[k] || ""));
  buildGoals(); buildPersons(); buildContact(); buildSlots();
  $$("[data-c]").forEach((el) => (el.value = a.contact?.[el.dataset.c] || ""));
  $("#pub-result").innerHTML = "";
  showCost(null);
}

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
  try {
    const j = await (await fetch("/api/config")).json();
    $("#key-state").textContent = j.hasKey ? "✅" : "";
  $("#net-state").textContent = j.hasNetlify ? "✅" : "";
  $("#net-state2").textContent = j.hasNetlify ? "✅ 열쇠 저장됨" : "";
    $("#usage").textContent = j.totalUsd ? `💰 지금까지 AI 사용 비용: 약 ${j.totalKrw.toLocaleString()}원 ($${j.totalUsd})` : "";
  } catch (e) {}
}
function showCost(cost) {
  const el = $("#cost-line");
  if (!cost) { el.hidden = true; return; }
  el.hidden = false;
  el.textContent = `💰 이번 AI 사용 비용: 약 ${cost.krw.toLocaleString()}원 ($${cost.usd}) · 지금까지 모두 약 ${cost.totalKrw.toLocaleString()}원`;
}

document.addEventListener("click", (e) => {
  const open = e.target.closest("[data-open]");
  if (open) $("#m-" + open.dataset.open).hidden = false;
  if (e.target.closest("[data-close]")) e.target.closest(".modal").hidden = true;
  const g = e.target.closest("[data-goto]");
  if (g) go(Number(g.dataset.goto));
});
$("#btn-start").onclick = () => startNew();
$("#go-home").onclick = () => showHome();
$("#go-back").onclick = () => history.back();
$("#go-new").onclick = () => { if (confirm("처음부터 새 웹사이트를 만들까요? (지금 작업은 저장돼 있어요)")) startNew(); };
$("#steps").onclick = (e) => { const s = e.target.closest("[data-step]"); if (s && !$("#maker").hidden) go(Number(s.dataset.step)); };
window.addEventListener("popstate", (e) => {
  const st = e.state;
  if (!st || st.view === "home") showHome(false); else go(st.step, false);
});
$("#btn-key").onclick = async () => {
  const j = await post("/api/config", { api_key: $("#f-key").value });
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
setInterval(async () => {
  try {
    const j = await (await fetch("/api/license")).json();
    if (j.ok !== !!LIC.ok || (!j.ok && j.error !== LIC.error)) checkLicense();
  } catch (e) {}
}, 30000);

buildHome();
fillAll();
history.replaceState({ view: "home" }, "");
checkLicense();
