/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        // Enterprise AI palette: deep navy base with blue/purple accent gradients.
        canvas: {
          DEFAULT: "#0b0e1a",
          surface: "#11152a",
          raised: "#171c36",
          border: "#252b4a",
        },
        brand: {
          blue: "#4f7dff",
          indigo: "#7c5cff",
          purple: "#b066ff",
          cyan: "#34d3e8",
        },
        risk: {
          critical: "#fb4570",
          high: "#ff9f4d",
          medium: "#ffd75e",
          low: "#62e1a8",
          info: "#7c9bff",
        },
      },
      backgroundImage: {
        "brand-gradient": "linear-gradient(135deg, #4f7dff 0%, #7c5cff 50%, #b066ff 100%)",
        "brand-gradient-soft": "linear-gradient(135deg, rgba(79,125,255,0.15) 0%, rgba(176,102,255,0.15) 100%)",
        "glow-radial": "radial-gradient(circle at top right, rgba(124,92,255,0.25), transparent 60%)",
      },
      boxShadow: {
        glow: "0 0 40px -10px rgba(124, 92, 255, 0.45)",
      },
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui", "sans-serif"],
      },
    },
  },
  plugins: [],
};
