// Tests for the Command Board's renderer, run against the real script text.
import test from "node:test"
import assert from "node:assert/strict"
import { readFileSync } from "node:fs"
import vm from "node:vm"

const html = readFileSync(new URL("../dashboard.html", import.meta.url), "utf8")
const raw = html.match(/<script>([\s\S]*)<\/script>/)[1]
// Drop the bootstrap call; the test drives the functions directly.
const script = raw.replace(/^poll\(\)$/m, "")

function load() {
  const elements = new Map()
  const document = {
    addEventListener() {},
    getElementById(id) {
      if (!elements.has(id)) {
        elements.set(id, {
          id,
          className: "",
          innerHTML: "",
          textContent: "",
          children: [],
          replaceChildren(...nodes) {
            this.children = nodes
          },
        })
      }
      return elements.get(id)
    },
    createElement(tag) {
      return { tag }
    },
    createTextNode(text) {
      return { text }
    },
  }
  const context = {
    document,
    location: { search: "" },
    setInterval() {},
    fetch: async () => ({ ok: false, text: async () => "" }),
    URLSearchParams,
    DOMParser: class {},
    console,
    elements,
  }
  vm.createContext(context)
  vm.runInContext(script, context)
  return context
}

test("markdown escapes html in every block kind", () => {
  const context = load()
  const out = context.markdown(
    "# <img src=x onerror=alert(1)>\n\n" +
      "| a | b |\n| --- | --- |\n| <script> | x |\n\n" +
      "- <b>bold</b>\n\n> <i>quote</i>\n\n```\n<svg onload=1>\n```\n",
  )
  for (const hostile of ["<img", "<script>", "<b>", "<i>", "<svg"]) {
    assert.ok(!out.includes(hostile), hostile)
  }
  assert.ok(out.includes("&lt;img"))
})

test("markdown links refuse javascript urls", () => {
  const out = load().inline("[x](javascript:alert(1))")
  assert.ok(!out.includes("href"))
})

test("card escapes every job field", () => {
  const context = load()
  const out = context.card(
    {
      id: "001-<img>",
      issue: 1,
      title: "<script>alert(1)</script>",
      stage: "build",
      pr: '"><img src=x>',
      pr_url: "javascript:alert(1)",
      issue_url: "javascript:alert(2)",
      cost_usd: 0,
      started: new Date().toISOString(),
      ended: null,
      intake: { risk: "low" },
    },
    [],
    "",
  )
  for (const hostile of ["<script>", "<img", 'href="javascript:']) {
    assert.ok(!out.includes(hostile), hostile)
  }
  assert.ok(out.includes("&lt;script&gt;"))
})

test("the status line is text, never html", () => {
  const context = load()
  context.setStatus("<img src=x onerror=alert(1)>")
  const status = context.elements.get("status")
  assert.equal(status.innerHTML, "")
  assert.equal(status.children[1].text, "<img src=x onerror=alert(1)>")
})

test("the data root is derived from the jobs root", () => {
  const { dataDir } = load()
  assert.equal(dataDir("jobs/"), "")
  assert.equal(dataDir("/repo/.latveria/jobs/"), "/repo/.latveria/")
  assert.equal(dataDir("C:/state/"), "C:/state/")
})

test("campaign cards escape their fields", () => {
  const context = load()
  const out = context.campaignCard({
    id: "<img>",
    mission: "<script>x</script>",
    status: "running",
    round: 1,
    max_rounds: 20,
    candidates: [],
    max_candidates: 20,
    spent_usd: 0,
    budget_usd: 25,
  })
  assert.ok(!out.includes("<img>"), out)
  assert.ok(!out.includes("<script>"), out)
  assert.ok(out.includes("&lt;img&gt;"), out)
})
