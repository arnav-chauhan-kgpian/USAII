import type { Config } from "tailwindcss";
import { fontFamily } from "tailwindcss/defaultTheme";

const config: Config = {
  darkMode: ["class"],
  content: [
    "./src/**/*.{ts,tsx}",
    "../../packages/ui/src/**/*.{ts,tsx}",
  ],
  theme: {
    extend: {
      // ─── Design Tokens ──────────────────────────────────────────────────────
      colors: {
        primary: {
          DEFAULT: "#2563EB",
          50:  "#EFF6FF",
          100: "#DBEAFE",
          200: "#BFDBFE",
          300: "#93C5FD",
          400: "#60A5FA",
          500: "#3B82F6",
          600: "#2563EB",
          700: "#1D4ED8",
          800: "#1E40AF",
          900: "#1E3A8A",
          950: "#172554",
        },
        secondary: {
          DEFAULT: "#14B8A6",
          50:  "#F0FDFA",
          100: "#CCFBF1",
          200: "#99F6E4",
          300: "#5EEAD4",
          400: "#2DD4BF",
          500: "#14B8A6",
          600: "#0D9488",
          700: "#0F766E",
          800: "#115E59",
          900: "#134E4A",
        },
        background: {
          DEFAULT: "#F8FAFC",
          secondary: "#F1F5F9",
          tertiary: "#E2E8F0",
        },
        surface: {
          DEFAULT: "#FFFFFF",
          elevated: "#FFFFFF",
          overlay: "rgba(255,255,255,0.85)",
        },
        success: {
          DEFAULT: "#22C55E",
          light: "#DCFCE7",
          dark: "#15803D",
        },
        warning: {
          DEFAULT: "#F59E0B",
          light: "#FEF3C7",
          dark: "#B45309",
        },
        error: {
          DEFAULT: "#EF4444",
          light: "#FEE2E2",
          dark: "#B91C1C",
        },
        // Semantic text colors
        content: {
          primary:   "#0F172A",
          secondary: "#334155",
          tertiary:  "#64748B",
          disabled:  "#94A3B8",
          inverse:   "#FFFFFF",
        },
        border: {
          DEFAULT: "#E2E8F0",
          strong: "#CBD5E1",
          subtle: "#F1F5F9",
        },
      },

      // ─── Typography ─────────────────────────────────────────────────────────
      fontFamily: {
        sans: ["Inter", ...fontFamily.sans],
        mono: ["JetBrains Mono", ...fontFamily.mono],
      },
      fontSize: {
        "2xs": ["0.625rem", { lineHeight: "0.875rem" }],
        xs:   ["0.75rem",  { lineHeight: "1rem" }],
        sm:   ["0.875rem", { lineHeight: "1.25rem" }],
        base: ["1rem",     { lineHeight: "1.5rem" }],
        lg:   ["1.125rem", { lineHeight: "1.75rem" }],
        xl:   ["1.25rem",  { lineHeight: "1.75rem" }],
        "2xl": ["1.5rem",  { lineHeight: "2rem" }],
        "3xl": ["1.875rem",{ lineHeight: "2.25rem" }],
        "4xl": ["2.25rem", { lineHeight: "2.5rem" }],
        "5xl": ["3rem",    { lineHeight: "1.1" }],
        "6xl": ["3.75rem", { lineHeight: "1.05" }],
        "7xl": ["4.5rem",  { lineHeight: "1" }],
      },

      // ─── Spacing ────────────────────────────────────────────────────────────
      spacing: {
        "18": "4.5rem",
        "22": "5.5rem",
        "26": "6.5rem",
        "30": "7.5rem",
        "sidebar": "260px",
        "sidebar-collapsed": "72px",
      },

      // ─── Shadows ────────────────────────────────────────────────────────────
      boxShadow: {
        "xs":     "0 1px 2px 0 rgba(15,23,42,0.04)",
        "sm":     "0 1px 3px 0 rgba(15,23,42,0.06), 0 1px 2px -1px rgba(15,23,42,0.06)",
        "md":     "0 4px 6px -1px rgba(15,23,42,0.07), 0 2px 4px -2px rgba(15,23,42,0.07)",
        "lg":     "0 10px 15px -3px rgba(15,23,42,0.07), 0 4px 6px -4px rgba(15,23,42,0.07)",
        "xl":     "0 20px 25px -5px rgba(15,23,42,0.08), 0 8px 10px -6px rgba(15,23,42,0.08)",
        "2xl":    "0 25px 50px -12px rgba(15,23,42,0.15)",
        "card":   "0 2px 8px 0 rgba(15,23,42,0.06), 0 0 0 1px rgba(15,23,42,0.04)",
        "card-hover": "0 8px 24px 0 rgba(15,23,42,0.10), 0 0 0 1px rgba(15,23,42,0.06)",
        "primary": "0 4px 14px 0 rgba(37,99,235,0.30)",
        "primary-lg": "0 8px 30px 0 rgba(37,99,235,0.35)",
        "glow-primary": "0 0 40px rgba(37,99,235,0.15)",
        "glow-secondary": "0 0 40px rgba(20,184,166,0.15)",
        "inner-sm": "inset 0 1px 2px 0 rgba(15,23,42,0.05)",
        "none": "none",
      },

      // ─── Border Radius ──────────────────────────────────────────────────────
      borderRadius: {
        "none": "0",
        "sm":   "0.25rem",
        "md":   "0.5rem",
        "lg":   "0.75rem",
        "xl":   "1rem",
        "2xl":  "1.25rem",
        "3xl":  "1.5rem",
        "4xl":  "2rem",
        "full": "9999px",
      },

      // ─── Animation ──────────────────────────────────────────────────────────
      keyframes: {
        "fade-in": {
          "0%": { opacity: "0", transform: "translateY(8px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        "fade-in-up": {
          "0%": { opacity: "0", transform: "translateY(20px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        "fade-in-down": {
          "0%": { opacity: "0", transform: "translateY(-10px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        "scale-in": {
          "0%": { opacity: "0", transform: "scale(0.95)" },
          "100%": { opacity: "1", transform: "scale(1)" },
        },
        "slide-in-right": {
          "0%": { transform: "translateX(100%)" },
          "100%": { transform: "translateX(0)" },
        },
        "slide-in-left": {
          "0%": { transform: "translateX(-100%)" },
          "100%": { transform: "translateX(0)" },
        },
        "shimmer": {
          "0%": { backgroundPosition: "-200% 0" },
          "100%": { backgroundPosition: "200% 0" },
        },
        "pulse-slow": {
          "0%, 100%": { opacity: "1" },
          "50%": { opacity: "0.5" },
        },
        "bounce-subtle": {
          "0%, 100%": { transform: "translateY(0)" },
          "50%": { transform: "translateY(-4px)" },
        },
        "spin-slow": {
          "0%": { transform: "rotate(0deg)" },
          "100%": { transform: "rotate(360deg)" },
        },
        "gradient-shift": {
          "0%, 100%": { backgroundPosition: "0% 50%" },
          "50%": { backgroundPosition: "100% 50%" },
        },
        "typing-dot": {
          "0%, 60%, 100%": { transform: "translateY(0)", opacity: "0.4" },
          "30%": { transform: "translateY(-6px)", opacity: "1" },
        },
        "float": {
          "0%, 100%": { transform: "translateY(0px)" },
          "50%": { transform: "translateY(-12px)" },
        },
        "glow-pulse": {
          "0%, 100%": { boxShadow: "0 0 20px rgba(37,99,235,0.3)" },
          "50%": { boxShadow: "0 0 40px rgba(37,99,235,0.6)" },
        },
      },
      animation: {
        "fade-in":       "fade-in 0.3s ease-out both",
        "fade-in-up":    "fade-in-up 0.4s ease-out both",
        "fade-in-down":  "fade-in-down 0.3s ease-out both",
        "scale-in":      "scale-in 0.2s ease-out both",
        "slide-in-right":"slide-in-right 0.3s ease-out both",
        "slide-in-left": "slide-in-left 0.3s ease-out both",
        "shimmer":       "shimmer 2s linear infinite",
        "pulse-slow":    "pulse-slow 2s ease-in-out infinite",
        "bounce-subtle": "bounce-subtle 2s ease-in-out infinite",
        "spin-slow":     "spin-slow 3s linear infinite",
        "gradient-shift":"gradient-shift 4s ease infinite",
        "typing-dot":    "typing-dot 1.4s ease-in-out infinite",
        "float":         "float 3s ease-in-out infinite",
        "glow-pulse":    "glow-pulse 2s ease-in-out infinite",
      },

      // ─── Background Images ───────────────────────────────────────────────────
      backgroundImage: {
        "gradient-primary":     "linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%)",
        "gradient-secondary":   "linear-gradient(135deg, #14B8A6 0%, #0D9488 100%)",
        "gradient-hero":        "linear-gradient(135deg, #F8FAFC 0%, #EFF6FF 50%, #F0FDFA 100%)",
        "gradient-card":        "linear-gradient(145deg, rgba(255,255,255,1) 0%, rgba(248,250,252,1) 100%)",
        "gradient-blue-teal":   "linear-gradient(135deg, #2563EB 0%, #14B8A6 100%)",
        "gradient-mesh":        "radial-gradient(at 40% 20%, rgba(37,99,235,0.08) 0px, transparent 50%), radial-gradient(at 80% 0%, rgba(20,184,166,0.06) 0px, transparent 50%), radial-gradient(at 0% 50%, rgba(37,99,235,0.04) 0px, transparent 50%)",
        "shimmer-gradient":     "linear-gradient(90deg, transparent 0%, rgba(255,255,255,0.6) 50%, transparent 100%)",
      },

      // ─── Transitions ────────────────────────────────────────────────────────
      transitionDuration: {
        "0":   "0ms",
        "150": "150ms",
        "200": "200ms",
        "250": "250ms",
        "300": "300ms",
        "400": "400ms",
        "500": "500ms",
      },
      transitionTimingFunction: {
        "spring": "cubic-bezier(0.175, 0.885, 0.32, 1.275)",
        "smooth": "cubic-bezier(0.4, 0, 0.2, 1)",
        "in-expo": "cubic-bezier(0.95, 0.05, 0.795, 0.035)",
        "out-expo": "cubic-bezier(0.19, 1, 0.22, 1)",
      },

      // ─── Z-Index ────────────────────────────────────────────────────────────
      zIndex: {
        "behind":  "-1",
        "base":    "0",
        "raised":  "10",
        "dropdown":"20",
        "sticky":  "30",
        "overlay": "40",
        "modal":   "50",
        "popover": "60",
        "toast":   "70",
        "tooltip": "80",
      },
    },
  },
  plugins: [
    require("@tailwindcss/typography"),
  ],
};

export default config;
