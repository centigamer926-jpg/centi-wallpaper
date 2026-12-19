/* Centi Wallpapers UI — works inside the app (real mode) and in a plain browser (demo mode). */
const $ = s => document.querySelector(s);
const esc = s => String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const GLYPH = {media:"▶", folder:"▦", stream:"⛓", html:"</>", web:"◍", demo:"", remote:"⬇"};
const TYPE = {media:"VIDEO", folder:"SLIDESHOW", stream:"URL", html:"HTML", web:"WEB", demo:"LIVE", remote:"FEATURED"};
const CATS = ["Anime","Nature","Gaming","Abstract"];
const hue = s => [...String(s)].reduce((a, c) => (a * 31 + c.charCodeAt(0)) % 360, 7);

const DEMO = [
 {id:"1",name:"Naruto — The End",cat:"Anime",desc:"Crimson moon • Shinobi atmosphere",glyph:"影",bg:"linear-gradient(145deg,#160b22,#681b39)",orb:"#ed315b"},
 {id:"2",name:"Zoro — Wano",cat:"Anime",desc:"Blue moon • Samurai energy",glyph:"⚔",bg:"linear-gradient(145deg,#08182e,#174b79)",orb:"#399dff"},
 {id:"3",name:"Itachi — Clouds",cat:"Anime",desc:"Akatsuki • Red moon",glyph:"☁",bg:"linear-gradient(145deg,#170d24,#56203e)",orb:"#e33d56"},
 {id:"4",name:"Gojo — Infinity",cat:"Anime",desc:"Purple cursed energy",glyph:"✧",bg:"linear-gradient(145deg,#140b2c,#58249a)",orb:"#a56bff"},
 {id:"5",name:"Anime Town",cat:"Nature",desc:"Japanese sunset • Sakura",glyph:"桜",bg:"linear-gradient(145deg,#392044,#d16c9b)",orb:"#ffb6db"},
 {id:"6",name:"Sukuna's Domain",cat:"Gaming",desc:"Dark red • Cursed realm",glyph:"🔥",bg:"linear-gradient(145deg,#19090d,#741b22)",orb:"#ff3d38"},
 {id:"7",name:"Moonlit Shrine",cat:"Nature",desc:"Peaceful night • Cherry blossoms",glyph:"鳥居",bg:"linear-gradient(145deg,#0a1731,#344d83)",orb:"#a4c8ff"},
 {id:"8",name:"Cyber Tokyo",cat:"Abstract",desc:"Neon city • Futuristic",glyph:"東京",bg:"linear-gradient(145deg,#071c28,#17617a)",orb:"#35e5ef"}
].map(w => ({...w, type:"demo", fav:false, thumb:null}));

