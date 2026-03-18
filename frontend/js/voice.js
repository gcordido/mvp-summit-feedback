document.addEventListener("DOMContentLoaded", async function () {
    const recordBtn = document.getElementById("record-btn");
    const transcriptBox = document.getElementById("transcript-box");
    const contentInput = document.getElementById("voice-content");
    const submitBtn = document.getElementById("submit-btn");
    const statusText = document.getElementById("voice-status");
    const form = document.getElementById("voice-form");
    const topicSelect = document.getElementById("topic-select");
    const successMsg = document.getElementById("voice-success");

    // Populate topics dropdown
    try {
        const topics = await api.get("/topics");
        topics.forEach(function (t) {
            const opt = document.createElement("option");
            opt.value = t.id;
            opt.textContent = t.name;
            topicSelect.appendChild(opt);
        });
    } catch (err) {
        console.error("Failed to load topics:", err);
    }

    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;

    if (!SpeechRecognition) {
        statusText.textContent = "Speech recognition is not supported in this browser. Please type your feedback below.";
        recordBtn.disabled = true;
        recordBtn.style.opacity = "0.4";

        const fallback = document.createElement("textarea");
        fallback.id = "transcript-fallback";
        fallback.rows = 5;
        fallback.placeholder = "Type your feedback here...";
        fallback.className = "transcript-box";
        fallback.addEventListener("input", function () {
            const text = fallback.value.trim();
            contentInput.value = text;
            submitBtn.disabled = !text;
        });
        transcriptBox.replaceWith(fallback);
        setupSubmit();
        return;
    }

    let recognition = null;
    let isRecording = false;
    let shouldBeRecording = false;
    let finalTranscript = "";

    function createRecognition() {
        const rec = new SpeechRecognition();
        rec.continuous = true;
        rec.interimResults = true;
        rec.lang = "en-US";

        rec.onstart = function () {
            isRecording = true;
            recordBtn.classList.add("recording");
            statusText.textContent = "Listening...";
        };

        rec.onresult = function (event) {
            let interimTranscript = "";

            for (let i = event.resultIndex; i < event.results.length; i++) {
                const transcript = event.results[i][0].transcript;
                if (event.results[i].isFinal) {
                    finalTranscript += transcript + " ";
                } else {
                    interimTranscript += transcript;
                }
            }

            transcriptBox.textContent = finalTranscript + interimTranscript;
            contentInput.value = (finalTranscript + interimTranscript).trim();
            submitBtn.disabled = !contentInput.value;
        };

        rec.onerror = function (event) {
            console.error("Speech recognition error:", event.error);

            if (event.error === "no-speech") {
                // Don't stop — just let onend auto-restart
                return;
            } else if (event.error === "audio-capture") {
                statusText.textContent = "No microphone found. Please check your device.";
                shouldBeRecording = false;
            } else if (event.error === "not-allowed") {
                statusText.textContent = "Microphone access denied. Please allow microphone access and try again.";
                shouldBeRecording = false;
            } else if (event.error === "aborted") {
                return;
            } else {
                statusText.textContent = "Error occurred. Tap to try again.";
                shouldBeRecording = false;
            }

            isRecording = false;
            recordBtn.classList.remove("recording");
        };

        rec.onend = function () {
            isRecording = false;

            // Auto-restart if the user hasn't pressed stop
            if (shouldBeRecording) {
                try {
                    recognition = createRecognition();
                    recognition.start();
                } catch (e) {
                    console.error("Failed to restart recognition:", e);
                    shouldBeRecording = false;
                    recordBtn.classList.remove("recording");
                    statusText.textContent = finalTranscript.trim()
                        ? "Recording stopped"
                        : "Tap to start recording";
                }
                return;
            }

            recordBtn.classList.remove("recording");
            if (finalTranscript.trim()) {
                statusText.textContent = "Recording stopped";
                contentInput.value = finalTranscript.trim();
                submitBtn.disabled = false;
            } else {
                statusText.textContent = "Tap to start recording";
            }
        };

        return rec;
    }

    recordBtn.addEventListener("click", function () {
        if (shouldBeRecording) {
            shouldBeRecording = false;
            if (recognition) {
                try { recognition.stop(); } catch (e) { /* ignore */ }
            }
        } else {
            finalTranscript = "";
            transcriptBox.classList.remove("empty");
            transcriptBox.textContent = "";
            shouldBeRecording = true;
            recognition = createRecognition();
            try {
                recognition.start();
            } catch (e) {
                console.error("Failed to start recognition:", e);
                shouldBeRecording = false;
                statusText.textContent = "Could not start recording. Please try again.";
            }
        }
    });

    setupSubmit();

    function setupSubmit() {
        form.addEventListener("submit", async function (e) {
            e.preventDefault();

            if (!contentInput.value.trim()) {
                statusText.textContent = "Please record some feedback before submitting.";
                return;
            }

            const body = {
                topic_id: topicSelect.value,
                content: contentInput.value.trim(),
                source: "voice",
            };

            const session = document.getElementById("session-name").value.trim();
            if (session) body.session_name = session;

            try {
                await api.post("/feedback", body);
                successMsg.style.display = "block";
                contentInput.value = "";
                submitBtn.disabled = true;
                if (transcriptBox) {
                    transcriptBox.textContent = "Your spoken words will appear here...";
                    transcriptBox.classList.add("empty");
                }
                const fallback = document.getElementById("transcript-fallback");
                if (fallback) fallback.value = "";
                statusText.textContent = "Tap to start recording";
            } catch (err) {
                console.error("Submission error:", err);
                statusText.textContent = "Submission failed. Please try again.";
            }
        });
    }
});
