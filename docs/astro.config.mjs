import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import starlightLinksValidator from 'starlight-links-validator';

export default defineConfig({
  site: 'https://brasil-interface.com.br',
  integrations: [
    starlight({
      title: 'brasil-interface',
      defaultLocale: 'root',
      locales: {
        root: { label: 'Português (Brasil)', lang: 'pt-BR' },
        en: { label: 'English', lang: 'en' },
      },
      logo: {
        light: './src/assets/mark-light.svg',
        dark: './src/assets/mark-dark.svg',
        alt: 'brasil-interface',
      },
      favicon: '/favicon.svg',
      social: [
        {
          icon: 'github',
          label: 'GitHub',
          href: 'https://github.com/pietrobondioli/brasil-interface',
        },
      ],
      credits: false,
      customCss: [
        '@fontsource/ibm-plex-sans/400.css',
        '@fontsource/ibm-plex-sans/500.css',
        '@fontsource/ibm-plex-sans/600.css',
        '@fontsource/ibm-plex-sans/700.css',
        '@fontsource/ibm-plex-mono/400.css',
        '@fontsource/ibm-plex-mono/500.css',
        '@fontsource/ibm-plex-mono/600.css',
        './src/styles/custom.css',
      ],
      expressiveCode: {
        themes: ['github-light', 'github-dark-default'],
        useStarlightDarkModeSwitch: true,
        styleOverrides: {
          borderRadius: '0.375rem',
          borderWidth: '1px',
          codeFontFamily: "'IBM Plex Mono', ui-monospace, SFMono-Regular, Menlo, monospace",
        },
      },
      routeMiddleware: ['./src/middleware/sidebar.ts'],
      sidebar: [],
      plugins: [starlightLinksValidator()],
    }),
  ],
});
