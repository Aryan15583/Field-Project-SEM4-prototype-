"use client";

import { useEffect, useMemo, useState } from "react";
import { autoReadOn, RATES, setAutoRead, speechSupported, useSpeech } from "@/lib/speech";
import { questionToSpeech, toSpeech } from "@/lib/speechText";
import { Icon } from "./ui";

const chip = "inline-flex min-h-[2.25rem] items-center gap-1.5 rounded-full border-2 border-line bg-raised px-3 py-1 text-sm font-extrabold text-primary transition-colors hover:border-primary/60 active:scale-95";

/** Listen / Pause / Resume / Stop, reading speed and "read automatically" for a lesson's reading part. */
export function ListenBar({ text, onSpeakingChange }) {
  const [ok, setOk] = useState(false); // known only in the browser (no voice on the server render)
  const [auto, setAuto] = useState(false);
  const pieces = useMemo(() => toSpeech(text), [text]);
  const sp = useSpeech();
  const { play } = sp;

  useEffect(() => {
    setOk(speechSupported());
    setAuto(autoReadOn());
  }, []);
  useEffect(() => {
    if (ok && autoReadOn() && pieces.length) play(pieces);
  }, [ok, pieces, play]);
  useEffect(() => onSpeakingChange?.(sp.state === "speaking"), [sp.state, onSpeakingChange]);

  if (!ok || !pieces.length) return null;
  const nextRate = RATES[(RATES.indexOf(sp.rate) + 1) % RATES.length];
  return (
    <div className="mb-4 flex flex-wrap items-center gap-2" role="group" aria-label="Read this lesson aloud">
      {sp.state === "speaking" ? (
        <button type="button" className={chip} onClick={sp.pause}>
          <Icon name="pause" className="h-4 w-4" /> Pause
        </button>
      ) : sp.state === "paused" ? (
        <button type="button" className={chip} onClick={sp.resume}>
          <Icon name="play" className="h-4 w-4" /> Resume
        </button>
      ) : (
        <button type="button" className={chip} onClick={() => sp.play(pieces)}>
          <Icon name="speaker" className="h-4 w-4" /> Listen
        </button>
      )}
      {sp.state !== "idle" && (
        <button type="button" className={chip} onClick={sp.stop} aria-label="Stop reading">
          <Icon name="stop" className="h-4 w-4" />
        </button>
      )}
      <button type="button" className={chip} onClick={() => sp.setRate(nextRate)} aria-label={`Reading speed ${sp.rate} times. Change to ${nextRate} times`}>
        {sp.rate}×
      </button>
      <label className="ml-1 inline-flex cursor-pointer items-center gap-2 text-xs font-bold text-muted">
        <input
          type="checkbox"
          className="h-4 w-4 accent-[rgb(var(--primary))]"
          checked={auto}
          onChange={(e) => {
            setAuto(e.target.checked);
            setAutoRead(e.target.checked);
          }}
        />
        Read automatically
      </label>
    </div>
  );
}

/** A small speaker button that reads a question (and its options) aloud. */
export function SpeakButton({ prompt, options }) {
  const [ok, setOk] = useState(false);
  const pieces = useMemo(() => questionToSpeech(prompt, options), [prompt, options]);
  const sp = useSpeech();
  const { play } = sp;
  useEffect(() => setOk(speechSupported()), []);
  useEffect(() => {
    if (ok && autoReadOn() && pieces.length) play(pieces);
  }, [ok, pieces, play]);
  if (!ok || !pieces.length) return null;
  const busy = sp.state === "speaking";
  return (
    <button
      type="button"
      onClick={() => (busy ? sp.stop() : sp.play(pieces))}
      aria-label={busy ? "Stop reading the question" : "Read the question aloud"}
      title={busy ? "Stop" : "Read aloud"}
      className={`grid h-10 w-10 shrink-0 place-items-center rounded-full border-2 transition-colors active:scale-95 ${busy ? "border-primary bg-primary text-on-primary" : "border-line bg-raised text-primary hover:border-primary/60"}`}
    >
      <Icon name={busy ? "stop" : "speaker"} className="h-5 w-5" />
    </button>
  );
}
