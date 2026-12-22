import { defineRouteMiddleware } from '@astrojs/starlight/route-data';
import {
  CATEGORY_GROUPS,
  catalog,
  cliGuideHref,
  cliRefHref,
  domainTitle,
  fnHref,
  homeHref,
  mcpGuideHref,
  mcpRefHref,
  playgroundHref,
  type Locale,
} from '../lib/catalog';

function normalizePath(pathname: string): string {
  return pathname.endsWith('/') ? pathname : `${pathname}/`;
}

export const onRequest = defineRouteMiddleware((context) => {
  const route = context.locals.starlightRoute;
  const locale: Locale = route.lang === 'en' ? 'en' : route.lang === 'es' ? 'es' : 'pt-BR';
  const currentPath = normalizePath(context.url.pathname);
  const home = homeHref(locale);
  const play = playgroundHref(locale);
  const cliGuide = cliGuideHref(locale);
  const cliRef = cliRefHref(locale);
  const mcpGuide = mcpGuideHref(locale);
  const mcpRef = mcpRefHref(locale);

  // A split domain (DEC-3) has two entries with one id; the core half wins, as the sidebar lists the core functions.
  const domainsById = new Map(
    [...catalog].sort((a, b) => Number(a.package === 'core') - Number(b.package === 'core')).map((d) => [d.id, d]),
  );

  const t =
    locale === 'en'
      ? {
          overview: 'Overview',
          playground: 'Playground',
          toolsGroup: 'CLI & MCP',
          cliGuide: 'CLI guide',
          cliRef: 'CLI commands',
          mcpGuide: 'MCP server guide',
          mcpRef: 'MCP tools',
          apiTag: 'API',
        }
      : locale === 'es'
        ? {
            overview: 'Inicio',
            playground: 'Probar en vivo',
            toolsGroup: 'CLI y MCP',
            cliGuide: 'Guía de la CLI',
            cliRef: 'Comandos de la CLI',
            mcpGuide: 'Guía del servidor MCP',
            mcpRef: 'Herramientas MCP',
            apiTag: 'API',
          }
        : {
            overview: 'Início',
            playground: 'Testar online',
            toolsGroup: 'CLI e MCP',
            cliGuide: 'Guia da CLI',
            cliRef: 'Comandos da CLI',
            mcpGuide: 'Guia do servidor MCP',
            mcpRef: 'Ferramentas MCP',
            apiTag: 'API',
          };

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
          label: domainTitle(domain, locale),
          entries: links,
          collapsed: !hasActive,
          badge: domain.package === 'apis' ? { text: t.apiTag, variant: 'note' as const } : undefined,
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
      label: t.overview,
      href: home,
      isCurrent: currentPath === home,
      badge: undefined,
      attrs: {},
    },
    {
      type: 'link',
      label: t.playground,
      href: play,
      isCurrent: currentPath === play,
      badge: undefined,
      attrs: {},
    },
    {
      type: 'group',
      label: t.toolsGroup,
      collapsed: ![cliGuide, cliRef, mcpGuide, mcpRef].includes(currentPath),
      badge: undefined,
      entries: [
        { type: 'link', label: t.cliGuide, href: cliGuide, isCurrent: currentPath === cliGuide, badge: undefined, attrs: {} },
        { type: 'link', label: t.cliRef, href: cliRef, isCurrent: currentPath === cliRef, badge: undefined, attrs: {} },
        { type: 'link', label: t.mcpGuide, href: mcpGuide, isCurrent: currentPath === mcpGuide, badge: undefined, attrs: {} },
        { type: 'link', label: t.mcpRef, href: mcpRef, isCurrent: currentPath === mcpRef, badge: undefined, attrs: {} },
      ],
    },
    ...groups,
  ];
});
