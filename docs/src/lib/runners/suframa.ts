import { suframa } from '@brasil-interface/core';
import type { AreaRunners } from '../runner';

export const noInput = ['suframa.generate'];

export default {
  'suframa.isValid': (i) => suframa.isValid(i.value),
  'suframa.format': (i) => suframa.format(i.value),
  'suframa.parse': (i) => suframa.parse(i.value),
  'suframa.generate': () => suframa.generate(),
} satisfies AreaRunners;
