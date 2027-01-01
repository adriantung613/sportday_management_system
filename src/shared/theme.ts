export type Theme = 'dark' | 'light'

export const THEME_STORAGE_KEY = 'sportday.theme'

export function resolveInitialTheme(storedValue: string | null): Theme {
  return storedValue === 'light' || storedValue === 'dark' ? storedValue : 'dark'
}

export function nextTheme(theme: Theme): Theme {
  return theme === 'dark' ? 'light' : 'dark'
}
