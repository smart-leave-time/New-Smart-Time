const toggle = document.getElementById("toggle");
if (toggle) {
    const password = document.getElementById("id_password");
    toggle.hidden = false;
    toggle.addEventListener("click", () => {
        const show = password.type === "password";
        password.type = show ? "text" : "password";
        toggle.textContent = show ? "Hide" : "Show";
        toggle.setAttribute("aria-label", toggle.textContent + " password");
    });
}

const weekForm = document.getElementById("week-form");
if (weekForm) {
    const submit = weekForm.querySelector('button[type="submit"]');
    const label = submit.textContent;
    const progress = document.getElementById("week-progress");
    let retryTimer;

    function resetWeekButton() {
        clearTimeout(retryTimer);
        submit.disabled = false;
        submit.textContent = label;
        progress.textContent = "";
    }

    weekForm.addEventListener("submit", (event) => {
        if (submit.disabled) {
            event.preventDefault();
            return;
        }
        if (event.defaultPrevented) return;

        // Keep the date and CSRF token enabled for the normal Django POST.
        submit.disabled = true;
        submit.textContent = "Loading…";
        progress.textContent = "Loading week…";
        // A cancelled native POST can leave this page open without an error event.
        retryTimer = setTimeout(resetWeekButton, 5000);
    });
    weekForm.addEventListener("input", resetWeekButton);
    window.addEventListener("pageshow", resetWeekButton);
}

// Keep the clicked button's action in the POST. Ignore a second submit.
for (const form of document.querySelectorAll(".work-save")) {
    form.addEventListener("submit", (event) => {
        if (form.hasAttribute("aria-busy")) {
            event.preventDefault();
            return;
        }
        form.setAttribute("aria-busy", "true");
        setTimeout(() => form.removeAttribute("aria-busy"), 5000);
    });
}

// Hide private content before a history snapshot. Recheck the session on restore.
window.addEventListener("pagehide", () => {
    if (document.querySelector(".role")) document.body.hidden = true;
});
window.addEventListener("pageshow", (event) => {
    if (event.persisted) window.location.reload();
});
