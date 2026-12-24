import { useCallback, useEffect, useRef, useState } from "react";

/** Speech in and out with the browser's own engines: no key, no extra service of ours. */

interface Recognition {
  lang: string;
  interimResults: boolean;
  start(): void;
  stop(): void;
  abort(): void;
  onresult: ((event: { results: ArrayLike<ArrayLike<{ transcript: string }> & { isFinal: boolean }> }) => void) | null;
  onerror: ((event: { error: string }) => void) | null;
  onend: (() => void) | null;
}
type Browser = typeof window & {
  SpeechRecognition?: new () => Recognition;
  webkitSpeechRecognition?: new () => Recognition;
};
const Engine = (window as Browser).SpeechRecognition ?? (window as Browser).webkitSpeechRecognition;
const PROBLEMS: Record<string, string> = {
  "not-allowed": "Allow the microphone for this site to talk to Genie.",
  "service-not-allowed": "Voice input is switched off in this browser.",
  "audio-capture": "No microphone was found.",
  "no-speech": "I didn't hear anything. Tap the microphone and try again.",
  network: "Voice input needs an internet connection.",
};

/** "₹272" and "TWG-863DA7E5BD" are for eyes, not ears. */
export const speakable = (text: string) =>
  text
    .replace(/Order TWG-[0-9A-F]+/g, "Your order")
    .replace(/₹([\d,.]*\d)/g, "$1 rupees")
    .replace(/\*\*/g, "")
    .replace(/(\d+) × /g, "$1 ")
    .replace(/\n+/g, ". ");

export function useVoice(onHeard: (text: string) => void, onProblem: (text: string) => void) {
  const [listening, setListening] = useState(false);
  const [partial, setPartial] = useState("");
  const engine = useRef<Recognition | null>(null);

  useEffect(
    () => () => {
      engine.current?.abort();
      window.speechSynthesis?.cancel();
    },
    [],
  );

  const listen = useCallback(() => {
    if (!Engine) return;
    window.speechSynthesis?.cancel(); // never listen to our own voice
    const recognition = new Engine();
    let heard = "";
    recognition.lang = "en-IN"; // Indian English also writes most Hinglish in Latin letters
    recognition.interimResults = true;
    recognition.onresult = ({ results }) => {
      heard = Array.from(results, (r) => r[0]?.transcript ?? "").join("");
      setPartial(heard);
    };
    recognition.onerror = ({ error }) => {
      heard = "";
      if (error !== "aborted") onProblem(PROBLEMS[error] ?? "Voice input stopped. Try again.");
    };
    recognition.onend = () => {
      setListening(false);
      setPartial("");
      if (heard.trim()) onHeard(heard.trim());
    };
    engine.current = recognition;
    recognition.start();
    setListening(true);
  }, [onHeard, onProblem]);

  const speak = useCallback((text: string) => {
    if (!window.speechSynthesis || !text) return;
    const speech = new SpeechSynthesisUtterance(speakable(text));
    speech.lang = "en-IN";
    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(speech);
  }, []);

  return {
    canListen: Boolean(Engine),
    canSpeak: "speechSynthesis" in window,
    listening,
    partial,
    listen,
    stopListening: () => engine.current?.stop(),
    speak,
    hush: () => window.speechSynthesis?.cancel(),
  };
}
