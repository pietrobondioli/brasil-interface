import { ncm } from '@brasil-interface/core';
import type { AreaRunners } from '../runner';

export default {
  'ncm.isValid': (i) => ncm.isValid(i.value),
  'ncm.format': (i) => ncm.format(i.value),
  'ncm.parse': (i) => ncm.parse(i.value),
} satisfies AreaRunners;
