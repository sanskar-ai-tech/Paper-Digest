(function () {
  const root = document.documentElement;
  const shell = document.getElementById("app-shell");
  const sidebar = document.getElementById("app-sidebar");
  const backdrop = document.getElementById("sidebar-backdrop");
  const desktopToggle = document.getElementById("sidebar-collapse-btn");
  const mobileToggle = document.getElementById("sidebar-mobile-btn");
  const themeButtons = document.querySelectorAll("[data-theme-toggle]");
  const themeIcons = document.querySelectorAll("[data-theme-icon]");
  const themeLabels = document.querySelectorAll("[data-theme-label]");

  /* --- Theme Management (defaults to premium dark) --- */
  function setTheme(theme) {
    const resolved = theme === "light" ? "light" : "dark";
    root.dataset.theme = resolved;
    root.dataset.bsTheme = resolved;
    themeIcons.forEach(function (el) {
      el.textContent = resolved === "dark" ? "☀" : "☾";
    });
    themeLabels.forEach(function (el) {
      el.textContent = resolved === "dark" ? "Light mode" : "Dark mode";
    });
    themeButtons.forEach(function (btn) {
      btn.setAttribute(
        "aria-label",
        resolved === "dark" ? "Switch to light theme" : "Switch to dark theme"
      );
    });
  }

  const savedTheme = localStorage.getItem("paperdigest-theme");
  setTheme(savedTheme || "dark");

  themeButtons.forEach(function (btn) {
    btn.addEventListener("click", function () {
      const next = root.dataset.theme === "dark" ? "light" : "dark";
      setTheme(next);
      localStorage.setItem("paperdigest-theme", next);
      if (window.paperDigestToast) {
        window.paperDigestToast("Switched to " + next + " theme.", "primary");
      }
    });
  });

  /* --- Collapsible Sidebar & Mobile Drawer --- */
  function applyCollapsed(collapsed) {
    if (!sidebar || !shell) return;
    sidebar.classList.toggle("is-collapsed", collapsed);
    shell.classList.toggle("sidebar-is-collapsed", collapsed);
    if (desktopToggle) {
      desktopToggle.setAttribute("aria-expanded", String(!collapsed));
      desktopToggle.setAttribute("title", collapsed ? "Expand sidebar" : "Collapse sidebar");
    }
  }

  if (localStorage.getItem("researchiq-sidebar-collapsed") === "true") {
    applyCollapsed(true);
  }

  if (desktopToggle) {
    desktopToggle.addEventListener("click", function () {
      if (window.innerWidth < 992) {
        toggleMobileDrawer(true);
        return;
      }
      const next = !sidebar.classList.contains("is-collapsed");
      applyCollapsed(next);
      localStorage.setItem("researchiq-sidebar-collapsed", String(next));
    });
  }

  function toggleMobileDrawer(open) {
    if (!sidebar || !backdrop) return;
    sidebar.classList.toggle("is-mobile-open", open);
    backdrop.classList.toggle("is-open", open);
    document.body.style.overflow = open ? "hidden" : "";
  }

  if (mobileToggle) {
    mobileToggle.addEventListener("click", function () {
      toggleMobileDrawer(!sidebar.classList.contains("is-mobile-open"));
    });
  }
  if (backdrop) {
    backdrop.addEventListener("click", function () { toggleMobileDrawer(false); });
  }
  window.addEventListener("resize", function () {
    if (window.innerWidth >= 992) toggleMobileDrawer(false);
  });

  /* --- Bootstrap Tooltips for collapsed sidebar --- */
  if (window.bootstrap && window.bootstrap.Tooltip) {
    document.querySelectorAll('[data-sidebar-tooltip="true"]').forEach(function (el) {
      new bootstrap.Tooltip(el, {
        trigger: "hover focus",
        placement: "right",
        boundary: "viewport",
      });
    });
  }

  /* --- Toast notifications --- */
  document.querySelectorAll("#toast-container .toast").forEach(function (toast) {
    bootstrap.Toast.getOrCreateInstance(toast).show();
  });

  window.paperDigestToast = function (message, variant) {
    const container = document.getElementById("toast-container");
    if (!container) return;
    const toast = document.createElement("div");
    const row = document.createElement("div");
    const body = document.createElement("div");
    const close = document.createElement("button");
    const isError = variant === "danger";
    const isSuccess = variant === "success";
    const badgeClass = isError
      ? "border-danger text-danger-emphasis"
      : isSuccess
        ? "border-success text-success-emphasis"
        : "";
    toast.className = "toast " + badgeClass;
    toast.setAttribute("role", isError ? "alert" : "status");
    toast.setAttribute("data-bs-delay", "4500");
    row.className = "d-flex align-items-center";
    body.className = "toast-body small fw-medium";
    body.textContent = message;
    close.type = "button";
    close.className = "btn-close me-2 m-auto";
    close.setAttribute("data-bs-dismiss", "toast");
    close.setAttribute("aria-label", "Dismiss notification");
    row.append(body, close);
    toast.append(row);
    container.append(toast);
    toast.addEventListener("hidden.bs.toast", function () { toast.remove(); });
    bootstrap.Toast.getOrCreateInstance(toast).show();
  };

  /* --- Global Search Command Palette (Ctrl+K / Cmd+K) --- */
  const paletteModalEl = document.getElementById("command-palette-modal");
  const paletteInput = document.getElementById("command-palette-input");
  const paletteResults = document.getElementById("command-palette-results");
  const defaultPaletteHtml = paletteResults ? paletteResults.innerHTML : "";
  let paletteTimer = null;

  function openPalette() {
    if (!paletteModalEl) return;
    bootstrap.Modal.getOrCreateInstance(paletteModalEl).show();
  }

  document.querySelectorAll("[data-open-palette]").forEach(function (trigger) {
    trigger.addEventListener("click", openPalette);
  });

  document.addEventListener("keydown", function (event) {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
      event.preventDefault();
      openPalette();
    }
  });

  if (paletteModalEl && paletteInput && paletteResults) {
    const searchUrl = paletteModalEl.dataset.searchUrl;

    paletteModalEl.addEventListener("shown.bs.modal", function () {
      paletteInput.focus();
      paletteInput.select();
    });

    function escapeHtml(text) {
      const div = document.createElement("div");
      div.textContent = text;
      return div.innerHTML;
    }

    paletteInput.addEventListener("input", function () {
      const query = paletteInput.value.trim();
      window.clearTimeout(paletteTimer);
      if (query.length < 2) {
        paletteResults.innerHTML = defaultPaletteHtml;
        return;
      }
      paletteTimer = window.setTimeout(async function () {
        paletteResults.innerHTML = '<div class="p-3 text-center text-muted small">Searching workspace...</div>';
        try {
          const response = await fetch(searchUrl + "?q=" + encodeURIComponent(query), {
            headers: { "Accept": "application/json" },
          });
          if (!response.ok) throw new Error("Search failed");
          const data = await response.json();
          let html = "";
          if (data.papers && data.papers.length) {
            html += '<div class="palette-group-label">Research Papers</div>';
            data.papers.forEach(function (p) {
              html += '<a class="palette-item" href="' + escapeHtml(p.url) + '">'
                + '<div class="text-truncate"><div class="fw-semibold text-truncate">' + escapeHtml(p.title) + '</div>'
                + '<div class="small text-muted text-truncate">' + escapeHtml(p.authors) + '</div></div>'
                + '<span class="status-pill status-' + escapeHtml(p.status.toLowerCase()) + '">' + escapeHtml(p.status) + '</span>'
                + '</a>';
            });
          }
          if (data.collections && data.collections.length) {
            html += '<div class="palette-group-label mt-2">Collections</div>';
            data.collections.forEach(function (c) {
              html += '<a class="palette-item" href="' + escapeHtml(c.url) + '">'
                + '<span class="fw-semibold text-truncate">' + escapeHtml(c.name) + '</span>'
                + '<span class="sidebar-badge">' + escapeHtml(String(c.paper_count)) + ' papers</span>'
                + '</a>';
            });
          }
          if (!html) {
            html = '<div class="p-4 text-center text-muted small">No papers or collections matched “' + escapeHtml(query) + '”.</div>';
          }
          paletteResults.innerHTML = html;
        } catch (err) {
          paletteResults.innerHTML = '<div class="p-3 text-center text-danger small">Could not search right now.</div>';
        }
      }, 200);
    });
  }

  /* --- Apply saved default summary length preference on upload selects --- */
  const defaultLength = localStorage.getItem("researchiq-default-length");
  if (defaultLength) {
    document.querySelectorAll('select[name="summary_length"]').forEach(function (select) {
      if (!select.dataset.keepValue) {
        select.value = defaultLength;
      }
    });
  }
})();
