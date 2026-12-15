"use strict";

// ---------- small helpers ----------

const $ = (sel, root = document) => root.querySelector(sel);

function h(tag, attrs = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") el.className = v;
    else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (v === true) el.setAttribute(k, "");
    else el.setAttribute(k, v);
  }
  for (const kid of kids.flat()) {
    if (kid === null || kid === undefined || kid === false) continue;
    el.append(kid instanceof Node ? kid : document.createTextNode(String(kid)));
  }
  return el;
}

const SVG_NS = "http://www.w3.org/2000/svg";
function closeIcon() {
  const svg = document.createElementNS(SVG_NS, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  const path = document.createElementNS(SVG_NS, "path");
  path.setAttribute("d", "M6 6l12 12M18 6 6 18");
  svg.append(path);
  return svg;
}

function money(n) {
  if (n === null || n === undefined || Number.isNaN(n)) return "—";
  const abs = Math.abs(n);
  if (abs >= 1e6) return "$" + trim(n / 1e6) + "M";
  if (abs >= 1e3) return "$" + trim(n / 1e3) + "K";
  return "$" + Math.round(n);
}
const PLATFORMS = { tiktok: "TikTok", instagram: "Instagram", youtube: "YouTube", x: "X", twitter: "X" };
function platform(p) {
  return PLATFORMS[String(p).toLowerCase()] || p;
}
function trim(n) {
  return (Math.round(n * 10) / 10).toFixed(1).replace(/\.0$/, "");
}
function rate(n) {
  return Number.isInteger(n) ? "$" + n : "$" + n.toFixed(2);
}
function cash(n) {
  return "$" + Number(n || 0).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}
function count(n) {
  return Number(n || 0).toLocaleString("es-ES");
}
function plural(n, one, many) {
  return n === 1 ? `1 ${one}` : `${count(n)} ${many}`;
}
function ago(iso) {
  if (!iso) return "todavía no";
  const min = Math.round((Date.now() - new Date(iso).getTime()) / 60000);
  if (min < 1) return "ahora mismo";
  if (min < 60) return `hace ${min} min`;
  const hours = Math.round(min / 60);
  if (hours < 24) return `hace ${hours} h`;
  return new Date(iso).toLocaleString("es-ES", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
}
function seconds(s) {
  const t = Math.round(s);
  return `${Math.floor(t / 60)}:${String(t % 60).padStart(2, "0")}`;
}
function safeUrl(u) {
  return /^https?:\/\//i.test(String(u || "")) ? u : "#";
}
function shortUrl(u) {
  try {
    const url = new URL(u);
    const path = url.pathname.length > 28 ? url.pathname.slice(0, 27) + "…" : url.pathname;
    return url.host.replace(/^www\./, "") + path;
  } catch {
    return u;
  }
}

let toastTimer;
function toast(text) {
  const el = $("#toast");
  el.textContent = text;
  el.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove("show"), 3200);
}

class AuthError extends Error {}

async function api(path, { json, form, method } = {}) {
  const opts = { method: method || (json || form ? "POST" : "GET"), credentials: "same-origin", headers: {} };
  if (json) {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(json);
  } else if (form) {
    opts.body = form;
  }
  const res = await fetch(path, opts);
  const data = await res.json().catch(() => ({}));
  if (res.status === 401 && path !== "/api/login") {
    showLogin();
    throw new AuthError("Inicia sesión");
  }
  if (!res.ok) throw new Error(data.detail || data.error || "No se ha podido completar. Inténtalo otra vez.");
  return data;
}

function failed(err) {
  if (!(err instanceof AuthError)) toast(err.message);
}

async function busy(button, label, fn) {
  const old = button.textContent;
  button.disabled = true;
  button.textContent = label;
  try {
    return await fn();
  } finally {
    button.disabled = false;
    button.textContent = old;
  }
}

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    const area = h("textarea", { style: "position:fixed;opacity:0" }, text);
    document.body.append(area);
    area.select();
    const ok = document.execCommand("copy");
    area.remove();
    return ok;
  }
}

// ---------- login and routing ----------

