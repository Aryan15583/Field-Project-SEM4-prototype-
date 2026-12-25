// Which course you're on, and which courses are "yours" (shown in the course switcher and the course row).
// Kept on this device: the current course was already stored here, and a course becomes yours as soon as you
// add it or finish a lesson in it (that part comes from the server's progress, so it follows you everywhere).

const CURRENT_KEY = "cg_course";
const ADDED_KEY = "cg_my_courses";
export const COURSE_EVENT = "cg:course";

const read = (key, fallback) => {
  try {
    return localStorage.getItem(key) ?? fallback;
  } catch {
    return fallback;
  }
};
const write = (key, value) => {
  try {
    localStorage.setItem(key, value);
  } catch {
    /* private mode: still works for this visit */
  }
};

export const currentCourse = () => read(CURRENT_KEY, "python");

/** Switch course everywhere: stored, and announced so the Learn page and the top bar update at once. */
export function setCurrentCourse(slug) {
  addCourse(currentCourse()); // the course you're leaving stays in your list, even before its first lesson
  write(CURRENT_KEY, slug);
  addCourse(slug);
  window.dispatchEvent(new CustomEvent(COURSE_EVENT, { detail: slug }));
}

export function addedCourses() {
  try {
    const list = JSON.parse(read(ADDED_KEY, "[]"));
    return Array.isArray(list) ? list.filter((s) => typeof s === "string") : [];
  } catch {
    return [];
  }
}

export function addCourse(slug) {
  const list = addedCourses();
  if (!list.includes(slug)) write(ADDED_KEY, JSON.stringify([...list, slug]));
}

/** Your courses, in catalog order: ones you added, started, or are on now (admin debug mode: every course). */
export function myCourses(courses, current = currentCourse(), debug = false) {
  if (!courses) return [];
  if (debug) return courses;
  const added = new Set(addedCourses());
  return courses.filter((c) => c.slug === current || c.completed > 0 || added.has(c.slug));
}
