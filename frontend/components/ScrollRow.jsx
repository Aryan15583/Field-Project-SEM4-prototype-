"use client";

import { Children, useCallback, useEffect, useRef, useState } from "react";

/**
 * A sideways-scrolling row of chips (the course pickers) that swipes easily on phones:
 * - the page's smooth scroller leaves it alone (`data-lenis-prevent`), so a finger swipe uses the phone's own fast,
 *   momentum scrolling instead of being caught by the page's slow vertical glide
 * - no snapping, so it never fights the swipe
 * - a hard swipe at either end doesn't trigger the browser's back/forward gesture (`overscroll-x-contain`)
 * - soft fades show there is more to either side
 * - the selected chip (aria-selected="true") glides into view when it changes
 */
export default function ScrollRow({ children, className = "", outerClassName = "", label, selectedKey }) {
  const ref = useRef(null);
  const [edges, setEdges] = useState({ left: false, right: false });
  const count = Children.count(children); // re-centre only when the chips or the selection change, never mid-swipe

  const measure = useCallback(() => {
    const el = ref.current;
    if (!el) return;
    const max = el.scrollWidth - el.clientWidth;
    setEdges({ left: el.scrollLeft > 4, right: el.scrollLeft < max - 4 });
  }, []);

  useEffect(() => {
    measure();
    const el = ref.current;
    if (!el) return undefined;
    const ro = new ResizeObserver(measure);
    ro.observe(el);
    return () => ro.disconnect();
  }, [measure, count]);

  // bring the selected chip into view (only the row scrolls - the page never jumps)
  useEffect(() => {
    const el = ref.current;
    const chip = el?.querySelector('[aria-selected="true"]');
    if (!el || !chip) return;
    const target = chip.offsetLeft - (el.clientWidth - chip.offsetWidth) / 2;
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    el.scrollTo({ left: Math.max(0, target), behavior: reduce ? "auto" : "smooth" });
  }, [selectedKey, count]);

  const fade = (side) =>
    `pointer-events-none absolute inset-y-0 ${side === "left" ? "left-0 bg-gradient-to-r" : "right-0 bg-gradient-to-l"} z-10 w-8 from-bg to-transparent transition-opacity duration-200 ${
      edges[side] ? "opacity-100" : "opacity-0"
    }`;

  return (
    <div className={`relative ${outerClassName}`}>
      <div
        ref={ref}
        onScroll={measure}
        data-lenis-prevent
        role="tablist"
        aria-label={label}
        className={`flex gap-2 overflow-x-auto overscroll-x-contain [-webkit-overflow-scrolling:touch] [scrollbar-width:none] [&::-webkit-scrollbar]:hidden ${className}`}
      >
        {children}
      </div>
      <span aria-hidden="true" className={fade("left")} />
      <span aria-hidden="true" className={fade("right")} />
    </div>
  );
}