function showLogin() {
  $("#shell").hidden = true;
  $("#login").hidden = false;
  $("#password").focus();
}

function showApp() {
  $("#login").hidden = true;
  $("#shell").hidden = false;
  route();
}

$("#login-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const err = $("#login-err");
  err.textContent = "";
  const button = e.submitter || $("#login-form button");
  try {
    await busy(button, "Entrando…", () => api("/api/login", { json: { password: $("#password").value } }));
    $("#password").value = "";
    showApp();
  } catch (ex) {
    err.textContent = ex.message;
  }
});

const SCREENS = { campanas: renderCampaigns, clips: renderClips, ganancias: renderEarnings, ajustes: renderSettings };

function current() {
  const name = location.hash.slice(1);
  return SCREENS[name] ? name : "campanas";
}

function route() {
  if ($("#shell").hidden) return;
  const name = current();
  for (const el of document.querySelectorAll(".screen")) el.hidden = el.id !== name;
  for (const a of document.querySelectorAll(".tabs a")) {
    if (a.getAttribute("href") === "#" + name) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  }
  window.scrollTo(0, 0);
  SCREENS[name]().catch(failed);
}

window.addEventListener("hashchange", route);
document.addEventListener("visibilitychange", () => {
  if (document.visibilityState === "visible" && !$("#shell").hidden) SCREENS[current()]().catch(failed);
});

// ---------- campaigns ----------

const PAGE = 40;
let campaignRows = [];
let campaignShown = PAGE;

async function renderCampaigns() {
  const [rows, status] = await Promise.all([api("/api/campaigns"), api("/api/status")]);
  campaignRows = rows;
  campaignShown = PAGE;
  const last = status.last_cycle;
  const when = last ? `Última búsqueda ${ago(last.at)}.` : "La primera búsqueda está en marcha.";
  $("#camp-sub").textContent = rows.length > 1
    ? `${count(rows.length)} campañas abiertas, las que más pagan arriba. ${when}`
    : rows.length ? `1 campaña abierta. ${when}` : when;
  drawCampaigns();
}

function drawCampaigns() {
  const list = $("#camp-list");
  list.replaceChildren();
  if (!campaignRows.length) {
    list.append(h("div", { class: "empty" },
      h("h2", {}, "Todavía no hay campañas"),
      h("p", {}, "La primera búsqueda tarda unos minutos. Te aviso cuando encuentre las que más pagan.")));
    return;
  }
  for (const row of campaignRows.slice(0, campaignShown)) list.append(campaignCard(row));
  const left = campaignRows.length - campaignShown;
  if (left > 0) {
    list.append(h("button", {
      class: "btn line more", type: "button",
      onclick: () => { campaignShown += PAGE; drawCampaigns(); },
    }, `Ver ${Math.min(left, PAGE)} más`));
  }
}

function budgetOf(row) {
  const d = row.detail || {};
  const total = d.budget || row.budget;
  const left = d.budget_left ?? row.remaining;
  return { total, left };
}

function filmStrip(left, total) {
  const frames = 24;
  const share = Math.max(0, Math.min(1, left / total));
  const on = Math.round(share * frames);
  const strip = h("div", { class: "strip", role: "img", "aria-label": `Queda el ${Math.round(share * 100)} % del presupuesto` });
  for (let i = 0; i < frames; i++) strip.append(h("i", { class: i < on ? "on" : "" }));
  return strip;
}

