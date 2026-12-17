/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "media",
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        flow: {
          blue: "#2563FF",
          electric: "#1F6BFF",
          cyan: "#22C7F0",
          violet: "#7C5CFF",
          emerald: "#16C784",
          coral: "#FF6B5B",
          ice: "#EEF5FF",
          ink: "#0B1B3A",
        },
      },
      fontFamily: {
        sans: ["-apple-system", "BlinkMacSystemFont", "SF Pro Text", "Inter", "system-ui", "sans-serif"],
        display: ["-apple-system", "BlinkMacSystemFont", "SF Pro Display", "Inter", "system-ui", "sans-serif"],
      },
      boxShadow: {
        glass: "0 1px 0 rgba(255,255,255,0.7) inset, 0 12px 40px -12px rgba(37,99,255,0.18), 0 2px 8px rgba(11,27,58,0.06)",
        float: "0 20px 60px -20px rgba(37,99,255,0.35), 0 4px 14px rgba(11,27,58,0.08)",
      },
      backdropBlur: { glass: "28px" },
    },
  },
  plugins: [],
};
