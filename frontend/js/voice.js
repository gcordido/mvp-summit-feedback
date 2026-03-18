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
    let restartTimer = null;
    let restartCount = 0;
    var MAX_RESTARTS = 10;

    function startRecognition() {
        if (!shouldBeRecording) return;
        try {
            recognition = new SpeechRecognition();
            recognition.continuous = true;
            recognition.interimResults = true;
            recognition.lang = "en-US";
            recognition.onstart = onRecStart;
            recognition.onresult = onRecResult;
            recognition.onerror = onRecError;
            recognition.onend = onRecEnd;
            recognition.start();
        } catch (e) {
            console.error("Failed to start recognition:", e);
            stopEverything("Could not start recording. Please try again.");
        }
    }

    function stopEverything(msg) {
        shouldBeRecording = false;
        isRecording = false;
        clearTimeout(restartTimer);
        recordBtn.classList.remove("recording");
        statusText.textContent = msg || "Tap to start recording";
    }

    function scheduleRestart() {
        if (!shouldBeRecording) return;
        restartCount++;
        if (restartCount > MAX_RESTARTS) {
            stopEverything(finalTranscript.trim()
                ? "Recording stopped — tap to restart"
                : "Tap to start recording");
            return;
        }
        // Keep the visual recording state while we restart
        recordBtn.classList.add("recording");
        statusText.textContent = "Listening...";
        restartTimer = setTimeout(startRecognition, 300);
    }

    function onRecStart() {
        isRecording = true;
        restartCount = 0;
        recordBtn.classList.add("recording");
        statusText.textContent = "Listening...";
    }

    function onRecResult(event) {
        restartCount = 0;
        var interimTranscript = "";

        for (var i = event.resultIndex; i < event.results.length; i++) {
            var transcript = event.results[i][0].transcript;
            if (event.results[i].isFinal) {
                finalTranscript += transcript + " ";
            } else {
                interimTranscript += transcript;
            }
        }

        transcriptBox.textContent = finalTranscript + interimTranscript;
        contentInput.value = (finalTranscript + interimTranscript).trim();
        submitBtn.disabled = !contentInput.value;
    }

    function onRecError(event) {
        console.warn("Speech recognition error:", event.error);
        // These are recoverable — let onend restart
        if (event.error === "no-speech" || event.error === "aborted") {
            return;
        }
        if (event.error === "network") {
            stopEverything("Network error — Chrome requires an internet connection for voice recognition. Please check your connection and try again.");
            showFallbackTextarea();
        } else if (event.error === "audio-capture") {
            stopEverything("No microphone found. Please check your device.");
        } else if (event.error === "not-allowed") {
            stopEverything("Microphone access denied. Please allow microphone access in your browser settings.");
        } else {
            stopEverything("Error: " + event.error + ". Tap to try again.");
        }
    }

    function showFallbackTextarea() {
        if (document.getElementById("transcript-fallback")) return;
        var fallback = document.createElement("textarea");
        fallback.id = "transcript-fallback";
        fallback.rows = 5;
        fallback.placeholder = "Type your feedback here instead...";
        fallback.className = "transcript-box";
        fallback.style.marginTop = "1rem";
        fallback.addEventListener("input", function () {
            var text = fallback.value.trim();
            contentInput.value = text;
            submitBtn.disabled = !text;
        });
        transcriptBox.parentNode.insertBefore(fallback, transcriptBox.nextSibling);
    }

    function onRecEnd() {
        isRecording = false;
        if (shouldBeRecording) {
            scheduleRestart();
        } else {
            recordBtn.classList.remove("recording");
            if (finalTranscript.trim()) {
                statusText.textContent = "Recording stopped";
                contentInput.value = finalTranscript.trim();
                submitBtn.disabled = false;
            } else {
                statusText.textContent = "Tap to start recording";
            }
        }
    }

    recordBtn.addEventListener("click", function () {
        if (shouldBeRecording) {
            shouldBeRecording = false;
            clearTimeout(restartTimer);
            if (recognition) {
                try { recognition.stop(); } catch (e) { /* ignore */ }
            }
        } else {
            finalTranscript = "";
            restartCount = 0;
            transcriptBox.classList.remove("empty");
            transcriptBox.textContent = "";
            shouldBeRecording = true;
            startRecognition();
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
