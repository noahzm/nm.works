import { existsSync } from "node:fs"
import path from "node:path"

export const siteName = "Noah Michaels"

export const siteHeadline =
  "Print Production & Graphic Design | VDP, Prepress, Signage & Web"

export const defaultTitle = `${siteName} · Print Production & Graphic Design`

export const defaultDescription =
  "Print production and graphic designer with 7+ years in prepress, variable-data workflows, signage, packaging dielines, brand identity, and HTML/CSS."

export const availabilityCopy =
  "I’m based in Raleigh, NC, and looking for print production, packaging, or graphic design roles, ideally in person (happy to relocate) or remote."

export const contactEmail = "hi@nm.works"
export const contactHref = `mailto:${contactEmail}?subject=Hi%20from%20nm.works`
export const linkedInUrl = "https://www.linkedin.com/in/noahzm/"
export const gitHubUrl = "https://github.com/noahzm"

// Print & packaging PDF portfolio (also linked from /portfolio).
export const portfolioPath = "/portfolio.pdf"

export const hasPortfolio = existsSync(
  path.join(process.cwd(), "public", portfolioPath)
)
