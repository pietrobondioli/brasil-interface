import { number } from '@brasil-interface/core';
import type { AreaRunners } from '../runner';

export default {
  'number.convertToWords': (i) => number.convertToWords(i.value, { fourteen: i.fourteen }),
} satisfies AreaRunners;
