/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    './index.html',
    './src/**/*.{vue,js,ts,jsx,tsx}',
  ],
  theme: {
    extend: {
      colors: {
        mdn: {
          header: '#1b1b1b',
          accent: '#ff6b35',
          'accent-hover': '#ff8555',
          body: '#f7f7f7',
          content: '#fff',
          text: '#1b1b1b',
          muted: '#4e4e4e',
          border: '#e2e2e2',
          block: '#f0f0f0',
        },
      },
      fontFamily: {
        sans: [
          '-apple-system',
          'BlinkMacSystemFont',
          'Segoe UI',
          'Roboto',
          'Oxygen',
          'Ubuntu',
          'Cantarell',
          'Fira Sans',
          'Helvetica Neue',
          'sans-serif',
        ],
      },
    },
  },
  plugins: [],
}
