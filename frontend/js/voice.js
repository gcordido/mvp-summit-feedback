document.addEventListener("DOMContentLoaded", async function () {
    var recordBtn = document.getElementById("record-btn");
    var transcriptBox = document.getElementById("transcript-box");
    var contentInput = document.getElementById("voice-content");
    var submitBtn = document.getElementById("submit-btn");
    var statusText = document.getElementById("voice-status");
    var form = document.getElementById("voice-form");
    var topicSelect = document.getElementById("topic-select");
    var successMsg = document.getElementById("voice-success");
    var errorMsg = document.getElementById("voice-error");

    // Populate topics dropdown
    try {
        var topics = await api.get("/topics");
        topics.forEach(function (t) {
            var opt = document.createElement("option");
            opt.value = t.id;
            opt.textContent = t.name;
            topicSelect.appendChild(opt);
        });
    } catch (err) {
        console.error("Failed to load topics:", err);
    }

    // Fetch speech token from our API
    var speechToken = null;
    var speechRegion = null;
    var recognizer = null;
    var isRecording = false;
    var finalTranscript = "";

    async function getSpeechToken() {
        try {
            var data = await api.get("/speech-token");
            speechToken = data.token;
            speechRegion = data.region;
            return true;
        } catch (err) {
            console.error("Failed to get speech token:", err);
            showError("Voice recording is not configured. Please contact an administrator to set up Azure Speech Services.");
            recordBtn.disabled = true;
            recordBtn.style.opacity = "0.4";
            return false;
        }
    }

    function showError(msg) {
        errorMsg.textContent = msg;
        errorMsg.style.display = "block";
    }

    function hideError() {
        errorMsg.style.display = "none";
    }

    // Get token on page load
    await getSpeechToken();

    recordBtn.addEventListener("click", async function () {
        hideError();

        if (isRecording) {
            // Stop recording
            if (recognizer) {
                recognizer.stopContinuousRecognitionAsync(
                    function () {
                        isRecording = false;
                        recordBtn.classList.remove("recording");
                        if (finalTranscript.trim()) {
                            statusText.textContent = "Recording stopped";
                            contentInput.value = finalTranscript.trim();
                            submitBtn.disabled = false;
                        } else {
                            statusText.textContent = "Tap to start recording";
                        }
                    },
                    function (err) {
                        console.error("Stop error:", err);
                        isRecording = false;
                        recordBtn.classList.remove("recording");
                    }
                );
            }
            return;
        }

        // Refresh token if needed
        if (!speechToken) {
            var ok = await getSpeechToken();
            if (!ok) return;
        }

        // Start recording
        finalTranscript = "";
        transcriptBox.classList.remove("empty");
        transcriptBox.textContent = "";
        contentInput.value = "";
        submitBtn.disabled = true;

        try {
            var speechConfig = SpeechSDK.SpeechConfig.fromAuthorizationToken(speechToken, speechRegion);
            speechConfig.speechRecognitionLanguage = "en-US";
            var audioConfig = SpeechSDK.AudioConfig.fromDefaultMicrophoneInput();
            recognizer = new SpeechSDK.SpeechRecognizer(speechConfig, audioConfig);

            // Interim results
            recognizer.recognizing = function (s, e) {
                if (e.result.reason === SpeechSDK.ResultReason.RecognizingSpeech) {
                    transcriptBox.textContent = finalTranscript + e.result.text;
                    contentInput.value = (finalTranscript + e.result.text).trim();
                    submitBtn.disabled = !contentInput.value;
                }
            };

            // Final results
            recognizer.recognized = function (s, e) {
                if (e.result.reason === SpeechSDK.ResultReason.RecognizedSpeech) {
                    finalTranscript += e.result.text + " ";
                    transcriptBox.textContent = finalTranscript;
                    contentInput.value = finalTranscript.trim();
                    submitBtn.disabled = !contentInput.value;
                } else if (e.result.reason === SpeechSDK.ResultReason.NoMatch) {
                    // Silence detected — keep listening
                }
            };

            recognizer.canceled = function (s, e) {
                if (e.reason === SpeechSDK.CancellationReason.Error) {
                    console.error("Speech canceled:", e.errorDetails);
                    if (e.errorCode === SpeechSDK.CancellationErrorCode.ConnectionFailure) {
                        showError("Connection failed. Please check your internet connection.");
                    } else if (e.errorCode === SpeechSDK.CancellationErrorCode.AuthenticationFailure) {
                        speechToken = null;
                        showError("Authentication failed. Refreshing token — please try again.");
                    } else {
                        showError("Speech error: " + e.errorDetails);
                    }
                }
                isRecording = false;
                recordBtn.classList.remove("recording");
                statusText.textContent = finalTranscript.trim() ? "Recording stopped" : "Tap to start recording";
            };

            recognizer.sessionStopped = function () {
                isRecording = false;
                recordBtn.classList.remove("recording");
                statusText.textContent = finalTranscript.trim() ? "Recording stopped" : "Tap to start recording";
            };

            recognizer.startContinuousRecognitionAsync(
                function () {
                    isRecording = true;
                    recordBtn.classList.add("recording");
                    statusText.textContent = "Listening...";
                },
                function (err) {
                    console.error("Start error:", err);
                    showError("Could not start recording: " + err);
                    isRecording = false;
                    recordBtn.classList.remove("recording");
                }
            );
        } catch (e) {
            console.error("Recognition setup error:", e);
            showError("Could not initialize speech recognition. Please try again.");
        }
    });

    // Form submission
    form.addEventListener("submit", async function (e) {
        e.preventDefault();
        hideError();

        // Stop recording if still active
        if (isRecording && recognizer) {
            recognizer.stopContinuousRecognitionAsync();
            isRecording = false;
            recordBtn.classList.remove("recording");
        }

        if (!contentInput.value.trim()) {
            statusText.textContent = "Please record some feedback before submitting.";
            return;
        }

        var body = {
            topic_id: topicSelect.value,
            content: contentInput.value.trim(),
            source: "voice",
        };

        var session = document.getElementById("session-name").value.trim();
        if (session) body.session_name = session;

        try {
            await api.post("/feedback", body);
            successMsg.style.display = "block";
            contentInput.value = "";
            finalTranscript = "";
            submitBtn.disabled = true;
            transcriptBox.textContent = "Your spoken words will appear here...";
            transcriptBox.classList.add("empty");
            statusText.textContent = "Tap to start recording";
        } catch (err) {
            console.error("Submission error:", err);
            showError("Submission failed. Please try again.");
        }
    });
});