function campaignCard(row) {
  const d = row.detail || {};
  const r = d.rate || row.rate;
  const { total, left } = budgetOf(row);
  const chips = [];
  if (d.category) chips.push(h("span", { class: "chip" }, d.category));
  if (d.max_payout) chips.push(h("span", { class: "chip" }, `Hasta ${money(d.max_payout)} por clip`));
  for (const p of d.platforms || []) chips.push(h("span", { class: "chip" }, platform(p)));
  if (total && left !== null && left !== undefined && left / total < 0.2) {
    chips.push(h("span", { class: "chip warn" }, "Se acaba pronto"));
  }

  const card = h("article", { class: "camp" });
  const remove = (text) => {
    card.remove();
    campaignRows = campaignRows.filter((x) => x.key !== row.key);
    toast(text);
  };
  card.append(
    h("div", { class: "camp-head" },
      h("span", { class: "tag" }, h("b", {}, rate(r)), h("small", {}, "por 1.000 visitas")),
      h("h2", {}, row.title)),
    h("button", {
      class: "x", type: "button", "aria-label": "Descartar", title: "Descartar",
      onclick: () => api(`/api/campaigns/${row.key}/dismiss`, { method: "POST" })
        .then(() => remove("Campaña descartada")).catch(failed),
    }, closeIcon()),
  );
  if (total && left !== null && left !== undefined) {
    card.append(filmStrip(left, total),
      h("p", { class: "budget" }, h("b", {}, `quedan ${money(left)}`), ` de ${money(total)}`));
  } else {
    card.append(h("p", { class: "budget" }, "Presupuesto sin publicar"));
  }
  if (chips.length) card.append(h("div", { class: "chips" }, chips));
  card.append(h("div", { class: "row" },
    h("a", { class: "btn line", href: safeUrl(row.url), target: "_blank", rel: "noopener" }, "Abrir y apuntarme"),
    h("button", {
      class: "btn", type: "button",
      onclick: (e) => busy(e.currentTarget, "Guardando…",
        () => api(`/api/campaigns/${row.key}/joined`, { method: "POST" }))
        .then(() => { remove("Hecho. Te aviso cuando sus clips estén listos."); refreshBadge(); })
        .catch(failed),
    }, "Ya me he apuntado"),
  ));
  return card;
}

// ---------- clips ----------

const STATUS = {
  joined: { pill: "En cola", cls: "busy", spin: true },
  processing: { pill: "Trabajando", cls: "busy", spin: true },
  needs_join: { pill: "Falta apuntarte", cls: "" },
  needs_session: { pill: "Falta conectar", cls: "" },
  no_material: { pill: "Sin vídeo", cls: "" },
  error: { pill: "Ha fallado", cls: "bad" },
};
let pollTimer;

async function renderClips() {
  const groups = await api("/api/clips");
  const list = $("#clip-list");
  list.replaceChildren();
  updateBadge(groups);
  if (!groups.length) {
    list.append(h("div", { class: "empty" },
      h("h2", {}, "Aún no hay clips"),
      h("p", {}, "En Campañas, apúntate a una y pulsa «Ya me he apuntado». Yo preparo los clips y te aviso.")));
  }
  for (const g of groups) list.append(clipGroup(g));
  clearTimeout(pollTimer);
  if (groups.some((g) => g.status === "processing" || g.status === "joined")) {
    pollTimer = setTimeout(() => { if (current() === "clips") renderClips().catch(failed); }, 20000);
  }
}