/* Featured picks. "Download & Add" fetches the file inside the app and puts it in your library (no browser). */
const FEATURED = [
 {
  "id": "mb-anime-1",
  "name": "Goku Ultra Instinct",
  "cat": "Anime",
  "url": "https://motionbgs.com/goku-ultra-instinct"
 },
 {
  "id": "mb-anime-2",
  "name": "Vegeta Ultra Ego",
  "cat": "Anime",
  "url": "https://motionbgs.com/vegeta-ultra-ego"
 },
 {
  "id": "mb-anime-3",
  "name": "Itachi Uchiha in Front of the Red Moon",
  "cat": "Anime",
  "url": "https://motionbgs.com/itachi-shillouette-in-front-of-the-red-moon"
 },
 {
  "id": "mb-anime-4",
  "name": "Frieren Under the Moonlight",
  "cat": "Anime",
  "url": "https://motionbgs.com/frieren-under-the-moonlight"
 },
 {
  "id": "mb-anime-5",
  "name": "Choso Blood Awakening",
  "cat": "Anime",
  "url": "https://motionbgs.com/choso-blood-awakening"
 },
 {
  "id": "mb-nature-1",
  "name": "Snowfall in Forest",
  "cat": "Nature",
  "url": "https://motionbgs.com/snowfall-in-forest"
 },
 {
  "id": "mb-nature-2",
  "name": "Large Cherry Blossom Tree",
  "cat": "Nature",
  "url": "https://motionbgs.com/large-cherry-blossom-tree"
 },
 {
  "id": "mb-nature-3",
  "name": "Rainy Forest",
  "cat": "Nature",
  "url": "https://motionbgs.com/rainy-forest"
 },
 {
  "id": "mb-nature-4",
  "name": "Blue Moonlight Lake",
  "cat": "Nature",
  "url": "https://motionbgs.com/blue-moonlight-lake"
 },
 {
  "id": "mb-nature-5",
  "name": "Sunrise Over Mountains",
  "cat": "Nature",
  "url": "https://motionbgs.com/sunrise-over-mountains"
 },
 {
  "id": "mb-gaming-1",
  "name": "Minecraft Sunset",
  "cat": "Gaming",
  "url": "https://motionbgs.com/minecraft-sunset"
 },
 {
  "id": "mb-gaming-2",
  "name": "GTA 6 Vice City Sunset",
  "cat": "Gaming",
  "url": "https://motionbgs.com/gta-6-vice-city-sunset"
 },
 {
  "id": "mb-gaming-3",
  "name": "Surviving (The Last of Us)",
  "cat": "Gaming",
  "url": "https://motionbgs.com/surviving-the-last-of-us"
 },
 {
  "id": "mb-gaming-4",
  "name": "Phantom Blade Zero - Warrior in the Rain",
  "cat": "Gaming",
  "url": "https://motionbgs.com/phantom-blade-zero-warrior-in-the-rain"
 },
 {
  "id": "mb-gaming-5",
  "name": "Firefly Among the Stars",
  "cat": "Gaming",
  "url": "https://motionbgs.com/firefly-among-the-stars"
 },
 {
  "id": "mb-abstract-1",
  "name": "Cosmic Drift",
  "cat": "Abstract",
  "url": "https://motionbgs.com/cosmic-drift"
 },
 {
  "id": "mb-abstract-2",
  "name": "Symphony of Stars",
  "cat": "Abstract",
  "url": "https://motionbgs.com/symphony-of-stars"
 },
 {
  "id": "mb-abstract-3",
  "name": "Cosmic Violet Nebula",
  "cat": "Abstract",
  "url": "https://motionbgs.com/cosmic-violet-nebula"
 },
 {
  "id": "mb-abstract-4",
  "name": "Colorful Galaxy",
  "cat": "Abstract",
  "url": "https://motionbgs.com/colorful-galaxy"
 },
 {
  "id": "mb-abstract-5",
  "name": "Red Nebula",
  "cat": "Abstract",
  "url": "https://motionbgs.com/red-nebula"
 }
 ];
const FEATURED_THUMBS = [
 "naruto-redmoon.jpg","gojo-purple.jpg","itachi-redmoon.jpg","moonlit-shrine.jpg","sukuna-domain.jpg",
 "moonlit-shrine.jpg","anime-town.jpg","cyber-tokyo.jpg","moonlit-shrine.jpg","anime-town.jpg",
 "cyber-tokyo.jpg","cyber-tokyo.jpg","sukuna-domain.jpg","kakashi-blue.jpg","infinity-vibes.jpg",
 "infinity-vibes.jpg","cyber-tokyo.jpg","gojo-purple.jpg","moonlit-shrine.jpg","naruto-redmoon.jpg"
];
FEATURED.forEach((w, i) => {
  w.type = "remote"; w.fav = false;
  // Bundled images display immediately and remain available offline; online cache can replace them.
  w.thumb = "assets/thumbs/" + FEATURED_THUMBS[i];
  w.desc = "Featured · downloads straight into your library";
});
const allItems = () => [...S.library, ...(real ? FEATURED.filter(f => !(S.owned || []).includes(f.url)) : [])];
const dl = {};   // featured id -> {pct, text} while downloading
let S = {library:[], history:[], owned:[], current:null, playing:false, banner:null,
         settings:{playback:"Loop", perf:"Balanced", sound:false, animations:true, volume:50, scale:"Fill",
                   pause_fullscreen:true, pause_lock:true, pause_battery:false, mute_in_apps:true, autostart:false, dl_quality:"HD"}};
let selected = null, page = "Home", real = false, started = false, paused = false;
const api = () => window.pywebview && window.pywebview.api;
const byId = id => allItems().find(w => w.id === id);

