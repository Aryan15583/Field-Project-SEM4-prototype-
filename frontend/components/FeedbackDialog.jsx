"use client";

// The feedback popup. Open it from anywhere with openFeedback(); AppShell mounts <FeedbackHost /> once.
// After a learner's 3rd finished lesson it also asks once, gently, on the Learn page (and not again for
// 30 days if they say "Not now").

import { AnimatePresence, motion } from "motion/react";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { ErrorNote, Modal } from "./ui";

const OPEN_EVENT = "cg:feedback";
const DONE_KEY = "cg_lessons_done";
const ASKED_KEY = "cg_fb_asked"; // when we last asked (ms), or "sent"
const ASK_AFTER = 3;
const ASK_AGAIN_MS = 30 * 24 * 3600 * 1000;

const FACES = [
  [1, "😣", "Hate it"],
  [2, "🙁", "Not great"],
  [3, "😐", "It's okay"],
  [4, "🙂", "Like it"],
  [5, "🤩", "Love it"],
];
const KINDS = [
  ["idea", "💡", "Idea"],
  ["bug", "🐞", "Something's broken"],
  ["content", "📘", "Lesson content"],
  ["other", "💬", "Other"],
];
const PAGES = {
  "/learn": "Learning path",
  "/lesson": "A lesson",
  "/practice": "Practice",
  "/review": "Practice",
  "/test": "Tests",
  "/contests": "Contests",
  "/leaderboard": "Leaderboard",
  "/profile": "Profile",
  "/stats": "Progress",
  "/daily": "Daily challenge",
};

const pageName = (path) => Object.entries(PAGES).find(([p]) => path === p || path?.startsWith(`${p}/`))?.[1] ?? null;

const store = {
  get: (k) => {
    try {
      return localStorage.getItem(k);
    } catch {
      return null;
    }
  },
  set: (k, v) => {
    try {
      localStorage.setItem(k, v);
    } catch {
      /* ignore */
    }
  },
};

/** Open the feedback popup from anywhere. */
export function openFeedback(options = {}) {
  window.dispatchEvent(new CustomEvent(OPEN_EVENT, { detail: options }));
}

/** Call when a lesson is finished: counts towards the one-time "enjoying Codeingo?" ask. */
export function noteLessonDone() {
  store.set(DONE_KEY, String((Number(store.get(DONE_KEY)) || 0) + 1));
}

function askIsDue() {
  if ((Number(store.get(DONE_KEY)) || 0) < ASK_AFTER) return false;
  const asked = store.get(ASKED_KEY);
  if (asked === "sent") return false;
  return !asked || Date.now() - Number(asked) > ASK_AGAIN_MS;
}