function clipGroup(g) {
  const st = STATUS[g.status];
  const pending = g.clips.filter((c) => !c.post_url).length;
  let pill;
  if (st) {
    pill = h("span", { class: `pill ${st.cls}` }, st.spin ? h("span", { class: "spin", "aria-hidden": "true" }) : null, st.pill);
  } else if (g.clips.length) {
    pill = h("span", { class: "pill ok" }, pending ? plural(pending, "por publicar", "por publicar") : "Todo publicado");
  }
  const section = h("section", { class: "group" },
    h("div", { class: "group-head" }, h("h2", {}, g.title), pill));
  if (st && g.status_msg) section.append(h("p", { class: "msg" }, g.status_msg));
  if (g.rules && g.rules.some((r) => r.paid)) {
    section.append(h("p", { class: "warn" },
      "Ojo: alguna regla habla de pagar promoción, anuncios o visitas. Léelas antes de pagar a TikTok."));
  }

  if (g.clips.length) {
    const grid = h("div", { class: "grid" });
    g.clips.forEach((c, i) => {
      grid.append(h("button", {
        class: "tile", type: "button", "aria-label": `Ver clip ${i + 1} de ${g.title}, ${seconds(c.duration)}`,
        onclick: () => openClip(g, c),
      },
      h("video", { src: `${c.url}#t=0.1`, preload: "metadata", muted: true, playsinline: true, "aria-hidden": "true" }),
      h("span", { class: "dur" }, seconds(c.duration)),
      c.post_url ? h("span", { class: "done" }, "Publicado") : null));
    });
    section.append(grid);
  }

  section.append(rulesBlock(g));

  const actions = [];
  if (g.status === "needs_join") {
    actions.push(h("a", { class: "btn line", href: safeUrl(g.url), target: "_blank", rel: "noopener" }, "Abrir campaña"));
    actions.push(h("button", {
      class: "btn", type: "button",
      onclick: (e) => busy(e.currentTarget, "Guardando…", () => api(`/api/campaigns/${g.key}/joined`, { method: "POST" }))
        .then(() => renderClips()).catch(failed),
    }, "Ya me he apuntado"));
  }
  if (g.status === "error") {
    actions.push(h("button", {
      class: "btn", type: "button",
      onclick: (e) => busy(e.currentTarget, "Reintentando…", () => api(`/api/campaigns/${g.key}/joined`, { method: "POST" }))
        .then(() => renderClips()).catch(failed),
    }, "Reintentar"));
  }
  if (g.status === "needs_session") {
    actions.push(h("button", { class: "btn", type: "button", onclick: () => { location.hash = "#ajustes"; } }, "Conectar cuenta"));
  }
  if (g.clips.length && !["joined", "processing"].includes(g.status)) {
    actions.push(h("button", {
      class: "btn line", type: "button",
      onclick: (e) => busy(e.currentTarget, "Guardando…",
        () => api(`/api/campaigns/${g.key}/redo`, { json: { subtitles: !g.subtitles } }))
        .then(() => renderClips()).catch(failed),
    }, g.subtitles ? "Rehacer sin subtítulos" : "Rehacer con subtítulos"));
  }
  if (["no_material", "needs_join", "error", "ready"].includes(g.status)) {
    actions.push(h("button", { class: "btn line", type: "button", onclick: () => openMaterial(g) },
      g.status === "ready" ? "Más clips con otro vídeo" : "Añadir vídeo"));
  }
  if (actions.length) section.append(h("div", { class: "row" }, actions));
  return section;
}

function rulesBlock(g) {
  const read = (label) => h("button", {
    class: "btn line", type: "button",
    onclick: (e) => busy(e.currentTarget, "Leyendo…", () => api(`/api/campaigns/${g.key}/rules`, { method: "POST" }))
      .then(() => renderClips()).catch(failed),
  }, label);
  if (!g.rules) {
    return h("div", { class: "rules" }, h("p", { class: "msg" }, "Aún no he leído las reglas."),
      h("div", { class: "row" }, read("Leer reglas")));
  }
  if (!g.rules.length) {
    return h("div", { class: "rules" }, h("p", { class: "msg" }, "No he encontrado las reglas en la página."),
      h("div", { class: "row" },
        h("a", { class: "btn line", href: safeUrl(g.url), target: "_blank", rel: "noopener" }, "Abrir campaña"),
        read("Leer otra vez")));
  }
  const paid = g.rules.some((r) => r.paid);
  return h("details", { class: "rules" },
    h("summary", {}, `Reglas de la campaña (${g.rules.length})`),
    paid ? null : h("p", { class: "msg" }, "Ninguna regla habla de promoción pagada. Si vas a pagar, pregunta antes a la campaña."),
    h("ol", {}, g.rules.map((r) => h("li", { class: r.paid ? "paid" : null }, r.text))));
}

function updateBadge(groups) {
  const n = groups.reduce((acc, g) => acc + g.clips.filter((c) => !c.post_url).length, 0);
  const badge = $("#clip-badge");
  badge.hidden = n === 0;
  badge.textContent = n > 99 ? "99+" : String(n);
  badge.setAttribute("aria-label", `${n} por publicar`);
}

function refreshBadge() {
  api("/api/clips").then(updateBadge).catch(() => {});
}

