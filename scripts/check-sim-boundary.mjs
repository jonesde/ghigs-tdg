// Verifies that src/sim imports no values from UI, render, sound, or persistence modules, and
// that every dynamic import names its module, since the check cannot follow any other.
// `import type` and `export type` are permitted: they are erased at build, so they cannot pull a
// store, a renderer, or a theme JSON chunk into the worker bundle. `import { type Name }` is not:
// verbatimModuleSyntax keeps it as a side-effect import.
import { readdirSync, readFileSync } from "node:fs";
import { dirname, relative, resolve } from "node:path";
import typescript from "typescript";

const projectRoot = resolve(import.meta.dirname, "..");
const sourceRoot = resolve(projectRoot, "src");
const forbiddenFolders = ["stores", "components", "composables", "router", "sound", "render", "sim-adapters"];

function valueImportSpecifier(node) {
  if (typescript.isImportDeclaration(node) && !node.importClause?.isTypeOnly) return node.moduleSpecifier;
  if (typescript.isExportDeclaration(node) && !node.isTypeOnly) return node.moduleSpecifier;
  if (typescript.isCallExpression(node) && node.expression.kind === typescript.SyntaxKind.ImportKeyword) {
    return node.arguments[0];
  }
  return undefined;
}

function isForbidden(specifier, importingFile) {
  if (!specifier.startsWith("@/") && !specifier.startsWith(".")) return false;
  const target = specifier.startsWith("@/")
    ? resolve(sourceRoot, specifier.slice(2))
    : resolve(dirname(importingFile), specifier);
  return forbiddenFolders.includes(relative(sourceRoot, target).split("/")[0]);
}

const violations = [];
const simFiles = readdirSync(resolve(sourceRoot, "sim"), { recursive: true }).filter((file) => file.endsWith(".ts"));
for (const file of simFiles.sort()) {
  const absolutePath = resolve(sourceRoot, "sim", file);
  const source = typescript.createSourceFile(file, readFileSync(absolutePath, "utf8"), typescript.ScriptTarget.Latest);
  const visit = (node) => {
    const specifier = valueImportSpecifier(node);
    const isNamed = specifier && typescript.isStringLiteralLike(specifier);
    if (specifier && (!isNamed || isForbidden(specifier.text, absolutePath))) {
      const { line } = source.getLineAndCharacterOfPosition(node.getStart(source));
      violations.push(`src/sim/${file}:${line + 1}: ${specifier.getText(source)}`);
    }
    typescript.forEachChild(node, visit);
  };
  visit(source);
}

if (violations.length > 0) {
  console.error("ERROR: src/sim/ must not import values from these folders, or modules it does not name:");
  console.error(`${forbiddenFolders.join(", ")}`);
  console.error("(`import type` is permitted)");
  console.error(violations.join("\n"));
  process.exit(1);
}
