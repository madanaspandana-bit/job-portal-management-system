/* Client-side interactivity & validation for Job Portal Management System */

document.addEventListener("DOMContentLoaded", () => {
  // Bootstrap custom form validation
  const forms = document.querySelectorAll(".needs-validation");
  forms.forEach((form) => {
    form.addEventListener("submit", (event) => {
      const passwordInput = form.querySelector("#password");
      const confirmInput = form.querySelector("#confirm_password");
      if (passwordInput && confirmInput) {
        if (passwordInput.value !== confirmInput.value) {
          confirmInput.setCustomValidity("Passwords do not match");
        } else {
          confirmInput.setCustomValidity("");
        }
      }

      if (!form.checkValidity()) {
        event.preventDefault();
        event.stopPropagation();
      }
      form.classList.add("was-validated");
    });
  });

  // Password visibility toggle buttons
  document.querySelectorAll("[data-toggle-password]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const targetId = btn.getAttribute("data-toggle-password");
      const input = document.getElementById(targetId);
      if (!input) return;
      const isPassword = input.type === "password";
      input.type = isPassword ? "text" : "password";
      const icon = btn.querySelector("i");
      if (icon) {
        icon.className = isPassword ? "bi bi-eye-slash" : "bi bi-eye";
      }
    });
  });

  // Auto-dismiss non-error flash alerts after 6 seconds
  document.querySelectorAll(".alert-dismissible[data-auto-dismiss='true']").forEach((alertEl) => {
    setTimeout(() => {
      const bsAlert = bootstrap.Alert.getOrCreateInstance(alertEl);
      bsAlert.close();
    }, 6000);
  });

  // Delete confirmation modal population (Admin Jobs page)
  const deleteModal = document.getElementById("deleteJobModal");
  if (deleteModal) {
    deleteModal.addEventListener("show.bs.modal", (event) => {
      const button = event.relatedTarget;
      if (!button) return;
      const jobTitle = button.getAttribute("data-job-title") || "this job";
      const deleteUrl = button.getAttribute("data-delete-url");
      const titleSpan = deleteModal.querySelector("#deleteJobTitle");
      const deleteForm = deleteModal.querySelector("#deleteJobForm");
      if (titleSpan) titleSpan.textContent = jobTitle;
      if (deleteForm && deleteUrl) deleteForm.setAttribute("action", deleteUrl);
    });
  }

  // Cover letter character counter
  const coverLetter = document.getElementById("cover_letter");
  const coverCounter = document.getElementById("coverLetterCount");
  if (coverLetter && coverCounter) {
    const updateCount = () => {
      coverCounter.textContent = `${coverLetter.value.length} / 3000 characters`;
    };
    coverLetter.addEventListener("input", updateCount);
    updateCount();
  }
});
