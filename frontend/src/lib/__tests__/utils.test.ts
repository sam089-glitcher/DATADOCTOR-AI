import { describe, expect, it } from 'vitest';
import { cn, formatBytes, formatNumber } from '../utils';

describe('frontend utility helpers', () => {
  it('formats byte sizes accurately', () => {
    expect(formatBytes(0)).toBe('0 B');
    expect(formatBytes(512)).toBe('512 B');
    expect(formatBytes(1024)).toBe('1.00 KB');
    expect(formatBytes(2.5 * 1024 * 1024)).toBe('2.50 MB');
  });

  it('formats numbers safely with fallback', () => {
    expect(formatNumber(0.84567, 3)).toBe('0.846');
    expect(formatNumber(null)).toBe('—');
    expect(formatNumber(undefined)).toBe('—');
  });

  it('merges Tailwind classnames cleanly', () => {
    expect(cn('px-2 py-1', 'px-4')).toBe('py-1 px-4');
  });
});
