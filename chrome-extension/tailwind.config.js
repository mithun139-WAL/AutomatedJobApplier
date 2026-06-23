/** @type {import('tailwindcss').Config} */
export default {
  content: ["./popup/**/*.{ts,tsx}", "./options/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        neon: {
          green: "#39FF14",
          dark: "#1b8a0a",
          deeper: "#0d4405",
        },
      },
      fontFamily: {
        mono: ["Courier New", "monospace"],
      },
    },
  },
  plugins: [],
};
