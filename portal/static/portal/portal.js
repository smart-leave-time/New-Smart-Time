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

// Hide private content before a history snapshot. Recheck the session on restore.
window.addEventListener("pagehide", () => {
    if (document.querySelector(".role")) document.body.hidden = true;
});
window.addEventListener("pageshow", (event) => {
    if (event.persisted) window.location.reload();
});
