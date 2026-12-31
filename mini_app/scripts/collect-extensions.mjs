// Copies the Mini App part of every module folder into src/extensions/ and
// the text catalogs into src/locales/.
//
// A module folder `extensions/<name>/` at the top of the repository keeps a
// part for each service it extends; the Mini App's part is
// `extensions/<name>/mini_app/` with an `index.ts` (or `index.tsx`). Vite
// builds only what lies under src/, so before `dev`, `build` and `test` the parts are
// copied to `src/extensions/<name>/` (git ignores those copies). The
// folder of module folders is `../extensions` (the same relative path in the
// repository and in the Docker build) or OWNIFY_EXTENSIONS_DIR.
//
// The catalogs `common.ftl` and `mini_app.ftl` of every language go to
// `src/locales/core/<locale>/` (from `../locales` or OWNIFY_LOCALES_DIR) and
// `src/locales/<module>/<locale>/` (from the module's `locales/`).
import { cpSync, existsSync, mkdirSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const app = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const target = join(app, 'src', 'extensions');
const source = resolve(app, process.env.OWNIFY_EXTENSIONS_DIR ?? '../extensions');

// drop the copies of the last run; index.ts and types.ts belong to the core
for (const entry of readdirSync(target)) {
  const path = join(target, entry);
  if (statSync(path).isDirectory()) {
    rmSync(path, { recursive: true, force: true });
  }
}

const copied = [];
if (existsSync(source)) {
  for (const name of readdirSync(source).sort()) {
    const part = join(source, name, 'mini_app');
    const entry = ['index.ts', 'index.tsx'].some((file) => existsSync(join(part, file)));
    if (entry) {
      cpSync(part, join(target, name), { recursive: true });
      copied.push(name);
    }
  }
}
// Tailwind skips what git ignores unless a folder is named
writeFileSync(
  join(target, 'modules.css'),
  copied.map((name) => `@source './${name}';\n`).join(''),
);
console.log(`extensions: ${copied.length ? copied.join(', ') : 'none'}`);

// ── texts ──
const CATALOG_FILES = ['common.ftl', 'mini_app.ftl'];
const texts = join(app, 'src', 'locales');
const coreTexts = resolve(app, process.env.OWNIFY_LOCALES_DIR ?? '../locales');

/** Copies `<folder>/<locale>/` catalogs to `src/locales/<owner>/<locale>/`. */
function collectTexts(folder, owner) {
  for (const locale of readdirSync(folder)) {
    for (const file of CATALOG_FILES) {
      const path = join(folder, locale, file);
      if (existsSync(path)) {
        mkdirSync(join(texts, owner, locale), { recursive: true });
        cpSync(path, join(texts, owner, locale, file));
      }
    }
  }
}

rmSync(texts, { recursive: true, force: true });
mkdirSync(texts);
cpSync(join(coreTexts, 'languages.json'), join(texts, 'languages.json'));
collectTexts(coreTexts, 'core');
for (const name of copied) {
  const folder = join(source, name, 'locales');
  if (existsSync(folder)) {
    collectTexts(folder, name);
  }
}
console.log(`texts: ${readdirSync(join(texts, 'core')).join(', ')}`);
