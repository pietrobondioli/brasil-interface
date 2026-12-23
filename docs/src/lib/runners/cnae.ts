import { cnae } from '@brasil-interface/core';
import type { AreaRunners } from '../runner';

export default {
  'cnae.isValid': (i) => cnae.isValid(i.value),
  'cnae.format': (i) => cnae.format(i.value),
  'cnae.parse': (i) => cnae.parse(i.value),
  'cnae.get': (i) => cnae.get(i.value),
} satisfies AreaRunners;
