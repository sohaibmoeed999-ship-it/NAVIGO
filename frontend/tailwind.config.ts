import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        navigo: {
          50: "#eef6ff",
          100: "#d9eaff",
          500: "#1d63dc",
          600: "#154eb8",
          700: "#123e94",
          900: "#0f2757",
        },
      },
    },
  },
  plugins: [],
};

export default config;
