import { passport } from '@brasil-interface/core';
import type { AreaRunners } from '../runner';

export const noInput = ['passport.generate'];

export default {
  'passport.isValid': (i) => passport.isValid(i.value),
  'passport.format': (i) => passport.format(i.value),
  'passport.parse': (i) => passport.parse(i.value),
  'passport.generate': () => passport.generate(),
} satisfies AreaRunners;
