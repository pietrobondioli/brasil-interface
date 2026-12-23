import { boleto } from '@brasil-interface/core';
import type { AreaRunners } from '../runner';

export const noInput = ['boleto.generate'];

export default {
  'boleto.format': (i) => boleto.format(i.value),
  'boleto.generate': () => boleto.generate(),
} satisfies AreaRunners;