function FeedbackForm({ prompt, page, onClose }) {
  const [step, setStep] = useState(prompt ? 1 : 2);
  const [rating, setRating] = useState(0);
  const [kind, setKind] = useState("idea");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const tooShort = message.trim().length < 10;

  const rate = (n) => {
    setRating(n);
    if (n <= 2) setKind("bug");
    setTimeout(() => setStep(2), 150);
  };

  const send = async (e) => {
    e.preventDefault();
    if (tooShort) return setError("Please write at least 10 characters.");
    setBusy(true);
    setError("");
    try {
      await api("/api/feedback", { method: "POST", body: { category: kind, message: message.trim(), rating: rating || null, page: page || null } });
      store.set(ASKED_KEY, "sent");
      setStep(3);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const placeholder =
    kind === "bug"
      ? "What happened, and what did you expect?"
      : kind === "content"
        ? "Which lesson, and what's wrong or unclear?"
        : rating && rating <= 2
          ? "What's not working for you?"
          : "What would make Codeingo better for you?";

  return (
    <div className="relative">
      <button type="button" onClick={onClose} aria-label="Close" className="absolute -right-2 -top-2 grid h-9 w-9 place-items-center rounded-xl text-muted hover:bg-surface">
        ✕
      </button>
      <AnimatePresence mode="wait" initial={false}>
        {step === 1 && (
          <motion.div key="rate" initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -20 }} transition={{ duration: 0.15 }} className="space-y-5 text-center">
            <div className="space-y-1 pt-2">
              <h2 className="text-xl font-black">Enjoying Codeingo?</h2>
              <p className="text-sm font-semibold text-muted">Tap a face - it takes two seconds.</p>
            </div>
            <div className="flex justify-center gap-1 sm:gap-2" role="radiogroup" aria-label="How do you like Codeingo?">
              {FACES.map(([n, face, label]) => (
                <button
                  key={n}
                  type="button"
                  role="radio"
                  aria-checked={rating === n}
                  aria-label={label}
                  onClick={() => rate(n)}
                  className={`flex w-14 flex-col items-center gap-1 rounded-2xl border-2 p-2 transition-transform hover:-translate-y-1 sm:w-16 ${
                    rating === n ? "border-primary bg-primary/10" : "border-transparent hover:bg-surface"
                  }`}
                >
                  <span className="text-3xl" aria-hidden="true">
                    {face}
                  </span>
                  <span className="text-[0.65rem] font-bold leading-tight text-muted">{label}</span>
                </button>
              ))}
            </div>
            <button type="button" className="btn-link text-sm" onClick={() => setStep(2)}>
              Skip - I just want to send a message
            </button>
          </motion.div>
        )}

        {step === 2 && (
          <motion.form key="write" onSubmit={send} initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -20 }} transition={{ duration: 0.15 }} className="space-y-4">
            <div className="space-y-1 pr-8">
              <h2 className="text-xl font-black">{rating >= 4 ? "Glad you like it! Anything to make it better?" : rating ? "Sorry about that. What went wrong?" : "Send feedback"}</h2>
              <p className="text-sm font-semibold text-muted">Every message is read by the Codeingo team.</p>
            </div>
            <div className="grid grid-cols-2 gap-2" role="radiogroup" aria-label="What is it about?">
              {KINDS.map(([k, icon, label]) => (
                <button
                  key={k}
                  type="button"
                  role="radio"
                  aria-checked={kind === k}
                  onClick={() => setKind(k)}
                  className={`flex items-center gap-2 rounded-2xl border-2 px-3 py-2 text-left text-sm font-bold ${
                    kind === k ? "border-primary bg-primary/10 text-primary" : "border-line text-muted hover:bg-surface"
                  }`}
                >
                  <span aria-hidden="true">{icon}</span> {label}
                </button>
              ))}
            </div>
            <label className="block space-y-1">
              <span className="sr-only">Your message</span>
              <textarea
                className="input min-h-28"
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                maxLength={2000}
                autoFocus
                placeholder={placeholder}
              />
              <span className="flex justify-between text-xs font-semibold text-muted">
                <span>{page ? `About: ${page}` : ""}</span>
                <span>{message.length}/2000</span>
              </span>
            </label>
            <ErrorNote>{error}</ErrorNote>
            <div className="flex gap-2">
              {prompt && (
                <button type="button" className="btn-ghost" onClick={() => setStep(1)}>
                  Back
                </button>
              )}
              <button className="btn-primary flex-1" disabled={busy || tooShort}>
                {busy ? "Sending..." : "Send feedback"}
              </button>
            </div>
          </motion.form>
        )}

        {step === 3 && (
          <motion.div key="thanks" initial={{ opacity: 0, scale: 0.9 }} animate={{ opacity: 1, scale: 1 }} className="space-y-4 py-4 text-center" role="status">
            <motion.div
              className="text-5xl"
              initial={{ rotate: -20, scale: 0.5 }}
              animate={{ rotate: 0, scale: 1 }}
              transition={{ type: "spring", stiffness: 300, damping: 12 }}
              aria-hidden="true"
            >
              🎉
            </motion.div>
            <h2 className="text-xl font-black">Thanks for the feedback!</h2>
            <p className="text-sm font-semibold text-muted">It went straight to the Codeingo team.</p>
            <button type="button" className="btn-primary w-full" onClick={onClose}>
              Done
            </button>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

/** Mounted once in AppShell: listens for openFeedback() and shows the one-time ask on the Learn page. */
export function FeedbackHost() {
  const pathname = usePathname();
  const [open, setOpen] = useState(null); // { prompt, page }

  useEffect(() => {
    const onOpen = (e) => setOpen({ prompt: !!e.detail?.prompt, page: e.detail?.page ?? pageName(pathname), n: Date.now() });
    window.addEventListener(OPEN_EVENT, onOpen);
    return () => window.removeEventListener(OPEN_EVENT, onOpen);
  }, [pathname]);

  useEffect(() => {
    if (pathname !== "/learn" || !askIsDue()) return undefined;
    const t = setTimeout(() => {
      store.set(ASKED_KEY, String(Date.now()));
      setOpen({ prompt: true, page: null, n: Date.now() });
    }, 1200); // let the path settle first
    return () => clearTimeout(t);
  }, [pathname]);

  const close = () => setOpen(null);
  return (
    <Modal open={!!open} onClose={close} label="Send feedback">
      {open && <FeedbackForm key={open.n} prompt={open.prompt} page={open.page} onClose={close} />}
    </Modal>
  );
}
