(function () {
  const modalElement = document.getElementById("delete-confirm-modal");
  const confirmButton = document.getElementById("confirm-delete-button");
  const paperTitle = document.getElementById("delete-paper-title");
  let pendingForm = null;
  let pendingSubmitter = null;

  document.addEventListener("submit", function (event) {
    const form = event.target;
    if (!(form instanceof HTMLFormElement)) return;
    const submitter = event.submitter;
    const deleteButton = submitter && submitter.matches("[data-confirm-delete]")
      ? submitter
      : form.querySelector("[data-confirm-delete]");
    if (!deleteButton) return;
    if (form.dataset.confirmed === "true") {
      delete form.dataset.confirmed;
      return;
    }
    event.preventDefault();
    pendingForm = form;
    pendingSubmitter = deleteButton;
    paperTitle.textContent = deleteButton.dataset.confirmDelete;
    bootstrap.Modal.getOrCreateInstance(modalElement).show();
  });

  confirmButton.addEventListener("click", function () {
    if (!pendingForm) return;
    const form = pendingForm;
    const submitter = pendingSubmitter;
    pendingForm = null;
    pendingSubmitter = null;
    bootstrap.Modal.getOrCreateInstance(modalElement).hide();
    form.dataset.confirmed = "true";
    form.requestSubmit(submitter);
  });
})();
