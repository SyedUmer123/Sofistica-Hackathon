import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#10212b",
        paper: "#f5f7fb",
        panel: "#ffffff",
        line: "#d9e2ec",
        accent: "#0f766e",
        accentSoft: "#c7f0ea",
        warn: "#b45309",
        danger: "#b91c1c",
        success: "#166534",
      },
      boxShadow: {
        lift: "0 20px 50px rgba(16, 33, 43, 0.10)",
      },
    },
  },
  plugins: [],
};

export default config;
