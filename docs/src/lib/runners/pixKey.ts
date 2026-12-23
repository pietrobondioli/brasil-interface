import { pixKey } from '@brasil-interface/core';
import type { AreaRunners } from '../runner';

export default {
  'pixKey.isValid': (i) => pixKey.isValid(i.value),
  'pixKey.getInfo': (i) => pixKey.getInfo(i.value),
} satisfies AreaRunners;
