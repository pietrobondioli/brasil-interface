import { cstIbsCbs } from '@brasil-interface/core';
import type { AreaRunners } from '../runner';

export default {
  'cstIbsCbs.isValid': (i) => cstIbsCbs.isValid(i.value),
  'cstIbsCbs.get': (i) => cstIbsCbs.get(i.value),
} satisfies AreaRunners;
