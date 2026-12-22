/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        canvas: '#FFFFFF',
        sidebar: '#FAFAFA',
        surface: '#FFFFFF',
        elevated: '#F4F4F5',
        border: '#E4E4E7',
        accent: {
          DEFAULT: '#7C3AED',
          hover: '#6D28D9',
          soft: 'rgba(124, 58, 237, 0.10)',
        },
      },
      fontFamily: {
        sans: ['Inter', 'ui-sans-serif', 'system-ui', '-apple-system', 'sans-serif'],
      },
    },
  },
  plugins: [],
};
