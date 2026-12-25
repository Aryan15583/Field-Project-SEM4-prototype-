"use client";

// Admin > Content: pick a course, then a unit, then a lesson, and edit it with plain form fields.
// (The raw JSON is still there behind "Edit as JSON" for anything the form doesn't cover.)

import { useCallback, useEffect, useMemo, useState } from "react";
import { api } from "@/lib/api";
import { courseTint, ErrorNote, Icon, Spinner } from "@/components/ui";

const COURSE_KEY = "cg_admin_course";

const KINDS = {
  mcq: "Multiple choice",
  fill: "Fill in the blank",
  order: "Put lines in order",
  code: "Write code (pattern check)",
  run: "Write code (runs tests)",
};

const BLANK = {
  mcq: () => ({ data: { options: ["", ""] }, solution: { index: 0 } }),
  fill: () => ({ data: {}, solution: { accepted: [""] } }),
  order: () => ({ data: { lines: ["", ""] }, solution: {} }),
  code: () => ({ data: { starter: "" }, solution: { patterns: [""], example: "" } }),
  run: () => ({ data: { language: "python", starter: "", tests: [{ name: "Output" }] }, solution: { expected: [""], example: "" } }),
};

const newExercise = (kind = "mcq") => ({ kind, prompt: "", code: null, explanation: "", hint: "", ...BLANK[kind]() });
const newLesson = (unitId) => ({ unit_id: unitId, title: "", intro: "", xp_reward: 10, exercises: [newExercise("mcq")] });

/** Turn the API's validation errors into lines a person can read ("Question 2: mcq needs 2-6 string options"). */
function readableErrors(e) {
  const errs = e.data?.errors || e.data?.detail;
  if (!Array.isArray(errs)) return e.message;
  return errs
    .map((x) => {
      const loc = (x.loc || []).filter((p) => p !== "body");
      const where = loc[0] === "exercises" && Number.isInteger(loc[1]) ? `Question ${loc[1] + 1}` : loc.join(" > ") || "Lesson";
      return `${where}: ${String(x.msg || "").replace(/^Value error, /, "")}`;
    })
    .join("\n");
}

const lines = (text) => text.split("\n");

/* ---------------------------------------------------------------- small form pieces */

function Field({ label, hint, children }) {
  return (
    <label className="block space-y-1">
      <span className="label block">{label}</span>
      {children}
      {hint && <span className="block text-xs font-semibold text-muted">{hint}</span>}
    </label>
  );
}

function ListEditor({ items, onChange, placeholder, min = 1, max = 10, mono = false, renderLead }) {
  return (
    <div className="space-y-2">
      {items.map((item, i) => (
        <div key={i} className="flex items-center gap-2">
          {renderLead?.(i)}
          <input
            className={`input flex-1 py-2 ${mono ? "font-mono text-sm" : ""}`}
            value={item}
            placeholder={`${placeholder} ${i + 1}`}
            onChange={(e) => onChange(items.map((x, j) => (j === i ? e.target.value : x)))}
          />
          <button
            type="button"
            className="grid h-9 w-9 shrink-0 place-items-center rounded-xl text-muted hover:bg-surface hover:text-bad disabled:opacity-30"
            disabled={items.length <= min}
            onClick={() => onChange(items.filter((_, j) => j !== i))}
            aria-label={`Remove ${placeholder.toLowerCase()} ${i + 1}`}
          >
            <Icon name="x" className="h-4 w-4" />
          </button>
        </div>
      ))}
      {items.length < max && (
        <button type="button" className="btn-link text-sm" onClick={() => onChange([...items, ""])}>
          + Add {placeholder.toLowerCase()}
        </button>
      )}
    </div>
  );
}

function JsonBox({ label, value, onChange }) {
  const [text, setText] = useState(() => JSON.stringify(value ?? {}, null, 2));
  const [bad, setBad] = useState(false);
  return (
    <Field label={label} hint={bad ? "Not valid JSON yet - fix it before saving." : undefined}>
      <textarea
        className={`input h-36 font-mono text-xs ${bad ? "border-bad" : ""}`}
        spellCheck={false}
        value={text}
        onChange={(e) => {
          setText(e.target.value);
          try {
            onChange(JSON.parse(e.target.value));
            setBad(false);
          } catch {
            setBad(true);
          }
        }}
      />
    </Field>
  );
}

/* ---------------------------------------------------------------- one question */

