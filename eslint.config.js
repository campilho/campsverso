import js from "@eslint/js";
import { defineConfig } from "eslint/config";
import globals from "globals";
import tseslint from "typescript-eslint";

export default defineConfig(
  {
    ignores: [
      "**/node_modules/**",
      "**/dist/**",
      "**/.venv/**",
      ".claude/**", // local de cada máquina: os worktrees das tarefas do Claude Code
      "data/**", // os dados dos mundos, fora do git: os clones da oficina do dev têm o repositório inteiro (ADR-0080)
      "packages/contracts-ts/src/**", // GERADO a partir de contracts/
      // As referências do Claude Design (protótipos, arte desenhada em código e as ferramentas que tiram
      // as amostras, em CommonJS para o navegador): referência, e não código do projeto. Eram duas
      // pastas; em 6/dez, os mapas e o Oráculo trouxeram ferramentas novas, e a regra vale para todas.
      "docs/design/**",
    ],
  },
  js.configs.recommended,
  tseslint.configs.strictTypeChecked,
  {
    languageOptions: {
      globals: { ...globals.node },
      parserOptions: { projectService: true, tsconfigRootDir: import.meta.dirname },
    },
  },
  { files: ["apps/ui/src/**/*.ts"], languageOptions: { globals: { ...globals.browser } } },
  { files: ["**/*.js", "**/*.cjs"], extends: [tseslint.configs.disableTypeChecked] },
  { files: ["**/*.cjs"], languageOptions: { sourceType: "commonjs" } },
);
