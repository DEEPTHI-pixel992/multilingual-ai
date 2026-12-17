const btn = document.getElementById("translateBtn");

btn.addEventListener("click", async function () {
    const text = document.getElementById("inputText").value;
    const from = document.getElementById("sourceLang").value;
    const to = document.getElementById("targetLang").value;

    document.getElementById("outputText").value = "Translating...";

    const response = await fetch("/api/translate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: text, source: from, target: to }),
    });

    const data = await response.json();
    document.getElementById("outputText").value = data.translation;

    loadHistory();
});
async function loadHistory() {
    const res = await fetch('/api/history');
    const data = await res.json();
    const box = document.getElementById('historyList');
    box.innerHTML = '';

    if (data.length === 0) {
        box.innerHTML = '<p>No translations yet.</p>';
        return;
    }

    data.forEach(item => {
        const div = document.createElement('div');
        div.className = 'history-item';
        div.innerHTML = `
            <div class="langs">${item.source.toUpperCase()} → ${item.target.toUpperCase()}</div>
            <div>${item.input}</div>
            <div><b>${item.output}</b></div>
            <div class="time">${item.time}</div>
        `;
        box.appendChild(div);
    });
}

// Load history when the page opens
window.addEventListener('DOMContentLoaded', loadHistory);

// ---------- Phase 5: Voice input (speech-to-text) ----------
// Browser speech locales for each of our languages
const SPEECH_LANG = {
    en: "en-IN",
    hi: "hi-IN",
    kn: "kn-IN",
    te: "te-IN",
    ta: "ta-IN",
    ml: "ml-IN",
};

const micBtn = document.getElementById("micBtn");
const listenBtn = document.getElementById("listenBtn");
const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
let recognition = null;
let listening = false;

if (SpeechRec) {
    recognition = new SpeechRec();
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    // When the browser hears something, put it in the input box
    recognition.addEventListener("result", function (event) {
        const said = event.results[0][0].transcript;
        const box = document.getElementById("inputText");
        box.value = (box.value + " " + said).trim();
    });

    // When listening stops, reset the button
    recognition.addEventListener("end", function () {
        listening = false;
        micBtn.classList.remove("active");
        micBtn.textContent = "🎤 Speak";
    });
} else {
    micBtn.disabled = true;
    micBtn.textContent = "🎤 Not supported";
}

micBtn.addEventListener("click", function () {
    if (!recognition) return;
    if (listening) {
        recognition.stop();
        return;
    }
    // Listen in the "From" language
    recognition.lang = SPEECH_LANG[document.getElementById("sourceLang").value] || "en-IN";
    recognition.start();
    listening = true;
    micBtn.classList.add("active");
    micBtn.textContent = "⏹ Stop";
});

// ---------- Phase 5: Voice output (text-to-speech) ----------
listenBtn.addEventListener("click", function () {
    const text = document.getElementById("outputText").value;
    if (!text || text === "Translating...") return;

    window.speechSynthesis.cancel(); // stop anything already speaking
    const utter = new SpeechSynthesisUtterance(text);
    // Speak in the "To" language
    utter.lang = SPEECH_LANG[document.getElementById("targetLang").value] || "en-IN";
    window.speechSynthesis.speak(utter);
});
