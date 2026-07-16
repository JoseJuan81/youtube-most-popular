import type { Config } from 'tailwindcss';

const config: Config = {
  content: ['./index.html', './src/**/*.{svelte,ts}'],
  theme: {
    extend: {
      fontFamily: {
        sans: [
          '"SF Pro Display"',
          '"Inter"',
          'system-ui',
          '-apple-system',
          'BlinkMacSystemFont',
          'sans-serif',
        ],
        mono: ['"SF Mono"', '"JetBrains Mono"', 'ui-monospace', 'monospace'],
      },
      colors: {
        // Apple-inspired neutrals
        'apple-bg': '#fbfbfd',
        'apple-surface': '#ffffff',
        'apple-text': '#1d1d1f',
        'apple-text-2': '#6e6e73',
        'apple-border': '#d2d2d7',
        'apple-accent': '#0071e3',
        'apple-success': '#30d158',
        'apple-danger': '#ff3b30',
        // Dark mode (v2; tokens ready, not wired in v1)
        'apple-bg-dark': '#000000',
        'apple-surface-dark': '#1c1c1e',
        'apple-text-dark': '#f5f5f7',
        'apple-text-2-dark': '#98989d',
        'apple-border-dark': '#38383a',
      },
      borderRadius: {
        apple: '18px',
        'apple-lg': '24px',
      },
      boxShadow: {
        'apple-sm': '0 1px 2px rgba(0,0,0,0.04), 0 1px 3px rgba(0,0,0,0.04)',
        apple: '0 4px 14px rgba(0,0,0,0.06), 0 1px 3px rgba(0,0,0,0.04)',
        'apple-lg': '0 24px 48px rgba(0,0,0,0.10), 0 4px 12px rgba(0,0,0,0.05)',
      },
      transitionTimingFunction: {
        apple: 'cubic-bezier(0.16, 1, 0.3, 1)', // ease-out-expo
      },
      transitionDuration: {
        '250': '250ms',
        '350': '350ms',
      },
      keyframes: {
        shimmer: {
          '0%': { backgroundPosition: '-200% 0' },
          '100%': { backgroundPosition: '200% 0' },
        },
      },
      animation: {
        shimmer: 'shimmer 2s linear infinite',
      },
    },
  },
  plugins: [],
};

export default config;
