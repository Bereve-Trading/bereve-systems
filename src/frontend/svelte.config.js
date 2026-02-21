import adapter from '@sveltejs/adapter-static';
import { sveltePreprocess } from 'svelte-preprocess';

/** @type {import('@sveltejs/kit').Config} */
const config = {
    preprocess: sveltePreprocess(),
    kit: {
        adapter: adapter({
            fallback: 'index.html',
            strict: true,
            precompress: true,
        }),
        serviceWorker: {
            register: false,
        },
    },
    vitePlugin: {
        inspector: {
            toggleButtonPos: 'bottom-right',
        },
    },
};

export default config;
