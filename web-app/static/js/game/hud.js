function updateGameHUD({ score, bananas } = {}) {
    if (Number.isFinite(score)) {
        document.getElementById("hud-score").textContent = score;
    }

    if (Number.isFinite(bananas)) {
        document.getElementById("hud-bananas").textContent = bananas;
    }
}

function updateMicrophoneHUD() {
    const level = Math.max(0, Math.min(100, volumeLevel));
    const meter = document.getElementById("volume-meter");
    const status = document.getElementById("voice-status");
    const voiceState = getVoiceState();

    meter.value = level;

    if (inputMethod === "keyboard") {
        status.textContent = "Keyboard mode";
    } else if (!microphone) {
        status.textContent = "Microphone disabled";
    } else if (voiceState === "jump") {
        status.textContent = "Loud voice - jump";
    } else if (voiceState === "walk") {
        status.textContent = "Speaking - walk";
    } else {
        status.textContent = "Quiet - idle";
    }
}

setInterval(updateMicrophoneHUD, 50);