let audioContext;
let microphone;
let volumeInterval;
let volumeLevel = 0;

const micButton = document.getElementById("mic-button");
const volumeDisplay = document.getElementById("volume");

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