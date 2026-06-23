import { execSync } from "child_process";
import { cpSync, mkdirSync, existsSync } from "fs";
import { resolve, dirname } from "path";
import { fileURLToPath } from "url";

const __dirname = dirname(fileURLToPath(import.meta.url));
const root = resolve(__dirname, "..");
const dist = resolve(root, "dist");

console.log("Building Chrome Extension...");

const builds = [
  { name: "background", config: "vite.background.config.ts", out: "background" },
  { name: "content", config: "vite.content.config.ts", out: "content" },
  { name: "popup", config: "vite.popup.config.ts", out: "popup" },
  { name: "options", config: "vite.options.config.ts", out: "options" },
];

for (const build of builds) {
  console.log(`Building ${build.name}...`);
  execSync(`npx vite build --config ${build.config}`, { cwd: root, stdio: "inherit" });
}

console.log("Assembling dist...");

mkdirSync(dist, { recursive: true });

// Copy manifest
cpSync(resolve(root, "manifest.json"), resolve(dist, "manifest.json"));

// Copy assets
if (existsSync(resolve(root, "assets"))) {
  cpSync(resolve(root, "assets"), resolve(dist, "assets"), { recursive: true });
}

// Copy built outputs
const buildDirs = [
  { src: "dist/background/service-worker.js", dest: "background/service-worker.js" },
  { src: "dist/background/service-worker.js.map", dest: "background/service-worker.js.map" },
  { src: "dist/content/content.js", dest: "content/linkedin/content.js" },
  { src: "dist/content/content.js.map", dest: "content/linkedin/content.js.map" },
  { src: "dist/popup/index.html", dest: "popup/index.html" },
  { src: "dist/popup/assets", dest: "popup/assets" },
  { src: "dist/options/index.html", dest: "options/index.html" },
  { src: "dist/options/assets", dest: "options/assets" },
];

for (const { src, dest } of buildDirs) {
  const srcPath = resolve(root, src);
  const destPath = resolve(dist, dest);
  if (existsSync(srcPath)) {
    mkdirSync(dirname(destPath), { recursive: true });
    cpSync(srcPath, destPath, { recursive: true });
  }
}

// Copy content styles
if (!existsSync(resolve(dist, "content/linkedin/styles.css"))) {
  mkdirSync(resolve(dist, "content/linkedin"), { recursive: true });
  cpSync(resolve(root, "content/linkedin/styles.css"), resolve(dist, "content/linkedin/styles.css"));
}

console.log("Build complete! Extension ready in dist/");
