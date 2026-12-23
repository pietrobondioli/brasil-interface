import { fileURLToPath } from 'node:url';
import preact from '@astrojs/preact';
import starlight from '@astrojs/starlight';
import { defineConfig } from 'astro/config';
import starlightLinksValidator from 'starlight-links-validator';

const tsSrc = (rel) => fileURLToPath(new URL(`../packages/ts/src/${rel}`, import.meta.url));

export default defineConfig({
  site: 'https://brasil-interface.com.br',
  integrations: [
    preact(),
    starlight({
      title: 'brasil-interface',
      defaultLocale: 'root',
      locales: {
        root: { label: 'Português (Brasil)', lang: 'pt-BR' },
        en: { label: 'English', lang: 'en' },
        es: { label: 'Español', lang: 'es' },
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
          href: 'https://github.com/brasil-interface/brasil-interface',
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
        './src/styles/playground.css',
      ],
      expressiveCode: {
        themes: ['github-dark-default'],
        useStarlightDarkModeSwitch: false,
        styleOverrides: {
          borderRadius: '0.45rem',
          borderWidth: '1px',
          codeBackground: '#181B18',
          codeFontFamily: "'IBM Plex Mono', ui-monospace, SFMono-Regular, Menlo, monospace",
        },
      },
      routeMiddleware: ['./src/middleware/sidebar.ts', './src/middleware/social.ts'],
      components: {
        PageTitle: './src/components/PageTitle.astro',
      },
      sidebar: [],
      plugins: [starlightLinksValidator()],
    }),
  ],
  vite: {
    resolve: {
      alias: {
        '@brasil-interface/core/cpf': tsSrc('domains/cpf.ts'),
        '@brasil-interface/core/cnpj': tsSrc('domains/cnpj.ts'),
        '@brasil-interface/core/pis': tsSrc('domains/pis.ts'),
        '@brasil-interface/core/cnh': tsSrc('domains/cnh.ts'),
        '@brasil-interface/core/voter-id': tsSrc('domains/voterId.ts'),
        '@brasil-interface/core/renavam': tsSrc('domains/renavam.ts'),
        '@brasil-interface/core/ie': tsSrc('domains/ie.ts'),
        '@brasil-interface/core/municipality': tsSrc('domains/municipality.ts'),
        '@brasil-interface/core/cid10': tsSrc('domains/cid10.ts'),
        '@brasil-interface/core/currency': tsSrc('domains/currency.ts'),
        '@brasil-interface/core/date': tsSrc('domains/date.ts'),
        '@brasil-interface/core/pix-code': tsSrc('domains/pixCode.ts'),
        '@brasil-interface/core/boleto': tsSrc('domains/boleto.ts'),
        '@brasil-interface/core/phone': tsSrc('domains/phone.ts'),
        '@brasil-interface/core/legal-process': tsSrc('domains/legalProcess.ts'),
        '@brasil-interface/core': tsSrc('index.ts'),
      },
    },
  },
});
