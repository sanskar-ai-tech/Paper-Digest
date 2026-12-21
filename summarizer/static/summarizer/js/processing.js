(function () {
  const config = JSON.parse(document.getElementById("processing-config").textContent);
  const bar = document.getElementById("progress-bar");
  const step = document.getElementById("current-step");
  const statusLabel = document.getElementById("status-label");
  const errorBox = document.getElementById("processing-error");
  let timer = null;

  async function poll() {
    try {
      const response = await fetch(config.statusUrl, {headers: {"Accept": "application/json"}});
      if (!response.ok) throw new Error("Status unavailable");
      const data = await response.json();
      bar.style.width = data.progress_percent + "%";
      bar.textContent = data.progress_percent + "%";
      step.textContent = data.current_step || "";
      statusLabel.textContent = data.status.charAt(0) + data.status.slice(1).toLowerCase();
      if (data.status === "DONE") {
        clearInterval(timer);
        window.location.assign(config.resultUrl);
      } else if (data.status === "FAILED") {
        clearInterval(timer);
        errorBox.classList.remove("d-none");
        errorBox.textContent = data.error_message || "Processing failed.";
      }
    } catch (error) {
      clearInterval(timer);
      setTimeout(function () { timer = setInterval(poll, 3000); }, 3000);
    }
  }
  timer = setInterval(poll, 1000);
})();