function sheet(title, ...body) {
  const dlg = h("dialog", { class: "sheet", "aria-label": title },
    h("div", { class: "grab", "aria-hidden": "true" }),
    h("div", { class: "sheet-head" },
      h("h2", {}, title),
      h("button", { class: "x", type: "button", "aria-label": "Cerrar", onclick: () => dlg.close() }, closeIcon())),
    ...body);
  dlg.addEventListener("close", () => dlg.remove());
  dlg.addEventListener("click", (e) => {
    const r = dlg.getBoundingClientRect();
    const inside = e.clientX >= r.left && e.clientX <= r.right && e.clientY >= r.top && e.clientY <= r.bottom;
    if (e.target === dlg && !inside) dlg.close();
  });
  document.body.append(dlg);
  dlg.showModal();
  return dlg;
}

function openClip(g, c) {
  let file = null;
  const name = `${g.title.replace(/[^\w\- ]+/g, "").trim().replace(/\s+/g, "-").toLowerCase() || "clip"}-${c.id}.mp4`;

  const download = h("a", { class: "btn line", href: c.url, download: name }, "Descargar");
  const share = h("button", {
    class: "btn", type: "button",
    onclick: async () => {
      const copied = copyText(c.caption || "");
      if (file && navigator.canShare && navigator.canShare({ files: [file] })) {
        try {
          await navigator.share({ files: [file] });
          if (await copied) toast("Texto copiado: pégalo al publicar.");
        } catch (err) {
          if (err.name !== "AbortError") toast("No se ha podido compartir. Usa Descargar.");
        }
      } else {
        download.click();
        if (await copied) toast("Descargando. Texto copiado: pégalo al publicar.");
      }
    },
  }, "Compartir");
  // iPhone only lets a page share right after a tap, so the video is fetched first
  // and the button turns on once it is ready.
  if (navigator.canShare) {
    share.disabled = true;
    share.textContent = "Preparando…";
    fetch(c.url, { credentials: "same-origin" })
      .then((r) => (r.ok ? r.blob() : null))
      .then((blob) => { if (blob) file = new File([blob], name, { type: "video/mp4" }); })
      .catch(() => {})
      .finally(() => { share.disabled = false; share.textContent = "Compartir"; });
  }

  const form = h("form", { hidden: true },
    h("label", { class: "field" }, "Enlace del post",
      h("input", { type: "url", name: "url", inputmode: "url", placeholder: "https://www.tiktok.com/@tu-cuenta/video/…", required: true })),
    h("button", { class: "btn", type: "submit", style: "width:100%" }, "Guardar enlace"));
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const url = form.elements.url.value.trim();
    try {
      await busy(e.submitter, "Guardando…", () => api(`/api/clips/${c.id}/posted`, { json: { url } }));
      dlg.close();
      toast("Enlace guardado. Apunta sus visitas en Ganancias.");
      renderClips().catch(failed);
    } catch (err) {
      failed(err);
    }
  });

  const posted = c.post_url
    ? null
    : h("button", {
      class: "btn line", type: "button",
      onclick: (e) => { e.currentTarget.hidden = true; form.hidden = false; form.elements.url.focus(); },
    }, "He publicado");
  const postedNote = c.post_url
    ? h("p", { class: "posted-ok" }, "Publicado en ", h("a", { href: safeUrl(c.post_url), target: "_blank", rel: "noopener" }, shortUrl(c.post_url)))
    : null;

  const dlg = sheet(`Clip de ${g.title}`,
    h("video", { src: c.url, controls: true, playsinline: true, autoplay: true }),
    h("p", { class: "caption" }, c.caption || c.text),
    h("div", { class: "row" }, share,
      h("button", {
        class: "btn line", type: "button",
        onclick: async () => toast((await copyText(c.caption || "")) ? "Texto copiado" : "No se ha podido copiar"),
      }, "Copiar texto")),
    h("div", { class: "row" }, download, posted),
    postedNote, form);
}

