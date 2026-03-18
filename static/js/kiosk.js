document.addEventListener("DOMContentLoaded", function () {
    const form = document.getElementById("kiosk-form");
    const overlay = document.getElementById("success-overlay");
    const contentField = document.getElementById("kiosk-content");
    const nameField = document.getElementById("kiosk-name");
    const topicSlug = form.dataset.topicSlug;

    form.addEventListener("submit", async function (e) {
        e.preventDefault();

        const content = contentField.value.trim();
        if (!content) return;

        const formData = new FormData();
        formData.append("content", content);
        if (nameField.value.trim()) {
            formData.append("submitter_name", nameField.value.trim());
        }

        try {
            const response = await fetch(`/kiosk/${topicSlug}/submit`, {
                method: "POST",
                body: formData,
            });

            const data = await response.json();

            if (data.success) {
                overlay.style.display = "flex";

                setTimeout(function () {
                    overlay.style.display = "none";
                    contentField.value = "";
                    nameField.value = "";
                    contentField.focus();
                }, 5000);
            }
        } catch (err) {
            console.error("Submission error:", err);
        }
    });
});
