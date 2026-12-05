/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: { sans: ["Inter", "system-ui", "sans-serif"] },
      colors: {
        side: { DEFAULT: "#26242f", item: "#3a3748" },
        brand: { 50: "#f3f1fe", 100: "#e9e5fd", 200: "#d4ccfb", 500: "#5b4ee6", 600: "#4f3fd9", 700: "#4334c0" },
      },
    },
  },
  plugins: [],
};
