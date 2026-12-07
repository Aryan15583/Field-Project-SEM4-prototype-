"use client";

import { useCallback, useEffect, useRef, useState } from "react";

/*
 * Read-aloud with the voice built into the learner's own phone or computer (the Web Speech API): free, no server,
 * no audio files, works for every lesson. Text is spoken piece by piece (see lib/speechText.js) so pausing,
 * resuming and changing speed are reliable everywhere, and Chrome's cut-off of long speech never triggers.
 * Only one thing reads at a time: starting a new reading stops any other.
 */
export const speechSupported = () =>
  typeof window !== "undefined" && "speechSynthesis" in window && typeof window.SpeechSynthesisUtterance === "function";

const RATE_KEY = "cg_tts_rate";
const AUTO_KEY = "cg_tts_auto";
export const RATES = [0.8, 1, 1.25, 1.5];

const read = (k, fallback) => {
  try {
    return localStorage.getItem(k) ?? fallback;
  } catch {
    return fallback;
  }
};
const write = (k, v) => {
  try {
    localStorage.setItem(k, String(v));
  } catch {
    /* private mode: just not remembered */
  }
};

/** Best English voice on this device: the learner's own accent first (e.g. en-IN), then natural / online voices. */
function pickVoice() {
  const voices = window.speechSynthesis.getVoices().filter((v) => /^en([-_]|$)/i.test(v.lang));
  if (!voices.length) return null;
  const want = (navigator.language || "en-US").toLowerCase().replace("_", "-");
  const score = (v) => {
    const lang = v.lang.toLowerCase().replace("_", "-");
    return (lang === want ? 4 : 0) + (/natural|neural|online|enhanced|premium/i.test(v.name) ? 3 : 0) + (/google/i.test(v.name) ? 2 : 0) + (v.default ? 1 : 0);
  };
  return voices.reduce((best, v) => (score(v) > score(best) ? v : best), voices[0]);
}

let nextId = 1;
const STOP_OTHERS = "cg-tts-start";

export function useSpeech() {
  const id = useRef(0);
  if (!id.current) id.current = nextId++;
  const [state, setState] = useState("idle"); // idle | speaking | paused
  const [rate, setRateState] = useState(1);
  const rateRef = useRef(1);
  const queue = useRef([]);
  const index = useRef(0);
  const run = useRef(0); // bumping it invalidates callbacks of an earlier reading

  useEffect(() => {
    const r = parseFloat(read(RATE_KEY, "1"));
    if (RATES.includes(r)) {
      rateRef.current = r;
      setRateState(r);
    }
  }, []);

  const halt = useCallback((next = "idle") => {
    run.current++;
    if (speechSupported()) window.speechSynthesis.cancel();
    setState(next);
  }, []);

  // someone else started reading: this reader stops
  useEffect(() => {
    const onOther = (e) => e.detail !== id.current && (run.current++, setState("idle"));
    window.addEventListener(STOP_OTHERS, onOther);
    return () => window.removeEventListener(STOP_OTHERS, onOther);
  }, []);
  // leaving the page / the lesson moving on: stop talking
  useEffect(() => () => {
    run.current++;
    if (speechSupported()) window.speechSynthesis.cancel();
  }, []);

  const speakNext = useCallback((token) => {
    if (token !== run.current) return;
    const text = queue.current[index.current];
    if (text == null) {
      setState("idle");
      return;
    }
    const u = new window.SpeechSynthesisUtterance(text);
    const voice = pickVoice();
    if (voice) {
      u.voice = voice;
      u.lang = voice.lang;
    } else u.lang = "en-US";
    u.rate = rateRef.current;
    const advance = () => {
      if (token !== run.current) return;
      index.current++;
      speakNext(token);
    };
    u.onend = advance;
    u.onerror = (e) => {
      if (e?.error === "interrupted" || e?.error === "canceled") return; // we stopped it on purpose
      advance(); // skip a piece the voice could not say rather than getting stuck
    };
    window.speechSynthesis.speak(u);
  }, []);

  const start = useCallback(
    (fromIndex) => {
      if (!speechSupported()) return;
      window.dispatchEvent(new CustomEvent(STOP_OTHERS, { detail: id.current }));
      window.speechSynthesis.cancel();
      index.current = fromIndex;
      const token = ++run.current;
      setState("speaking");
      setTimeout(() => speakNext(token), 60); // some browsers drop a speak() issued right after cancel()
    },
    [speakNext],
  );

  const play = useCallback(
    (pieces) => {
      queue.current = (pieces || []).filter(Boolean);
      if (queue.current.length) start(0);
    },
    [start],
  );
  const pause = useCallback(() => halt("paused"), [halt]); // resume restarts the current sentence: works on every browser
  const resume = useCallback(() => start(index.current), [start]);
  const stop = useCallback(() => {
    index.current = 0;
    halt("idle");
  }, [halt]);
  const setRate = useCallback(
    (r) => {
      rateRef.current = r;
      setRateState(r);
      write(RATE_KEY, r);
      if (state === "speaking") start(index.current); // apply the new speed from the current sentence
    },
    [state, start],
  );

  return { state, rate, play, pause, resume, stop, setRate };
}

export const autoReadOn = () => read(AUTO_KEY, "0") === "1";
export const setAutoRead = (on) => write(AUTO_KEY, on ? "1" : "0");
