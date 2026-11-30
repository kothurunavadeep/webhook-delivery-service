/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        paper: "#EDF0F5", ink: "#101828", muted: "#5B6577", line: "#D8DDE6",
        brand: { DEFAULT: "#3B2FD0", soft: "#E8E6FB" },
        ok: { DEFAULT: "#138A5B", soft: "#DDF3E8" },
        warn: { DEFAULT: "#A86A0B", soft: "#FBEBCB" },
        bad: { DEFAULT: "#C2362E", soft: "#FADCD9" },
      },
      fontFamily: {
        sans: ['"Schibsted Grotesk"', "system-ui", "sans-serif"],
        mono: ['"JetBrains Mono"', "ui-monospace", "monospace"],
      },
    },
  },
  plugins: [],
};
