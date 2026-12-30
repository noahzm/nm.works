import type { ImageMetadata } from "astro"
import grouchImg from "@/assets/projects/grouch/grouchorange.png"
import creativePrintingImg from "@/assets/projects/creative-printing/order-grid-current.png"
import ncgaLetterheadImg from "@/assets/projects/ncga-stationery/letterhead-house.png"
import ncgaStickersImg from "@/assets/projects/ncga-signage-and-volume-print/ncga-stickers-cutcontour.png"
import promoBoxFoldedImg from "@/assets/projects/earlier-packaging-and-flexo/promo-box-folded.jpg"
import printSplitImg from "@/assets/projects/print-split-calculator/calculator-full.png"
import wheelyHeroImg from "@/assets/projects/wheely-weather/home-verdict.png"

export type ProjectCategory = "case-study" | "side-project" | "archive"
export type ProjectDiscipline =
  | "packaging-dielines"
  | "prepress-flexo"
  | "print-production"
  | "typography-layout"
  | "html-css"
  | "web-design"
  | "brand-systems"
  | "wordpress"
  | "brand-identity"
  | "merchandising-screen-print"
  | "mobile"
  | "front-end"
  | "production-workflow"
  | "html-css-js"

export interface ProjectHeaderLink {
  label: string
  href: string
  external?: boolean
}

export interface ProjectHeaderDetail {
  label: string
  value: string
}

export interface Project {
  slug: string
  title: string
  category: ProjectCategory
  disciplines: ProjectDiscipline[]
  role: string
  year: string
  teaser: string
  description: string
  image?: ImageMetadata
  imageAlt?: string
  imageObjectPosition?: string
  liveUrl?: string
  liveUrlLabel?: string
  appStoreUrl?: string
  githubUrl?: string
  headerLinks?: ProjectHeaderLink[]
  headerDetails?: ProjectHeaderDetail[]
  whatICanShow?: string
}

