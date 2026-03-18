document.addEventListener("DOMContentLoaded", async function () {
    const root = document.getElementById("kiosk-root");
    const params = new URLSearchParams(window.location.search);
    const topicId = params.get("topic");

    if (!topicId) {
        root.innerHTML = '<div class="kiosk-card"><h1>Topic Not Found</h1><p>No topic specified. Use ?topic=ID in the URL.</p></div>';
        return;
    }

    // Fetch topic info
    let topic = null;
    try {
        const topics = await api.get("/topics");
        topic = topics.find(function (t) { return t.id === topicId; });
    } catch (err) {
        console.error("Failed to load topics:", err);
    }

    if (!topic) {
        root.innerHTML = '<div class="kiosk-card"><h1>Topic Not Found</h1><p>The requested feedback topic could not be found.</p></div>';
        return;
    }

    // Render kiosk form
    function esc(str) {
        const el = document.createElement("span");
        el.textContent = str;
        return el.innerHTML;
    }

    root.innerHTML =
        '<div class="kiosk-card">' +
            '<h1>Share Your Feedback</h1>' +
            '<p class="kiosk-subtitle">About: ' + esc(topic.name) + '</p>' +
            '<form id="kiosk-form">' +
                '<div class="form-group">' +
                    '<textarea id="kiosk-content" name="content" rows="6" placeholder="Tap here and start typing your thoughts..." required></textarea>' +
                '</div>' +
                '<div class="form-group">' +
                    '<label class="label-optional">Your name (optional)</label>' +
                    '<input type="text" id="kiosk-name" name="submitter_name" placeholder="Anonymous is fine!">' +
                '</div>' +
                '<button type="submit" class="btn btn-success btn-block btn-lg">Submit Feedback</button>' +
            '</form>' +
        '</div>' +
        '<div id="success-overlay" class="success-overlay" style="display: none;">' +
            '<div class="success-content">' +
                '<div class="success-icon">✅</div>' +
                '<h2>Thank you!</h2>' +
                '<p>Your feedback has been submitted successfully.</p>' +
            '</div>' +
        '</div>';

    const form = document.getElementById("kiosk-form");
    const overlay = document.getElementById("success-overlay");
    const contentField = document.getElementById("kiosk-content");
    const nameField = document.getElementById("kiosk-name");

    form.addEventListener("submit", async function (e) {
        e.preventDefault();

        const content = contentField.value.trim();
        if (!content) return;

        const body = {
            topic_id: topicId,
            content: content,
            source: "kiosk",
        };
        if (nameField.value.trim()) {
            body.submitter_name = nameField.value.trim();
        }

        try {
            await api.post("/feedback", body);
            overlay.style.display = "flex";

            setTimeout(function () {
                overlay.style.display = "none";
                contentField.value = "";
                nameField.value = "";
                contentField.focus();
            }, 5000);
        } catch (err) {
            console.error("Submission error:", err);
        }
    });
});
