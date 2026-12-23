(function () {
  const form = document.getElementById("history-filters");
  const results = document.getElementById("history-results");
  const search = document.getElementById("history-search");
  const statusFilter = document.getElementById("history-status-filter");
  const collectionFilter = document.getElementById("history-collection-filter");
  const sortSelect = document.getElementById("history-sort");
  const liveStatus = document.getElementById("history-live-status");
  let requestController = null;
  let searchTimer = null;
  let pollTimer = null;

  if (!form || !results) return;

  function setLoading(loading) {
    results.setAttribute("aria-busy", String(loading));
    results.classList.toggle("is-loading", loading);
    const skeleton = results.querySelector("#history-skeleton");
    if (skeleton) skeleton.hidden = !loading;
  }

  function syncFilters(url) {
    const params = new URL(url, window.location.origin).searchParams;
    if (search) search.value = params.get("q") || "";
    if (statusFilter) statusFilter.value = params.get("status") || "";
    if (collectionFilter) collectionFilter.value = params.get("collection") || "";
    if (sortSelect) sortSelect.value = params.get("sort") || "newest";
    const viewInput = form.querySelector('input[name="view"]');
    const view = params.get("view") || "table";
    if (viewInput) viewInput.value = view;
    document.querySelectorAll(".history-view-link").forEach(function (link) {
      const linkView = new URL(link.href, window.location.origin).searchParams.get("view") || "table";
      link.classList.toggle("active", linkView === view);
    });
  }

  function currentFiltersUrl() {
    const params = new URLSearchParams(new FormData(form));
    for (const [key, value] of Array.from(params.entries())) {
      if (!value) params.delete(key);
    }
    const query = params.toString();
    return form.action + (query ? "?" + query : "");
  }

  async function refreshResults(url, updateAddress) {
    if (requestController) requestController.abort();
    const controller = new AbortController();
    requestController = controller;
    setLoading(true);
    try {
      const response = await fetch(url, {
        headers: { "X-Requested-With": "XMLHttpRequest" },
        credentials: "same-origin",
        signal: controller.signal,
      });
      if (!response.ok) throw new Error("History request failed (" + response.status + ").");
      const html = await response.text();
      const parsed = new DOMParser().parseFromString(html, "text/html");
      const nextResults = parsed.getElementById("history-results");
      if (!nextResults) throw new Error("The history response did not contain its results.");
      results.innerHTML = nextResults.innerHTML;
      if (updateAddress) {
        window.history.pushState({}, "", url);
        syncFilters(url);
      }
      if (liveStatus) liveStatus.textContent = "Paper history updated.";
    } catch (error) {
      if (error.name !== "AbortError") {
        if (liveStatus) liveStatus.textContent = "Could not update paper history.";
        if (window.paperDigestToast) {
          window.paperDigestToast("Could not update history. Please try again.", "danger");
        }
      }
    } finally {
      if (requestController === controller) {
        setLoading(false);
        requestController = null;
        scheduleStatusRefresh();
      }
    }
  }

  function scheduleStatusRefresh() {
    window.clearTimeout(pollTimer);
    const hasActivePaper = results.querySelector(
      '[data-paper-status="PENDING"], [data-paper-status="PROCESSING"]'
    );
    if (!hasActivePaper || document.hidden) return;
    pollTimer = window.setTimeout(function () {
      refreshResults(window.location.href, false);
    }, 5000);
  }

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    refreshResults(currentFiltersUrl(), true);
  });

  if (search) {
    search.addEventListener("input", function () {
      window.clearTimeout(searchTimer);
      searchTimer = window.setTimeout(function () {
        refreshResults(currentFiltersUrl(), true);
      }, 250);
    });
  }

  if (statusFilter) statusFilter.addEventListener("change", function () { refreshResults(currentFiltersUrl(), true); });
  if (collectionFilter) collectionFilter.addEventListener("change", function () { refreshResults(currentFiltersUrl(), true); });
  if (sortSelect) sortSelect.addEventListener("change", function () { refreshResults(currentFiltersUrl(), true); });

  document.addEventListener("click", function (event) {
    const link = event.target.closest(".history-sort-link, .history-page-link");
    if (!link || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    refreshResults(link.href, true);
  });

  window.addEventListener("popstate", function () {
    syncFilters(window.location.href);
    refreshResults(window.location.href, false);
  });
  document.addEventListener("visibilitychange", scheduleStatusRefresh);
  scheduleStatusRefresh();
})();
