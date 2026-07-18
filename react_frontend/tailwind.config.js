/** @type {import('tailwindcss').Config} */
export default {
    content: [
        "./index.html",
        "./src/**/*.{js,ts,jsx,tsx}",
    ],
    theme: {
        extend: {
            colors: {
                primary: {
                    50: '#eff6ff', 100: '#dbeafe',
                    500: '#3b82f6', 600: '#2563eb', 700: '#1d4ed8', 800: '#1e40af', 900: '#1e3a8a'
                },
                secondary: {
                    50: '#fef2f2', 100: '#fee2e2',
                    500: '#ef4444', 600: '#dc2626', 700: '#b91c1c', 800: '#991b1b', 900: '#7f1d1d'
                },
                dark: { 50: '#f9fafb', 100: '#f3f4f6', 800: '#1f2937', 900: '#111827' },
                success: '#10b981', warning: '#f59e0b', danger: '#ef4444', info: '#06b6d4'
            },
            fontFamily: { sans: ['Inter', 'sans-serif'] },
            boxShadow: {
                'soft': '0 4px 20px -2px rgba(0, 0, 0, 0.08)',
                'medium': '0 6px 25px -3px rgba(0, 0, 0, 0.1)',
                'hard': '0 10px 40px -10px rgba(0, 0, 0, 0.15)'
            }
        },
    },
    plugins: [],
}
