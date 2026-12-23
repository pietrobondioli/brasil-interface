import { text } from '@brasil-interface/core';
import type { AreaRunners } from '../runner';

export default {
  'text.capitalize': (i) => text.capitalize(i.value),
  'text.removeAccents': (i) => text.removeAccents(i.value),
} satisfies AreaRunners;
