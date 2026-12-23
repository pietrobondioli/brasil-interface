import { cbo } from '@brasil-interface/core';
import type { AreaRunners } from '../runner';

export default {
  'cbo.isValid': (i) => cbo.isValid(i.value),
  'cbo.format': (i) => cbo.format(i.value),
  'cbo.parse': (i) => cbo.parse(i.value),
  'cbo.get': (i) => cbo.get(i.value),
} satisfies AreaRunners;
