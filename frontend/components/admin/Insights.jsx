"use client";

import { useEffect, useState } from "react";
import ScrollRow from "@/components/ScrollRow";
import { ErrorNote, Spinner } from "@/components/ui";
import { api, cached } from "@/lib/api";

const KIND = { mcq: "Multiple choice", fill: "Fill in", order: "Put in order", code: "Write code", run: "Program" };

function Bar({ value, max, className = "bg-primary" }) {
  const pct = max ? Math.max(2, Math.round((100 * value) / max)) : 0;
  return (
    <span className="block h-2 w-full overflow-hidden rounded-full bg-line/60" aria-hidden="true">
      <span className={`block h-full rounded-full ${className}`} style={{ width: `${pct}%` }} />
    </span>
  );
}

function Total({ value, label }) {
  return (
    <div className="rounded-2xl bg-primary/10 px-3 py-2 text-center">
      <p className="text-xl font-black text-primary">{value}</p>
      <p className="text-[11px] font-bold uppercase tracking-wide text-muted">{label}</p>
    </div>
  );
}

/** Admin -> Lesson stats: where learners quit, and the questions they miss most, for one course. */
export function LessonStats() {
  const [courses, setCourses] = useState(() => cached("/api/courses"));
  const [course, setCourse] = useState("python");
  const [days, setDays] = useState(30);
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => {
    api("/api/courses")
      .then(setCourses)
      .catch(() => {});
  }, []);
  useEffect(() => {
    setData(null);
    setError("");
    api(`/api/admin/stats/lessons?course=${encodeURIComponent(course)}&days=${days}`)
      .then(setData)
      .catch((e) => setError(e.message));
  }, [course, days]);

  const finishRate = data?.totals.starts ? Math.round((100 * data.totals.finishes) / data.totals.starts) : null;
  const topMiss = data?.missed[0]?.misses || 0;
  return (
    <div className="space-y-4">
      <ScrollRow label="Course" selectedKey={course} outerClassName="-mx-4 sm:mx-0" className="px-4 pb-2 sm:px-0">
        {(courses || []).map((c) => (
          <button key={c.slug} role="tab" aria-selected={course === c.slug} onClick={() => setCourse(c.slug)} className={`chip shrink-0 border-2 ${course === c.slug ? "border-primary bg-primary/10 text-primary" : "border-line text-muted"}`}>
            <span aria-hidden="true">{c.icon}</span> {c.title}
          </button>
        ))}
      </ScrollRow>
      <label className="flex items-center gap-2 text-sm font-bold text-muted">
        Period
        <select value={days} onChange={(e) => setDays(Number(e.target.value))} className="input w-auto py-1 text-sm">
          <option value={7}>Last 7 days</option>
          <option value={30}>Last 30 days</option>
          <option value={90}>Last 90 days</option>
          <option value={365}>Last year</option>
        </select>
      </label>
      <ErrorNote>{error}</ErrorNote>
      {!data && !error ? (
        <Spinner />
      ) : data && (
        <>
          <div className="grid grid-cols-3 gap-2">
            <Total value={data.totals.learners} label="Learners" />
            <Total value={data.totals.starts} label="Lessons started" />
            <Total value={finishRate == null ? "-" : `${finishRate}%`} label="Finished" />
          </div>

          <section className="card p-4 sm:p-5">
            <h2 className="font-black">Where people stop</h2>
            <p className="mb-3 text-xs font-semibold text-muted">Lessons started but not finished, most-quit first. A high number often means the lesson is too hard or too long.</p>
            {data.lessons.length === 0 ? (
              <p className="text-sm font-semibold text-muted">No lessons started in this period.</p>
            ) : (
              <ul className="space-y-3">
                {data.lessons.map((l) => (
                  <li key={l.lesson_id}>
                    <div className="flex items-baseline justify-between gap-3 text-sm">
                      <span className="min-w-0 truncate font-extrabold">{l.lesson}</span>
                      <span className="shrink-0 font-black text-primary">{l.quit_rate}% quit</span>
                    </div>
                    <Bar value={l.quit_rate} max={100} className={l.quit_rate >= 50 ? "bg-bad" : "bg-primary"} />
                    <p className="mt-0.5 truncate text-xs font-semibold text-muted">
                      {l.unit.replace(/^Unit \d+ · /, "")} · {l.finishes}/{l.starts} finished · {l.learners} learner{l.learners === 1 ? "" : "s"}
                      {l.mistakes_per_finish != null && ` · ${l.mistakes_per_finish} mistakes per finish`}
                    </p>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="card p-4 sm:p-5">
            <h2 className="font-black">Most-missed questions</h2>
            <p className="mb-3 text-xs font-semibold text-muted">Wrong answers across all time. Fix unclear wording in Content.</p>
            {data.missed.length === 0 ? (
              <p className="text-sm font-semibold text-muted">Nobody has missed a question in this course yet.</p>
            ) : (
              <ol className="space-y-3">
                {data.missed.map((q) => (
                  <li key={q.exercise_id}>
                    <p className="line-clamp-2 text-sm font-bold">{q.prompt || "(no question text)"}</p>
                    <Bar value={q.misses} max={topMiss} className="bg-bad" />
                    <p className="mt-0.5 truncate text-xs font-semibold text-muted">
                      {q.misses} wrong · {q.learners} learner{q.learners === 1 ? "" : "s"} · {KIND[q.kind] ?? q.kind} · {q.lesson}
                    </p>
                  </li>
                ))}
              </ol>
            )}
          </section>
        </>
      )}
    </div>
  );
}

const CAT = { bug: ["bug", "bugs"], idea: ["idea", "ideas"], content: ["content note", "content notes"], other: ["other", "other"] };

/** Top of Admin -> Feedback: ratings, categories, screens and weekly volume over the last 8 weeks. */
export function FeedbackTrends() {
  const [data, setData] = useState(null);
  const [open, setOpen] = useState(false);
  useEffect(() => {
    api("/api/admin/feedback/trends?weeks=8")
      .then(setData)
      .catch(() => {});
  }, []);
  if (!data || data.total === 0) return null;
  const maxWeek = Math.max(1, ...data.per_week.map((w) => w.count));
  const maxRating = Math.max(1, ...Object.values(data.ratings));
  return (
    <section className="card p-4 sm:p-5">
      <button type="button" onClick={() => setOpen((o) => !o)} aria-expanded={open} className="flex w-full items-center justify-between gap-3 text-left">
        <span>
          <span className="block font-black">Trends · last 8 weeks</span>
          <span className="block text-xs font-semibold text-muted">
            {data.total} message{data.total === 1 ? "" : "s"}
            {data.avg_rating != null && ` · average rating ${data.avg_rating} / 5`}
            {" · "}
            {Object.entries(data.categories).filter(([, n]) => n).map(([k, n]) => `${n} ${CAT[k][n === 1 ? 0 : 1]}`).join(", ")}
          </span>
        </span>
        <span className="btn-link shrink-0 text-sm">{open ? "Hide" : "Show"}</span>
      </button>
      {open && (
        <div className="mt-4 grid gap-5 sm:grid-cols-2">
          <div>
            <h3 className="label mb-2">Per week</h3>
            <div className="flex h-24 items-end gap-1" role="img" aria-label={`Feedback per week: ${data.per_week.map((w) => w.count).join(", ")}`}>
              {data.per_week.map((w) => (
                <div key={w.week} className="flex flex-1 flex-col items-center justify-end gap-1" title={`Week of ${w.week}: ${w.count}${w.avg_rating ? `, rating ${w.avg_rating}` : ""}`}>
                  <span className="text-[10px] font-bold text-muted">{w.count || ""}</span>
                  <span className="w-full rounded-t-md bg-primary" style={{ height: `${Math.max(w.count ? 6 : 2, Math.round((60 * w.count) / maxWeek))}px`, opacity: w.count ? 1 : 0.25 }} />
                </div>
              ))}
            </div>
          </div>
          <div>
            <h3 className="label mb-2">Ratings</h3>
            <ul className="space-y-1">
              {[5, 4, 3, 2, 1].map((n) => (
                <li key={n} className="flex items-center gap-2 text-xs font-bold">
                  <span className="w-6 shrink-0 text-muted">{n}★</span>
                  <Bar value={data.ratings[String(n)]} max={maxRating} className={n <= 2 ? "bg-bad" : "bg-primary"} />
                  <span className="w-5 shrink-0 text-right text-muted">{data.ratings[String(n)]}</span>
                </li>
              ))}
            </ul>
          </div>
          <div className="sm:col-span-2">
            <h3 className="label mb-2">By screen</h3>
            <ul className="divide-y-2 divide-line">
              {data.pages.map((p) => (
                <li key={p.page} className="flex items-center justify-between gap-3 py-1.5 text-sm">
                  <span className="min-w-0 truncate font-bold">{p.page}</span>
                  <span className="shrink-0 text-xs font-bold text-muted">
                    {p.count} · {p.avg_rating == null ? "no rating" : `${p.avg_rating}★`}
                  </span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </section>
  );
}
