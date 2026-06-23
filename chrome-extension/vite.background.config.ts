import { defineConfig } from "vite";
import { resolve } from "path";

export default defineConfig({
  build: {
    outDir: "dist/background",
    emptyOutDir: true,
    lib: {
      entry: resolve(__dirname, "background/service-worker.ts"),
      formats: ["iife"],
      name: "JsosBackground",
      fileName: () => "service-worker.js",
    },
    rollupOptions: {
      output: {
        inlineDynamicImports: true,
      },
    },
  },
});
