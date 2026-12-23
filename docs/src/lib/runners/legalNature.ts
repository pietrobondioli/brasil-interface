import { legalNature } from '@brasil-interface/core';
import type { AreaRunners } from '../runner';

export const noInput = ['legalNature.generate', 'legalNature.list'];

export default {
  'legalNature.isValid': (i) => legalNature.isValid(i.value),
  'legalNature.format': (i) => legalNature.format(i.value),
  'legalNature.parse': (i) => legalNature.parse(i.value),
  'legalNature.generate': () => legalNature.generate(),
  'legalNature.get': (i) => legalNature.get(i.value),
  'legalNature.getDescription': (i) => legalNature.getDescription(i.value),
  'legalNature.list': () => legalNature.list(),
  'legalNature.listByCategory': (i) => legalNature.listByCategory(i.value),
} satisfies AreaRunners;
