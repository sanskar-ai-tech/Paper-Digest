(function () {
  const area = document.getElementById("drop-area");
  const input = document.getElementById("id_pdf_file");
  const nameLabel = document.getElementById("file-name");
  const fileCard = document.getElementById("selected-file-card");
  const fileName = document.getElementById("selected-file-name");
  const fileSize = document.getElementById("selected-file-size");
  const removeButton = document.getElementById("remove-file");
  const errorBox = document.getElementById("upload-error");
  const form = document.getElementById("upload-form");
  const submit = document.getElementById("upload-submit");
  const progress = document.getElementById("upload-progress");
  const progressBar = document.getElementById("upload-progress-bar");
  const progressValue = document.getElementById("upload-progress-value");
  const progressLabel = document.getElementById("upload-progress-label");
  const progressRole = progress.querySelector('[role="progressbar"]');
  const maxFileSize = Number(input.dataset.maxUploadSize) || 25 * 1048576;
  const maxFileSizeMb = (maxFileSize / 1048576).toFixed(0);

  function showError(message) {
    errorBox.textContent = message;
    errorBox.hidden = false;
    if (window.paperDigestToast) window.paperDigestToast(message, "danger");
  }
  function clearError() {
    errorBox.textContent = "";
    errorBox.hidden = true;
  }
  function clearFile() {
    input.value = "";
    fileCard.hidden = true;
    nameLabel.textContent = "No file selected";
    clearError();
  }
  function rejectFile(message) {
    input.value = "";
    fileCard.hidden = true;
    nameLabel.textContent = "No file selected";
    showError(message);
    return false;
  }
  function showFile(file) {
    if (!file) return false;
    const allowedTypes = ["application/pdf", "application/x-pdf", "application/octet-stream"];
    if (!/\.pdf$/i.test(file.name)
        || (file.type && !allowedTypes.includes(file.type.toLowerCase()))) {
      return rejectFile("Choose a valid PDF file.");
    }
    if (file.size > maxFileSize) {
      return rejectFile("The PDF exceeds the " + maxFileSizeMb + " MB upload limit.");
    }
    clearError();
    fileName.textContent = file.name;
    fileSize.textContent = (file.size / 1048576).toFixed(2) + " MB";
    nameLabel.textContent = "PDF selected";
    fileCard.hidden = false;
    return true;
  }
  if (input) input.addEventListener("change", function () {
    if (!showFile(input.files[0])) input.value = "";
  });
  if (removeButton) removeButton.addEventListener("click", clearFile);
  if (area) {
    area.addEventListener("keydown", event => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        input.click();
      }
    });
    ["dragenter", "dragover"].forEach(name => area.addEventListener(name, event => {
      event.preventDefault(); area.classList.add("dragging");
    }));
    ["dragleave", "drop"].forEach(name => area.addEventListener(name, event => {
      event.preventDefault(); area.classList.remove("dragging");
    }));
    area.addEventListener("drop", event => {
      if (event.dataTransfer.files.length) {
        const file = event.dataTransfer.files[0];
        if (!showFile(file)) return;
        const transfer = new DataTransfer();
        transfer.items.add(file);
        input.files = transfer.files;
      }
    });
  }
  if (form) form.addEventListener("submit", function (event) {
    const file = input.files[0];
    if (!showFile(file)) {
      event.preventDefault();
      return;
    }
    event.preventDefault();
    submit.disabled = true;
    submit.textContent = "Uploading...";
    removeButton.disabled = true;
    progress.hidden = false;
    progressLabel.textContent = "Uploading PDF";
    const xhr = new XMLHttpRequest();
    xhr.open("POST", form.action);
    xhr.setRequestHeader("X-Requested-With", "XMLHttpRequest");
    xhr.upload.addEventListener("progress", function (progressEvent) {
      if (!progressEvent.lengthComputable) return;
      const percent = Math.round(progressEvent.loaded / progressEvent.total * 100);
      progressBar.style.width = percent + "%";
      progressValue.textContent = percent + "%";
      progressRole.setAttribute("aria-valuenow", String(percent));
    });
    xhr.addEventListener("load", function () {
      if (xhr.status >= 200 && xhr.status < 400 && xhr.responseURL) {
        progressBar.style.width = "100%";
        progressValue.textContent = "100%";
        progressRole.setAttribute("aria-valuenow", "100");
        progressLabel.textContent = "Upload complete; opening processing status";
        window.location.assign(xhr.responseURL);
        return;
      }
      showError("Upload failed. Check the PDF and try again.");
      submit.disabled = false;
      submit.textContent = "Upload & Analyze";
      removeButton.disabled = false;
    });
    xhr.addEventListener("error", function () {
      showError("The upload could not reach the server. Check your connection and try again.");
      submit.disabled = false;
      submit.textContent = "Upload & Analyze";
      removeButton.disabled = false;
    });
    xhr.send(new FormData(form));
  });
})();
