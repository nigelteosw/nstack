import { readdir, readFile } from "node:fs/promises"
import { basename, dirname, join } from "node:path"
import { fileURLToPath } from "node:url"
import { Plugin, Skill } from "@opencode/plugin"

const PACKAGE_ROOT = fileURLToPath(new URL("..", import.meta.url))
const PLUGINS_DIR = join(PACKAGE_ROOT, "plugins")
const MAX_SEARCH_DEPTH = 6

interface SkillDefinition {
  id: string
  name: string
  description?: string
  autoinvoke: boolean
  path: string
  content: string
}

function unquote(value: string): string {
  const trimmed = value.trim()
  if (
    trimmed.length >= 2 &&
    ((trimmed.startsWith('"') && trimmed.endsWith('"')) ||
      (trimmed.startsWith("'") && trimmed.endsWith("'")))
  ) {
    return trimmed.slice(1, -1)
  }
  return trimmed
}

function parseFrontmatter(source: string): {
  data: Record<string, string>
  body: string
} {
  const match = source.match(/^---\r?\n([\s\S]*?)\r?\n---(?:\r?\n|$)/)
  if (!match) return { data: {}, body: source }

  const data: Record<string, string> = {}
  for (const line of match[1].split(/\r?\n/)) {
    const field = line.match(/^([A-Za-z0-9_./-]+):\s*(.*)$/)
    if (!field) continue
    data[field[1]] = unquote(field[2])
  }
  return { data, body: source.slice(match[0].length) }
}

async function findSkillFiles(dir: string, depth = 0): Promise<string[]> {
  if (depth > MAX_SEARCH_DEPTH) return []

  let entries
  try {
    entries = await readdir(dir, { withFileTypes: true })
  } catch {
    return []
  }

  const files: string[] = []
  for (const entry of entries) {
    if (entry.name.startsWith(".") || entry.name === "node_modules") continue
    const path = join(dir, entry.name)
    if (entry.isDirectory()) {
      files.push(...(await findSkillFiles(path, depth + 1)))
    } else if (entry.isFile() && entry.name === "SKILL.md") {
      files.push(path)
    }
  }
  return files
}

async function discoverSkills(): Promise<SkillDefinition[]> {
  let pluginDirs
  try {
    pluginDirs = await readdir(PLUGINS_DIR, { withFileTypes: true })
  } catch {
    return []
  }

  const skills: SkillDefinition[] = []
  for (const entry of pluginDirs) {
    if (!entry.isDirectory() || entry.name.startsWith(".")) continue
    const files = await findSkillFiles(join(PLUGINS_DIR, entry.name, "skills"))
    for (const path of files) {
      const source = await readFile(path, "utf8")
      const { data, body } = parseFrontmatter(source)
      const id = basename(dirname(path))
      const hidden =
        data["disable-model-invocation"] === "true" ||
        data["opencode/autoinvoke"] === "false"

      skills.push({
        id,
        name: data.name || id,
        description: data.description || undefined,
        autoinvoke: !hidden,
        path,
        content: body.trim(),
      })
    }
  }
  return skills
}

export default Plugin.define({
  id: "nstack",
  async setup(ctx) {
    const skills = await discoverSkills()
    const registration = await ctx.skill.transform((editor) => {
      for (const skill of skills) {
        const value = {
          id: Skill.ID.make(skill.id),
          name: Skill.Name.make(skill.name),
          description: skill.description,
          autoinvoke: skill.autoinvoke,
          path: Skill.Info.fields.path.make(skill.path),
          content: skill.content,
        }
        if (editor.get(skill.id)) {
          editor.update(skill.id, (existing) => {
            Object.assign(existing, value)
          })
        } else {
          editor.add(value)
        }
      }
    })
    return () => registration.dispose()
  },
})
