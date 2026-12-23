(function () {
  const config = JSON.parse(document.getElementById("processing-config").textContent);
  const page = document.getElementById("processing-view");
  const bar = document.getElementById("progress-bar");
  const step = document.getElementById("current-step");
  const statusLabel = document.getElementById("status-label");
  const errorBox = document.getElementById("processing-error");
  const retryForm = document.getElementById("retry-form");
  const elapsedLabel = document.getElementById("elapsed-time");
  const steps = Array.from(document.querySelectorAll(".processing-step"));
  const storageKey = "paperdigest-processing-start-" + config.paperId;
  let startedAt = Number(sessionStorage.getItem(storageKey));
  if (!startedAt) {
    startedAt = Date.now();
    sessionStorage.setItem(storageKey, String(startedAt));
  }
  let timer = null;

  function formatElapsed(milliseconds) {
    const totalSeconds = Math.floor(milliseconds / 1000);
    const hours = Math.floor(totalSeconds / 3600);
    const minutes = Math.floor((totalSeconds % 3600) / 60);
    const seconds = totalSeconds % 60;
    const padded = value => String(value).padStart(2, "0");
    return hours
      ? padded(hours) + ":" + padded(minutes) + ":" + padded(seconds)
      : padded(minutes) + ":" + padded(seconds);
  }

  function updateElapsed() {
    elapsedLabel.textContent = formatElapsed(Date.now() - startedAt);
  }

  function updateChecklist(status, currentStep) {
    const currentIndex = steps.findIndex(item => item.dataset.step === currentStep);
    steps.forEach((item, index) => {
      let state = "pending";
      if (status === "DONE" || (currentIndex >= 0 && index < currentIndex)) {
        state = "done";
      } else if (status === "FAILED" && index === currentIndex) {
        state = "failed";
      } else if (status === "PROCESSING" && index === currentIndex) {
        state = "current";
      }
      item.dataset.state = state;
      item.querySelector(".step-state").textContent =
        state === "done" ? "Done" : state === "current" ? "Current"
          : state === "failed" ? "Failed" : "Pending";
      if (state === "current" || state === "failed") {
        item.setAttribute("aria-current", "step");
      } else {
        item.removeAttribute("aria-current");
      }
      item.querySelector(".step-indicator").textContent =
        state === "done" ? "✓" : state === "current" ? "●"
          : state === "failed" ? "!" : "○";
    });
  }

  function updateProgress(percent) {
    const value = Math.max(0, Math.min(100, Number(percent) || 0));
    bar.style.width = value + "%";
    bar.textContent = value + "%";
    bar.parentElement.setAttribute("aria-valuenow", String(value));
  }

  function showFailure(message) {
    errorBox.classList.remove("d-none");
    errorBox.textContent = message || "Processing failed.";
    retryForm.classList.remove("d-none");
  }

  async function poll() {
    try {
      const response = await fetch(config.statusUrl, {headers: {"Accept": "application/json"}});
      if (!response.ok) throw new Error("Status unavailable");
      const data = await response.json();
      updateProgress(data.progress_percent);
      updateChecklist(data.status, data.current_step);
      step.textContent = data.status === "FAILED"
        ? "Failed during " + (data.current_step || "processing")
        : data.current_step || "";
      statusLabel.textContent = data.status.charAt(0) + data.status.slice(1).toLowerCase();
      if (data.status === "DONE") {
        clearInterval(timer);
        clearInterval(elapsedTimer);
        window.location.assign(config.resultUrl);
      } else if (data.status === "FAILED") {
        clearInterval(timer);
        clearInterval(elapsedTimer);
        showFailure(data.error_message);
      }
    } catch (error) {
      statusLabel.textContent = "Reconnecting to processing status...";
      clearInterval(timer);
      setTimeout(function () { timer = setInterval(poll, 3000); }, 3000);
    }
  }

  updateChecklist(page.dataset.status, page.dataset.currentStep);
  updateElapsed();
  const elapsedTimer = setInterval(updateElapsed, 1000);
  retryForm.addEventListener("submit", function () {
    sessionStorage.setItem(storageKey, String(Date.now()));
  });
  timer = setInterval(poll, 1000);
  poll();
})();
