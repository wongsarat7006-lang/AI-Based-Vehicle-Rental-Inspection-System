import type { Config } from "tailwindcss";
export default {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: { sans: ["Vris", "ui-sans-serif", "system-ui", "sans-serif"] },
      colors: {
        brand: { 50: "#f1f4fd", 100: "#e3e9fb", 200: "#c7d3f6", 300: "#9db0e8", 400: "#5b78d8", 500: "#3355c9", 600: "#1c398e", 700: "#162f75", 800: "#132761", 900: "#0f1f4d" },
        lime: { 400: "#a3e635", 500: "#84cc16", 600: "#65a30d" },
        ink: "#1f2433",
        muted: "#6b7280",
        line: "#e6e9f2",
        ok: "#10b981", warn: "#f59e0b", done: "#9ca3af",
      },
      boxShadow: {
        soft: "0 1px 2px rgba(16,24,64,.04), 0 8px 24px rgba(16,24,64,.06)",
        lift: "0 2px 4px rgba(16,24,64,.05), 0 16px 36px -4px rgba(28,57,142,.16)",
        glow: "0 0 0 1px rgba(28,57,142,.08), 0 20px 50px -10px rgba(28,57,142,.35)",
      },
      transitionTimingFunction: { snap: "cubic-bezier(.2,.8,.2,1)" },
    },
  },
  plugins: [],
} satisfies Config;