function openMaterial(g) {
  const err = h("p", { class: "err", role: "alert" });
  const form = h("form", {},
    h("label", { class: "field" }, "Enlace del vídeo",
      h("input", { type: "url", name: "url", inputmode: "url", placeholder: "YouTube, Drive, Dropbox, TikTok…" })),
    h("span", { class: "or" }, "o"),
    h("label", { class: "field file-pick" }, "Un vídeo de tu móvil",
      h("input", { type: "file", name: "video", accept: "video/*" })),
    err,
    h("button", { class: "btn", type: "submit", style: "width:100%" }, "Hacer clips"));
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    err.textContent = "";
    const data = new FormData(form);
    const video = form.elements.video.files[0];
    if (!video) data.delete("video");
    if (!video && !String(data.get("url")).trim()) {
      err.textContent = "Pega un enlace o elige un vídeo.";
      return;
    }
    const button = e.submitter;
    button.disabled = true;
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `/api/campaigns/${g.key}/material`);
    xhr.upload.onprogress = (ev) => {
      if (ev.lengthComputable) button.textContent = `Subiendo… ${Math.round((ev.loaded / ev.total) * 100)} %`;
    };
    xhr.onload = () => {
      button.disabled = false;
      button.textContent = "Hacer clips";
      if (xhr.status === 401) return showLogin();
      if (xhr.status >= 400) {
        let msg = "No se ha podido enviar.";
        try { msg = JSON.parse(xhr.responseText).detail || msg; } catch {}
        err.textContent = msg;
        return;
      }
      dlg.close();
      toast("Recibido. Te aviso cuando los clips estén listos.");
      renderClips().catch(failed);
    };
    xhr.onerror = () => {
      button.disabled = false;
      button.textContent = "Hacer clips";
      err.textContent = "Se ha cortado la conexión. Inténtalo otra vez.";
    };
    button.textContent = video ? "Subiendo…" : "Enviando…";
    xhr.send(data);
  });
  const dlg = sheet(`Vídeo para ${g.title}`,
    h("p", { class: "note" }, "Usa el vídeo original de la campaña (el que te dan para recortar). Saco los mejores momentos con subtítulos."),
    form);
}

// ---------- earnings ----------

async function renderEarnings() {
  const data = await api("/api/earnings");
  const box = $("#earn");
  box.replaceChildren();
  const net = data.rows.reduce((acc, r) => acc + r.net, 0);
  const fee = Math.round(data.fee * 100);
  box.append(h("div", { class: "total" },
    h("span", { class: "big" }, cash(net)),
    h("p", {}, `estimado, ya restada la comisión del ${fee} %`)));
  if (!data.posts.length) {
    box.append(h("div", { class: "empty" },
      h("h2", {}, "Sin posts todavía"),
      h("p", {}, "Cuando publiques un clip, pulsa «He publicado» y pega el enlace. Aquí verás lo que llevas.")));
    return;
  }
  const byCampaign = h("div", { class: "block" }, h("h2", {}, "Por campaña"));
  for (const r of data.rows) {
    byCampaign.append(h("div", { class: "line-item" },
      h("b", {}, r.campaign), h("span", { class: "num" }, cash(r.net)),
      h("span", { class: "sub" }, `${plural(r.posts, "post", "posts")}, ${plural(r.views, "visita", "visitas")}`)));
  }
  const list = h("ul", { class: "posts" });
  for (const p of data.posts) {
    const input = h("input", { type: "number", inputmode: "numeric", min: "0", step: "1", value: String(p.views) });
    input.addEventListener("keydown", (e) => { if (e.key === "Enter") input.blur(); });
    input.addEventListener("change", () => {
      api(`/api/posts/${p.id}/views`, { json: { views: Math.max(0, parseInt(input.value || "0", 10)) } })
        .then(() => { toast("Visitas guardadas"); return renderEarnings(); })
        .catch(failed);
    });
    list.append(h("li", {},
      h("a", { href: safeUrl(p.url), target: "_blank", rel: "noopener" }, shortUrl(p.url)),
      h("label", {}, "Visitas", input),
      h("span", { class: "meta" }, `${p.campaign}, ${rate(p.rate)} por 1.000`)));
  }
  box.append(byCampaign, h("div", { class: "block" }, h("h2", {}, "Tus posts"), list),
    h("p", { class: "fine" }, "Copia las visitas que ves en cada red. Content Rewards paga con sus propios datos, así que esto es una estimación."));
}

