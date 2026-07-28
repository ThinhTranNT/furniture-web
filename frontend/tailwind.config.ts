import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#fdfbf7",
          100: "#f7f2e8",
          200: "#eee3cf",
          300: "#e2cea8",
          400: "#d4b37d",
          500: "#c49a56",
          600: "#b28344",
          700: "#946738",
          800: "#785233",
          900: "#63442d",
          950: "#372417",
        },
        slate: {
          850: "#152033",
          950: "#0b1120",
        }
      },
      fontFamily: {
        sans: ["Inter", "sans-serif"],
      },
    },
  },
  plugins: [],
};
export default config;
