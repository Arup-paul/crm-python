// ESLint flat config (ADR 007): type-aware TypeScript rules, React hooks rules, and Prettier last so the two
// tools never disagree about formatting.
import js from "@eslint/js";
import prettier from "eslint-config-prettier";
import reactHooks from "eslint-plugin-react-hooks";
import reactRefresh from "eslint-plugin-react-refresh";
import { defineConfig, globalIgnores } from "eslint/config";
import globals from "globals";
import tseslint from "typescript-eslint";

export default defineConfig([
  globalIgnores(["dist"]),
  {
    files: ["**/*.{ts,tsx,js}"],
    extends: [
      js.configs.recommended,
      tseslint.configs.recommendedTypeChecked, // uses the type checker: no-floating-promises, no-unsafe-*, no-explicit-any
      reactHooks.configs.flat.recommended,
      reactRefresh.configs.vite, // components-only exports, so hot reload keeps state
    ],
    languageOptions: {
      ecmaVersion: 2023,
      globals: globals.browser,
      parserOptions: {
        projectService: true, // each .ts/.tsx file is checked with its own tsconfig
        tsconfigRootDir: import.meta.dirname,
      },
    },
  },
  {
    // Plain .js here is only config (this file): no tsconfig includes it, so lint it without type information.
    files: ["**/*.js"],
    extends: [tseslint.configs.disableTypeChecked],
  },
  prettier,
]);
