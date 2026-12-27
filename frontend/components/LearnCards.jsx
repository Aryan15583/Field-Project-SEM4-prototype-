"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { Icon, IconTile } from "./ui";

/** Remembers that a card was closed for one "period" (a day, a week) on this device. */
function useDismissed(key, period) {
  const [closed, setClosed] = useState(true); // closed until we know (no flash on first paint)
  useEffect(() => {
    try {
      setClosed(localStorage.getItem(key) === period);
    } catch {
      setClosed(false);
    }
  }, [key, period]);
  const close = () => {
    setClosed(true);
    try {
      localStorage.setItem(key, period);
    } catch {
      /* ignore */
    }
  };
  return [closed, close];
}

/** The Monday of this week, as YYYY-MM-DD (local time): one recap per week. */
function weekKey(now = new Date()) {
  const d = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  d.setDate(d.getDate() - ((d.getDay() + 6) % 7));
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

/** From midday on, a learner with a streak who hasn't practised today sees one gentle reminder. */
export function StreakReminder({ user }) {
  const today = new Date().toDateString();
  const [closed, close] = useDismissed("cg_streak_nudge", today);
  const [afternoon, setAfternoon] = useState(false);
  useEffect(() => setAfternoon(new Date().getHours() >= 12), []);
  if (!user || user.debug || !user.streak || user.practiced_today || !afternoon || closed) return null;
  const evening = new Date().getHours() >= 18;
  return (
    <div role="status" className="card tint-orange mb-6 flex items-center gap-3 p-4">
      <IconTile icon="flame" size="sm" />
      <p className="flex-1 text-sm font-bold">
        {evening ? `Your ${user.streak}-day streak ends tonight.` : `Keep your ${user.streak}-day streak going.`} One short lesson today keeps it alive.
        {user.streak_freezes > 0 && <span className="block text-xs font-semibold text-muted">A streak freeze would cover today, but a lesson saves it for a busier day.</span>}
      </p>
      <button type="button" className="btn-ghost px-3 py-1 text-xs" onClick={close} aria-label="Hide the streak reminder for today">
        Later
      </button>
    </div>
  );
}

function Stat({ value, label }) {
  return (
    <div className="rounded-2xl bg-primary/10 px-3 py-2 text-center">
      <p className="text-lg font-black leading-tight text-primary sm:text-xl">{value}</p>
      <p className="text-[11px] font-bold uppercase tracking-wide text-muted">{label}</p>
    </div>
  );
}

/** Once a week: what the last 7 days added up to. Hidden for a week once closed, and when there is nothing to show. */
export function WeeklyRecap({ user }) {
  const week = weekKey();
  const [closed, close] = useDismissed("cg_recap_seen", week);
  const [recap, setRecap] = useState(null);
  useEffect(() => {
    if (closed || !user || user.debug) return;
    api("/api/recap")
      .then(setRecap)
      .catch(() => {});
  }, [closed, user]);
  if (closed || !recap || recap.xp <= 0) return null;
  const change = recap.xp - recap.xp_last_week;
  const best = recap.best_day ? new Date(`${recap.best_day.date}T12:00:00`).toLocaleDateString(undefined, { weekday: "long" }) : null;
  return (
    <section className="card tint-violet mb-6 p-4 sm:p-5" aria-labelledby="recap-title">
      <div className="mb-3 flex items-start justify-between gap-3">
        <div>
          <p className="label">Your week in code</p>
          <h2 id="recap-title" className="text-lg font-black sm:text-xl">
            {recap.xp} XP in the last 7 days
          </h2>
          <p className="text-sm font-semibold text-muted">
            {recap.xp_last_week === 0
              ? "A fresh start - nice work."
              : change >= 0
                ? `${change} XP more than the week before.`
                : `${-change} XP less than the week before - a lesson today closes the gap.`}
          </p>
        </div>
        <button type="button" onClick={close} aria-label="Close the weekly recap" className="grid h-9 w-9 shrink-0 place-items-center rounded-xl text-muted hover:bg-surface">
          <Icon name="x" className="h-4 w-4" />
        </button>
      </div>
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        <Stat value={recap.lessons} label={recap.lessons === 1 ? "Lesson" : "Lessons"} />
        <Stat value={`${recap.active_days}/7`} label="Days active" />
        <Stat value={recap.accuracy == null ? "-" : `${recap.accuracy}%`} label="Accuracy" />
        <Stat value={recap.streak} label="Day streak" />
      </div>
      <p className="mt-3 text-xs font-semibold text-muted">
        {best && `Best day: ${best} (${recap.best_day.xp} XP). `}League: {recap.league}.
      </p>
    </section>
  );
}

/** A course you haven't started: offer a placement test that jumps you to a later section. */
export function PlacementCard({ path }) {
  const [closed, close] = useDismissed(`cg_placement_${path?.slug}`, "closed");
  if (!path || closed) return null;
  const started = path.units.some((u) => u.lessons.some((l) => l.status === "completed"));
  const jumps = Object.entries(path.section_tests || {}).filter(([, t]) => t.status === "available");
  if (started || jumps.length === 0) return null;
  return (
    <section className="card tint-teal mb-6 p-4 sm:p-5" aria-labelledby="placement-title">
      <div className="flex items-start gap-3">
        <IconTile icon="target" size="sm" />
        <div className="min-w-0 flex-1">
          <h2 id="placement-title" className="font-black">
            Already know some {path.title}?
          </h2>
          <p className="mt-0.5 text-sm font-semibold text-muted">Take a short placement test and skip straight to the level that fits. Or start from lesson 1 - your choice.</p>
          <div className="mt-3 flex flex-wrap gap-2">
            {jumps.map(([name, t]) => (
              <Link
                key={name}
                href={`/test?course=${encodeURIComponent(path.slug)}&section=${encodeURIComponent(name)}`}
                className="btn-primary px-3 py-1.5 text-xs"
              >
                Test into {name} · {t.questions} questions
              </Link>
            ))}
          </div>
        </div>
        <button type="button" onClick={close} aria-label="Start from the beginning instead" className="grid h-9 w-9 shrink-0 place-items-center rounded-xl text-muted hover:bg-surface">
          <Icon name="x" className="h-4 w-4" />
        </button>
      </div>
    </section>
  );
}
