/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          50: "#eef2f8",
          100: "#dbe3ee",
          200: "#b4c1d9",
          500: "#3b5680",
          700: "#1f3559",
          800: "#152848",
          900: "#0a1731",
        },
        accent: {
          50: "#fef7ec",
          100: "#fcecc8",
          400: "#e8a93c",
          500: "#d99526",
          700: "#9c6717",
        },
      },
      fontFamily: {
        sans: ['"Inter"', "ui-sans-serif", "system-ui", "-apple-system", "Segoe UI", "sans-serif"],
        serif: ['"Source Serif Pro"', "ui-serif", "Georgia", "serif"],
      },
      boxShadow: {
        card: "0 1px 3px rgba(15, 23, 42, 0.06), 0 1px 2px rgba(15, 23, 42, 0.04)",
        cardHover: "0 4px 12px rgba(15, 23, 42, 0.10), 0 2px 4px rgba(15, 23, 42, 0.06)",
      },
      maxWidth: {
        readable: "65ch",
      },
    },
  },
  plugins: [],
};
