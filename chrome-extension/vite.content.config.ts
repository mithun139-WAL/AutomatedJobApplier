import { defineConfig } from "vite";
import { resolve } from "path";

export default defineConfig({
  build: {
    outDir: "dist/content",
    emptyOutDir: true,
    lib: {
      entry: resolve(__dirname, "content/linkedin/content.ts"),
      formats: ["iife"],
      name: "JsosContent",
      fileName: () => "content.js",
    },
    rollupOptions: {
      output: {
        inlineDynamicImports: true,
      },
    },
  },
});