/* ---------- rendering ---------- */
function artStyle(w) {
  if (w.thumb) return `background-image:url(${w.thumb});background-size:cover;background-position:center`;
  if (w.bg) return `background:${w.bg};--orb:${w.orb}`;
  const h = hue(w.name);
  return `background:linear-gradient(145deg,hsl(${h} 55% 12%),hsl(${(h+40)%360} 60% 32%));--orb:hsl(${h} 90% 62%)`;
}
function visible() {
  const hist = S.history.map(byId).filter(Boolean);
  let list = allItems();
  if (page === "Favorites") list = list.filter(w => w.fav && w.type !== "remote");
  else if (CATS.includes(page)) list = list.filter(w => w.cat === page);
  else if (page === "History") list = hist;
  else if (page === "Home") list = [...hist, ...list.filter(w => !hist.includes(w))];
  return list;
}
function render() {
  const titles = {Home: real ? (S.library.length ? "Your Wallpapers" : "Featured Wallpapers") : "Trending Wallpapers", Favorites:"Your Favorites",
                  History:"Recently Used", "Live Wallpapers":"All Live Wallpapers"};
  $("#section-title").textContent = titles[page] || page;
  $("#hero").classList.toggle("hidden", page !== "Home");
  const list = visible();
  const pending = list.filter(w => w.type === "remote" && !dl[w.id]);
  $("#dl-all").classList.toggle("hidden", !real || !pending.length);
  $("#dl-all").textContent = `⬇ Download all (${pending.length})`;
  $("#wallpaper-grid").innerHTML = list.map(w => `
    <article class="wall-card ${selected === w.id ? "selected" : ""} ${S.playing && S.current === w.id ? "playing" : ""}" data-id="${esc(w.id)}">
      <div class="wall-art ${w.thumb ? "has-thumb" : ""}" style="${artStyle(w)}">${w.thumb ? "" : `<span class="glyph">${esc(w.glyph || GLYPH[w.type])}</span>`}<span class="live-badge">${w.type === "remote" ? badgeText(w) : (S.playing && S.current === w.id ? "● NOW" : "LIVE")}</span></div>
      <div class="wall-info"><div><b title="${esc(w.name)}">${esc(w.name)}</b><small>${esc(w.cat)} · ${TYPE[w.type]}</small></div>
            ${w.type === "remote" ? "" : `<div class="card-actions"><button class="heart ${w.fav ? "on" : ""}" data-fav="${esc(w.id)}" aria-label="Toggle favorite">${w.fav ? "♥" : "♡"}</button><button class="dots" data-dots="${esc(w.id)}" aria-label="More options" title="More options">⋮</button></div>`}</div>
    </article>`).join("") ||
    `<p class="empty">${real && !S.library.length ? "✿ Nothing here yet.<br>Press <b>＋ Add</b> to import a video, GIF, image, folder, HTML file or web page." : "No wallpapers found."}</p>`;
  renderPreview();
}
const badgeText = w => dl[w.id] ? (dl[w.id].pct > 0 ? `⬇ ${dl[w.id].pct}%` : "⬇ …") : "⬇ GET";
function applyLabel(w) {
  if (!w || w.type !== "remote") return "✓ &nbsp; Apply Wallpaper";
  return dl[w.id] ? `⬇ &nbsp; ${esc(dl[w.id].text || "Downloading…")}` : "⬇ &nbsp; Download &amp; Add";
}
function renderPreview() {
  const w = byId(selected), art = $("#preview-art");
  art.classList.toggle("has-thumb", !!(w && w.thumb));
  if (w) {
    art.style.cssText = artStyle(w);
    art.querySelector(".preview-scene").textContent = w.glyph || GLYPH[w.type];
    art.querySelector(".preview-orb").style.background = `radial-gradient(circle at 35% 30%,#fff,${w.orb || "#a8caff"} 55%,#20152f)`;
    art.querySelector(".preview-label").textContent = w.name.toUpperCase();
  } else {
    art.style.cssText = ""; art.querySelector(".preview-label").textContent = "SELECT A WALLPAPER";
  }
  $("#selected-name").textContent = w ? w.name : "No wallpaper selected";
  $("#selected-desc").textContent = w ? `${w.desc} · ${w.cat}` : "Pick one from the library";
  const remote = !!(w && w.type === "remote");
  $("#apply").innerHTML = applyLabel(w); $("#apply").disabled = !!(w && dl[w.id]);
  $("#favorite").classList.toggle("hidden", remote);
  $("#favorite").innerHTML = w && w.fav ? "♥ &nbsp; Remove from Favorites" : "☆ &nbsp; Add to Favorites";
  const cur = byId(S.current), np = $("#np-art");
  np.classList.toggle("has-thumb", !!(cur && cur.thumb));
  np.style.backgroundImage = cur && cur.thumb ? `url(${cur.thumb})` : "";
  np.textContent = cur && cur.thumb ? "" : "影";
  $("#np-title").textContent = cur ? "Keep watching..." : "Keep watching...";
  $("#np-sub").textContent = cur ? cur.name : "Your next desktop vibe awaits.";
  const s = S.settings;
  $("#playback").value = s.playback; $("#quality").value = s.perf; $("#sound").checked = !!s.sound;
  document.body.classList.toggle("reduce", s.animations === false);
}
function applyBanner() {
  const el = $("#hero-art");
  const art = S.banner || "assets/hero-anime.jpg";
  el.classList.add("has-art");
  el.style.backgroundImage = `url("${art}")`;
}
function applyState(st) {
  const keep = selected;
  S = {...S, ...st};
  selected = byId(keep) ? keep : (byId(S.current) ? S.current : (S.library[0] || {}).id || null);
  if (st.status) setStatus(st.status.text, st.status.kind);
  if (st.stats) $("#stats").textContent = st.stats;
  applyBanner(); render();
}

