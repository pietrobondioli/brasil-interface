import { type PresetChip, PIX_STATIC } from '../runner-presets';

export default (c: Record<string, string>): Record<string, PresetChip[]> => ({
  'pixCode.isValid': [
    { label: c.pixStatic ?? 'Static Pix', patch: { value: PIX_STATIC } },
    { label: c.invalidCrc ?? 'Invalid CRC', patch: { value: `${PIX_STATIC.slice(0, -1)}0` } },
  ],
  'pixCode.getInfo': [{ label: c.pixStatic ?? 'Static Pix', patch: { value: PIX_STATIC } }],
  'pixCode.build': [
    {
      label: c.staticKey ?? 'Static key',
      patch: {
        pixKey: '123e4567-e12b-12d1-a456-426655440000',
        merchantName: 'Fulano de Tal',
        merchantCity: 'BRASILIA',
        amount: '',
        txid: '***',
        description: '',
      },
    },
  ],
});
