"use client";

import { motion } from "motion/react";
import { PREMIUM_EASE } from "@/components/Reveal";
import { pace } from "@/lib/motionPace";

// phones / tablets get a slower, more noticeable rise when switching tabs (desktop stays snappier)
const isSmallScreen = () => typeof window !== "undefined" && window.matchMedia("(max-width: 1023px)").matches;

/** Re-mounts on every navigation inside the app shell: the page rises gently into place (transform/opacity only).
 *  Lessons are outside this layout on purpose - answering stays instant there. */
export default function Template({ children }) {
  const slow = isSmallScreen();
  return (
    <motion.div
      initial={{ opacity: 0, y: 56 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: pace(slow ? 2 : 0.7), ease: PREMIUM_EASE }}
    >
      {children}
    </motion.div>
  );
}
