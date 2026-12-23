import { serviceItem } from '@brasil-interface/core';
import type { AreaRunners } from '../runner';

export default {
  'serviceItem.isValid': (i) => serviceItem.isValid(i.value),
  'serviceItem.get': (i) => serviceItem.get(i.value),
} satisfies AreaRunners;
