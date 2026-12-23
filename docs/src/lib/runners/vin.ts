import { vin } from '@brasil-interface/core';
import type { AreaRunners } from '../runner';

export default {
  'vin.isValid': (i) => vin.isValid(i.value, { mode: i.mode }),
} satisfies AreaRunners;
