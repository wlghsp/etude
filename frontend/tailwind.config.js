/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        'surface': 'rgb(var(--c-surface) / <alpha-value>)',
        'surface-container': 'rgb(var(--c-surface-container) / <alpha-value>)',
        'surface-container-low': 'rgb(var(--c-surface-container-low) / <alpha-value>)',
        'surface-container-high': 'rgb(var(--c-surface-container-high) / <alpha-value>)',
        'surface-container-highest': 'rgb(var(--c-surface-container-highest) / <alpha-value>)',
        'surface-container-lowest': 'rgb(var(--c-surface-container-lowest) / <alpha-value>)',
        'surface-variant': 'rgb(var(--c-surface-variant) / <alpha-value>)',
        'on-surface': 'rgb(var(--c-on-surface) / <alpha-value>)',
        'on-surface-variant': 'rgb(var(--c-on-surface-variant) / <alpha-value>)',
        // 브랜드 색(보라). 로그인 버튼의 파랑→보라 그라데이션 끝 색과 같다. 버튼·진행 막대·선택 상태에 쓴다
        'primary': 'rgb(var(--c-primary) / <alpha-value>)',
        'on-primary': 'rgb(var(--c-on-primary) / <alpha-value>)',
        'primary-container': 'rgb(var(--c-primary-container) / <alpha-value>)',
        'on-primary-container': 'rgb(var(--c-on-primary-container) / <alpha-value>)',
        'primary-fixed': 'rgb(var(--c-primary-fixed) / <alpha-value>)',
        'secondary': 'rgb(var(--c-secondary) / <alpha-value>)',
        'secondary-container': 'rgb(var(--c-secondary-container) / <alpha-value>)',
        'on-secondary': 'rgb(var(--c-on-secondary) / <alpha-value>)',
        'outline': 'rgb(var(--c-outline) / <alpha-value>)',
        'outline-variant': 'rgb(var(--c-outline-variant) / <alpha-value>)',
        'error': 'rgb(var(--c-error) / <alpha-value>)',
        'error-container': 'rgb(var(--c-error-container) / <alpha-value>)',
        'success': 'rgb(var(--c-success) / <alpha-value>)',
        'info': 'rgb(var(--c-info) / <alpha-value>)',
        'warning': 'rgb(var(--c-warning) / <alpha-value>)',
        'accent': 'rgb(var(--c-accent) / <alpha-value>)',
        'gold': 'rgb(var(--c-gold) / <alpha-value>)',
        'rose': 'rgb(var(--c-rose) / <alpha-value>)',
        'sky': 'rgb(var(--c-sky) / <alpha-value>)',
        'teal': 'rgb(var(--c-teal) / <alpha-value>)',
        'lime': 'rgb(var(--c-lime) / <alpha-value>)',
        'coral': 'rgb(var(--c-coral) / <alpha-value>)',
        'indigo': 'rgb(var(--c-indigo) / <alpha-value>)', // 시스템 설계 분야 색 (docs/specs/spec_system_design_category.md)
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

