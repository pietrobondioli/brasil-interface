import { creditCard } from '@brasil-interface/core';
import type { AreaRunners } from '../runner';

export default {
  'creditCard.isValid': (i) => creditCard.isValid(i.value),
} satisfies AreaRunners;
