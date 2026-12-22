import type { Config } from 'tailwindcss'

const config: Config = {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'ui-sans-serif', 'system-ui', '-apple-system', 'sans-serif'],
      },
      colors: {
        charcoal: {
          950: '#090D12',
          900: '#0D131A',
          850: '#11161C',
          800: '#151C24',
          700: '#1E2732',
          600: '#2A3644',
        },
        warm: {
          50: '#FAF9F6',
          100: '#F5F3EE',
          200: '#E9E6DD',
          300: '#DAD5C9',
        },
        teal: {
          50: '#F0FDFA',
          100: '#CCFBF1',
          400: '#2DD4BF',
          500: '#14B8A6',
          600: '#0D9488',
          700: '#0F766E',
        },
        emerald: {
          400: '#34D399',
          500: '#10B981',
          600: '#059669',
        },
      },
      boxShadow: {
        card: '0 1px 2px rgba(15, 23, 42, 0.04), 0 4px 16px -4px rgba(15, 23, 42, 0.05)',
        'card-dark': '0 1px 2px rgba(0, 0, 0, 0.35), 0 8px 24px -8px rgba(0, 0, 0, 0.45)',
        glow: '0 0 0 1px rgba(20, 184, 166, 0.25), 0 8px 28px -8px rgba(13, 148, 136, 0.30)',
      },
    },
  },
  plugins: [],
}

export default config
