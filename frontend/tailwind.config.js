export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      fontFamily: { sans: ['"Plus Jakarta Sans"', 'system-ui', 'sans-serif'] },
      colors: {
        ink: '#07050f',       // page background
        panel: '#0e0a1b',     // cards
        raise: '#16112a',     // inputs, hover
        line: 'rgba(255,255,255,0.08)',
        brand: { DEFAULT: '#7c3aed', deep: '#6d28d9', soft: '#a78bfa', glow: '#3b1d7a' },
        fg: '#f4f2fa',
        mute: '#8f89a6'
      }
    }
  },
  plugins: []
}
