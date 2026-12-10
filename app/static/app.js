// ==================== STATE ====================
const state = {
  statuses: [],
  authors: [],
  papers: [],
  reviews: [],
  notifications: [],
  activeTab: "dashboard",
  currentUser: null,
  token: localStorage.getItem("sciconf_token") || null,
};

const TRACKS = [
  "Sun’iy intellekt",
  "Bulutli texnologiyalar",
  "Kiberxavfsizlik",
  "Kvant hisoblash",
  "Ma’lumotlar fani",
  "Biotexnologiya",
];

const REC_LABELS = {
  accept: { text: "Qabul qilish", color: "#34d399" },
  minor_revision: { text: "Kichik tuzatish", color: "#fbbf24" },
  major_revision: { text: "Katta tuzatish", color: "#f97316" },
  reject: { text: "Rad etish", color: "#fb7185" },
};

// ==================== API HELPER ====================
async function api(path, options = {}) {
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  if (state.token) {
    headers["Authorization"] = `Bearer ${state.token}`;
  }
  const opts = {
    ...options,
    headers,
  };
  const res = await fetch(path, opts);
  if (res.status === 204) return null;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = Array.isArray(data.detail)
      ? data.detail.map((e) => `${e.loc?.slice(-1)[0] || ""}: ${e.msg}`).join("; ")
      : data.detail || "Serverda xatolik yuz berdi";
    throw new Error(detail);
  }
  return data;
}

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function showToast(msg, isError = false) {
  const container = document.getElementById("toastContainer");
  const el = document.createElement("div");
  el.className = `toast${isError ? " error" : ""}`;
  el.textContent = msg;
  container.appendChild(el);
  setTimeout(() => {
    el.style.opacity = "0";
    el.style.transform = "translateY(10px)";
    setTimeout(() => el.remove(), 250);
  }, 3600);
}

function formatDate(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  return d.toLocaleDateString("uz-UZ", {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

// ==================== THEME & NAVIGATION ====================
function initTheme() {
  const saved = localStorage.getItem("sciconf_theme") || "aurora-dark";
  document.documentElement.setAttribute("data-theme", saved);
  updateThemeIcon(saved);
  document.getElementById("themeToggle").addEventListener("click", () => {
    const current = document.documentElement.getAttribute("data-theme");
    const next = current === "aurora-dark" ? "aurora-light" : "aurora-dark";
    document.documentElement.setAttribute("data-theme", next);
    localStorage.setItem("sciconf_theme", next);
    updateThemeIcon(next);
  });
}

function updateThemeIcon(theme) {
  document.getElementById("themeToggle").textContent = theme === "aurora-dark" ? "☀️" : "🌙";
}

function switchTab(tabName) {
  state.activeTab = tabName;
  document.querySelectorAll(".nav-btn").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.tab === tabName);
  });
  document.querySelectorAll(".tab-panel").forEach((panel) => {
    panel.classList.toggle("active", panel.id === `tab-${tabName}`);
  });
  if (tabName === "dashboard") loadDashboard();
  if (tabName === "papers") loadPapers();
  if (tabName === "authors") loadAuthors();
  if (tabName === "reviews") loadReviews();
  if (tabName === "notifications") loadNotifications();
  if (tabName === "statuses") loadStatuses();
}

// ==================== ANIMATED SCIENTIFIC CANVAS ====================
function initScienceCanvas() {
  const canvas = document.getElementById("scienceCanvas");
  const ctx = canvas.getContext("2d");
  let w = (canvas.width = window.innerWidth);
  let h = (canvas.height = window.innerHeight);

  const mouse = { x: null, y: null, radius: 145 };
  window.addEventListener("mousemove", (e) => {
    mouse.x = e.clientX;
    mouse.y = e.clientY;
  });
  window.addEventListener("mouseleave", () => {
    mouse.x = null;
    mouse.y = null;
  });
  window.addEventListener("resize", () => {
    w = canvas.width = window.innerWidth;
    h = canvas.height = window.innerHeight;
  });

  const palette = ["#38bdf8", "#34d399", "#a78bfa", "#fbbf24", "#f472b6"];
  const nodeCount = Math.min(62, Math.floor((w * h) / 22000));
  const nodes = Array.from({ length: nodeCount }, () => ({
    x: Math.random() * w,
    y: Math.random() * h,
    vx: (Math.random() - 0.5) * 0.55,
    vy: (Math.random() - 0.5) * 0.55,
    r: Math.random() * 2.4 + 1.4,
    color: palette[Math.floor(Math.random() * palette.length)],
    pulse: Math.random() * Math.PI * 2,
  }));

  const symbols = ["∑", "π", "λ", "Δ", "∞", "⚛", "✦", "∫", "Ω"];
  const floaters = Array.from({ length: 14 }, () => ({
    x: Math.random() * w,
    y: Math.random() * h,
    vy: -(Math.random() * 0.25 + 0.12),
    vx: (Math.random() - 0.5) * 0.15,
    char: symbols[Math.floor(Math.random() * symbols.length)],
    size: Math.random() * 14 + 13,
    alpha: Math.random() * 0.14 + 0.06,
  }));

  function animate() {
    ctx.clearRect(0, 0, w, h);
    const isLight = document.documentElement.getAttribute("data-theme") === "aurora-light";

    // Draw floating scientific symbols
    ctx.textAlign = "center";
    for (const f of floaters) {
      f.y += f.vy;
      f.x += f.vx;
      if (f.y < -30) {
        f.y = h + 30;
        f.x = Math.random() * w;
      }
      ctx.font = `600 ${f.size}px "Space Grotesk", sans-serif`;
      ctx.fillStyle = isLight
        ? `rgba(14, 116, 144, ${f.alpha})`
        : `rgba(186, 230, 253, ${f.alpha})`;
      ctx.fillText(f.char, f.x, f.y);
    }

    // Update & connect molecular constellation nodes
    for (let i = 0; i < nodes.length; i++) {
      const a = nodes[i];
      a.pulse += 0.025;
      a.x += a.vx;
      a.y += a.vy;

      if (a.x < 0 || a.x > w) a.vx *= -1;
      if (a.y < 0 || a.y > h) a.vy *= -1;

      // Subtle mouse attraction / halo
      if (mouse.x !== null) {
        const dx = mouse.x - a.x;
        const dy = mouse.y - a.y;
        const dist = Math.hypot(dx, dy);
        if (dist < mouse.radius && dist > 1) {
          ctx.beginPath();
          ctx.strokeStyle = isLight
            ? `rgba(14, 165, 233, ${(1 - dist / mouse.radius) * 0.35})`
            : `rgba(56, 189, 248, ${(1 - dist / mouse.radius) * 0.45})`;
          ctx.lineWidth = 1;
          ctx.moveTo(a.x, a.y);
          ctx.lineTo(mouse.x, mouse.y);
          ctx.stroke();
        }
      }

      for (let j = i + 1; j < nodes.length; j++) {
        const b = nodes[j];
        const dist = Math.hypot(a.x - b.x, a.y - b.y);
        if (dist < 130) {
          const opacity = (1 - dist / 130) * (isLight ? 0.2 : 0.28);
          ctx.beginPath();
          ctx.strokeStyle = isLight
            ? `rgba(79, 70, 229, ${opacity})`
            : `rgba(125, 211, 252, ${opacity})`;
          ctx.lineWidth = 0.85;
          ctx.moveTo(a.x, a.y);
          ctx.lineTo(b.x, b.y);
          ctx.stroke();
        }
      }

      const glowR = a.r + Math.sin(a.pulse) * 0.7;
      ctx.beginPath();
      ctx.arc(a.x, a.y, Math.max(1, glowR), 0, Math.PI * 2);
      ctx.fillStyle = a.color;
      ctx.globalAlpha = isLight ? 0.65 : 0.85;
      ctx.fill();
      ctx.globalAlpha = 1;
    }

    requestAnimationFrame(animate);
  }
  animate();
}

