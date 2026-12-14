import { access, readdir, readFile } from "node:fs/promises"
import path from "node:path"
import ts from "typescript"

const root = process.cwd()
const publicDir = path.join(root, "public")
const pagesDir = path.join(root, "src/pages")
const projectsDataPath = path.join(root, "src/data/projects.ts")
const projectPagesDir = path.join(root, "src/pages/projects")
const redirectsPath = path.join(publicDir, "_redirects")

async function findFilesByName(dir, fileName) {
  const matches = []
  const entries = await readdir(dir, { withFileTypes: true })

  for (const entry of entries) {
    const entryPath = path.join(dir, entry.name)

    if (entry.isDirectory()) {
      matches.push(...(await findFilesByName(entryPath, fileName)))
    } else if (entry.name === fileName) {
      matches.push(path.relative(root, entryPath))
    }
  }

  return matches
}

function getProperty(obj, name) {
  return obj.properties.find(
    (prop) =>
      ts.isPropertyAssignment(prop) &&
      ts.isIdentifier(prop.name) &&
      prop.name.text === name
  )
}

function getStringLiteralValue(node) {
  if (ts.isStringLiteral(node) || ts.isNoSubstitutionTemplateLiteral(node)) {
    return node.text
  }
  return null
}

function parseStringProperties(sourceText, propertyName) {
  const sourceFile = ts.createSourceFile(
    "source.ts",
    sourceText,
    ts.ScriptTarget.Latest,
    true
  )
  const results = []

  function visit(node) {
    if (
      ts.isPropertyAssignment(node) &&
      ts.isIdentifier(node.name) &&
      node.name.text === propertyName
    ) {
      const value = getStringLiteralValue(node.initializer)
      if (value !== null) {
        results.push(value)
      }
    }
    ts.forEachChild(node, visit)
  }

  visit(sourceFile)
  return results
}

function findMissingAltPairs(sourceText, imageProp, altProp, idProp = "slug") {
  const sourceFile = ts.createSourceFile(
    "source.ts",
    sourceText,
    ts.ScriptTarget.Latest,
    true
  )
  const missing = []

  function visit(node) {
    if (ts.isObjectLiteralExpression(node)) {
      const img = getProperty(node, imageProp)
      if (img) {
        const alt = getProperty(node, altProp)
        const altText = alt ? getStringLiteralValue(alt.initializer) : null
        if (!altText || altText.trim().length === 0) {
          const id = getProperty(node, idProp)
          const idValue = id ? getStringLiteralValue(id.initializer) : null
          missing.push(idValue ?? `<unnamed entry with ${imageProp}>`)
        }
      }
    }
    ts.forEachChild(node, visit)
  }

  visit(sourceFile)
  return missing
}

async function getProjectPageSlugs() {
  const entries = await readdir(projectPagesDir, { withFileTypes: true })

  return entries
    .filter((entry) => entry.isFile())
    .map((entry) => entry.name)
    .filter(
      (fileName) => fileName.endsWith(".astro") && fileName !== "index.astro"
    )
    .map((fileName) => fileName.replace(/\.astro$/, ""))
    .sort()
}

async function getKnownPageRoutes(dir = pagesDir, prefix = "") {
  const routes = new Set()
  const entries = await readdir(dir, { withFileTypes: true })

  for (const entry of entries) {
    const entryPath = path.join(dir, entry.name)
    if (entry.isDirectory()) {
      for (const route of await getKnownPageRoutes(
        entryPath,
        `${prefix}/${entry.name}`
      )) {
        routes.add(route)
      }
    } else if (entry.name.endsWith(".astro")) {
      const stem = entry.name.replace(/\.astro$/, "")
      if (stem === "404") continue
      if (stem === "index") {
        routes.add(prefix || "/")
      } else {
        routes.add(`${prefix}/${stem}`)
      }
    }
  }

  return routes
}

async function fileExists(filePath) {
  try {
    await access(filePath)
    return true
  } catch {
    return false
  }
}

function difference(left, right) {
  const rightSet = new Set(right)
  return left.filter((item) => !rightSet.has(item))
}

function fail(message, details) {
  console.error(message)

  if (details.length > 0) {
    for (const detail of details) {
      console.error(`- ${detail}`)
    }
  }

  process.exitCode = 1
}

const dsStoreFiles = await findFilesByName(publicDir, ".DS_Store")

if (dsStoreFiles.length > 0) {
  fail(
    "Static asset invariant failed: remove macOS metadata files from public/.",
    dsStoreFiles
  )
}

const projectsSource = await readFile(projectsDataPath, "utf8")
const projectSlugs = parseStringProperties(projectsSource, "slug").sort()
const pageSlugs = await getProjectPageSlugs()

const missingPages = difference(projectSlugs, pageSlugs)
const missingData = difference(pageSlugs, projectSlugs)

if (missingPages.length > 0) {
  fail(
    "Project invariant failed: every project in src/data/projects.ts needs a page.",
    missingPages
  )
}

if (missingData.length > 0) {
  fail(
    "Project invariant failed: every project page needs an entry in src/data/projects.ts.",
    missingData
  )
}

const projectsMissingAlt = findMissingAltPairs(
  projectsSource,
  "image",
  "imageAlt"
)

if (projectsMissingAlt.length > 0) {
  fail(
    "Project invariant failed: every project with an image needs a non-empty imageAlt.",
    projectsMissingAlt
  )
}

if (await fileExists(redirectsPath)) {
  const knownRoutes = await getKnownPageRoutes()
  const redirectsText = await readFile(redirectsPath, "utf8")
  const brokenRedirects = []

  for (const rawLine of redirectsText.split(/\r?\n/)) {
    const line = rawLine.trim()
    if (!line || line.startsWith("#")) continue
    const [source, target] = line.split(/\s+/)
    if (!target || !target.startsWith("/")) continue
    const normalized = target.replace(/[?#].*$/, "").replace(/\/$/, "") || "/"
    const matchesRoute = knownRoutes.has(normalized)
    const matchesPublicFile = await fileExists(
      path.join(publicDir, normalized.replace(/^\/+/, ""))
    )
    if (!matchesRoute && !matchesPublicFile) {
      brokenRedirects.push(`${source} -> ${target}`)
    }
  }

  if (brokenRedirects.length > 0) {
    fail(
      "Redirect invariant failed: every internal target in public/_redirects needs a matching page or public/ file.",
      brokenRedirects
    )
  }
}

if (process.exitCode) {
  process.exit(process.exitCode)
}

console.log("Site invariants passed.")