// ---------- settings ----------

const isIOS = /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
const standalone = window.matchMedia("(display-mode: standalone)").matches || navigator.standalone === true;

async function renderSettings() {
  const status = await api("/api/status");
  const box = $("#settings");
  box.replaceChildren(crSection(status), await pushSection(), filterSection(status.filters), stateSection(status));
}

function crSection(status) {
  const section = h("section", { class: "set" }, h("h2", {}, "Cuenta de Content Rewards"));
  const connected = status.session;
  section.append(h("p", {}, "Con tu sesión puedo ver los vídeos de las campañas a las que te apuntas. Nunca me apunto ni publico nada por ti."));
  section.append(h("div", { class: "state" },
    h("span", { class: `dot ${connected ? "ok" : "bad"}`, "aria-hidden": "true" }),
    connected ? "Conectada" : "Sin conectar"));

  const err = h("p", { class: "err", role: "alert" });
  const emailForm = h("form", {},
    h("label", { class: "field" }, "Tu email de Content Rewards",
      h("input", { type: "email", name: "email", autocomplete: "email", required: true })),
    h("button", { class: "btn", type: "submit" }, "Enviar código"));
  const codeForm = h("form", { hidden: true },
    h("label", { class: "field" }, "Código del email",
      h("small", {}, "Te ha llegado un código de 6 cifras."),
      h("input", { type: "text", name: "code", inputmode: "numeric", autocomplete: "one-time-code", maxlength: "6", required: true })),
    h("button", { class: "btn", type: "submit" }, "Conectar"));

  emailForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    err.textContent = "";
    try {
      await busy(e.submitter, "Enviando…", () => api("/api/cr/send-code", { json: { email: emailForm.elements.email.value.trim() } }));
      emailForm.hidden = true;
      codeForm.hidden = false;
      codeForm.elements.code.focus();
    } catch (ex) {
      if (!(ex instanceof AuthError)) err.textContent = ex.message;
    }
  });
  codeForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    err.textContent = "";
    try {
      const res = await busy(e.submitter, "Conectando…", () => api("/api/cr/verify", { json: { code: codeForm.elements.code.value.trim() } }));
      if (!res.ok) {
        err.textContent = "Ese código no ha funcionado. Revisa el email o pide otro.";
        return;
      }
      toast("Cuenta conectada");
      renderSettings().catch(failed);
    } catch (ex) {
      if (!(ex instanceof AuthError)) err.textContent = ex.message;
    }
  });

  if (connected) {
    emailForm.hidden = true;
    section.append(h("button", {
      class: "btn line", type: "button",
      onclick: (e) => { e.currentTarget.remove(); emailForm.hidden = false; },
    }, "Volver a conectar"));
  }
  section.append(emailForm, codeForm, err);
  return section;
}

function swReady() {
  const wait = new Promise((resolve) => setTimeout(() => resolve(null), 4000));
  return Promise.race([navigator.serviceWorker.ready, wait]).catch(() => null);
}

function vapidKey(b64) {
  const pad = "=".repeat((4 - (b64.length % 4)) % 4);
  const raw = atob((b64 + pad).replace(/-/g, "+").replace(/_/g, "/"));
  return Uint8Array.from(raw, (ch) => ch.charCodeAt(0));
}

