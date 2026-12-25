/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#eef4ff",
          100: "#dbe6ff",
          200: "#bed2ff",
          300: "#93b4ff",
          400: "#5f8bff",
          500: "#3a63f5",
          600: "#2745e0",
          700: "#2036b4",
          800: "#1f3190",
          900: "#1e2d72",
        },
      },
    },
  },
  plugins: [],
};
