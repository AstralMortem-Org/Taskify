// https://nuxt.com/docs/api/configuration/nuxt-config
export default defineNuxtConfig({
  modules: [
    '@nuxt/eslint',
    '@nuxt/ui',
    '@nuxtjs/i18n'
  ],

  // SPA: `nuxt generate` output is served by nginx (see .build/Dockerfile)
  ssr: false,

  devtools: {
    enabled: true
  },

  css: ['~/assets/css/main.css'],

  ui: {
    colorMode: false,
    eslint: {
      rules: {
        'no-unknown-classes': 'error',
        'no-conflicting-classes': 'error',
        'no-palette-colors': 'error'
      }
    }
  },

  runtimeConfig: {
    public: {
      // Same origin: the host's or the image's nginx routes /api/ to the backend. Override with NUXT_PUBLIC_API_BASE at build time.
      apiBase: '/api/v1'
    }
  },

  compatibilityDate: '2026-06-30',

  nitro: {
    // `pnpm dev` only: forward /api to the local backend (backend/.build/docker-compose.dev.yml)
    devProxy: {
      '/api': { target: 'http://localhost:8000/api', changeOrigin: true }
    }
  },

  eslint: {
    config: {
      stylistic: {
        commaDangle: 'never',
        braceStyle: '1tbs'
      }
    }
  },

  // Another language: its file in i18n/locales, a line here and one in app/utils/i18n.ts.
  i18n: {
    strategy: 'no_prefix',
    defaultLocale: 'en',
    locales: [
      { code: 'en', language: 'en', name: 'English', file: 'en.json' },
      { code: 'uk', language: 'uk', name: 'Українська', file: 'uk.json' }
    ],
    detectBrowserLanguage: { cookieKey: 'locale' }
  },

  icon: {
    // Or a static build fetches every icon from api.iconify.design.
    clientBundle: { scan: { globInclude: ['app/**/*.{vue,ts}'] } }
  }
})
