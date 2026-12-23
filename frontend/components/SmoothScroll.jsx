"use client";

import Lenis from "lenis";
import { useEffect } from "react";

let active = null; // the running instance, so page code can glide to a spot with the same easing

/** Smoothly scroll to an element. Uses the eased scroller when it is running, else the browser's own scrolling
 *  (instant for people who asked for less motion). */
export function scrollToElement(el, { offset = -96, onDone } = {}) {
  if (!el) return;
  if (active) return active.scrollTo(el, { offset, duration: 1.2, onComplete: onDone });
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  el.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "center" });
  onDone?.();
}

/**
 * Eased, inertial scrolling for the public landing page: wheel and trackpad scrolling glides to a stop instead of
 * stepping. Touch scrolling stays native (it already has momentum). Skipped for people who asked for less motion.
 * Only the landing page mounts this - lessons and the app keep ordinary scrolling (editors and panels scroll natively).
 */
export default function SmoothScroll() {
  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const lenis = new Lenis({
      duration: 1.4, // how long a scroll takes to settle
      easing: (t) => Math.min(1, 1.001 - Math.pow(2, -10 * t)), // fast start, long soft landing
      wheelMultiplier: 0.9,
    });
    active = lenis;
    let frame = requestAnimationFrame(function loop(time) {
      lenis.raf(time);
      frame = requestAnimationFrame(loop);
    });
    return () => {
      cancelAnimationFrame(frame);
      lenis.destroy();
      if (active === lenis) active = null;
    };
  }, []);
  return null;
}
