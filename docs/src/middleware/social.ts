import { defineRouteMiddleware } from '@astrojs/starlight/route-data';
import type { Locale } from '../lib/catalog';

const COVER = 'https://brasil-interface.com.br/brand/cover.png';

const ALT: Record<Locale, string> = {
  'pt-BR':
    'Capa do brasil-interface: documentos e dados brasileiros, iguais em 10 idiomas. Grade de losangos creme sobre verde.',
  en: 'brasil-interface cover: Brazilian documents and data, the same in 10 languages. A grid of cream diamonds on green.',
  es: 'Portada de brasil-interface: documentos y datos brasileños, iguales en 10 idiomas. Cuadrícula de rombos crema sobre verde.',
};

export const onRequest = defineRouteMiddleware((context) => {
  const route = context.locals.starlightRoute;
  const locale: Locale = route.lang === 'en' ? 'en' : route.lang === 'es' ? 'es' : 'pt-BR';
  route.head.push(
    { tag: 'meta', attrs: { property: 'og:image', content: COVER } },
    { tag: 'meta', attrs: { property: 'og:image:width', content: '1280' } },
    { tag: 'meta', attrs: { property: 'og:image:height', content: '640' } },
    { tag: 'meta', attrs: { property: 'og:image:alt', content: ALT[locale] } },
    { tag: 'meta', attrs: { name: 'twitter:image:alt', content: ALT[locale] } },
  );
});