async function pushSection() {
  const section = h("section", { class: "set" }, h("h2", {}, "Avisos"));
  const supported = "serviceWorker" in navigator && "PushManager" in window && "Notification" in window;
  if (!supported) {
    section.append(h("p", {}, isIOS && !standalone
      ? "En iPhone, primero añade Clipbot a tu pantalla de inicio: toca Compartir y luego «Añadir a pantalla de inicio». Abre Clipbot desde ese icono y vuelve aquí."
      : "Este navegador no permite avisos. Abre Clipbot en Safari (iPhone) o Chrome."));
    return section;
  }
  section.append(h("p", {}, "Te aviso cuando haya campañas nuevas que paguen bien y cuando tus clips estén listos."));
  const reg = await swReady();
  const sub = reg ? await reg.pushManager.getSubscription().catch(() => null) : null;
  const on = Boolean(sub) && Notification.permission === "granted";
  section.append(h("div", { class: "state" },
    h("span", { class: `dot ${on ? "ok" : ""}`, "aria-hidden": "true" }), on ? "Activados en este móvil" : "Desactivados"));
  if (Notification.permission === "denied") {
    section.append(h("p", {}, "Has bloqueado los avisos. Actívalos en los ajustes del móvil, en Notificaciones, Clipbot."));
    return section;
  }
  if (on) {
    section.append(h("button", {
      class: "btn line", type: "button",
      onclick: (e) => busy(e.currentTarget, "Enviando…", () => api("/api/push/test", { method: "POST" }))
        .then((r) => toast(r.sent ? "Aviso enviado" : "No ha llegado a ningún móvil. Vuelve a activarlos."))
        .catch(failed),
    }, "Probar aviso"));
  } else {
    section.append(h("button", {
      class: "btn", type: "button",
      onclick: (e) => busy(e.currentTarget, "Activando…", async () => {
        const perm = await Notification.requestPermission();
        if (perm !== "granted") throw new Error("Sin permiso no puedo avisarte.");
        const { key } = await api("/api/push/key");
        const r = await swReady();
        if (!r) throw new Error("No he podido activar los avisos. Recarga la app e inténtalo otra vez.");
        const s = await r.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: vapidKey(key) });
        await api("/api/push/subscribe", { json: s.toJSON() });
      }).then(() => { toast("Avisos activados"); renderSettings().catch(failed); }).catch(failed),
    }, "Activar avisos"));
  }
  return section;
}

function filterSection(f) {
  const form = h("form", {},
    h("label", { class: "field" }, "Pago mínimo por 1.000 visitas",
      h("input", { type: "number", name: "min_rate", min: "0", step: "0.5", inputmode: "decimal", value: String(f.min_rate) })),
    h("label", { class: "field" }, "Presupuesto restante mínimo",
      h("small", {}, "En dólares. Las campañas casi agotadas pagan poco tiempo."),
      h("input", { type: "number", name: "min_remaining", min: "0", step: "100", inputmode: "numeric", value: String(f.min_remaining) })),
    h("label", { class: "field" }, "Palabras a evitar",
      h("small", {}, "Separadas por comas. Ejemplo: casino, crypto"),
      h("input", { type: "text", name: "exclude", value: (f.exclude || []).join(", ") })),
    h("button", { class: "btn", type: "submit" }, "Guardar filtros"));
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const els = form.elements;
    busy(e.submitter, "Guardando…", () => api("/api/filters", {
      json: {
        min_rate: parseFloat(els.min_rate.value || "0"),
        min_remaining: parseFloat(els.min_remaining.value || "0"),
        exclude: els.exclude.value.split(",").map((w) => w.trim()).filter(Boolean),
      },
    })).then(() => toast("Filtros guardados. Se aplican en la próxima búsqueda.")).catch(failed);
  });
  return h("section", { class: "set" }, h("h2", {}, "Qué campañas busco"), form);
}

function stateSection(status) {
  const last = status.last_cycle;
  return h("section", { class: "set" }, h("h2", {}, "Estado"),
    h("dl", { class: "facts" },
      h("dt", {}, "Última búsqueda"), h("dd", {}, ago(last && last.at)),
      h("dt", {}, "Campañas nuevas"), h("dd", {}, last ? count(last.new) : "—"),
      h("dt", {}, "Clips en cola"), h("dd", {}, count(status.queue))));
}

// ---------- start ----------

if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});

api("/api/status").then(showApp).catch((err) => {
  if (!(err instanceof AuthError)) {
    showLogin();
    $("#login-err").textContent = "No consigo conectar con el servidor. Revisa tu conexión.";
  }
});
