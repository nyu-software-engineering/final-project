let audioContext;
let microphone;
let volumeInterval;
let volumeLevel = 0;
let microphoneSensitivity = 50;

const micButton = document.getElementById("mic-button");
const volumeDisplay = document.getElementById("volume");

const sensitivitySlider = document.getElementById("sensitivity-slider");
const sensitivityDisplay = document.getElementById("sensitivity-value");

sensitivitySlider.addEventListener("input", () => {
    microphoneSensitivity = Number(sensitivitySlider.value);
    sensitivityDisplay.textContent = microphoneSensitivity;
});

function getVoiceThresholds() {
    const factor = 1.75 - microphoneSensitivity * 0.015;

    return {
        walk: 10 * factor,
        jump: 35 * factor
    };
}

function getVoiceState() {
    const thresholds = getVoiceThresholds();

    if (volumeLevel >= thresholds.jump) {
        return "jump";
    }

    if (volumeLevel >= thresholds.walk) {
        return "walk";
    }

    return "idle";
}

async function startMicrophone() {
    microphone = await navigator.mediaDevices.getUserMedia({
        audio: true
    });

    audioContext = new AudioContext();
    await audioContext.resume();

    const source = audioContext.createMediaStreamSource(microphone);
    const analyser = audioContext.createAnalyser();

    source.connect(analyser);

    const samples = new Float32Array(analyser.fftSize);

    volumeInterval = setInterval(() => {
        analyser.getFloatTimeDomainData(samples);

        let sum = 0;

        for (let sample of samples) {
            sum += sample * sample;
        }

        volumeLevel = Math.sqrt(sum / samples.length) * 100;
        volumeDisplay.textContent = volumeLevel.toFixed(1);
    }, 50);
}

async function stopMicrophone() {
    clearInterval(volumeInterval);

    if (microphone) {
        microphone.getTracks().forEach(track => track.stop());
        microphone = null;
    }

    if (audioContext) {
        await audioContext.close();
        audioContext = null;
    }

    volumeLevel = 0;
    volumeDisplay.textContent = "0";
}

micButton.addEventListener("click", async () => {
    micButton.disabled = true;

    try {
        if (microphone) {
            await stopMicrophone();
            micButton.textContent = "Enable Microphone";
        } else {
            await startMicrophone();
            micButton.textContent = "Disable Microphone";
        }
    } catch (error) {
        await stopMicrophone();
        micButton.textContent = "Enable Microphone";
        alert("Microphone error: " + error.message);
    } finally {
        micButton.disabled = false;
    }
});