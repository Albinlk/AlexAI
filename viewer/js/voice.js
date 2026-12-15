/**
 * voice.js - Browser-native voice engine for Jarvis.
 * Uses Web Speech API & webkitSpeechRecognition. Zero paid speech services.
 */

const FINISH_MS = 900;
let speechBuffer = '';
let finishTimer = null;
let recognition = null;
let audioUnlocked = false;
let britishVoice = null;

// Registry of Voice Routes: checked BEFORE a sentence goes to the brain
const voiceRoutes = [];

export function registerVoiceRoute(pattern, handler, isInstant = false) {
  voiceRoutes.push({ pattern, handler, isInstant });
}

export function initVoiceEngine({ onTranscript, onStatusChange, onSpeechEnd }) {
  // 1. Voice Synthesis Setup
  function selectBritishVoice() {
    const voices = window.speechSynthesis.getVoices();
    // Prioritize British English male/female voices
    britishVoice = voices.find(v => v.lang === 'en-GB' || v.lang.startsWith('en-GB')) ||
                   voices.find(v => v.lang.includes('GB')) ||
                   voices.find(v => v.lang.startsWith('en')) ||
                   voices[0];
  }

  if (window.speechSynthesis) {
    window.speechSynthesis.onvoiceschanged = selectBritishVoice;
    selectBritishVoice();
  }

  // 2. Audio Unlock on first user gesture
  function unlockAudio() {
    if (audioUnlocked) return;
    audioUnlocked = true;
    if (window.speechSynthesis) {
      const silent = new SpeechSynthesisUtterance('');
      window.speechSynthesis.speak(silent);
    }
    window.removeEventListener('click', unlockAudio);
    window.removeEventListener('keydown', unlockAudio);
  }
  window.addEventListener('click', unlockAudio, { once: true });
  window.addEventListener('keydown', unlockAudio, { once: true });

  // 3. Speech Recognition Setup
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    console.warn('Speech recognition not supported in this browser. Use Chrome.');
    return { speak, toggleListen: () => false };
  }

  recognition = new SpeechRecognition();
  recognition.continuous = true;
  recognition.interimResults = true;
  recognition.lang = 'en-GB';

  let isListening = false;

  recognition.onstart = () => {
    isListening = true;
    onStatusChange('listening', 'Listening...');
  };

  recognition.onend = () => {
    isListening = false;
    onStatusChange('idle', 'Ready');
  };

  recognition.onerror = (event) => {
    console.error('Speech recognition error:', event.error);
    isListening = false;
    onStatusChange('idle', 'Ready');
  };

  // THE PART EVERYONE GETS WRONG: Debouncing speech finalization
  const INTERRUPT_WORDS = new Set(['stop', 'wait', 'cancel', 'quiet', 'halt']);

  recognition.onresult = (event) => {
    let interim = '';

    for (let i = event.resultIndex; i < event.results.length; ++i) {
      const transcript = event.results[i][0].transcript.trim();
      const lower = transcript.toLowerCase();

      // Immediate interrupt words bypass the buffer and fire instantly
      if (INTERRUPT_WORDS.has(lower)) {
        clearTimeout(finishTimer);
        speechBuffer = '';
        window.speechSynthesis.cancel();
        onStatusChange('idle', 'Halted');
        executeVoiceDispatch('stop');
        return;
      }

      if (event.results[i].isFinal) {
        speechBuffer += (speechBuffer ? ' ' : '') + transcript;
      } else {
        interim += transcript;
      }
    }

    onTranscript(interim || speechBuffer);

    // Buffer wait window: restart timer on any new speech
    clearTimeout(finishTimer);
    finishTimer = setTimeout(() => {
      if (speechBuffer.trim()) {
        const fullSentence = speechBuffer.trim();
        speechBuffer = '';
        executeVoiceDispatch(fullSentence);
      }
    }, FINISH_MS);
  };

  function executeVoiceDispatch(sentence) {
    onStatusChange('thinking', 'Processing...');
    
    // Check registered voice routes first
    for (const route of voiceRoutes) {
      const match = sentence.match(route.pattern);
      if (match) {
        const handled = route.handler(sentence, match);
        if (handled !== false) {
          return;
        }
      }
    }

    // Default: Dispatch through normal chat flow
    if (onTranscript) {
      onTranscript(sentence, true); // true indicates final committed utterance
    }
  }

  function toggleListen() {
    if (!recognition) return false;
    if (isListening) {
      recognition.stop();
      return false;
    } else {
      unlockAudio();
      try {
        recognition.start();
        return true;
      } catch (e) {
        return false;
      }
    }
  }

  return { speak, toggleListen, isAudioUnlocked: () => audioUnlocked, unlockAudio };
}

/**
 * Mute flag: with ?mute=1 in the page URL this tab stays silent.
 * The check lives in speak(), the only function that produces speech, so no caller can bypass it.
 */
export function speak(text, onComplete, queue = false) {
  const urlParams = new URLSearchParams(window.location.search);
  if (urlParams.get('mute') === '1') {
    console.log('[MUTE ACTIVE] Suppressed utterance:', text);
    if (onComplete) onComplete();
    return;
  }

  if (!text || !text.trim() || !window.speechSynthesis) {
    if (onComplete) onComplete();
    return;
  }

  // Stop any overlapping utterance, unless this one continues a streamed answer.
  if (!queue) window.speechSynthesis.cancel();

  const utterance = new SpeechSynthesisUtterance(text);
  if (britishVoice) {
    utterance.voice = britishVoice;
  }
  utterance.rate = 1.05;
  utterance.pitch = 0.98;

  utterance.onend = () => {
    if (onComplete) onComplete();
  };

  utterance.onerror = (e) => {
    console.error('Speech synthesis error:', e);
    if (onComplete) onComplete();
  };

  window.speechSynthesis.speak(utterance);
}
