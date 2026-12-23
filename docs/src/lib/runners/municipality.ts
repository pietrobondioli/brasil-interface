import type { AreaRunners } from '../runner';

// The municipality table is large, so each call loads it on demand.
export const noInput = ['municipality.list'];

export default {
  'municipality.getByCode': async (i) =>
    (await import('@brasil-interface/core/municipality')).getByCode(i.value),
  'municipality.getCodeByName': async (i) =>
    (await import('@brasil-interface/core/municipality')).getCodeByName(i.value, i.uf.trim().toUpperCase()),
  'municipality.list': async () => (await import('@brasil-interface/core/municipality')).list(),
  'municipality.listByAreaCode': async (i) =>
    (await import('@brasil-interface/core/municipality')).listByAreaCode(i.value),
} satisfies AreaRunners;
