import { sveltekit } from '@sveltejs/kit/vite';
import { defineConfig } from 'vite';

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
                target: 'http://backend-dev:8000/',
                changeOrigin: true,
                cookieDomainRewrite: 'apps-dev.berevetrading.com'
            }
        },
    },
    server: {
        strictPort: true,
        port: 5274,
        proxy: {
            '^/api/.*': {
                target: 'http://10.10.10.118:8001/',
                changeOrigin: true,
                cookieDomainRewrite: '10.10.10.118'
            }
        },
    },
});
