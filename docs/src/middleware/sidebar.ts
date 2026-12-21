import { defineRouteMiddleware } from '@astrojs/starlight/route-data';
import { CATEGORY_GROUPS, catalog, fnHref, type Locale } from '../lib/catalog';

function normalizePath(pathname: string): string {
  return pathname.endsWith('/') ? pathname : `${pathname}/`;
}

export const onRequest = defineRouteMiddleware((context) => {
  const route = context.locals.starlightRoute;
  const locale: Locale = route.lang === 'en' ? 'en' : 'pt-BR';
  const currentPath = normalizePath(context.url.pathname);
  const homeHref = locale === 'en' ? '/en/' : '/';

  const domainsById = new Map(catalog.map((d) => [d.id, d]));

  const groups = CATEGORY_GROUPS.map((category) => {
    const domainEntries = category.domains
      .map((id) => domainsById.get(id))
      .filter((d): d is NonNullable<typeof d> => d !== undefined)
      .map((domain) => {
        const links = domain.functions.map((fn) => {
          const href = fnHref(locale, fn.slug);
          return {
            type: 'link' as const,
            label: fn.op,
            href,
            isCurrent: currentPath === href,
            badge: undefined,
            attrs: {},
          };
        });
        const hasActive = links.some((l) => l.isCurrent);
        return {
          type: 'group' as const,
          label: domain.title[locale],
          entries: links,
          collapsed: !hasActive,
          badge: domain.package === 'apis' ? { text: 'apis', variant: 'note' as const } : undefined,
        };
      });

    return {
      type: 'group' as const,
      label: category.label[locale],
      entries: domainEntries,
      collapsed: false,
      badge: undefined,
    };
  });

  route.sidebar = [
    {
      type: 'link',
      label: locale === 'en' ? 'Overview' : 'Visão geral',
      href: homeHref,
      isCurrent: currentPath === homeHref,
      badge: undefined,
      attrs: {},
    },
    ...groups,
  ];
});
