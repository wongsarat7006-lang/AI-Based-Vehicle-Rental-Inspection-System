import type { Config } from "tailwindcss";
export default {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: { sans: ["Vris", "ui-sans-serif", "system-ui", "sans-serif"] },
      colors: {
        brand: { 50: "#f1f4fd", 100: "#e3e9fb", 200: "#c7d3f6", 400: "#5b78d8", 500: "#3355c9", 600: "#1c398e", 700: "#162f75", 900: "#0f1f4d" },
        ink: "#1f2433",
        muted: "#6b7280",
        line: "#e6e9f2",
        ok: "#10b981", warn: "#f59e0b", done: "#9ca3af",
      },
      boxShadow: { soft: "0 1px 2px rgba(16,24,64,.04), 0 8px 24px rgba(16,24,64,.06)" },
    },
  },
  plugins: [],
} satisfies Config;
