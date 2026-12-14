import { defineConfig } from "vite";
import { compression } from "vite-plugin-compression2";

export default defineConfig({
  build: {
    outDir: "../custom_components/hermes_agent/static/dashboard",
    emptyOutDir: true,
    target: "es2021",
    lib: { entry: "dashboard/src/index.ts", formats: ["es"], fileName: () => "hermes-agent.js" },
    rollupOptions: { output: { chunkFileNames: "chunks/[name]-[hash].js" } }
  },
  plugins: [compression({ algorithms: ["gzip", "brotliCompress"], exclude: [/\.(br|gz)$/] })]
});