function ExerciseCard({ ex, index, count, onChange, onMove, onRemove }) {
  const set = (patch) => onChange({ ...ex, ...patch });
  const setData = (patch) => set({ data: { ...ex.data, ...patch } });
  const setSol = (patch) => set({ solution: { ...ex.solution, ...patch } });

  const changeKind = (kind) => {
    if (kind === ex.kind) return;
    if (!window.confirm(`Change question ${index + 1} to "${KINDS[kind]}"? Its answer fields will be cleared.`)) return;
    set({ kind, ...BLANK[kind]() });
  };

  return (
    <section className="card space-y-4 p-4" aria-label={`Question ${index + 1}`}>
      <div className="flex flex-wrap items-center gap-2">
        <span className="grid h-8 w-8 place-items-center rounded-xl bg-primary/15 text-sm font-black text-primary">{index + 1}</span>
        <select className="input w-auto py-2 text-sm font-bold" value={ex.kind} onChange={(e) => changeKind(e.target.value)} aria-label="Question type">
          {Object.entries(KINDS).map(([k, label]) => (
            <option key={k} value={k}>
              {label}
            </option>
          ))}
        </select>
        <span className="flex-1" />
        <button type="button" className="btn-ghost px-3 py-1 text-xs" disabled={index === 0} onClick={() => onMove(-1)} aria-label="Move question up">
          ↑
        </button>
        <button type="button" className="btn-ghost px-3 py-1 text-xs" disabled={index === count - 1} onClick={() => onMove(1)} aria-label="Move question down">
          ↓
        </button>
        <button type="button" className="btn-ghost px-3 py-1 text-xs text-bad" disabled={count <= 1} onClick={onRemove}>
          Delete
        </button>
      </div>

      <Field label="Question">
        <textarea className="input h-20" value={ex.prompt} onChange={(e) => set({ prompt: e.target.value })} placeholder="What should the learner do?" />
      </Field>

      {ex.kind !== "run" && ex.kind !== "code" && (
        <Field label="Code shown with the question (optional)" hint={ex.kind === "fill" ? "Use ___ where the blank goes." : undefined}>
          <textarea className="input h-20 font-mono text-sm" spellCheck={false} value={ex.code ?? ""} onChange={(e) => set({ code: e.target.value || null })} />
        </Field>
      )}

      {ex.kind === "mcq" && (
        <Field label="Options" hint="Tick the correct one. 2 to 6 options.">
          <ListEditor
            items={ex.data.options || []}
            placeholder="Option"
            min={2}
            max={6}
            onChange={(options) => set({ data: { ...ex.data, options }, solution: { ...ex.solution, index: Math.min(ex.solution.index ?? 0, options.length - 1) } })}
            renderLead={(i) => (
              <input
                type="radio"
                name={`correct-${index}`}
                className="h-5 w-5 accent-[rgb(var(--primary))]"
                checked={ex.solution.index === i}
                onChange={() => setSol({ index: i })}
                aria-label={`Option ${i + 1} is correct`}
              />
            )}
          />
        </Field>
      )}

      {ex.kind === "fill" && (
        <Field label="Accepted answers" hint="Any of these counts as right.">
          <ListEditor items={ex.solution.accepted || []} placeholder="Answer" mono onChange={(accepted) => setSol({ accepted })} />
        </Field>
      )}

      {ex.kind === "order" && (
        <Field label="Lines, in the correct order" hint="Learners see them shuffled. 2 to 12 lines.">
          <ListEditor items={ex.data.lines || []} placeholder="Line" mono min={2} max={12} onChange={(l) => setData({ lines: l })} />
        </Field>
      )}

      {ex.kind === "code" && (
        <>
          <Field label="Starter code (optional)">
            <textarea className="input h-24 font-mono text-sm" spellCheck={false} value={ex.data.starter ?? ""} onChange={(e) => setData({ starter: e.target.value })} />
          </Field>
          <Field label="Patterns the answer must match" hint="Regular expressions, one per line. The learner's code is never run.">
            <textarea
              className="input h-24 font-mono text-sm"
              spellCheck={false}
              value={(ex.solution.patterns || []).join("\n")}
              onChange={(e) => setSol({ patterns: lines(e.target.value) })}
            />
          </Field>
          <Field label="Example answer (shown after checking)">
            <textarea className="input h-20 font-mono text-sm" spellCheck={false} value={ex.solution.example ?? ""} onChange={(e) => setSol({ example: e.target.value })} />
          </Field>
        </>
      )}

      {ex.kind === "run" && (
        <>
          <Field label="Starter code">
            <textarea className="input h-24 font-mono text-sm" spellCheck={false} value={ex.data.starter ?? ""} onChange={(e) => setData({ starter: e.target.value })} />
          </Field>
          <details className="rounded-2xl border-2 border-line p-3">
            <summary className="cursor-pointer text-sm font-extrabold">Tests and expected output (advanced)</summary>
            <div className="mt-3 grid gap-3 lg:grid-cols-2">
              <JsonBox label="Data (language, tests, setup)" value={ex.data} onChange={(data) => set({ data })} />
              <JsonBox label="Answer (expected, example, require)" value={ex.solution} onChange={(solution) => set({ solution })} />
            </div>
          </details>
        </>
      )}

      <div className="grid gap-3 sm:grid-cols-2">
        <Field label="Explanation (after answering)">
          <textarea className="input h-20" value={ex.explanation ?? ""} onChange={(e) => set({ explanation: e.target.value })} />
        </Field>
        <Field label="Hint (optional)">
          <textarea className="input h-20" value={ex.hint ?? ""} onChange={(e) => set({ hint: e.target.value })} />
        </Field>
      </div>
    </section>
  );
}