/* ---------- status / toasts ---------- */
function setStatus(text, kind) {
  $("#status-text").textContent = text; $("#status").textContent = text;
  for (const id of ["#dot", "#side-dot"]) $(id).className = "online-dot dot-" + kind;
  $("#side-text").textContent = kind === "playing" ? "Wallpaper active" : kind === "paused" ? "Paused" : "All systems ready";
  const was = S.playing; S.playing = kind === "playing" || kind === "paused";
  if (was !== S.playing) render();
}
let toastTimer;
function toast(msg, ms = 6000) {
  const t = $("#toast"); t.textContent = msg; t.classList.remove("hidden");
  clearTimeout(toastTimer); toastTimer = setTimeout(() => t.classList.add("hidden"), ms);
}
window.onStatus = setStatus;
window.onStats = t => { $("#stats").textContent = t; };
window.onState = applyState;
window.onThumb = (id, uri) => { const w = byId(id); if (w) { w.thumb = uri; render(); } };
window.toast = toast;
window.onDownload = (id, pct, text) => {
  if (pct < 0) { delete dl[id]; if (!S.library.some(x=>x.id===id)) hideLoading(); return render(); }
  dl[id] = {pct, text};
  if (!$("#loading").classList.contains("hidden")) $("#loading-message").textContent = text || "Loading wallpaper…";
  const badge = document.querySelector(`[data-id="${CSS.escape(id)}"] .live-badge`);
  if (badge) badge.textContent = badgeText({id});
  if (selected === id) $("#apply").innerHTML = applyLabel({type: "remote", id});
};
window.onFeatThumb = (id, uri) => { const w = FEATURED.find(f => f.id === id); if (w) { w.thumb = uri; render(); } };
window.onDownloaded = async (id, name) => {
  hideLoading(); selected = id; render();
  toast(`Downloaded ${name}. Applying to desktop…`, 3500);
  await doApply(id);
};

