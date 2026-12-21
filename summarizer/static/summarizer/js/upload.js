(function () {
  const area = document.getElementById("drop-area");
  const input = document.getElementById("id_pdf_file");
  const nameLabel = document.getElementById("file-name");
  const form = document.getElementById("upload-form");
  const submit = document.getElementById("upload-submit");
  function showFile(file) {
    if (!file) return;
    nameLabel.textContent = file.name + " (" + (file.size / 1048576).toFixed(2) + " MB)";
  }
  if (input) input.addEventListener("change", function () { showFile(input.files[0]); });
  if (area) {
    ["dragenter", "dragover"].forEach(name => area.addEventListener(name, event => {
      event.preventDefault(); area.classList.add("dragging");
    }));
    ["dragleave", "drop"].forEach(name => area.addEventListener(name, event => {
      event.preventDefault(); area.classList.remove("dragging");
    }));
    area.addEventListener("drop", event => {
      if (event.dataTransfer.files.length) {
        const file = event.dataTransfer.files[0];
        if (!file.name.toLowerCase().endsWith(".pdf")) {
          nameLabel.textContent = "Please select a PDF file.";
          return;
        }
        const transfer = new DataTransfer();
        transfer.items.add(file);
        input.files = transfer.files;
        showFile(file);
      }
    });
  }
  if (form) form.addEventListener("submit", function () {
    submit.disabled = true;
    submit.textContent = "Uploading...";
  });
})();
