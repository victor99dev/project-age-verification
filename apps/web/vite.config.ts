import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { defineConfig, type Plugin } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

const raizWeb = path.dirname(fileURLToPath(import.meta.url));

function copyMediaPipeWasm(): Plugin {
  const copiar = () => {
    const origem = path.resolve(raizWeb, "node_modules/@mediapipe/tasks-vision/wasm");
    const destino = path.resolve(raizWeb, "public/wasm");
    if (!fs.existsSync(origem)) return;
    fs.mkdirSync(destino, { recursive: true });
    for (const arquivo of fs.readdirSync(origem)) {
      const src = path.join(origem, arquivo);
      const dst = path.join(destino, arquivo);
      if (fs.statSync(src).isFile()) {
        const precisaCopiar =
          !fs.existsSync(dst) || fs.statSync(src).size !== fs.statSync(dst).size;
        if (precisaCopiar) {
          fs.copyFileSync(src, dst);
        }
      }
    }
  };

  return {
    name: "copy-mediapipe-wasm",
    buildStart() {
      copiar();
    },
    configureServer() {
      copiar();
    },
  };
}

export default defineConfig({
  plugins: [react(), tailwindcss(), copyMediaPipeWasm()],
  server: {
    port: 3000,
    strictPort: true,
  },
  preview: {
    port: 3000,
    strictPort: true,
    host: "0.0.0.0",
  },
  build: {
    outDir: "dist",
    sourcemap: true,
  },
});
