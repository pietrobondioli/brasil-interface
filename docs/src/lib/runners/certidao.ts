import { certidao } from '@brasil-interface/core';
import type { AreaRunners } from '../runner';

export default {
  'certidao.format': (i) => certidao.format(i.value),
  'certidao.parse': (i) => certidao.parse(i.value),
  'certidao.getInfo': (i) => certidao.getInfo(i.value),
} satisfies AreaRunners;
