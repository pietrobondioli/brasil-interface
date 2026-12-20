import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import starlightLinksValidator from 'starlight-links-validator';

export default defineConfig({
  integrations: [
    starlight({
      title: 'brasil-interface',
      defaultLocale: 'root',
      locales: {
        root: { label: 'Português (Brasil)', lang: 'pt-BR' },
        en: { label: 'English', lang: 'en' },
      },
      // Starlight prefixes sidebar directories with the locale, so one sidebar cannot
      // list funcoes/ for PT-BR and en/functions/ for EN. The index pages are the nav.
      sidebar: [],
      // Every internal link and anchor must resolve, or the build fails.
      plugins: [starlightLinksValidator()],
    }),
  ],
});