export const projects: Project[] = [
  {
    slug: "ncga-variable-data-stationery",
    title: "NCGA Variable-Data Stationery",
    category: "case-study",
    disciplines: ["print-production", "typography-layout", "html-css"],
    role: "Solo designer & developer",
    year: "2026",
    teaser:
      "Variable-data stationery for all 170 NC legislators: base letterhead merged with each recipient’s address and letter body in one press pass instead of two.",
    description:
      "A variable-data workflow for the NCGA print shop: one legislator record drives locked letterhead and envelope templates, and a merge step lays each recipient’s address and letter body onto that stationery in a single pass.",
    image: ncgaLetterheadImg,
    imageAlt:
      "NCGA letterhead editor with a form sidebar and print-accurate preview of legislator stationery.",
    imageObjectPosition: "left center",
    headerDetails: [
      {
        label: "Built with",
        value:
          "HTML/CSS/JS, PDF generation, browser merge tool, and AI-assisted Python scripting",
      },
    ],
    whatICanShow:
      "An internal print-shop tool, not publicly hosted. Screenshots use fictional legislator data; I can demo it on request.",
  },
  {
    slug: "ncga-signage-and-volume-print",
    title: "NCGA Signage, Stickers & Volume Mailings",
    category: "case-study",
    disciplines: ["print-production", "production-workflow"],
    role: "Print production & graphic designer",
    year: "2024–2026",
    teaser:
      "In-house production at the NC General Assembly print shop: 2-up cut-and-stack VDP imposition for 11k–25k mailings, vendor-spec displays, CutContour stickers, and the NCGA America 250 logo.",
    description:
      "Current in-house print production for the North Carolina General Assembly: a Python cut-and-stack VDP imposition script for high-volume duplex mailings, vendor-spec career fair displays, 12-up CutContour visitor stickers, and the official NCGA America 250 Committee logo.",
    image: ncgaStickersImg,
    imageAlt:
      "Twelve 2-inch round NC General Assembly visitor stickers imposed on a letter sheet with magenta CutContour spot-plate rings.",
    imageObjectPosition: "center 22%",
    headerDetails: [
      {
        label: "Tools",
        value:
          "Adobe Creative Cloud, CutContour spot plates, AI-assisted Python scripting",
      },
    ],
  },
  {
    slug: "print-split-calculator",
    title: "Print Split Calculator",
    category: "case-study",
    disciplines: ["production-workflow", "html-css-js"],
    role: "Solo designer & developer",
    year: "2026",
    teaser:
      "A portable web tool that turns originals, copies, and press speeds into a recommended split across the shop’s printers.",
    description:
      "An internal tool for the NCGA print shop that converts production data, like press speeds, setup time, and job specs, into a recommended machine split: which printers to use, in what order, and how many copies to send each.",
    image: printSplitImg,
    imageAlt:
      "Print Split calculator for a 25-original, 55-copy job recommending 3 printers, KM 1, KM 2, and KM 4, with a finish time of 4 minutes 22 seconds.",
    imageObjectPosition: "center top",
    headerDetails: [
      {
        label: "Built with",
        value:
          "One self-contained HTML file: HTML, CSS, and vanilla JavaScript",
      },
    ],
    whatICanShow:
      "An internal print-shop tool, not publicly hosted. The screenshot shows the calculator’s built-in example job; I can demo it on request.",
  },
  {
    slug: "creative-printing-order-flow",
    title: "Creative Printing & Client Web Systems",
    category: "case-study",
    disciplines: ["web-design", "brand-systems", "wordpress"],
    role: "Web designer & front-end developer",
    year: "2019–2026",
    teaser:
      "Creative Printing’s order-entry portal, 20+ responsive WordPress and Drupal client sites, and print-to-web brand systems.",
    description:
      "Order-entry homepage and ongoing web systems for Creative Printing in Boone, NC, alongside 20+ responsive WordPress and Drupal client sites and print-to-web brand work.",
    image: creativePrintingImg,
    imageAlt:
      "Creative Printing order-entry grid with eight service categories for online requests.",
    liveUrl: "https://creative-printing.com",
    liveUrlLabel: "View live site",
    headerDetails: [
      { label: "Built with", value: "WordPress, Elementor, and Drupal" },
    ],
  },
  {
    slug: "wheely-weather",
    title: "Wheely Weather",
    category: "side-project",
    disciplines: ["mobile", "front-end"],
    role: "Solo designer & developer",
    year: "2026",
    teaser:
      "A cyclist-first weather app, live on the App Store: live weather and air-quality data turned into a 0–5 star ride verdict, ride windows, and hour-by-hour kit plans.",
    description:
      "A cyclist-first weather app that turns live weather and air-quality data into a 0–5 star ride verdict, configurable ride windows, hourly and 8-day ratings, and hour-by-hour kit plans. Built with Expo for iOS, web, and Android, and live on the App Store.",
    image: wheelyHeroImg,
    imageAlt:
      "Wheely Weather on iPhone showing a 5-star ‘LET’S RIDE’ frosted-glass verdict for Portland at 64°F over a painted sky and open road, with the Hour by Hour chart and Today’s Kit below.",
    appStoreUrl: "https://apps.apple.com/app/id6788117343",
    liveUrl: "https://wheelyweather.app",
    liveUrlLabel: "View live web app",
    githubUrl: "https://github.com/noahzm/wheely-weather",
    headerLinks: [
      { label: "How it works", href: "#how-it-works", external: false },
    ],
    headerDetails: [
      {
        label: "Built with",
        value:
          "Expo SDK 58, React Native, SwiftUI widget, and Cloudflare Workers",
      },
    ],
  },
  {
    slug: "grouch",
    title: "Grouch",
    category: "side-project",
    disciplines: ["brand-identity", "merchandising-screen-print"],
    role: "Design & screen printing",
    year: "2022",
    teaser:
      "An independent apparel and print goods line: custom wordmark, spot-color screen printing separations, headwear, tote bags, and die-cut stickers.",
    description:
      "Hands-on apparel and print goods line co-founded with my roommate: custom wordmark, film positives and two-color screen separations pulled on a manual press, embroidered hats, totes, and die-cut vinyl stickers.",
    image: grouchImg,
    imageAlt:
      "White Grouch T-shirt with a jagged red-orange wordmark above three black cartoon cats.",
    imageObjectPosition: "center 30%",
    headerDetails: [
      { label: "With", value: "Amari, who helped with printing and marketing" },
    ],
  },
  {
    slug: "earlier-packaging-and-flexo",
    title: "Packaging Cartons & Flexo Presswork",
    category: "archive",
    disciplines: ["packaging-dielines", "prepress-flexo", "print-production"],
    role: "Packaging & prepress production",
    year: "2019–2020",
    teaser:
      "A storefront illustration that wraps around a cube, a reverse-tuck pie carton, and a 12,500-label flexo run. See the dielines, spot plates, and finished pieces.",
    description:
      "Foundational structural packaging and narrow-web flexo production from Creative Printing and Appalachian State’s print lab: a wraparound promo cube carton, an ArtiosCAD reverse-tuck carton with named spot plates, flexo spot separations and distortion math, and a 12,500-label press run.",
    image: promoBoxFoldedImg,
    imageAlt:
      "Printed and folded Creative Printing 3×3×3 cube carton with an illustrated storefront wrapping across the corners and the shop logo on the tuck lid.",
    imageObjectPosition: "center 38%",
    headerLinks: [
      {
        label: "View full PDF portfolio",
        href: "/portfolio.pdf",
        external: false,
      },
    ],
    headerDetails: [
      {
        label: "Tools",
        value: "ArtiosCAD, Illustrator, Photoshop, narrow-web flexo press",
      },
    ],
  },
]

export const disciplineLabels: Record<ProjectDiscipline, string> = {
  "packaging-dielines": "Packaging & Dielines",
  "prepress-flexo": "Prepress & Flexo",
  "print-production": "Print Production",
  "typography-layout": "Typography & Layout",
  "html-css": "HTML/CSS",
  "web-design": "Web Design",
  "brand-systems": "Brand Systems",
  wordpress: "WordPress",
  "brand-identity": "Brand Identity",
  "merchandising-screen-print": "Merchandising & Screen Print",
  mobile: "Mobile",
  "front-end": "Front-End",
  "production-workflow": "Production Workflow",
  "html-css-js": "HTML/CSS/JS",
}

export const caseStudies = projects.filter(
  (project) => project.category === "case-study"
)

export const sideProjects = projects.filter(
  (project) => project.category === "side-project"
)

export const archivedProjects = projects.filter(
  (project) => project.category === "archive"
)

export const featuredProjects = [
  "ncga-signage-and-volume-print",
  "earlier-packaging-and-flexo",
  "ncga-variable-data-stationery",
  "print-split-calculator",
  "wheely-weather",
].map((slug) => {
  const project = getProject(slug)
  if (!project) throw new Error(`Unknown featured project: ${slug}`)
  return project
})

export function getProject(slug: string) {
  return projects.find((project) => project.slug === slug)
}