/* ---------- actions ---------- */
function downloadItem(w) {
  if (!real) return toast("Run the Centi Wallpapers app to download wallpapers.", 3500);
  if (dl[w.id]) return;
  dl[w.id] = {pct: 0, text: "Starting…"}; render();
  api().download_featured(w.id, w.url, w.name, w.cat);
}
async function doApply(id) {
  const w = byId(id);
  if (!w) return toast("Select a wallpaper first.", 3000);
  if (w.type === "remote") return downloadItem(w);
  if (!real) return ($("#status").textContent = `${w.name} selected — run the Centi Wallpapers app to apply it.`);
  showLoading("Changing wallpaper", `Loading “${w.name}” on your desktop…`);
  try {
    const r = await api().apply(id);
    if (!r.ok) { hideLoading(); toast(r.error); if (r.need_mpv) openSettings(); return; }
    S.current = id; if (r.history) S.history = r.history; paused = false; $("#pause").innerHTML = "❚❚ &nbsp; Pause"; render();
    setTimeout(hideLoading, 1800);
  } catch(e) { hideLoading(); toast("Wallpaper could not be changed: " + (e.message || e)); }
}
async function toggleFav(id) {
  const w = byId(id); if (!w || w.type === "remote") return;
  w.fav = real ? await api().toggle_fav(id) : !w.fav;
  render();
}
function select(id) { selected = id; render(); const w = byId(id); if (w) $("#status").textContent = "Previewing " + w.name; }
function closeMenus() { $("#ctx").classList.add("hidden"); }
function showMenu(items, x, y) {
  const m = $("#ctx");
  m.innerHTML = items.map((it, i) => it === "-" ? "<hr>" : `<button data-i="${i}">${it[0]}</button>`).join("");
  m.classList.remove("hidden");
  m.style.left = Math.min(x, innerWidth - 230) + "px"; m.style.top = Math.min(y, innerHeight - 40 - items.length * 34) + "px";
  m.onclick = e => { const b = e.target.closest("[data-i]"); if (b) { closeMenus(); items[b.dataset.i][1](); } };
}
/* ---------- three-dot menu: rename / remove ---------- */
function openCardMenu(id, btn) {
  const r = btn.getBoundingClientRect();
  showMenu([["✎  Rename", () => renameWallpaper(id)], "-", ["✕  Remove from app", () => removeWallpaper(id)]],
           Math.max(8, r.right - 200), r.bottom + 6);
}
function renameWallpaper(id) {
  const w = byId(id); if (!w) return;
  openModal(`<h3>Rename wallpaper</h3><p>This only changes the name shown in the app. Your video file is not renamed.</p>
    <input type="text" id="rename-in" maxlength="80" value="${esc(w.name)}">
    <div class="actions"><button class="btn" id="m-cancel">Cancel</button><button class="btn go" id="m-ok">Save</button></div>`);
  const go = async () => {
    const name = $("#rename-in").value.trim(); closeModal();
    if (!name || name === w.name) return;
    if (real) applyState(await api().rename(id, name)); else { w.name = name; render(); }
  };
  $("#m-cancel").onclick = closeModal; $("#m-ok").onclick = go;
  $("#rename-in").addEventListener("keydown", e => { if (e.key === "Enter") go(); });
  setTimeout(() => { const i = $("#rename-in"); i.focus(); i.select(); }, 50);
}
function removeWallpaper(id) {
  const w = byId(id); if (!w) return;
  openModal(`<h3>Remove wallpaper?</h3><p><b>${esc(w.name)}</b> will be removed from Centi Wallpapers. The video file on your PC is not deleted.</p>
    <div class="actions"><button class="btn" id="m-cancel">Cancel</button><button class="btn go" id="m-ok">Remove</button></div>`);
  $("#m-cancel").onclick = closeModal;
  $("#m-ok").onclick = async () => {
    closeModal();
    if (real) applyState(await api().remove(id)); else { S.library = S.library.filter(x => x.id !== id); if (selected === id) selected = null; render(); }
  };
}
const need = f => (...a) => real ? f(...a) : toast("Run the Centi Wallpapers app to use this.", 3000);

