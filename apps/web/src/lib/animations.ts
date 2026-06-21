/**
 * Shared Framer Motion animation variants.
 * Import these across all components for consistent, polished motion.
 */
import type { Variants, Transition } from "framer-motion";

// ─── Transitions ────────────────────────────────────────────────────────────

export const spring: Transition = {
  type: "spring",
  stiffness: 400,
  damping: 30,
};

export const springGentle: Transition = {
  type: "spring",
  stiffness: 260,
  damping: 20,
};

export const easeOut: Transition = {
  type: "tween",
  ease: [0.4, 0, 0.2, 1],
  duration: 0.3,
};

export const easeOutFast: Transition = {
  type: "tween",
  ease: [0.4, 0, 0.2, 1],
  duration: 0.15,
};

// ─── Base Variants ──────────────────────────────────────────────────────────

export const fadeIn: Variants = {
  hidden:  { opacity: 0 },
  visible: { opacity: 1, transition: easeOut },
};

export const fadeInUp: Variants = {
  hidden:  { opacity: 0, y: 16 },
  visible: { opacity: 1, y: 0, transition: easeOut },
};

export const fadeInDown: Variants = {
  hidden:  { opacity: 0, y: -10 },
  visible: { opacity: 1, y: 0, transition: easeOut },
};

export const fadeInLeft: Variants = {
  hidden:  { opacity: 0, x: -20 },
  visible: { opacity: 1, x: 0, transition: easeOut },
};

export const fadeInRight: Variants = {
  hidden:  { opacity: 0, x: 20 },
  visible: { opacity: 1, x: 0, transition: easeOut },
};

export const scaleIn: Variants = {
  hidden:  { opacity: 0, scale: 0.95 },
  visible: { opacity: 1, scale: 1, transition: springGentle },
};

export const scaleInSmall: Variants = {
  hidden:  { opacity: 0, scale: 0.85 },
  visible: { opacity: 1, scale: 1, transition: spring },
};

// ─── Stagger Containers ──────────────────────────────────────────────────────

export const staggerContainer: Variants = {
  hidden:  { opacity: 0 },
  visible: {
    opacity: 1,
    transition: {
      staggerChildren: 0.08,
      delayChildren: 0.1,
    },
  },
};

export const staggerContainerFast: Variants = {
  hidden:  { opacity: 0 },
  visible: {
    opacity: 1,
    transition: {
      staggerChildren: 0.05,
      delayChildren: 0.05,
    },
  },
};

export const staggerItem: Variants = {
  hidden:  { opacity: 0, y: 20 },
  visible: {
    opacity: 1,
    y: 0,
    transition: {
      type: "spring",
      stiffness: 300,
      damping: 24,
    },
  },
};

// ─── Card Hover ──────────────────────────────────────────────────────────────

export const cardHover: Variants = {
  rest:  { y: 0, boxShadow: "0 2px 8px 0 rgba(15,23,42,0.06), 0 0 0 1px rgba(15,23,42,0.04)" },
  hover: {
    y: -3,
    boxShadow: "0 8px 24px 0 rgba(15,23,42,0.10), 0 0 0 1px rgba(15,23,42,0.06)",
    transition: { duration: 0.2, ease: [0.4, 0, 0.2, 1] },
  },
};

// ─── Page Transitions ────────────────────────────────────────────────────────

export const pageTransition: Variants = {
  initial:  { opacity: 0, y: 8 },
  animate:  { opacity: 1, y: 0, transition: { duration: 0.35, ease: [0.4, 0, 0.2, 1] } },
  exit:     { opacity: 0, y: -8, transition: { duration: 0.2 } },
};

// ─── Sidebar ─────────────────────────────────────────────────────────────────

export const sidebarVariants: Variants = {
  expanded:  { width: 260, transition: { type: "spring", stiffness: 300, damping: 30 } },
  collapsed: { width: 72,  transition: { type: "spring", stiffness: 300, damping: 30 } },
};

// ─── Chat Messages ───────────────────────────────────────────────────────────

export const messageVariants: Variants = {
  hidden:  { opacity: 0, y: 12, scale: 0.98 },
  visible: {
    opacity: 1,
    y: 0,
    scale: 1,
    transition: { type: "spring", stiffness: 350, damping: 28 },
  },
};

// ─── Slide Panel ─────────────────────────────────────────────────────────────

export const slidePanelRight: Variants = {
  hidden:  { x: "100%", opacity: 0 },
  visible: { x: 0, opacity: 1, transition: { type: "spring", stiffness: 300, damping: 30 } },
  exit:    { x: "100%", opacity: 0, transition: { duration: 0.2, ease: "easeIn" } },
};

// ─── Progress Bar ─────────────────────────────────────────────────────────────

export const progressBarVariants: Variants = {
  hidden:  { scaleX: 0 },
  visible: (custom: number) => ({
    scaleX: custom,
    transition: { duration: 0.8, ease: [0.4, 0, 0.2, 1], delay: 0.2 },
  }),
};

// ─── Tooltip / Popover ────────────────────────────────────────────────────────

export const tooltipVariants: Variants = {
  hidden:  { opacity: 0, scale: 0.92, y: 4 },
  visible: { opacity: 1, scale: 1, y: 0, transition: { duration: 0.15, ease: "easeOut" } },
  exit:    { opacity: 0, scale: 0.92, y: 4, transition: { duration: 0.1 } },
};

// ─── Number Counter ──────────────────────────────────────────────────────────

export const numberVariants: Variants = {
  hidden:  { opacity: 0, y: 10 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.5, ease: "easeOut" } },
};

// ─── Timeline ────────────────────────────────────────────────────────────────

export const timelineItemVariants: Variants = {
  hidden:  { opacity: 0, x: -16 },
  visible: (i: number) => ({
    opacity: 1,
    x: 0,
    transition: { delay: i * 0.12, type: "spring", stiffness: 300, damping: 24 },
  }),
};

// ─── Floating Elements ───────────────────────────────────────────────────────

export const floatVariants: Variants = {
  animate: {
    y: [0, -12, 0],
    transition: { duration: 3, repeat: Infinity, ease: "easeInOut" },
  },
};
