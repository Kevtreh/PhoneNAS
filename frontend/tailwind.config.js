/* global process */
/** @type {import('tailwindcss').Config} */
export default {
  content:
    process.env.PHONENAS_PHONE_BUILD === '1'
      ? [
          './index.html',
          './src/**/*.{ts,tsx}',
          '!./src/preview/**',
          '!./src/test/**',
          '!./src/**/*.test.{ts,tsx}',
        ]
      : ['./index.html', './src/**/*.{ts,tsx}'],
  darkMode: 'class',
  theme: { extend: {} },
  plugins: [],
}
