/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'monospace'],
      },
      colors: {
        brand: {
          50:  '#f0f4ff',
          100: '#dde6ff',
          200: '#c3d0ff',
          300: '#9db1ff',
          400: '#7488fb',
          500: '#5060f5',
          600: '#3d42ea',
          700: '#3133cf',
          800: '#2a2ca8',
          900: '#282c84',
          950: '#191a52',
        },
        fake: {
          light: '#fef2f2',
          DEFAULT: '#ef4444',
          dark: '#991b1b',
          glow: 'rgba(239, 68, 68, 0.15)',
        },
        real: {
          light: '#f0fdf4',
          DEFAULT: '#22c55e',
          dark: '#14532d',
          glow: 'rgba(34, 197, 94, 0.15)',
        },
        warning: {
          light: '#fffbeb',
          DEFAULT: '#f59e0b',
          dark: '#78350f',
        },
        surface: {
          50:  '#f8fafc',
          100: '#f1f5f9',
          800: '#1e293b',
          850: '#172032',
          900: '#0f172a',
          950: '#080d1a',
        }
      },
      animation: {
        'fade-in': 'fadeIn 0.4s ease-out',
        'slide-up': 'slideUp 0.5s cubic-bezier(0.16, 1, 0.3, 1)',
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'shimmer': 'shimmer 2s linear infinite',
        'spin-slow': 'spin 3s linear infinite',
        'bounce-once': 'bounceOnce 0.6s ease-out',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        slideUp: {
          '0%': { opacity: '0', transform: 'translateY(20px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        shimmer: {
          '0%': { backgroundPosition: '-200% 0' },
          '100%': { backgroundPosition: '200% 0' },
        },
        bounceOnce: {
          '0%, 100%': { transform: 'translateY(0)' },
          '50%': { transform: 'translateY(-8px)' },
        },
      },
      backgroundImage: {
        'gradient-radial': 'radial-gradient(var(--tw-gradient-stops))',
        'glass': 'linear-gradient(135deg, rgba(255,255,255,0.08) 0%, rgba(255,255,255,0.02) 100%)',
      },
      backdropBlur: {
        xs: '2px',
      },
      boxShadow: {
        'glass': '0 8px 32px rgba(0, 0, 0, 0.37)',
        'glass-lg': '0 20px 60px rgba(0, 0, 0, 0.5)',
        'glow-fake': '0 0 30px rgba(239, 68, 68, 0.25)',
        'glow-real': '0 0 30px rgba(34, 197, 94, 0.25)',
        'glow-brand': '0 0 30px rgba(80, 96, 245, 0.25)',
      },
    },
  },
  plugins: [],
}
