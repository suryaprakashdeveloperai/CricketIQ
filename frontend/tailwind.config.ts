import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: ["class"],
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        terminal: {
          bg: "#06080D",
          panel: "#0E131B",
          elevated: "#131A24",
          border: "#1E293B",
          neon: "#00FF87",
          blue: "#00D2FF",
          purple: "#9D4EDD",
          amber: "#FFB703",
          danger: "#FF4D6D",
          muted: "#94A3B8",
        },
      },
      boxShadow: {
        "neon-green": "0 0 18px rgba(0, 255, 135, 0.14)",
        "neon-blue": "0 0 18px rgba(0, 210, 255, 0.14)",
      },
    },
  },
  plugins: [],
};

export default config;
