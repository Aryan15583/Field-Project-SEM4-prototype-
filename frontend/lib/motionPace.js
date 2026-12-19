/** Android phones get a slower, softer feel: animations run longer and touch scrolling glides (see SmoothScroll). */
export const isAndroid = () => typeof navigator !== "undefined" && /Android/i.test(navigator.userAgent);

/** Stretch an animation duration (seconds) on Android. Safe during server rendering (returns it unchanged). */
export const pace = (seconds) => (isAndroid() ? seconds * 1.5 : seconds);
