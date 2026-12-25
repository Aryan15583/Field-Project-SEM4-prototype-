"use client";

import { AnimatePresence, motion } from "motion/react";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { api, cached } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { COURSE_EVENT, currentCourse, myCourses, setCurrentCourse } from "@/lib/courses";
import { courseTint, Icon, Modal } from "./ui";

/** A course's emoji on its own colour: the course "flag". */
export function CourseBadge({ course, size = "h-9 w-9 text-xl" }) {
  return (
    <span className={`${courseTint(course.slug)} grid ${size} shrink-0 place-items-center rounded-xl border-2 border-primary/40 bg-primary/15`} aria-hidden="true">
      {course.icon}
    </span>
  );
}

/** Pick a course you haven't added yet. */
export function AddCourseDialog({ open, onClose, courses, mine, onPick }) {
  const others = (courses || []).filter((c) => !mine.some((m) => m.slug === c.slug));
  return (
    <Modal open={open} onClose={onClose} label="Add a course">
      <div className="mb-3 flex items-center justify-between sm:mb-4">
        <h2 className="text-lg font-black sm:text-xl">Add a course</h2>
        <button type="button" onClick={onClose} aria-label="Close" className="grid h-9 w-9 place-items-center rounded-xl text-muted hover:bg-surface">
          ✕
        </button>
      </div>
      {others.length === 0 ? (
        <p className="text-sm font-semibold text-muted">You&apos;ve added every course. Impressive!</p>
      ) : (
        <ul data-lenis-prevent className="max-h-[60vh] space-y-1.5 overflow-y-auto pr-1 sm:space-y-2">
          {others.map((c) => (
            <li key={c.slug}>
              <button
                type="button"
                onClick={() => onPick(c.slug)}
                className="flex w-full items-center gap-2.5 rounded-2xl border-2 border-line p-2 text-left sm:gap-3 sm:p-3 transition-colors hover:border-primary/40 hover:bg-surface focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-primary/30"
              >
                <CourseBadge course={c} size="h-9 w-9 text-xl sm:h-11 sm:w-11 sm:text-2xl" />
                <span className="min-w-0 flex-1">
                  <span className="block text-sm font-extrabold sm:text-base">{c.title}</span>
                  <span className="block truncate text-xs font-semibold text-muted">{c.description}</span>
                </span>
                <span className="shrink-0 text-xs font-bold text-muted">{c.lessons}<span className="hidden sm:inline"> lessons</span></span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </Modal>
  );
}

/** Top-bar course menu: your current course's badge; open it to switch course or add one. */
export default function CourseSwitcher() {
  const router = useRouter();
  const pathname = usePathname();
  const { user } = useAuth();
  const debug = !!user?.debug;
  const [courses, setCourses] = useState(() => cached("/api/courses"));
  const [current, setCurrent] = useState("python");
  const [open, setOpen] = useState(false);
  const [adding, setAdding] = useState(false);
  const [shift, setShift] = useState(0); // phones: slide the menu so it stays on screen under the button
  const box = useRef(null);

  useEffect(() => {
    setCurrent(currentCourse());
    const onCourse = (e) => setCurrent(e.detail);
    window.addEventListener(COURSE_EVENT, onCourse);
    return () => window.removeEventListener(COURSE_EVENT, onCourse);
  }, []);
  useEffect(() => {
    api("/api/courses")
      .then(setCourses)
      .catch(() => {});
  }, [open]); // refresh progress when the menu opens
  useEffect(() => {
    if (!open) return undefined;
    const onDown = (e) => box.current && !box.current.contains(e.target) && setOpen(false);
    const onKey = (e) => e.key === "Escape" && setOpen(false);
    document.addEventListener("pointerdown", onDown);
    window.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("pointerdown", onDown);
      window.removeEventListener("keydown", onKey);
    };
  }, [open]);

  const course = courses?.find((c) => c.slug === current);
  if (!course) return null;
  const mine = myCourses(courses, current, debug);

  const pick = (slug) => {
    setOpen(false);
    setAdding(false);
    setCurrentCourse(slug);
    if (pathname !== "/learn") router.push("/learn");
  };

  return (
    <div ref={box} className="relative">
      <button
        type="button"
        onClick={(e) => {
          const r = e.currentTarget.getBoundingClientRect();
          const vw = window.innerWidth;
          const w = Math.min(240, vw - 24);
          // centred under the button, kept 12px from both screen edges
          const left = Math.max(12, Math.min(r.left + r.width / 2 - w / 2, vw - w - 12));
          setShift(left - r.left);
          setOpen((o) => !o);
        }}
        aria-haspopup="true"
        aria-expanded={open}
        aria-label={`Course: ${course.title}. Switch or add a course`}
        title="Switch course"
        className="flex items-center gap-1 rounded-xl p-0.5 hover:bg-surface focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-primary/30"
      >
        <CourseBadge course={course} size="h-8 w-8 text-lg sm:h-9 sm:w-9 sm:text-xl" />
        <Icon name="chevron" className={`hidden h-4 w-4 text-muted transition-transform sm:block ${open ? "rotate-180" : ""}`} />
      </button>
      <AnimatePresence>
        {open && (
          <motion.div
            initial={{ opacity: 0, y: -6, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -6, scale: 0.98 }}
            transition={{ duration: 0.15 }}
            style={{ "--shift": `${shift}px` }}
            className="card absolute left-[var(--shift)] top-full z-40 mt-2 w-[min(15rem,calc(100vw-1.5rem))] p-1.5 shadow-2xl sm:left-auto sm:right-0 sm:w-72 sm:p-2"
          >
            <p className="px-2.5 pb-1 pt-1.5 text-[11px] font-black uppercase tracking-widest text-muted sm:px-3 sm:pt-2 sm:text-xs">My courses</p>
            <ul data-lenis-prevent className="max-h-[50vh] overflow-y-auto sm:max-h-[60vh]">
              {mine.map((c) => (
                <li key={c.slug}>
                  <button
                    type="button"
                    onClick={() => pick(c.slug)}
                    aria-current={c.slug === current ? "true" : undefined}
                    className={`flex w-full items-center gap-2.5 rounded-xl px-2.5 py-1.5 text-left hover:bg-surface sm:gap-3 sm:px-3 sm:py-2 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-primary/30 ${c.slug === current ? "bg-primary/10" : ""}`}
                  >
                    <CourseBadge course={c} size="h-8 w-8 text-lg sm:h-9 sm:w-9 sm:text-xl" />
                    <span className="min-w-0 flex-1">
                      <span className="block truncate text-sm font-extrabold sm:text-base">{c.title}</span>
                      <span className="block text-xs font-semibold text-muted">
                        {c.completed}/{c.lessons} lessons
                      </span>
                    </span>
                    {c.slug === current && <Icon name="check" className="h-5 w-5 text-primary" />}
                  </button>
                </li>
              ))}
            </ul>
            {!debug && <div className="my-1 border-t-2 border-line" />}
            {!debug && <button
              type="button"
              onClick={() => (setOpen(false), setAdding(true))}
              className="flex w-full items-center gap-2.5 rounded-xl px-2.5 py-1.5 text-sm font-extrabold text-primary sm:gap-3 sm:px-3 sm:py-2 sm:text-base hover:bg-surface focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-primary/30"
            >
              <span className="grid h-8 w-8 place-items-center rounded-xl border-2 border-dashed border-primary/50 text-lg sm:h-9 sm:w-9 sm:text-xl" aria-hidden="true">
                +
              </span>
              Add a course
            </button>}
            {debug && <p className="px-3 pb-2 pt-1 text-xs font-bold text-muted">Debug mode: every course is open.</p>}
          </motion.div>
        )}
      </AnimatePresence>
      <AddCourseDialog open={adding} onClose={() => setAdding(false)} courses={courses} mine={mine} onPick={pick} />
    </div>
  );
}