/* ---------------------------------------------------------------- the lesson editor */

function LessonEditor({ lesson, setLesson, unitTitle, onSave, onDelete, onClose, saving, dirty, error, msg }) {
  const [asJson, setAsJson] = useState(false);
  const [json, setJson] = useState("");
  const [jsonError, setJsonError] = useState("");

  const ex = lesson.exercises;
  const setEx = (list) => setLesson({ ...lesson, exercises: list });

  const toggleJson = () => {
    if (!asJson) {
      setJson(JSON.stringify(lesson, null, 2));
      setJsonError("");
      return setAsJson(true);
    }
    try {
      setLesson(JSON.parse(json));
      setAsJson(false);
    } catch {
      setJsonError("That isn't valid JSON - fix it, or reload the lesson.");
    }
  };

  return (
    <div className="space-y-4">
      <div className="card sticky top-16 z-20 space-y-2 p-3 sm:top-20">
        <div className="min-w-0">
          <p className="label truncate">{lesson.id ? `Lesson #${lesson.id}` : "New lesson"} · {unitTitle}</p>
          <p className="truncate font-extrabold">{lesson.title || "Untitled lesson"}</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs font-bold text-muted">{dirty ? "Unsaved changes" : lesson.id ? "All changes saved" : ""}</span>
          <span className="flex-1" />
        <button type="button" className="btn-ghost px-3 py-2 text-xs" onClick={toggleJson}>
          {asJson ? "Back to form" : "Edit as JSON"}
        </button>
        {lesson.id && (
          <button type="button" className="btn-ghost px-3 py-2 text-xs text-bad" onClick={onDelete}>
            Delete
          </button>
        )}
        <button type="button" className="btn-ghost px-3 py-2 text-xs" onClick={onClose}>
          <span className="xl:hidden">All lessons</span>
          <span className="hidden xl:inline">Close</span>
        </button>
        <button type="button" className="btn-primary px-5 py-2" disabled={saving || asJson} onClick={onSave}>
          {saving ? "Saving..." : "Save"}
        </button>
        </div>
      </div>
      {error && <pre className="whitespace-pre-wrap rounded-2xl bg-bad/10 p-3 text-sm font-bold text-bad">{error}</pre>}
      {msg && <p className="text-sm font-bold text-primary">{msg}</p>}

      {asJson ? (
        <div className="space-y-2">
          <textarea className="input h-[60vh] font-mono text-xs" spellCheck={false} value={json} onChange={(e) => setJson(e.target.value)} aria-label="Lesson JSON" />
          {jsonError && <ErrorNote>{jsonError}</ErrorNote>}
          <p className="text-xs font-semibold text-muted">Press &quot;Back to form&quot; to apply your JSON, then Save.</p>
        </div>
      ) : (
        <>
          <div className="card space-y-4 p-4">
            <div className="grid gap-3 sm:grid-cols-[1fr_7rem]">
              <Field label="Lesson title">
                <input className="input" value={lesson.title} maxLength={200} onChange={(e) => setLesson({ ...lesson, title: e.target.value })} />
              </Field>
              <Field label="XP reward">
                <input
                  type="number"
                  min={1}
                  max={50}
                  className="input"
                  value={lesson.xp_reward}
                  onChange={(e) => setLesson({ ...lesson, xp_reward: Number(e.target.value) || 1 })}
                />
              </Field>
            </div>
            <Field label="Introduction (shown before the questions)">
              <textarea className="input h-32" value={lesson.intro ?? ""} onChange={(e) => setLesson({ ...lesson, intro: e.target.value })} />
            </Field>
          </div>

          <h3 className="flex items-center gap-2 text-lg font-black">
            Questions <span className="chip bg-surface text-muted">{ex.length}/20</span>
          </h3>
          {ex.map((item, i) => (
            <ExerciseCard
              // eslint-disable-next-line react/no-array-index-key -- questions have no ids of their own
              key={`${lesson.id ?? "new"}-${i}-${item.kind}`}
              ex={item}
              index={i}
              count={ex.length}
              onChange={(next) => setEx(ex.map((x, j) => (j === i ? next : x)))}
              onRemove={() => window.confirm(`Delete question ${i + 1}?`) && setEx(ex.filter((_, j) => j !== i))}
              onMove={(d) => {
                const list = [...ex];
                [list[i], list[i + d]] = [list[i + d], list[i]];
                setEx(list);
              }}
            />
          ))}
          {ex.length < 20 && (
            <div className="flex flex-wrap gap-2">
              {Object.entries(KINDS).map(([k, label]) => (
                <button key={k} type="button" className="btn-ghost px-3 py-2 text-xs" onClick={() => setEx([...ex, newExercise(k)])}>
                  + {label}
                </button>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}

/* ---------------------------------------------------------------- the Content tab */

export default function ContentEditor() {
  const [tree, setTree] = useState(null);
  const [courseId, setCourseId] = useState(null);
  const [openUnit, setOpenUnit] = useState(null);
  const [query, setQuery] = useState("");
  const [lesson, setLessonState] = useState(null); // the lesson being edited
  const [dirty, setDirty] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");

  const load = useCallback(() => api("/api/admin/tree").then(setTree).catch((e) => setError(e.message)), []);
  useEffect(() => {
    load();
  }, [load]);

  // remember the course you were editing
  useEffect(() => {
    if (!tree || courseId) return;
    let saved = null;
    try {
      saved = Number(localStorage.getItem(COURSE_KEY));
    } catch {
      /* ignore */
    }
    setCourseId(tree.some((c) => c.id === saved) ? saved : tree[0]?.id ?? null);
  }, [tree, courseId]);

  // warn before leaving the page with unsaved edits
  useEffect(() => {
    if (!dirty) return undefined;
    const warn = (e) => {
      e.preventDefault();
      e.returnValue = "";
    };
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [dirty]);

  const course = tree?.find((c) => c.id === courseId);
  const setLesson = (l) => {
    setLessonState(l);
    setDirty(true);
    setMsg("");
  };
  const okToLeave = () => !dirty || window.confirm("You have unsaved changes to this lesson. Discard them?");

  const pickCourse = (id) => {
    if (id === courseId || !okToLeave()) return;
    setCourseId(id);
    setOpenUnit(null);
    setLessonState(null);
    setDirty(false);
    setQuery("");
    try {
      localStorage.setItem(COURSE_KEY, String(id));
    } catch {
      /* ignore */
    }
  };

  const openLesson = async (id) => {
    if (lesson?.id === id || !okToLeave()) return;
    setError("");
    setMsg("");
    try {
      setLessonState(await api(`/api/admin/lessons/${id}`));
      setDirty(false);
    } catch (e) {
      setError(e.message);
    }
  };

  const addLesson = (unitId) => {
    if (!okToLeave()) return;
    setError("");
    setMsg("");
    setLessonState(newLesson(unitId));
    setDirty(true);
  };

  const save = async () => {
    setSaving(true);
    setError("");
    setMsg("");
    const { id, ...body } = lesson;
    try {
      const res = id ? await api(`/api/admin/lessons/${id}`, { method: "PUT", body }) : await api("/api/admin/lessons", { method: "POST", body });
      setLessonState({ ...lesson, id: res.id });
      setDirty(false);
      setMsg("Saved - learners see the change right away.");
      load();
    } catch (e) {
      setError(readableErrors(e));
    } finally {
      setSaving(false);
    }
  };

  const remove = async () => {
    if (!lesson?.id || !window.confirm(`Delete "${lesson.title}" permanently? Learners' progress on it is lost too.`)) return;
    try {
      await api(`/api/admin/lessons/${lesson.id}`, { method: "DELETE" });
      setLessonState(null);
      setDirty(false);
      load();
    } catch (e) {
      setError(e.message);
    }
  };

  const unitOf = (unitId) => course?.units.find((u) => u.id === unitId);
  const matches = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q || !course) return null;
    return course.units.flatMap((u, ui) =>
      u.lessons.filter((l) => l.title.toLowerCase().includes(q)).map((l) => ({ ...l, unit: u.title, ui })),
    );
  }, [query, course]);

  if (!tree) return error ? <ErrorNote>{error}</ErrorNote> : <Spinner />;
  const editingUnit = lesson && unitOf(lesson.unit_id);

  return (
    <div className="space-y-4">
      {/* 1. course */}
      <div className="flex snap-x gap-2 overflow-x-auto pb-2 [scrollbar-width:thin]" role="tablist" aria-label="Course to edit">
        {tree.map((c) => (
          <button
            key={c.id}
            role="tab"
            aria-selected={c.id === courseId}
            onClick={() => pickCourse(c.id)}
            className={`chip shrink-0 snap-start border-2 ${courseTint(c.slug)} ${
              c.id === courseId ? "border-primary bg-primary/10 text-primary" : "border-line text-muted hover:border-primary/40 hover:text-primary"
            }`}
          >
            {c.title}
          </button>
        ))}
      </div>

      <div className="grid items-start gap-4 xl:grid-cols-[19rem_1fr]">
        {/* 2. unit + lesson */}
        <aside className={`card space-y-3 p-3 xl:sticky xl:top-20 ${lesson ? "hidden xl:block" : ""}`}>
          <input className="input py-2 text-sm" type="search" placeholder={`Find a lesson in ${course?.title ?? "this course"}`} value={query} onChange={(e) => setQuery(e.target.value)} />
          <div data-lenis-prevent className="max-h-[65vh] space-y-1 overflow-y-auto pr-1">
            {matches ? (
              matches.length ? (
                matches.map((l) => (
                  <button
                    key={l.id}
                    onClick={() => openLesson(l.id)}
                    className={`block w-full rounded-xl px-3 py-2 text-left hover:bg-surface ${lesson?.id === l.id ? "bg-primary/10 text-primary" : ""}`}
                  >
                    <span className="block text-sm font-bold">{l.title}</span>
                    <span className="block truncate text-xs font-semibold text-muted">{l.unit}</span>
                  </button>
                ))
              ) : (
                <p className="p-3 text-sm font-semibold text-muted">No lesson matches &quot;{query}&quot;.</p>
              )
            ) : (
              course?.units.map((u, ui) => {
                const open = openUnit === u.id || (openUnit === null && lesson?.unit_id === u.id);
                return (
                  <div key={u.id} className="rounded-xl">
                    <button
                      onClick={() => setOpenUnit(open ? -1 : u.id)}
                      aria-expanded={open}
                      className={`flex w-full items-center gap-2 rounded-xl px-3 py-2 text-left hover:bg-surface ${open ? "bg-surface" : ""}`}
                    >
                      <span className="grid h-7 w-7 shrink-0 place-items-center rounded-lg bg-primary/15 text-xs font-black text-primary">{ui + 1}</span>
                      <span className="min-w-0 flex-1 text-sm font-extrabold leading-tight">{u.title}</span>
                      <span className="text-xs font-bold text-muted">{u.lessons.length}</span>
                      <Icon name="chevron" className={`h-4 w-4 text-muted transition-transform ${open ? "rotate-180" : ""}`} />
                    </button>
                    {open && (
                      <div className="mb-2 ml-5 mt-1 space-y-0.5 border-l-2 border-line pl-2">
                        {u.lessons.map((l, li) => (
                          <button
                            key={l.id}
                            onClick={() => openLesson(l.id)}
                            className={`flex w-full gap-2 rounded-lg px-2 py-1.5 text-left text-sm hover:bg-surface ${
                              lesson?.id === l.id ? "bg-primary/10 font-extrabold text-primary" : "font-semibold"
                            }`}
                          >
                            <span className="w-5 shrink-0 text-right text-xs font-bold text-muted">{li + 1}.</span>
                            <span className="min-w-0 flex-1">{l.title}</span>
                          </button>
                        ))}
                        <button className="btn-link px-2 py-1 text-sm" onClick={() => addLesson(u.id)}>
                          + Add a lesson here
                        </button>
                      </div>
                    )}
                  </div>
                );
              })
            )}
          </div>
        </aside>

        {/* 3. edit */}
        <div>
          {lesson ? (
            <LessonEditor
              lesson={lesson}
              setLesson={setLesson}
              unitTitle={editingUnit?.title ?? ""}
              onSave={save}
              onDelete={remove}
              onClose={() => okToLeave() && (setLessonState(null), setDirty(false))}
              saving={saving}
              dirty={dirty}
              error={error}
              msg={msg}
            />
          ) : (
            <div className="card space-y-2 p-6 text-center">
              <p className="text-lg font-black">Pick a lesson to edit</p>
              <p className="text-sm font-semibold text-muted">
                Choose a course above, open a unit on the left, then click a lesson. Or use &quot;+ Add a lesson here&quot; inside a unit.
              </p>
              <ErrorNote>{error}</ErrorNote>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
