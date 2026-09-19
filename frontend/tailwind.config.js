/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        background: '#090d16',
        surface: 'rgba(15, 23, 42, 0.65)',
        'surface-border': 'rgba(255, 255, 255, 0.12)',
        primary: {
          DEFAULT: '#38bdf8',
          glow: '#0284c7'
        },
        accent: {
          purple: '#c084fc',
          emerald: '#34d399',
          amber: '#fbbf24',
          rose: '#f43f5e'
        }
      },
      backdropBlur: {
        xs: '2px',
        glass: '16px'
      },
      boxShadow: {
        'glass-glow': '0 0 25px -5px rgba(56, 189, 248, 0.25)',
        'card-glow': '0 8px 32px 0 rgba(0, 0, 0, 0.37)'
      }
    },
  },
  plugins: [],
}
