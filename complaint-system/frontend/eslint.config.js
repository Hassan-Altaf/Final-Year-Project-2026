// Accessibility-focused lint config (WCAG 2.1 AA support via eslint-plugin-jsx-a11y).
// Run: npm run lint:a11y
import tsParser from '@typescript-eslint/parser'
import jsxA11y from 'eslint-plugin-jsx-a11y'
import reactHooks from 'eslint-plugin-react-hooks'

export default [
  {
    files: ['src/**/*.tsx'],
    // react-hooks is registered so the project's `eslint-disable react-hooks/*`
    // directives resolve; only the jsx-a11y rule set is actively enforced here, so
    // those directives are intentionally "unused" in this a11y-only config.
    plugins: { 'jsx-a11y': jsxA11y, 'react-hooks': reactHooks },
    linterOptions: { reportUnusedDisableDirectives: 'off' },
    languageOptions: {
      parser: tsParser,
      parserOptions: { ecmaFeatures: { jsx: true }, sourceType: 'module' },
    },
    rules: jsxA11y.flatConfigs.recommended.rules,
  },
]
