import { readFile } from "node:fs/promises"
import { fileURLToPath } from "node:url"
import type { Plugin, Skill } from "@opencode/plugin"

const SKILL_ID = "humanizer"
const SKILL_PATH = fileURLToPath(new URL("../SKILL.md", import.meta.url))

function parseSkill(source: string) {
  const frontmatter = source.match(/^---\n([\s\S]*?)\n---\n?/)
  const metadata = frontmatter?.[1] ?? ""
  const body = (frontmatter ? source.slice(frontmatter[0].length) : source).trimStart()
  const name = metadata.match(/^name:\s*(.+)$/m)?.[1]?.trim() ?? SKILL_ID
  const inline = metadata.match(/^description:\s*([^|>].*)$/m)?.[1]?.trim()
  const block = metadata.match(/^description:\s*[|>]-?\s*\n((?:[ \t]+.*\n?)+)/m)
  const description = block
    ? block[1]
        .split("\n")
        .map((line) => line.trim())
        .filter(Boolean)
        .join(" ")
    : inline
  return { name, description, body }
}

const plugin: Plugin = {
  id: "humanizer",
  async setup(ctx) {
    const skill = parseSkill(await readFile(SKILL_PATH, "utf8"))
    const skillInfo = {
      id: SKILL_ID,
      name: skill.name,
      description: skill.description,
      path: SKILL_PATH,
      content: skill.body,
      autoinvoke: true,
    } as unknown as Skill.Info

    await ctx.skill.transform((editor) => {
      editor.add(skillInfo)
    })

    await ctx.command.transform((editor) => {
      editor.add({
        name: "humanize",
        description: "Rewrite text with the Humanizer skill",
        execute: async ({ sessionID, prompt, delivery }) => {
          const skills = prompt.skills ?? []
          const attached = skills.some((item) => item.id === SKILL_ID)
            ? skills
            : [...skills, { id: SKILL_ID as Skill.ID }]
          const text = prompt.text.trim() || "Use the humanizer skill to rewrite the draft I share next."
          await ctx.session.prompt({
            ...prompt,
            sessionID,
            text,
            skills: attached,
            delivery,
          })
        },
      })
    })
  },
}

export default plugin
