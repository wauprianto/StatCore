import { defineConfig } from "vite";
import { fileURLToPath } from "node:url";
const page = (path: string) => fileURLToPath(new URL(path, import.meta.url));
export default defineConfig({
  build: {
    rolldownOptions: {
      input: {
        studio: page("./index.html"),
        documentation: page("./docs/v1/index.html"),
      },
    },
  },
});
