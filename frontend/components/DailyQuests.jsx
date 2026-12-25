"use client";

import { Icon, IconTile, ProgressBar } from "@/components/ui";

/** Today's three quests, the bonus for finishing all of them, and the learner's streak freezes. */
export default function DailyQuests({ data }) {
  if (!data) return null;
  const done = data.quests.filter((q) => q.done).length;
  return (
    <div className="card tint-teal card-accent p-5">
      <div className="mb-3 flex items-center justify-between">
        <h3 className="flex items-center gap-3 font-extrabold">
          <IconTile icon="check" size="sm" /> Daily quests
        </h3>
        <span className="text-sm font-bold text-muted">
          {done}/{data.quests.length}
        </span>
      </div>
      <ul className="space-y-3">
        {data.quests.map((q) => (
          <li key={q.key} className="space-y-1.5">
            <div className="flex items-center gap-2 text-sm font-bold">
              <span
                className={`grid h-5 w-5 shrink-0 place-items-center rounded-full border-2 ${q.done ? "border-primary bg-primary text-on-primary" : "border-line"}`}
                aria-hidden="true"
              >
                {q.done && <Icon name="check" className="h-3.5 w-3.5" />}
              </span>
              <span className={q.done ? "text-muted line-through decoration-2" : ""}>{q.title}</span>
              <span className="ml-auto text-xs font-semibold text-muted">
                {q.progress}/{q.target}
              </span>
            </div>
            {!q.done && <ProgressBar value={q.progress} max={q.target} />}
            <span className="sr-only">{q.done ? "Done" : `${q.progress} of ${q.target}`}</span>
          </li>
        ))}
      </ul>
      <p className="mt-4 text-sm font-semibold text-muted">
        {data.bonus_earned ? `All done! +${data.bonus_xp} bonus XP earned today.` : `Finish all three for +${data.bonus_xp} bonus XP.`}
      </p>
      <p className="mt-2 flex items-center gap-2 text-sm font-semibold text-muted" title="Each freeze covers one missed day, so your streak survives it">
        <Icon name="freeze" className="h-5 w-5 text-[rgb(var(--c-sky))]" />
        {data.streak_freezes > 0
          ? `${data.streak_freezes} streak freeze${data.streak_freezes > 1 ? "s" : ""} ready (max ${data.max_freezes}). Earn one every 7 days of streak.`
          : "No streak freezes left. Earn one every 7 days of streak."}
      </p>
    </div>
  );
}