/* ---------- modals ---------- */
function openModal(html) { const m = $("#modal"); m.innerHTML = `<div class="modal">${html}</div>`; m.classList.remove("hidden"); }
function closeModal() { $("#modal").classList.add("hidden"); }
$("#modal").addEventListener("mousedown", e => { if (e.target.id === "modal") closeModal(); });
function askUrl(kind, cat) {
  const web = kind === "web";
  openModal(`<h3>${web ? "Web page / web app" : "Video URL"}</h3><p>${web ? "Any website or web app becomes your wallpaper (https://…)." : "Direct video link, or a YouTube link (needs yt-dlp installed)."}</p>
    <input type="text" id="url-in" placeholder="https://" autofocus><div class="actions"><button class="btn" id="m-cancel">Cancel</button><button class="btn go" id="m-ok">Add</button></div>`);
  const go = async () => { const v = $("#url-in").value; closeModal(); applyState(await api().add_url(kind, v, cat)); };
  $("#m-cancel").onclick = closeModal; $("#m-ok").onclick = go;
  $("#url-in").addEventListener("keydown", e => { if (e.key === "Enter") go(); });
  setTimeout(() => $("#url-in").focus(), 50);
}
function openAbout() {
  openModal(`<h3>✦ Centi Wallpapers</h3><p>GPU-decoded live wallpapers with near-zero CPU/GPU use. Videos, GIFs, images, slideshows, HTML files and web pages.<br><br>The wallpaper pauses automatically when you maximize an app, lock the screen, or (optionally) run on battery.</p>
   <div class="actions"><button class="btn" id="m-quit">Quit app</button><button class="btn go" id="m-ok">Close</button></div>`);
  $("#m-ok").onclick = closeModal; $("#m-quit").onclick = () => real ? api().quit_app() : closeModal();
}
function openSettings() {
  const s = S.settings;
  const rows = [["pause_fullscreen","Pause when an app covers the desktop"],["pause_lock","Pause when the screen is locked"],
    ["pause_battery","Pause on battery power"],["mute_in_apps","Silence sound while I'm using apps"],
    ["animations","Animations"],["autostart","Start with Windows"]];
  openModal(`<h3>⚙ Settings</h3>` + rows.map(([k, t]) =>
    `<div class="setting-row"><label>${t}</label><label class="switch"><input type="checkbox" data-k="${k}" ${s[k] ? "checked" : ""}><span></span></label></div>`).join("") +
    `<div class="setting-row"><label>Volume</label><input type="range" min="0" max="100" value="${s.volume}" id="set-vol"></div>
     <div class="setting-row"><label>Scaling</label><select id="set-scale"><option>Fill</option><option>Fit</option><option>Stretch</option></select></div>
     <div class="setting-row"><label>Download quality</label><select id="set-dlq"><option value="HD">HD (1080p, small)</option><option value="4K">4K (large)</option></select></div>
     <div class="actions"><button class="btn go" id="m-ok">Done</button></div>`);
  $("#set-scale").value = s.scale; $("#set-dlq").value = s.dl_quality || "HD";
  const set = (k, v) => { S.settings[k] = v; if (real) api().set_setting(k, v); };
  $("#modal").querySelectorAll("[data-k]").forEach(i => i.onchange = () => { set(i.dataset.k, i.checked); if (i.dataset.k === "animations") renderPreview(); });
  $("#set-vol").oninput = e => set("volume", +e.target.value);
  $("#set-scale").onchange = e => set("scale", e.target.value);
  $("#set-dlq").onchange = e => set("dl_quality", e.target.value);
  $("#m-ok").onclick = closeModal;
}

/* ---------- wallpaper loading overlay ---------- */
function showLoading(title, message) { $("#loading-title").textContent=title; $("#loading-message").textContent=message; $("#loading").classList.remove("hidden"); }
function hideLoading() { $("#loading").classList.add("hidden"); }

/* ---------- events ---------- */
const grid = $("#wallpaper-grid");
grid.addEventListener("click", e => {
  const d = e.target.closest("[data-dots]"); if (d) { e.stopPropagation(); return openCardMenu(d.dataset.dots, d); }
  const f = e.target.closest("[data-fav]"); if (f) return toggleFav(f.dataset.fav);
  const c = e.target.closest("[data-id]"); if (c) select(c.dataset.id);
});
grid.addEventListener("dblclick", e => { const c = e.target.closest("[data-id]"); if (c && !e.target.closest("[data-fav],[data-dots]")) { select(c.dataset.id); doApply(c.dataset.id); } });
grid.addEventListener("contextmenu", e => {
  const c = e.target.closest("[data-id]"); if (!c) return; e.preventDefault();
  const id = c.dataset.id; select(id);
  if (byId(id).type === "remote") return showMenu([["⬇  Download & add to library", () => doApply(id)]], e.clientX, e.clientY);
  showMenu([["▶  Set wallpaper", () => doApply(id)], ["♥  Toggle favorite", () => toggleFav(id)], ["✎  Rename", () => renameWallpaper(id)], "-",
    ...CATS.map(k => [`Move to ${k}`, need(async () => { await api().set_category(id, k); byId(id).cat = k; render(); })]), "-",
    ["✕  Remove from library", need(async () => { applyState(await api().remove(id)); })]], e.clientX, e.clientY);
});
document.addEventListener("click", e => { if (!e.target.closest("#ctx") && !e.target.closest("#btn-add")) closeMenus(); });
document.addEventListener("keydown", e => { if (e.key === "Escape") { closeMenus(); closeModal(); }
  if (e.key === "Enter" && !/INPUT|SELECT|BUTTON/.test(document.activeElement.tagName) && $("#modal").classList.contains("hidden")) doApply(selected); });
