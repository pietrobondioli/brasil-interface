import { classTrib } from '@brasil-interface/core';
import type { AreaRunners } from '../runner';

export default {
  'classTrib.isValid': (i) => classTrib.isValid(i.value),
  'classTrib.get': (i) => classTrib.get(i.value),
} satisfies AreaRunners;
