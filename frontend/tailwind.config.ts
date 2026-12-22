import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ["var(--font-inter)", "system-ui", "-apple-system", "sans-serif"],
        mono: ["var(--font-jetbrains)", "ui-monospace", "SFMono-Regular", "Consolas", "monospace"],
      },
      colors: {
        cream: {
          50: "#faf7f2",
          100: "#f6f1e8",
          200: "#ede5d8",
          300: "#e4dace",
          400: "#d6c9b8",
        },
        brand: {
          DEFAULT: "#0b63ce",
          hover: "#0952ab",
          soft: "#eff6ff",
        },
      },
    },
  },
  plugins: [],
};

export default config;
