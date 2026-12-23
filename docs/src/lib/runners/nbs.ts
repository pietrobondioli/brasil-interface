import { nbs } from '@brasil-interface/core';
import type { AreaRunners } from '../runner';

export default {
  'nbs.isValid': (i) => nbs.isValid(i.value),
  'nbs.format': (i) => nbs.format(i.value),
  'nbs.parse': (i) => nbs.parse(i.value),
  'nbs.get': (i) => nbs.get(i.value),
} satisfies AreaRunners;
