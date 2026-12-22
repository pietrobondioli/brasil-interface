import { useEffect, useState } from 'preact/hooks';
import type { Locale } from '../lib/catalog';
import { OFFLINE_RUNNER_LABELS } from '../lib/ui-strings';
import TryItWidget from './TryItWidget';

export interface PlaygroundFnItem {
  id: string;
  domain: string;
  op: string;
  kind: string;
  summary: string;
  href: string;
}

export interface PlaygroundDomainItem {
  id: string;
  title: string;
  functions: PlaygroundFnItem[];
}

export interface PlaygroundGroupItem {
  id: string;
  label: string;
  domains: PlaygroundDomainItem[];
}

interface Props {
  locale: Locale;
  groups: PlaygroundGroupItem[];
}

export default function Playground({ locale, groups }: Props) {
  const t = OFFLINE_RUNNER_LABELS[locale];
  const allDomains = groups.flatMap((g) => g.domains);
  const domainsById = new Map(allDomains.map((d) => [d.id, d]));

  const [domainId, setDomainId] = useState('cpf');
  const [op, setOp] = useState('isValid');

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const d = params.get('d');
    const o = params.get('op');
    if (d && domainsById.has(d)) {
      const dom = domainsById.get(d);
      if (dom) {
        setDomainId(d);
        const validOp = dom.functions.some((f) => f.op === o) ? (o as string) : (dom.functions[0]?.op ?? 'isValid');
        setOp(validOp);
      }
    }
  }, []);

  const currentDomain = domainsById.get(domainId) ?? allDomains[0];
  if (!currentDomain) return null;
  const currentFn = currentDomain.functions.find((f) => f.op === op) ?? currentDomain.functions[0];
  if (!currentFn) return null;

  function select(nextDomainId: string, nextOp?: string) {
    const dom = domainsById.get(nextDomainId);
    if (!dom) return;
    const opToUse = nextOp && dom.functions.some((f) => f.op === nextOp) ? nextOp : (dom.functions[0]?.op ?? '');
    setDomainId(nextDomainId);
    setOp(opToUse);
    const url = new URL(window.location.href);
    url.searchParams.set('d', nextDomainId);
    url.searchParams.set('op', opToUse);
    window.history.replaceState({}, '', url);
  }

  return (
    <div class="bi-pg not-content">
      <aside class="bi-pg-nav" aria-label={t.selectDomain}>
        {groups.map((cat) => (
          <div class="bi-pg-group">
            <div class="bi-pg-group-label">{cat.label}</div>
            {cat.domains.map((dom) => {
              const active = dom.id === currentDomain.id;
              return (
                <button
                  type="button"
                  class={`bi-pg-domain-btn ${active ? 'is-active' : ''}`}
                  onClick={() => select(dom.id)}
                >
                  {dom.title}
                </button>
              );
            })}
          </div>
        ))}
      </aside>

      <div class="bi-pg-main">
        <div class="bi-pg-head">
          <div>
            <h2>{currentDomain.title}</h2>
            <p>{currentFn.summary}</p>
          </div>
          <a class="bi-badge bi-badge--accent" href={currentFn.href}>
            {currentFn.id} →
          </a>
        </div>

        <div class="bi-pg-ops" role="tablist" aria-label={t.selectOp}>
          {currentDomain.functions.map((f) => (
            <button
              type="button"
              role="tab"
              aria-selected={f.op === currentFn.op ? 'true' : 'false'}
              class={`bi-pg-op-tab ${f.op === currentFn.op ? 'is-active' : ''}`}
              onClick={() => select(currentDomain.id, f.op)}
            >
              {f.op}
            </button>
          ))}
        </div>

        <TryItWidget
          locale={locale}
          domain={currentDomain.id}
          op={currentFn.op}
          kind={currentFn.kind}
          embedded={false}
        />
      </div>
    </div>
  );
}