// ==================== DASHBOARD ====================
async function loadDashboard() {
  try {
    const [stats, papers] = await Promise.all([api("/api/stats"), api("/api/papers")]);
    state.papers = papers;

    const t = stats.totals;
    document.getElementById("statPapers").textContent = t.papers;
    document.getElementById("statAccepted").textContent = t.accepted_papers;
    document.getElementById("statAcceptRateHint").textContent = `${t.acceptance_rate}% qabul ko‘rsatkichi`;
    document.getElementById("heroAcceptanceRate").textContent = `${t.acceptance_rate}%`;
    document.getElementById("statAvgScore").textContent = `${t.avg_review_score} / 10`;
    document.getElementById("statReviewsHint").textContent = `${t.reviews} ta ekspert taqrizi`;
    document.getElementById("statAuthors").textContent = t.authors;
    document.getElementById("statNotifsHint").textContent = `${t.notifications} ta qabul xabarnomasi`;

    // Status chart
    const maxStatus = Math.max(1, ...stats.by_status.map((s) => s.count));
    document.getElementById("statusChart").innerHTML = stats.by_status
      .map(
        (s) => `
        <div class="bar-row">
          <div class="bar-row-head">
            <span><strong>${escapeHtml(s.name)}</strong></span>
            <span>${s.count} ta</span>
          </div>
          <div class="bar-track">
            <div class="bar-fill" style="width:${(s.count / maxStatus) * 100}%; background:${s.color}"></div>
          </div>
        </div>`
      )
      .join("");

    // Track chart
    document.getElementById("trackChart").innerHTML = stats.by_track.length
      ? stats.by_track
          .map(
            (tr) => `
          <div class="track-item">
            <span class="track-name">${escapeHtml(tr.track)}</span>
            <span class="track-count">${tr.count}</span>
          </div>`
          )
          .join("")
      : `<p class="muted">Hozircha sho‘balar bo‘yicha ma’lumot yo‘q.</p>`;

    // Recent papers
    document.getElementById("recentPapersList").innerHTML = papers.slice(0, 5).length
      ? papers
          .slice(0, 5)
          .map(
            (p) => `
          <div class="recent-row" onclick="openPaperDetail(${p.id})">
            <div>
              <strong>${escapeHtml(p.title)}</strong>
              <div class="muted" style="font-size:0.78rem">
                ${escapeHtml(p.author_name)} · ${escapeHtml(p.track)}
              </div>
            </div>
            <span class="status-badge" style="background:${p.status_color}22; color:${p.status_color}; border-color:${p.status_color}55">
              ● ${escapeHtml(p.status_name)}
            </span>
          </div>`
          )
          .join("")
      : `<p class="muted">Maqolalar topilmadi.</p>`;
  } catch (err) {
    showToast(err.message, true);
  }
}

// ==================== PAPERS ====================
let paperSearchTimer;
function debouncedLoadPapers() {
  clearTimeout(paperSearchTimer);
  paperSearchTimer = setTimeout(loadPapers, 250);
}

function resetPaperFilters() {
  document.getElementById("paperSearch").value = "";
  document.getElementById("paperStatusFilter").value = "";
  document.getElementById("paperTrackFilter").value = "";
  loadPapers();
}

