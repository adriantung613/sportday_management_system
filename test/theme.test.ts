import { describe, expect, it } from 'vitest'
import { nextTheme, resolveInitialTheme } from '../src/shared/theme'

describe('theme helpers', () => {
  it('defaults to dark when nothing is stored or the stored value is invalid', () => {
    expect(resolveInitialTheme(null)).toBe('dark')
    expect(resolveInitialTheme('')).toBe('dark')
    expect(resolveInitialTheme('sepia')).toBe('dark')
  })

  it('keeps valid stored themes', () => {
    expect(resolveInitialTheme('dark')).toBe('dark')
    expect(resolveInitialTheme('light')).toBe('light')
  })

  it('toggles between dark and light', () => {
    expect(nextTheme('dark')).toBe('light')
    expect(nextTheme('light')).toBe('dark')
  })
})
