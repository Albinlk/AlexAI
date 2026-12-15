# Voice & Speech Pipeline Specification

## 1. Zero-Cost Audio Architecture

The voice pipeline runs **100% locally in Google Chrome** using standard browser APIs without external paid STT (Speech-to-Text) or TTS (Text-to-Speech) service dependencies.

- **Speech Recognition (Ear)**: `webkitSpeechRecognition`
- **Speech Synthesis (Mouth)**: `window.speechSynthesis` (Web Speech API)
- **Voice Preference**: British English voice (`en-GB`), e.g., `"Google UK English Male"`, `"Daniel"`, or `"Arthur"`.

---

## 2. Audio Autoplay & Interaction Guard

Browsers block programmatic speech synthesis until the user performs their first user gesture (click, tap, or keydown).

### The First-Click Gate
```javascript
let audioUnlocked = false;

function unlockAudio() {
  if (audioUnlocked) return;
  audioUnlocked = true;
  
  // Warm up speech synthesis with a silent utterance
  const silentUtterance = new SpeechSynthesisUtterance('');
  window.speechSynthesis.speak(silentUtterance);
  
  // Trigger initial boot greeting
  speak("Hello, sir.");
}

window.addEventListener('click', unlockAudio, { once: true });
window.addEventListener('keydown', unlockAudio, { once: true });
```

---

## 3. The Speech Buffering Engine (`FINISH_MS = 900`)

### The Mid-Sentence Pause Problem
Standard `webkitSpeechRecognition` fires `onresult` with `isFinal = true` whenever the speaker pauses. In human speech, natural pauses occur mid-thought (e.g., *"Build me a... [pause] ...mechanical watch movement"*). Submitting immediately on `isFinal` cuts off sentences prematurely.

### The Unified Buffer Algorithm
All speech results pass through a single buffer controlled by a single constant: `const FINISH_MS = 900;`

```mermaid
flowchart TD
    SpeechIn[User Speaks Voice Input] --> CheckBypass{Is short interrupt?<br/>'stop' / 'wait'}
    CheckBypass -- Yes --> FastFire[Bypass Buffer: Fire Handler Immediately]
    CheckBypass -- No --> AppendBuffer[Append to Text Buffer]
    AppendBuffer --> ResetTimer[Reset Finish Timer to 900ms]
    ResetTimer --> Wait[Wait FINISH_MS]
    Wait -->|More audio arrives before timeout| AppendBuffer
    Wait -->|Timer fires without new speech| Dispatch[Dispatch Full Utterance to Voice Router]
```

### Reference Implementation
```javascript
const FINISH_MS = 900;
let speechBuffer = '';
let speechTimer = null;

const IMMEDIATE_INTERRUPTS = new Set(['stop', 'wait', 'cancel', 'halt', 'quiet']);

recognition.onresult = (event) => {
  let interimTranscript = '';
  for (let i = event.resultIndex; i < event.results.length; ++i) {
    const transcript = event.results[i][0].transcript.trim().toLowerCase();
    
    // Check for instant interrupt words
    if (IMMEDIATE_INTERRUPTS.has(transcript)) {
      clearTimeout(speechTimer);
      speechBuffer = '';
      executeInterrupt(transcript);
      return;
    }
    
    if (event.results[i].isFinal) {
      speechBuffer += (speechBuffer ? ' ' : '') + transcript;
    } else {
      interimTranscript += transcript;
    }
  }

  // Update real-time status HUD
  updateStatus('listening', interimTranscript || speechBuffer);

  // Buffer reset
  clearTimeout(speechTimer);
  speechTimer = setTimeout(() => {
    if (speechBuffer.trim()) {
      const finalUtterance = speechBuffer.trim();
      speechBuffer = '';
      dispatchVoiceRoute(finalUtterance);
    }
  }, FINISH_MS);
};
```

---

## 4. The Voice Routing Engine

Before any voice sentence is sent to Claude Opus 5.5, it passes through a prioritized list of **Voice Routes**. Each route is registered as `{ pattern: RegExp, handler: Function, instant: boolean }`.

### Precedence Table

| Priority | Trigger Pattern / Phrases | Destination / Handler | Instant | Description |
| :--- | :--- | :--- | :--- | :--- |
| **0** | `stop`, `wait`, `cancel` | `emergencyStop()` | Yes | Halts active speech, cancels streaming build |
| **1** | `remember that (.+)`, `note to self (.+)` | `POST /remember` | No | Appends to captures folder & creates live node |
| **2** | `pull it apart`, `explode` *(Stage Open)* | `stage.pullApart()` | Yes | Triggers exploded view animation |
| **3** | `put it back together`, `assemble` | `stage.putTogether()`| Yes | Collapses exploded view |
| **4** | `from the top`, `from the front`, `zoom in` | `stage.setCamera()` | Yes | Repositions 3D camera instantly |
| **5** | `studio`, `day`, `sunset`, `night` | `stage.setLighting()`| Yes | Changes environment lighting preset |
| **6** | `3d print it`, `export stl` | `POST /export-stl` | No | Exports meshes to `~/Downloads` |
| **7** | `render it`, `photograph it`, `make it real` | `POST /photo` | No | Triggers studio product photo render |
| **8** | `put the roof on`, `take the roof off` | `stage.toggleRoof()` | Yes | Architect roof opacity toggle |
| **9** | `how much did that cost` | `showReceipt()` | Yes | Speaks API usage cost from receipt log |
| **10**| `build / make / design me a <physical>` | `POST /build` | No | Verified physical objects list |
| **11**| *Any speech while Workshop is open* | `POST /build/{id}/say`| No | Incremental changes or build inspection |
| **12**| *Default Fallback* | `POST /chat` | No | General knowledge query to Butler |

---

## 5. The Silence & Testing Guard (`?mute=1`)

To prevent background tabs and automated test harnesses (`preflight.py`, `drill.py`) from generating audible audio, the speak function enforces an inescapable mute check:

```javascript
function speak(text) {
  // CRITICAL: Single point of speech control
  const urlParams = new URLSearchParams(window.location.search);
  if (urlParams.get('mute') === '1') {
    console.log('[MUTE ACTIVE] Suppressed speech:', text);
    return;
  }
  
  if (!text || !text.trim()) return;
  
  window.speechSynthesis.cancel(); // Stop any pending utterance
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.voice = selectedBritishVoice;
  utterance.rate = 1.05;
  utterance.pitch = 0.95;
  
  utterance.onstart = () => updateStatus('speaking', text);
  utterance.onend = () => updateStatus('idle', '');
  
  window.speechSynthesis.speak(utterance);
}
```

---

## 6. HUD Status State Machine

A discrete status pill displayed at the bottom of the viewer provides continuous transparency:

- `LISTENING`: Microphone active; displaying real-time interim speech transcription.
- `THINKING`: Buffer committed; waiting for Claude API response (with periodic 10-second chatter lines).
- `SPEAKING`: Browser Web Speech synthesis active.
- `IDLE`: Ready for user input.
