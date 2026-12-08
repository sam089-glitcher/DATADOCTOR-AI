import type { Config } from 'tailwindcss';

const config: Config = {
  content: ['./src/**/*.{js,ts,jsx,tsx,mdx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['var(--font-jakarta)', 'Inter', '-apple-system', 'BlinkMacSystemFont', 'sans-serif'],
        display: ['var(--font-space)', 'var(--font-jakarta)', 'sans-serif'],
      },
      colors: {
        canvas: '#F4F5F2',
        surface: '#FFFFFF',
        subtle: '#ECEEE9',
        obsidian: '#111214',
        limeAccent: '#9FE81A',
        limeHover: '#8FD612',
        primary: {
          DEFAULT: '#111214',
          hover: '#24272C',
          foreground: '#FFFFFF',
        },
        success: '#10B981',
        warning: '#F59E0B',
        danger: '#EF4444',
        ink: '#111214',
        muted: '#5C626E',
      },
      boxShadow: {
        card: '0 10px 35px rgba(17, 18, 20, 0.045)',
        obsidian: '0 24px 60px rgba(17, 18, 20, 0.22)',
        limeGlow: '0 12px 32px rgba(159, 232, 26, 0.28)',
      },
      borderRadius: {
        xl: '0.875rem',
        '2xl': '1.25rem',
        '3xl': '1.625rem',
      },
    },
  },
  plugins: [],
};

export default config;
