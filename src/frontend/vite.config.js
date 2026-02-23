import { sveltekit } from '@sveltejs/kit/vite';
import { defineConfig } from 'vite';

const ENVIRON = process.env.ENVIRON

export default defineConfig({
    plugins: [sveltekit()],
    build: {
        sourcemap: true,
    },
    preview: {
        strictPort: true,
        port: 3000,
        allowedHosts: [
            'apps.berevetrading.com',
            'apps-dev.berevetrading.com',
            'frontend-prod',
            'frontend-dev'
        ],
        proxy: {
            '^/api/.*': {
                target: `http://backend-${ENVIRON}:8000/`,
                changeOrigin: true,
                cookieDomainRewrite: `apps${ENVIRON == 'dev' ? '-dev' : ''}.berevetrading.com`
            }
        },
    },
    server: {
        strictPort: true,
        port: 3000,
        allowedHosts: [
            'frontend-dev'
        ],
        proxy: {
            '^/api/.*': {
                target: 'http://backend-dev:8000/',
                changeOrigin: true,
                cookieDomainRewrite: 'frontend-dev'
            }
        },
    },
});
