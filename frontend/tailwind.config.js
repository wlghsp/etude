/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        'surface': '#141313',
        'surface-container': '#201f1f',
        'surface-container-low': '#1c1b1b',
        'surface-container-high': '#2b2a2a',
        'surface-container-highest': '#353434',
        'surface-container-lowest': '#0e0e0e',
        'surface-variant': '#353434',
        'on-surface': '#e5e2e1',
        'on-surface-variant': '#c4c7c7',
        // 브랜드 색(보라). 로그인 버튼의 파랑→보라 그라데이션 끝 색과 같다. 버튼·진행 막대·선택 상태에 쓴다
        'primary': '#a78bfa',
        'on-primary': '#1e1338',
        'primary-container': '#111111',
        'on-primary-container': '#7e7c7c',
        'primary-fixed': '#e5e2e1',
        'secondary': '#c8c6c5',
        'secondary-container': '#474746',
        'on-secondary': '#313030',
        'outline': '#8e9192',
        'outline-variant': '#444748',
        'error': '#ffb4ab',
        'error-container': '#93000a',
        'success': '#22c55e',
        'info': '#3b82f6',
        'warning': '#f59e0b',
        'accent': '#a78bfa',
        'gold': '#facc15',
        'rose': '#f472b6',
        'sky': '#38bdf8',
        'teal': '#2dd4bf',
        'lime': '#a3e635',
        'coral': '#fb923c',
        'indigo': '#818cf8', // 시스템 설계 분야 색 (docs/specs/spec_system_design_category.md)
      },
      fontFamily: {
        sans: ['Pretendard Variable', 'Pretendard', 'system-ui', '-apple-system', 'Segoe UI', 'sans-serif'],
        mono: ['JetBrains Mono', 'ui-monospace', 'monospace'],
      },
      fontSize: {
        'headline-lg': ['24px', { lineHeight: '32px', letterSpacing: '-0.02em', fontWeight: '700' }],
        'headline-md': ['20px', { lineHeight: '28px', letterSpacing: '-0.01em', fontWeight: '600' }],
        'body-lg': ['16px', { lineHeight: '24px', fontWeight: '400' }],
        'body-md': ['15px', { lineHeight: '22px', fontWeight: '400' }],
        'code-sm': ['14px', { lineHeight: '20px', fontWeight: '400' }],
        'label-caps': ['14px', { lineHeight: '20px', letterSpacing: '0.02em', fontWeight: '600' }],
      },
      spacing: {
        'gutter': '16px',
        'margin-page': '24px',
      },
    },
  },
  plugins: [],
}

