import { useEffect, useState } from 'preact/hooks';
import type { Locale } from '../lib/catalog';
import { executeOffline, NO_INPUT, type RunInput, type RunResult } from '../lib/runner';
import { getInitialInput, getPresets } from '../lib/runner-presets';
import { localizedTryError, OFFLINE_RUNNER_LABELS } from '../lib/ui-strings';

interface Props {
  locale: Locale;
  domain: string;
  op: string;
  kind: string;
  embedded?: boolean;
}

export default function TryItWidget({ locale, domain, op, kind, embedded = true }: Props) {
  const t = OFFLINE_RUNNER_LABELS[locale];
  const presets = getPresets(domain, op, locale);
  const [input, setInput] = useState<RunInput>(() => getInitialInput(domain, op, locale));
  const [result, setResult] = useState<RunResult | null>(null);
  const [loading, setLoading] = useState(false);

  const isGenerate = kind === 'generate';
  const isPixBuild = domain === 'pixCode' && op === 'build';
  const isGetHolidays = domain === 'date' && op === 'getHolidays';
  const takesNoInput =
    (domain === 'bank' && op === 'list') ||
    (domain === 'state' && (op === 'list' || op === 'getRegions')) ||
    NO_INPUT.has(`${domain}.${op}`);
  const needsUfRequired =
    domain === 'ie' || (domain === 'municipality' && op === 'getCodeByName') || (domain === 'rg' && !isGenerate);
  const acceptsUfOptional = domain === 'date' || (domain === 'rg' && isGenerate);
  const acceptsAsOf = domain === 'boleto' && op === 'getInfo';
  const acceptsObfuscate = domain === 'cpf' && op === 'format';
  const acceptsFormatted =
    isGenerate && (domain === 'cpf' || domain === 'cnpj' || domain === 'pis' || domain === 'cep' || domain === 'licensePlate' || domain === 'rg');
  const acceptsMode = (domain === 'voterId' || domain === 'ie') && op === 'isValid';
  const acceptsFourteen = domain === 'currency' && op === 'convertToWords';
  const isAddOrSub = domain === 'date' && (op === 'addBusinessDays' || op === 'subBusinessDays');
  const isDifference = domain === 'date' && op === 'differenceInBusinessDays';

  async function run(next: RunInput) {
    setLoading(domain === 'municipality');
    const out = await executeOffline(domain, op, next);
    setResult(out);
    setLoading(false);
  }

  useEffect(() => {
    const initial = getInitialInput(domain, op, locale);
    setInput(initial);
    setResult(null);
    if (!isGenerate) {
      void run(initial);
    }
  }, [domain, op, locale]);

  function update(patch: Partial<RunInput>, autoRun = true) {
    const next = { ...input, ...patch };
    setInput(next);
    if (autoRun && !isGenerate) {
      void run(next);
    }
  }

  return (
    <div class={`bi-try not-content ${embedded ? '' : 'bi-try--standalone'}`}>
      {embedded && (
        <div class="bi-try-head">
          <strong>{t.tryTitle}</strong>
          <span class="bi-try-note">{t.tryNote}</span>
        </div>
      )}

      {isGenerate && (
        <p class="bi-try-warn">{t.testOnlyHint}</p>
      )}

      {!isGenerate && presets.length > 0 && (
        <div class="bi-try-presets">
          <span class="bi-try-label">{t.samplesLabel}:</span>
          {presets.map((chip) => (
            <button
              type="button"
              class="bi-try-chip"
              onClick={() => update(chip.patch)}
            >
              {chip.label}
            </button>
          ))}
        </div>
      )}

      <form
        class="bi-try-form"
        onSubmit={(e) => {
          e.preventDefault();
          void run(input);
        }}
      >
        {!isGenerate && !isPixBuild && !isGetHolidays && !takesNoInput && (
          <label class="bi-try-field">
            <span>{domain === 'date' ? t.dateLabel : domain === 'municipality' && op === 'getCodeByName' ? t.nameLabel : t.valueLabel}</span>
            <input
              type="text"
              class="bi-try-input mono"
              value={input.value}
              onInput={(e) => update({ value: (e.currentTarget as HTMLInputElement).value })}
            />
          </label>
        )}

        {isGetHolidays && (
          <label class="bi-try-field">
            <span>{t.yearLabel}</span>
            <input
              type="number"
              class="bi-try-input mono"
              value={input.year}
              onInput={(e) => update({ year: (e.currentTarget as HTMLInputElement).value })}
            />
          </label>
        )}

        {isAddOrSub && (
          <label class="bi-try-field bi-try-field--short">
            <span>{t.nLabel}</span>
            <input
              type="number"
              min="0"
              class="bi-try-input mono"
              value={input.n}
              onInput={(e) => update({ n: (e.currentTarget as HTMLInputElement).value })}
            />
          </label>
        )}

        {isDifference && (
          <label class="bi-try-field">
            <span>{t.endDateLabel}</span>
            <input
              type="text"
              class="bi-try-input mono"
              value={input.endDate}
              onInput={(e) => update({ endDate: (e.currentTarget as HTMLInputElement).value })}
            />
          </label>
        )}

        {(needsUfRequired || acceptsUfOptional) && (
          <label class="bi-try-field bi-try-field--short">
            <span>{needsUfRequired ? t.ufRequiredLabel : t.ufLabel}</span>
            <input
              type="text"
              maxLength={2}
              placeholder="SP"
              class="bi-try-input mono"
              value={input.uf}
              onInput={(e) => update({ uf: (e.currentTarget as HTMLInputElement).value })}
            />
          </label>
        )}

        {acceptsAsOf && (
          <label class="bi-try-field bi-try-field--short">
            <span>{t.asOfLabel}</span>
            <input
              type="text"
              placeholder="2025-02-22"
              class="bi-try-input mono"
              value={input.asOf}
              onInput={(e) => update({ asOf: (e.currentTarget as HTMLInputElement).value })}
            />
          </label>
        )}

        {isPixBuild && (
          <div class="bi-try-grid">
            <label class="bi-try-field">
              <span>{t.pixKeyLabel}</span>
              <input
                type="text"
                class="bi-try-input mono"
                value={input.pixKey}
                onInput={(e) => update({ pixKey: (e.currentTarget as HTMLInputElement).value })}
              />
            </label>
            <label class="bi-try-field">
              <span>{t.merchantNameLabel}</span>
              <input
                type="text"
                class="bi-try-input"
                value={input.merchantName}
                onInput={(e) => update({ merchantName: (e.currentTarget as HTMLInputElement).value })}
              />
            </label>
            <label class="bi-try-field">
              <span>{t.merchantCityLabel}</span>
              <input
                type="text"
                class="bi-try-input"
                value={input.merchantCity}
                onInput={(e) => update({ merchantCity: (e.currentTarget as HTMLInputElement).value })}
              />
            </label>
            <label class="bi-try-field">
              <span>{t.amountLabel}</span>
              <input
                type="text"
                placeholder="12.50"
                class="bi-try-input mono"
                value={input.amount}
                onInput={(e) => update({ amount: (e.currentTarget as HTMLInputElement).value })}
              />
            </label>
            <label class="bi-try-field">
              <span>{t.txidLabel}</span>
              <input
                type="text"
                class="bi-try-input mono"
                value={input.txid}
                onInput={(e) => update({ txid: (e.currentTarget as HTMLInputElement).value })}
              />
            </label>
            <label class="bi-try-field">
              <span>{t.descriptionLabel}</span>
              <input
                type="text"
                class="bi-try-input"
                value={input.description}
                onInput={(e) => update({ description: (e.currentTarget as HTMLInputElement).value })}
              />
            </label>
          </div>
        )}

        <div class="bi-try-controls">
          {acceptsObfuscate && (
            <label class="bi-try-check">
              <input
                type="checkbox"
                checked={input.obfuscate}
                onChange={(e) => update({ obfuscate: (e.currentTarget as HTMLInputElement).checked })}
              />
              <span>{t.obfuscateLabel}</span>
            </label>
          )}

          {acceptsFormatted && (
            <label class="bi-try-check">
              <input
                type="checkbox"
                checked={input.formatted}
                onChange={(e) => update({ formatted: (e.currentTarget as HTMLInputElement).checked }, false)}
              />
              <span>{t.formattedLabel}</span>
            </label>
          )}

          {acceptsMode && (
            <label class="bi-try-select-wrap">
              <span>{t.modeLabel}</span>
              <select
                class="bi-try-select"
                value={input.mode}
                onChange={(e) =>
                  update({ mode: (e.currentTarget as HTMLSelectElement).value as 'permissive' | 'strict' })
                }
              >
                <option value="permissive">permissive</option>
                <option value="strict">strict</option>
              </select>
            </label>
          )}

          {acceptsFourteen && (
            <label class="bi-try-select-wrap">
              <span>{t.fourteenLabel}</span>
              <select
                class="bi-try-select"
                value={input.fourteen}
                onChange={(e) =>
                  update({ fourteen: (e.currentTarget as HTMLSelectElement).value as 'quatorze' | 'catorze' })
                }
              >
                <option value="quatorze">quatorze</option>
                <option value="catorze">catorze</option>
              </select>
            </label>
          )}

          <button type="submit" class="bi-try-btn">
            {isGenerate ? t.generateBtn : t.runBtn}
          </button>
        </div>
      </form>

      {loading && <p class="bi-try-note">{t.loadingMunicipality}</p>}

      {result && !loading && (() => {
        const errInfo = result.ok ? null : localizedTryError(locale, result.kind);
        return (
          <div class={`bi-try-out ${result.ok ? 'is-ok' : 'is-err'}`}>
            <div class="bi-try-out-head">
              <span>{result.ok ? t.resultLabel : t.errorLabel}</span>
              {result.ok && typeof result.value === 'boolean' && (
                <span class={`bi-badge ${result.value ? 'bi-badge--accent' : 'bi-badge--error'}`}>
                  {result.value ? t.validText : t.invalidText}
                </span>
              )}
              {errInfo && (
                <span class="bi-badge bi-badge--error">{errInfo.badge}</span>
              )}
            </div>
            <pre class="bi-try-pre">
              <code>
                {result.ok
                  ? typeof result.value === 'string'
                    ? result.value
                    : JSON.stringify(result.value, null, 2)
                  : errInfo?.message}
              </code>
            </pre>
          </div>
        );
      })()}
    </div>
  );
}
