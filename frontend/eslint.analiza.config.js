// Strožja pravila ESLint za MegaLinter (samo spremenjene datoteke v PR). Osnova ostane eslint.config.js.
import base from './eslint.config.js'

export default [
  ...base,
  {
    files: ['**/*.{ts,tsx}'],
    rules: {
      'no-unreachable': 'error', // nedosegljiva koda
      'no-empty': ['error', { allowEmptyCatch: false }], // prazni bloki in prazen catch
      'no-useless-catch': 'error', // catch, ki napako samo ponovno vrže
      '@typescript-eslint/no-unused-vars': ['error', { ignoreRestSiblings: true }], // neuporabljene spremenljivke
      complexity: ['error', 20], // preveč kompleksne funkcije
      'max-depth': ['error', 4],
    },
  },
  {
    // Lažni API za E2E je ena preslikava poti v odgovore; kompleksnost tu ni težava vzdržljivosti.
    files: ['**/e2e/fixtures.ts'],
    rules: { complexity: 'off' },
  },
]