$("#nav").addEventListener("click", e => { const b = e.target.closest("[data-page]"); if (!b) return; page = b.dataset.page;
  document.querySelectorAll(".nav-item").forEach(x => x.classList.toggle("active", x === b)); render(); });
$("#favorite").onclick = () => selected && toggleFav(selected);
$("#apply").onclick = () => doApply(selected);
$("#explore").onclick = () => $("#wallpaper-grid").scrollIntoView({behavior: "smooth"});
$("#dl-all").onclick = async () => {
  const items = visible().filter(w => w.type === "remote" && !dl[w.id]);
  if (!items.length) return;
  items.forEach(w => dl[w.id] = {pct: 0, text: "Waiting…"}); render();
  await api().download_all(items.map(({id, url, name, cat}) => ({id, url, name, cat})));
  toast(`Downloading ${items.length} wallpapers in the background…`, 4000);
};
$("#see-all").onclick = () => { page = "Live Wallpapers"; document.querySelectorAll(".nav-item").forEach(x => x.classList.toggle("active", x.dataset.page === page)); render(); };
$("#pause").onclick = need(async () => { paused = await api().toggle_pause(); $("#pause").innerHTML = paused ? "▶ &nbsp; Resume" : "❚❚ &nbsp; Pause"; });
$("#stop").onclick = need(async () => { await api().stop(); });
$("#playback").onchange = e => { S.settings.playback = e.target.value; real && api().set_setting("playback", e.target.value); };
$("#quality").onchange = e => { S.settings.perf = e.target.value; real && api().set_setting("perf", e.target.value); };
$("#sound").onchange = e => { S.settings.sound = e.target.checked; real && api().set_setting("sound", e.target.checked); };
$("#btn-settings").onclick = openSettings;
$("#btn-about").onclick = openAbout;
$("#btn-add").onclick = async e => {
  e.stopPropagation();
  if (!real) return toast("Run the Centi Wallpapers app to add wallpapers.", 3500);
  closeMenus();
  const A = api(), cat = CATS.includes(page) ? page : null;
  try {
    applyState(await A.add_files(cat));
  } catch (err) {
    toast("Could not open the Windows file picker: " + (err?.message || err), 7000);
  }
};

function showUpdateNotice(update) {
  const safeNotes = String(update.notes || "Bug fixes and improvements.").replace(/[&<>"']/g, ch => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[ch]));
  openModal(`<div class="modal-head"><div><div class="eyebrow">CENTI WALLPAPERS UPDATE</div><h2>Version ${update.version} is ready</h2></div><button class="icon-btn" onclick="closeModal()">✕</button></div>
    <p class="muted">You're using version ${update.current}. A newer version is available.</p>
    <div class="update-notes">${safeNotes.replace(/\n/g,"<br>")}</div>
    <div class="modal-actions"><button class="secondary" id="skip-update">Skip this version</button><button class="primary" id="install-update">⬇ Update now</button></div>`);
  $("#skip-update").onclick = async () => { await api().skip_update(update.version); closeModal(); toast(`Skipped version ${update.version}.`); };
  $("#install-update").onclick = async () => {
    const b = $("#install-update"); b.disabled = true; b.textContent = "Preparing update…";
    const result = await api().install_update(update.url);
    if (!result || !result.ok) { b.disabled = false; b.textContent = "⬇ Update now"; toast(result?.error || "Could not start the update.", 7000); }
    else { b.textContent = "Installing…"; toast("Centi Wallpapers is closing to install the update.", 5000); }
  };
}

/* ---------- start ---------- */
async function init() {
  if (started) return; started = true;
  if (api()) {
    real = true; applyState(await api().ready());
    const have = await api().prefetch_featured(FEATURED.map(({id, url, name, cat}) => ({id, url, name, cat})));
    FEATURED.forEach(w => { if (have[w.id]) w.thumb = have[w.id]; }); render();
    try {
      const update = await api().check_update();
      if (update && update.configured && update.available && !update.skipped) showUpdateNotice(update);
    } catch (e) { /* Update checks must never block app startup. */ }
  }
  else { S.library = DEMO; selected = "7"; applyBanner(); render(); }
}
window.addEventListener("pywebviewready", init);
setTimeout(init, 900);