async function loadPapers() {
  try {
    const q = document.getElementById("paperSearch").value.trim();
    const statusId = document.getElementById("paperStatusFilter").value;
    const track = document.getElementById("paperTrackFilter").value;
    const params = new URLSearchParams();
    if (q) params.set("q", q);
    if (statusId) params.set("status_id", statusId);
    if (track) params.set("track", track);

    const papers = await api(`/api/papers?${params.toString()}`);
    state.papers = papers;

    const grid = document.getElementById("papersGrid");
    if (!papers.length) {
      grid.innerHTML = `<div class="empty-state glass">🔍 Qidiruv bo‘yicha maqola topilmadi. Yangi maqola qo‘shib ko‘ring!</div>`;
      return;
    }

    grid.innerHTML = papers
      .map((p) => {
        const keywords = p.keywords
          .split(",")
          .map((k) => k.trim())
          .filter(Boolean)
          .slice(0, 4);
        const statusOpts = state.statuses
          .map(
            (s) =>
              `<option value="${s.id}" ${s.id === p.status_id ? "selected" : ""}>${escapeHtml(s.name)}</option>`
          )
          .join("");
        return `
        <article class="card glass">
          <div class="card-top">
            <span class="track-badge">${escapeHtml(p.track)}</span>
            <span class="status-badge" style="background:${p.status_color}22; color:${p.status_color}; border-color:${p.status_color}55">
              ● ${escapeHtml(p.status_name)}
            </span>
          </div>
          <h3 class="card-title">${escapeHtml(p.title)}</h3>
          <p class="card-abstract">${escapeHtml(p.abstract)}</p>
          <div class="tags">
            ${keywords.map((k) => `<span class="tag">#${escapeHtml(k)}</span>`).join("")}
          </div>
          <div class="card-meta">
            <span>👤 ${escapeHtml(p.author_name)}</span>
            <span>⭐ ${p.avg_score !== null ? p.avg_score + "/10" : "Taqriz yo‘q"} (${p.review_count}) · 📨 ${p.notification_count}</span>
          </div>
          <div class="card-actions">
            <select class="inline-status-select" title="Holatni o‘zgartirish" onchange="quickChangeStatus(${p.id}, this.value)">
              ${statusOpts}
            </select>
            <div style="display:flex; gap:6px;">
              <button class="btn btn-ghost btn-sm" onclick="openPaperDetail(${p.id})">Ko‘rish</button>
              <button class="btn btn-ghost btn-sm" onclick="openPaperModal(${p.id})">Tahrir</button>
              <button class="btn btn-danger btn-sm" onclick="deletePaper(${p.id})">O‘chirish</button>
            </div>
          </div>
        </article>`;
      })
      .join("");
  } catch (err) {
    showToast(err.message, true);
  }
}

async function quickChangeStatus(paperId, statusId) {
  try {
    const updated = await api(`/api/papers/${paperId}/status`, {
      method: "PATCH",
      body: JSON.stringify({ status_id: Number(statusId), notify: true, channel: "email" }),
    });
    if (updated.status_code === "accepted") {
      showToast(`🎉 Maqola QABUL QILINDI va muallifga (${updated.author_email}) xabarnoma yuborildi!`);
    } else {
      showToast(`Holat «${updated.status_name}» ga yangilandi`);
    }
    loadPapers();
    loadDashboard();
  } catch (err) {
    showToast(err.message, true);
  }
}

async function openPaperDetail(paperId) {
  try {
    const p = await api(`/api/papers/${paperId}`);
    const reviewsHtml = p.reviews.length
      ? p.reviews
          .map(
            (r) => `
          <div class="card glass" style="padding:14px; margin-top:10px;">
            <div class="card-top">
              <strong>${escapeHtml(r.reviewer_name)}</strong>
              <span class="pill pill-accent">⭐ ${r.score}/10</span>
            </div>
            <div class="muted" style="font-size:0.78rem">${escapeHtml(r.reviewer_affiliation)}</div>
            <p style="font-size:0.86rem; margin-top:6px;">${escapeHtml(r.comment)}</p>
          </div>`
          )
          .join("")
      : `<p class="muted" style="margin-top:8px;">Hozircha taqrizlar mavjud emas.</p>`;

    const notifsHtml = p.notifications.length
      ? p.notifications
          .map(
            (n) => `
          <div class="notif-message" style="margin-top:8px;">
            <strong>${escapeHtml(n.subject)}</strong>
            <div class="muted" style="font-size:0.74rem; margin:4px 0;">${escapeHtml(n.recipient_email)} · ${escapeHtml(n.channel.toUpperCase())} · ${formatDate(n.created_at)}</div>
            ${escapeHtml(n.message)}
          </div>`
          )
          .join("")
      : `<p class="muted" style="margin-top:8px;">Hali xabarnoma yuborilmagan.</p>`;

    openModal(
      "📄 Maqola tafsilotlari",
      `
      <div style="display:flex; gap:8px; flex-wrap:wrap; margin-bottom:10px;">
        <span class="track-badge">${escapeHtml(p.track)}</span>
        <span class="status-badge" style="background:${p.status_color}22; color:${p.status_color}; border-color:${p.status_color}55">● ${escapeHtml(p.status_name)}</span>
        ${p.doi ? `<span class="tag">DOI: ${escapeHtml(p.doi)}</span>` : ""}
      </div>
      <h3 style="margin-bottom:8px;">${escapeHtml(p.title)}</h3>
      <p class="muted" style="margin-bottom:12px;">👤 ${escapeHtml(p.author_name)} · ${escapeHtml(p.author_affiliation)} · ${p.page_count} bet</p>
      <p style="font-size:0.9rem; margin-bottom:14px;">${escapeHtml(p.abstract)}</p>
      <div class="tags" style="margin-bottom:18px;">
        ${p.keywords.split(",").map((k) => `<span class="tag">#${escapeHtml(k.trim())}</span>`).join("")}
      </div>
      <div style="display:flex; gap:10px; margin-bottom:18px; flex-wrap:wrap;">
        <button class="btn btn-primary btn-sm" onclick="closeModal(); openReviewModal(null, ${p.id})">+ Taqriz yozish</button>
        <button class="btn btn-secondary btn-sm" onclick="closeModal(); openNotifyModal(${p.id})">📨 Qabul xabarnomasi yuborish</button>
      </div>
      <h4>Ekspert taqrizlari (${p.reviews.length})</h4>
      ${reviewsHtml}
      <h4 style="margin-top:18px;">Yuborilgan xabarnomalar (${p.notifications.length})</h4>
      ${notifsHtml}
    `
    );
  } catch (err) {
    showToast(err.message, true);
  }
}

async function openPaperModal(paperId = null) {
  await Promise.all([refreshAuthorsCache(), refreshStatusesCache()]);
  if (!state.authors.length) {
    showToast("Avval kamida bitta muallif qo‘shing!", true);
    return openAuthorModal();
  }
  const existing = paperId ? state.papers.find((p) => p.id === paperId) : null;
  const authorOpts = state.authors
    .map(
      (a) =>
        `<option value="${a.id}" ${existing && existing.author_id === a.id ? "selected" : ""}>${escapeHtml(a.full_name)} (${escapeHtml(a.affiliation)})</option>`
    )
    .join("");
  const statusOpts = state.statuses
    .map(
      (s) =>
        `<option value="${s.id}" ${existing && existing.status_id === s.id ? "selected" : ""}>${escapeHtml(s.name)}</option>`
    )
    .join("");
  const trackOpts = TRACKS.map(
    (tr) => `<option value="${tr}" ${existing && existing.track === tr ? "selected" : ""}>${tr}</option>`
  ).join("");

  openModal(
    existing ? "✏️ Maqolani tahrirlash" : "✨ Yangi ilmiy maqola topshirish",
    `
    <form id="paperForm" class="form-grid">
      <div class="form-group full">
        <label>Maqola sarlavhasi *</label>
        <input name="title" required minlength="5" value="${escapeHtml(existing?.title || "")}" placeholder="Masalan: Bulutli tizimlarda sun'iy intellekt..." />
      </div>
      <div class="form-group">
        <label>Muallif *</label>
        <select name="author_id" required>${authorOpts}</select>
      </div>
      <div class="form-group">
        <label>Ilmiy sho‘ba (Track) *</label>
        <select name="track" required>${trackOpts}</select>
      </div>
      <div class="form-group">
        <label>Holat</label>
        <select name="status_id">${statusOpts}</select>
      </div>
      <div class="form-group">
        <label>Sahifalar soni (2–50)</label>
        <input type="number" name="page_count" min="2" max="50" value="${existing?.page_count || 8}" required />
      </div>
      <div class="form-group full">
        <label>Kalit so‘zlar (vergul bilan ajrating) *</label>
        <input name="keywords" required minlength="3" value="${escapeHtml(existing?.keywords || "")}" placeholder="bulutli texnologiyalar, AI, mikroservis" />
      </div>
      <div class="form-group full">
        <label>Annotatsiya (kamida 20 ta belgi) *</label>
        <textarea name="abstract" rows="4" required minlength="20" placeholder="Tadqiqot maqsadi, usuli va asosiy natijalari...">${escapeHtml(existing?.abstract || "")}</textarea>
      </div>
      <div class="form-group full">
        <label>DOI (ixtiyoriy)</label>
        <input name="doi" value="${escapeHtml(existing?.doi || "")}" placeholder="10.5281/sciconf.2026.010" />
      </div>
      <div class="form-actions full">
        <button type="button" class="btn btn-ghost" onclick="closeModal()">Bekor qilish</button>
        <button type="submit" class="btn btn-primary">${existing ? "Saqlash" : "Maqolani yuborish"}</button>
      </div>
    </form>
  `
  );

  document.getElementById("paperForm").onsubmit = async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const body = {
      title: fd.get("title"),
      author_id: Number(fd.get("author_id")),
      track: fd.get("track"),
      status_id: Number(fd.get("status_id")),
      page_count: Number(fd.get("page_count")),
      keywords: fd.get("keywords"),
      abstract: fd.get("abstract"),
      doi: fd.get("doi") || null,
    };
    try {
      if (existing) {
        await api(`/api/papers/${existing.id}`, { method: "PUT", body: JSON.stringify(body) });
        showToast("Maqola muvaffaqiyatli yangilandi");
      } else {
        await api("/api/papers", { method: "POST", body: JSON.stringify(body) });
        showToast("✨ Yangi maqola muvaffaqiyatli qo‘shildi!");
      }
      closeModal();
      loadPapers();
      loadDashboard();
    } catch (err) {
      showToast(err.message, true);
    }
  };
}

async function deletePaper(id) {
  if (!confirm("Ushbu maqolani o‘chirishni tasdiqlaysizmi?")) return;
  try {
    await api(`/api/papers/${id}`, { method: "DELETE" });
    showToast("Maqola o‘chirildi");
    loadPapers();
    loadDashboard();
  } catch (err) {
    showToast(err.message, true);
  }
}

// ==================== AUTHORS ====================
let authorSearchTimer;
function debouncedLoadAuthors() {
  clearTimeout(authorSearchTimer);
  authorSearchTimer = setTimeout(loadAuthors, 250);
}

async function refreshAuthorsCache() {
  state.authors = await api("/api/authors");
}

async function loadAuthors() {
  try {
    const q = document.getElementById("authorSearch").value.trim();
    const params = q ? `?q=${encodeURIComponent(q)}` : "";
    const authors = await api(`/api/authors${params}`);
    state.authors = authors;

    const grid = document.getElementById("authorsGrid");
    if (!authors.length) {
      grid.innerHTML = `<div class="empty-state glass">Mualliflar topilmadi.</div>`;
      return;
    }

    grid.innerHTML = authors
      .map((a) => {
        const initials = a.full_name
          .split(" ")
          .filter(Boolean)
          .slice(-2)
          .map((w) => w[0].toUpperCase())
          .join("");
        return `
        <article class="card glass">
          <div class="author-head">
            <div class="avatar">${escapeHtml(initials || "M")}</div>
            <div>
              <h3 class="card-title" style="font-size:1rem">${escapeHtml(a.full_name)}</h3>
              <div class="muted" style="font-size:0.78rem">${escapeHtml(a.academic_title)}</div>
            </div>
          </div>
          <div style="font-size:0.84rem; color:var(--text-secondary)">
            <div>🏛️ ${escapeHtml(a.affiliation)}</div>
            <div>✉️ ${escapeHtml(a.email)}</div>
            <div>🌍 ${escapeHtml(a.country)} ${a.orcid ? `· ORCID: ${escapeHtml(a.orcid)}` : ""}</div>
          </div>
          <div class="card-meta">
            <span class="pill pill-accent">📄 ${a.paper_count} ta maqola</span>
            <div style="display:flex; gap:6px;">
              <button class="btn btn-ghost btn-sm" onclick="openAuthorModal(${a.id})">Tahrir</button>
              <button class="btn btn-danger btn-sm" onclick="deleteAuthor(${a.id})">O‘chirish</button>
            </div>
          </div>
        </article>`;
      })
      .join("");
  } catch (err) {
    showToast(err.message, true);
  }
}

function openAuthorModal(authorId = null) {
  const existing = authorId ? state.authors.find((a) => a.id === authorId) : null;
  openModal(
    existing ? "✏️ Muallifni tahrirlash" : "👤 Yangi muallif qo‘shish",
    `
    <form id="authorForm" class="form-grid">
      <div class="form-group full">
        <label>F.I.Sh. *</label>
        <input name="full_name" required minlength="3" value="${escapeHtml(existing?.full_name || "")}" placeholder="Prof. Alisher Navoiy" />
      </div>
      <div class="form-group">
        <label>Elektron pochta *</label>
        <input type="email" name="email" required value="${escapeHtml(existing?.email || "")}" placeholder="muallif@university.uz" />
      </div>
      <div class="form-group">
        <label>Ilmiy daraja / unvon *</label>
        <input name="academic_title" required value="${escapeHtml(existing?.academic_title || "Tadqiqotchi")}" />
      </div>
      <div class="form-group full">
        <label>OTM / Ilmiy tashkilot *</label>
        <input name="affiliation" required value="${escapeHtml(existing?.affiliation || "")}" placeholder="TATU / O‘zMU" />
      </div>
      <div class="form-group">
        <label>ORCID (ixtiyoriy)</label>
        <input name="orcid" value="${escapeHtml(existing?.orcid || "")}" placeholder="0000-0002-1234-5678" />
      </div>
      <div class="form-group">
        <label>Davlat</label>
        <input name="country" value="${escapeHtml(existing?.country || "O‘zbekiston")}" />
      </div>
      <div class="form-actions full">
        <button type="button" class="btn btn-ghost" onclick="closeModal()">Bekor qilish</button>
        <button type="submit" class="btn btn-primary">${existing ? "Saqlash" : "Qo‘shish"}</button>
      </div>
    </form>
  `
  );

  document.getElementById("authorForm").onsubmit = async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const body = Object.fromEntries(fd.entries());
    if (!body.orcid) body.orcid = null;
    try {
      if (existing) {
        await api(`/api/authors/${existing.id}`, { method: "PUT", body: JSON.stringify(body) });
        showToast("Muallif ma’lumotlari yangilandi");
      } else {
        await api("/api/authors", { method: "POST", body: JSON.stringify(body) });
        showToast("Yangi muallif ro‘yxatdan o‘tkazildi!");
      }
      closeModal();
      loadAuthors();
      loadDashboard();
    } catch (err) {
      showToast(err.message, true);
    }
  };
}

async function deleteAuthor(id) {
  if (!confirm("Muallif va uning maqolalarini o‘chirishni tasdiqlaysizmi?")) return;
  try {
    await api(`/api/authors/${id}`, { method: "DELETE" });
    showToast("Muallif o‘chirildi");
    loadAuthors();
    loadDashboard();
  } catch (err) {
    showToast(err.message, true);
  }
}

// ==================== REVIEWS ====================
async function loadReviews() {
  try {
    const reviews = await api("/api/reviews");
    state.reviews = reviews;
    const grid = document.getElementById("reviewsGrid");
    if (!reviews.length) {
      grid.innerHTML = `<div class="empty-state glass">Hozircha taqrizlar mavjud emas.</div>`;
      return;
    }

    grid.innerHTML = reviews
      .map((r) => {
        const rec = REC_LABELS[r.recommendation] || { text: r.recommendation, color: "#38bdf8" };
        return `
        <article class="card glass">
          <div class="card-top">
            <div>
              <strong>${escapeHtml(r.reviewer_name)}</strong>
              <div class="muted" style="font-size:0.78rem">${escapeHtml(r.reviewer_affiliation)}</div>
            </div>
            <span class="status-badge" style="background:${rec.color}22; color:${rec.color}; border-color:${rec.color}55">${rec.text}</span>
          </div>
          <div class="track-badge" style="align-self:flex-start">📄 ${escapeHtml(r.paper_title || "Maqola #" + r.paper_id)}</div>
          <div class="score-grid">
            <div class="score-pill"><strong>${r.score}/10</strong><span>Umumiy ball</span></div>
            <div class="score-pill"><strong>${r.originality}/10</strong><span>Originallik</span></div>
            <div class="score-pill"><strong>${r.clarity}/10</strong><span>Aniqlik</span></div>
          </div>
          <p style="font-size:0.86rem; color:var(--text-secondary)">${escapeHtml(r.comment)}</p>
          <div class="card-meta">
            <span>🕒 ${formatDate(r.created_at)}</span>
            <button class="btn btn-danger btn-sm" onclick="deleteReview(${r.id})">O‘chirish</button>
          </div>
        </article>`;
      })
      .join("");
  } catch (err) {
    showToast(err.message, true);
  }
}

async function openReviewModal(_reviewId = null, preselectPaperId = null) {
  state.papers = await api("/api/papers");
  if (!state.papers.length) {
    showToast("Avval kamida bitta maqola qo‘shing!", true);
    return;
  }
  const paperOpts = state.papers
    .map(
      (p) =>
        `<option value="${p.id}" ${preselectPaperId === p.id ? "selected" : ""}>${escapeHtml(p.title)}</option>`
    )
    .join("");

  openModal(
    "⭐ Yangi ekspert taqrizi qo‘shish",
    `
    <form id="reviewForm" class="form-grid">
      <div class="form-group full">
        <label>Maqola *</label>
        <select name="paper_id" required>${paperOpts}</select>
      </div>
      <div class="form-group">
        <label>Taqrizchi F.I.Sh. *</label>
        <input name="reviewer_name" required minlength="3" placeholder="Prof. Jamshid Karimov" />
      </div>
      <div class="form-group">
        <label>Ekspert tashkiloti *</label>
        <input name="reviewer_affiliation" required value="Ilmiy ekspert kengashi" />
      </div>
      <div class="form-group">
        <label>Umumiy ball (1–10) *</label>
        <input type="number" name="score" min="1" max="10" value="9" required />
      </div>
      <div class="form-group">
        <label>Tavsiya *</label>
        <select name="recommendation">
          <option value="accept">Qabul qilish</option>
          <option value="minor_revision">Kichik tuzatish</option>
          <option value="major_revision">Katta tuzatish</option>
          <option value="reject">Rad etish</option>
        </select>
      </div>
      <div class="form-group">
        <label>Originallik (1–10)</label>
        <input type="number" name="originality" min="1" max="10" value="9" required />
      </div>
      <div class="form-group">
        <label>Bayon aniqligi (1–10)</label>
        <input type="number" name="clarity" min="1" max="10" value="8" required />
      </div>
      <div class="form-group full">
        <label>Taqriz matni (kamida 10 ta belgi) *</label>
        <textarea name="comment" rows="4" required minlength="10" placeholder="Ilmiy yangilik, metodologiya va tavsiyalar..."></textarea>
      </div>
      <div class="form-actions full">
        <button type="button" class="btn btn-ghost" onclick="closeModal()">Bekor qilish</button>
        <button type="submit" class="btn btn-primary">Taqrizni saqlash</button>
      </div>
    </form>
  `
  );

  document.getElementById("reviewForm").onsubmit = async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const body = {
      paper_id: Number(fd.get("paper_id")),
      reviewer_name: fd.get("reviewer_name"),
      reviewer_affiliation: fd.get("reviewer_affiliation"),
      score: Number(fd.get("score")),
      originality: Number(fd.get("originality")),
      clarity: Number(fd.get("clarity")),
      recommendation: fd.get("recommendation"),
      comment: fd.get("comment"),
    };
    try {
      await api("/api/reviews", { method: "POST", body: JSON.stringify(body) });
      showToast("⭐ Ekspert taqrizi qo‘shildi!");
      closeModal();
      loadReviews();
      loadDashboard();
    } catch (err) {
      showToast(err.message, true);
    }
  };
}

async function deleteReview(id) {
  if (!confirm("Taqrizni o‘chirishni tasdiqlaysizmi?")) return;
  try {
    await api(`/api/reviews/${id}`, { method: "DELETE" });
    showToast("Taqriz o‘chirildi");
    loadReviews();
    loadDashboard();
  } catch (err) {
    showToast(err.message, true);
  }
}

// ==================== NOTIFICATIONS ====================
async function loadNotifications() {
  try {
    const items = await api("/api/notifications");
    state.notifications = items;
    const list = document.getElementById("notificationsList");
    if (!items.length) {
      list.innerHTML = `<div class="empty-state glass">Hozircha yuborilgan xabarnomalar yo‘q.</div>`;
      return;
    }

    list.innerHTML = items
      .map(
        (n) => `
      <article class="notif-card glass">
        <div class="card-top">
          <div>
            <span class="pill pill-live" style="margin-bottom:6px;">✓ ${escapeHtml(n.delivery_status.toUpperCase())} · ${escapeHtml(n.channel.toUpperCase())}</span>
            <h3 class="card-title">${escapeHtml(n.subject)}</h3>
            <div class="muted" style="font-size:0.8rem">Qabul qiluvchi: ${escapeHtml(n.recipient_name)} (${escapeHtml(n.recipient_email)})</div>
          </div>
          <button class="btn btn-danger btn-sm" onclick="deleteNotification(${n.id})">O‘chirish</button>
        </div>
        <div class="notif-message">${escapeHtml(n.message)}</div>
        <div class="muted" style="font-size:0.78rem">🕒 Yuborilgan vaqt: ${formatDate(n.created_at)}</div>
      </article>`
      )
      .join("");
  } catch (err) {
    showToast(err.message, true);
  }
}

async function openNotifyModal(preselectPaperId = null) {
  state.papers = await api("/api/papers");
  const paperOpts = state.papers
    .map(
      (p) =>
        `<option value="${p.id}" ${preselectPaperId === p.id ? "selected" : ""}>${escapeHtml(p.title)} (${escapeHtml(p.author_name)})</option>`
    )
    .join("");

  openModal(
    "📨 Maqola qabul qilinganligi haqida xabarnoma yuborish",
    `
    <form id="notifyForm" class="form-grid">
      <div class="form-group full">
        <label>Maqolani tanlang *</label>
        <select name="paper_id" required>${paperOpts}</select>
      </div>
      <div class="form-group full">
        <label>Yuborish kanali</label>
        <select name="channel">
          <option value="email">Elektron pochta (Email)</option>
          <option value="portal">Konferensiya portali</option>
          <option value="sms">SMS xabarnoma</option>
        </select>
      </div>
      <div class="form-group full">
        <label>Qo‘shimcha eslatma (ixtiyoriy)</label>
        <textarea name="custom_note" rows="3" placeholder="Masalan: Taqdimot slaydlarini 15-maygacha yuboring."></textarea>
      </div>
      <div class="form-actions full">
        <button type="button" class="btn btn-ghost" onclick="closeModal()">Bekor qilish</button>
        <button type="submit" class="btn btn-primary">Xabarnomani yuborish</button>
      </div>
    </form>
  `
  );

  document.getElementById("notifyForm").onsubmit = async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const paperId = Number(fd.get("paper_id"));
    const body = {
      channel: fd.get("channel"),
      custom_note: fd.get("custom_note") || null,
    };
    try {
      await api(`/api/notifications/send/${paperId}`, {
        method: "POST",
        body: JSON.stringify(body),
      });
      showToast("📨 Qabul xabarnomasi muvaffaqiyatli yuborildi!");
      closeModal();
      loadNotifications();
      loadDashboard();
    } catch (err) {
      showToast(err.message, true);
    }
  };
}

async function deleteNotification(id) {
  try {
    await api(`/api/notifications/${id}`, { method: "DELETE" });
    showToast("Xabarnoma o‘chirildi");
    loadNotifications();
    loadDashboard();
  } catch (err) {
    showToast(err.message, true);
  }
}

// ==================== STATUSES ====================
async function refreshStatusesCache() {
  state.statuses = await api("/api/statuses");
  const select = document.getElementById("paperStatusFilter");
  const current = select.value;
  select.innerHTML =
    `<option value="">Barcha holatlar</option>` +
    state.statuses
      .map((s) => `<option value="${s.id}">${escapeHtml(s.name)}</option>`)
      .join("");
  select.value = current;
}

async function loadStatuses() {
  try {
    await refreshStatusesCache();
    const grid = document.getElementById("statusesGrid");
    grid.innerHTML = state.statuses
      .map(
        (s) => `
      <article class="card glass" style="border-top: 3px solid ${s.color}">
        <div class="card-top">
          <span class="status-badge" style="background:${s.color}22; color:${s.color}; border-color:${s.color}55">● ${escapeHtml(s.name)}</span>
          <span class="tag">${escapeHtml(s.code)}</span>
        </div>
        <p style="font-size:0.86rem; color:var(--text-secondary)">${escapeHtml(s.description || "Izoh kiritilmagan")}</p>
        <div class="card-meta">
          <span>📄 ${s.paper_count} ta maqola</span>
          <button class="btn btn-danger btn-sm" onclick="deleteStatus(${s.id})">O‘chirish</button>
        </div>
      </article>`
      )
      .join("");
  } catch (err) {
    showToast(err.message, true);
  }
}

function openStatusModal() {
  openModal(
    "🏷️ Yangi holat qo‘shish",
    `
    <form id="statusForm" class="form-grid">
      <div class="form-group">
        <label>Holat kodi (lotin, masalan: camera_ready) *</label>
        <input name="code" required pattern="[a-z0-9_]+" placeholder="camera_ready" />
      </div>
      <div class="form-group">
        <label>Holat nomi *</label>
        <input name="name" required placeholder="Nashrga tayyor" />
      </div>
      <div class="form-group">
        <label>Rang</label>
        <input type="color" name="color" value="#22d3ee" style="height:42px; padding:4px;" />
      </div>
      <div class="form-group">
        <label>Tartib raqami</label>
        <input type="number" name="sort_order" value="6" min="0" max="100" />
      </div>
      <div class="form-group full">
        <label>Tavsif</label>
        <input name="description" placeholder="Holat haqida qisqacha izoh" />
      </div>
      <div class="form-actions full">
        <button type="button" class="btn btn-ghost" onclick="closeModal()">Bekor qilish</button>
        <button type="submit" class="btn btn-primary">Qo‘shish</button>
      </div>
    </form>
  `
  );

  document.getElementById("statusForm").onsubmit = async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const body = {
      code: fd.get("code"),
      name: fd.get("name"),
      color: fd.get("color"),
      sort_order: Number(fd.get("sort_order")),
      description: fd.get("description") || null,
    };
    try {
      await api("/api/statuses", { method: "POST", body: JSON.stringify(body) });
      showToast("Yangi holat yaratildi");
      closeModal();
      loadStatuses();
      loadDashboard();
    } catch (err) {
      showToast(err.message, true);
    }
  };
}

async function deleteStatus(id) {
  if (!confirm("Holatni o‘chirishni tasdiqlaysizmi?")) return;
  try {
    await api(`/api/statuses/${id}`, { method: "DELETE" });
    showToast("Holat o‘chirildi");
    loadStatuses();
  } catch (err) {
    showToast(err.message, true);
  }
}

// ==================== MODAL HELPERS ====================
function openModal(title, html) {
  document.getElementById("modalTitle").textContent = title;
  document.getElementById("modalBody").innerHTML = html;
  document.getElementById("modalOverlay").classList.remove("hidden");
}

function closeModal() {
  document.getElementById("modalOverlay").classList.add("hidden");
}

function closeModalOnBackdrop(e) {
  if (e.target.id === "modalOverlay") closeModal();
}

// ==================== AUTH UI ====================
async function initAuth() {
  if (state.token) {
    try {
      state.currentUser = await api("/api/auth/me");
    } catch {
      state.token = null;
      state.currentUser = null;
      localStorage.removeItem("sciconf_token");
    }
  }
  renderAuthArea();
}

function renderAuthArea() {
  const el = document.getElementById("authArea");
  if (!el) return;
  if (state.currentUser) {
    const roleLabel = state.currentUser.role === "admin" ? "🛡️ Admin" : "👤 Muallif";
    el.innerHTML = `
      <span class="user-pill" title="${escapeHtml(state.currentUser.email)}">
        ${roleLabel}: ${escapeHtml(state.currentUser.full_name.split(" ")[0])}
      </span>
      <button class="btn btn-ghost btn-sm" onclick="logoutUser()">Chiqish</button>
    `;
  } else {
    el.innerHTML = `
      <button class="btn btn-secondary btn-sm" onclick="openAuthModal('register')">🔐 Kirish / Ro‘yxatdan o‘tish</button>
    `;
  }
}

function logoutUser() {
  state.token = null;
  state.currentUser = null;
  localStorage.removeItem("sciconf_token");
  renderAuthArea();
  showToast("Tizimdan chiqdingiz");
}

function openAuthModal(mode = "login") {
  const isReg = mode === "register";
  openModal(
    isReg ? "📧 Gmail orqali ro‘yxatdan o‘tish" : "🔐 Tizimga kirish",
    `
    <div class="auth-tabs">
      <button type="button" class="auth-tab-btn ${!isReg ? "active" : ""}" onclick="openAuthModal('login')">Kirish</button>
      <button type="button" class="auth-tab-btn ${isReg ? "active" : ""}" onclick="openAuthModal('register')">Ro‘yxatdan o‘tish (Gmail)</button>
    </div>
    ${
      isReg
        ? `
      <p class="muted" style="margin-bottom:14px;">
        Gmail manzilingizni kiriting — tizim sizga avtomatik <strong>login va parol</strong> yaratib, shu zahotiyoq pochtangizga yuboradi!
      </p>
      <form id="registerForm" class="form-grid">
        <div class="form-group full">
          <label>F.I.Sh. *</label>
          <input name="full_name" required minlength="3" placeholder="Azizjon Xalimov" />
        </div>
        <div class="form-group full">
          <label>Google (Gmail) manzilingiz *</label>
          <input type="email" name="email" required placeholder="ismingiz@gmail.com" />
        </div>
        <div class="form-group">
          <label>OTM / Tashkilot *</label>
          <input name="affiliation" required value="TATU" placeholder="Universitet nomi" />
        </div>
        <div class="form-group">
          <label>Ilmiy daraja / maqom</label>
          <input name="academic_title" value="Tadqiqotchi" placeholder="Talaba / Doktorant / PhD" />
        </div>
        <div class="form-actions full">
          <button type="button" class="btn btn-ghost" onclick="closeModal()">Bekor qilish</button>
          <button type="submit" class="btn btn-primary" id="regSubmitBtn">📧 Ro‘yxatdan o‘tish va Parol olish</button>
        </div>
      </form>
      <div id="regResult"></div>
      `
        : `
      <form id="loginForm" class="form-grid">
        <div class="form-group full">
          <label>Login yoki Gmail manzili *</label>
          <input name="login" required placeholder="login yoki ismingiz@gmail.com" />
        </div>
        <div class="form-group full">
          <label>Parol *</label>
          <input type="password" name="password" required placeholder="Gmail'ga kelgan parol" />
        </div>
        <div class="form-actions full">
          <button type="button" class="btn btn-ghost" onclick="closeModal()">Bekor qilish</button>
          <button type="submit" class="btn btn-primary">Kirish</button>
        </div>
      </form>
      `
    }
  `
  );

  if (isReg) {
    document.getElementById("registerForm").onsubmit = async (e) => {
      e.preventDefault();
      const btn = document.getElementById("regSubmitBtn");
      btn.disabled = true;
      btn.textContent = "Yuborilmoqda...";
      const fd = new FormData(e.target);
      const body = Object.fromEntries(fd.entries());
      try {
        const res = await api("/api/auth/register", {
          method: "POST",
          body: JSON.stringify(body),
        });
        showToast(res.email_sent ? "📧 Login va parol Gmail’ingizga yuborildi!" : "✅ Ro‘yxatdan o‘tdingiz!");
        document.getElementById("regResult").innerHTML = `
          <div class="cred-box">
            <strong>${res.email_sent ? "✅ Gmail pochtangizga yuborildi!" : "✅ Akkaunt yaratildi!"}</strong>
            <p style="margin-top:6px; font-size:0.86rem;">${escapeHtml(res.message)}</p>
            <div style="margin-top:10px; font-size:0.88rem;">
              <div><strong>Login:</strong> <code>${escapeHtml(res.username)}</code></div>
              <div><strong>Email:</strong> <code>${escapeHtml(res.email)}</code></div>
              ${
                res.generated_password
                  ? `<div><strong>Parol:</strong> <code>${escapeHtml(res.generated_password)}</code></div>`
                  : `<div class="muted" style="margin-top:4px;">Parol <strong>${escapeHtml(res.email)}</strong> pochtasiga yuborildi.</div>`
              }
            </div>
            <button type="button" class="btn btn-primary btn-sm" style="margin-top:12px;" onclick="openAuthModal('login')">
              Kirish oynasiga o‘tish →
            </button>
          </div>
        `;
        e.target.reset();
        refreshAuthorsCache();
        loadDashboard();
      } catch (err) {
        showToast(err.message, true);
      } finally {
        btn.disabled = false;
        btn.textContent = "📧 Ro‘yxatdan o‘tish va Parol olish";
      }
    };
  } else {
    document.getElementById("loginForm").onsubmit = async (e) => {
      e.preventDefault();
      const fd = new FormData(e.target);
      const body = Object.fromEntries(fd.entries());
      try {
        const res = await api("/api/auth/login", {
          method: "POST",
          body: JSON.stringify(body),
        });
        state.token = res.access_token;
        state.currentUser = res.user;
        localStorage.setItem("sciconf_token", res.access_token);
        renderAuthArea();
        closeModal();
        showToast(`Xush kelibsiz, ${res.user.full_name}! 🎉`);
      } catch (err) {
        showToast(err.message, true);
      }
    };
  }
}

// ==================== BOOTSTRAP ====================
document.addEventListener("DOMContentLoaded", async () => {
  initTheme();
  initScienceCanvas();

  document.querySelectorAll(".nav-btn").forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });

  await Promise.all([initAuth(), refreshStatusesCache(), refreshAuthorsCache()]);
  await loadDashboard();
});
