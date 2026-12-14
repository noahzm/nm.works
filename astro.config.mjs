// @ts-check

import tailwindcss from "@tailwindcss/vite"
import { defineConfig } from "astro/config"
import sitemap from "@astrojs/sitemap"

// https://astro.build/config
export default defineConfig({
  site: "https://nm.works",
  trailingSlash: "never",
  build: {
    format: "file",
  },
  prefetch: true,
  vite: {
    plugins: [tailwindcss()],
  },
  integrations: [sitemap()],
})
