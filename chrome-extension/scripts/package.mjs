import { execSync } from "child_process";
import { cpSync, existsSync, mkdirSync, readFileSync, writeFileSync } from "fs";
import { resolve, dirname } from "path";
import { fileURLToPath } from "url";

const __dirname = dirname(fileURLToPath(import.meta.url));
const root = resolve(__dirname, "..");
const dist = resolve(root, "dist");
const packageDir = resolve(root, "package-output");

console.log("Building extension package...");

if (!existsSync(resolve(dist, "manifest.json"))) {
  execSync("node scripts/build-all.mjs", { cwd: root, stdio: "inherit" });
}

mkdirSync(packageDir, { recursive: true });

// Copy dist to package
cpSync(dist, packageDir, { recursive: true });

// Create zip
execSync(`cd "${packageDir}" && zip -r ../jobsearch-os-extension.zip .`, { stdio: "inherit" });

console.log("Package created: jobsearch-os-extension.zip");
