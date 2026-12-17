// Tests for the Command Board's renderer, run against the real script text.
import test from "node:test"
import assert from "node:assert/strict"
import { readFileSync } from "node:fs"
import vm from "node:vm"

const html = readFileSync(new URL("../dashboard.html", import.meta.url), "utf8")
const raw = html.match(/<script>([\s\S]*)<\/script>/)[1]
// Drop the bootstrap call; the test drives the functions directly.
const script = raw.replace(/^poll\(\)$/m, "")

function load(search = "") {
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
    location: { search },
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

// ---- Liveness --------------------------------------------------------------

const NOW = new Date("2026-12-17T12:00:00Z").getTime()
const ago = (min) => new Date(NOW - min * 60000).toISOString()

function jobLike(extra = {}) {
  return {
    id: "002-editor-focus-safe-panels",
    issue: 102,
    title: "Editor focus",
    stage: "intake",
    round: 0,
    started: ago(24),
    stage_since: ago(24),
    agents: {},
    cost_usd: 0,
    ...extra,
  }
}

test("an agent-driven stage with no agent renders idle, not running", () => {
  const out = load().card(jobLike(), [], "", NOW)
  assert.ok(out.includes("waiting for latveria-intake"), out)
  assert.ok(out.includes("idle 24m"), out)
  assert.ok(!out.includes("pulse"), out)
  assert.ok(!out.includes(" running · "), out)
})

test("a recorded agent renders running with its session", () => {
  const job = jobLike({
    agents: { current: { stage: "intake", name: "latveria-intake", session: "ses_demo", started: ago(2) } },
  })
  const out = load().card(job, [], "", NOW)
  assert.ok(out.includes("latveria-intake running"), out)
  assert.ok(out.includes("ses_demo"), out)
  assert.ok(out.includes("pulse"), out)
})

test("an agent recorded for another stage is not live", () => {
  const job = jobLike({
    agents: { current: { stage: "build", name: "latveria-builder", session: "ses_old", started: ago(2) } },
  })
  const out = load().card(job, [], "", NOW)
  assert.ok(out.includes("waiting for latveria-intake"), out)
})

test("an idle stage goes stale after the threshold", () => {
  const context = load()
  assert.ok(context.card(jobLike(), [], "", NOW).includes("stale"))
  assert.ok(!context.card(jobLike({ stage_since: ago(3) }), [], "", NOW).includes("stale"))
})

test("the session chip escapes hostile ids", () => {
  const job = jobLike({
    agents: { current: { stage: "intake", session: "<img src=x>", started: ago(1) } },
  })
  const out = load().sessionChip(job)
  assert.ok(!out.includes("<img"), out)
  assert.ok(out.includes("&lt;img"), out)
})

test("elapsed says active, idle or done", () => {
  const context = load()
  assert.equal(context.elapsed(jobLike(), NOW), "idle 24m")
  assert.equal(
    context.elapsed(jobLike({ agents: { current: { stage: "intake", session: "s", started: ago(2) } } }), NOW),
    "active 2m",
  )
  const done = jobLike({ stage: "merged", started: ago(180), ended: ago(120), stage_since: ago(120) })
  assert.equal(context.elapsed(done, NOW), "done 1h00m")
})

test("the time label keeps the absolute timestamp in its title", () => {
  const job = jobLike({ stage_since: "2026-12-17T11:36:00Z" })
  const out = load().card(job, [], "", NOW)
  assert.ok(out.includes('title="idle since 2026-12-17T11:36:00Z"'), out)
})

test("the footer counts only live agents", () => {
  const idle = jobLike()
  const live = jobLike({
    id: "003-live",
    agents: { current: { stage: "intake", session: "s", started: ago(1) } },
  })
  const done = jobLike({ id: "001-done", stage: "merged", ended: ago(5) })
  const c = load().counts([idle, live, done])
  assert.equal(c.running, 1)
  assert.equal(c.idle, 1)
})

test("campaign polling backs off after a miss", async () => {
  const context = load()
  let calls = 0
  context.fetch = async () => { calls++; return { ok: false, text: async () => "" } }
  for (let i = 0; i < 61; i++) await context.loadCampaigns()
  assert.ok(calls <= 3, `fetched ${calls} times`)
})

test("swarm=0 never polls and swarm=1 always does", async () => {
  const off = load("swarm=0")
  let offCalls = 0
  off.fetch = async () => { offCalls++; return { ok: false, text: async () => "" } }
  for (let i = 0; i < 10; i++) await off.loadCampaigns()
  assert.equal(offCalls, 0)

  const on = load("swarm=1")
  let onCalls = 0
  on.fetch = async () => { onCalls++; return { ok: false, text: async () => "" } }
  for (let i = 0; i < 10; i++) await on.loadCampaigns()
  assert.equal(onCalls, 10)
})

test("campaigns read from an explicit data root", async () => {
  const context = load("data=/data/")
  const urls = []
  context.fetch = async (url) => { urls.push(url); return { ok: false, text: async () => "" } }
  await context.loadCampaigns()
  assert.deepEqual(urls, ["/data/swarm/"])
})

// ---- Repos -----------------------------------------------------------------

test("repo helpers group and filter", () => {
  const context = load()
  const jobs = [
    { id: "1", repo: "C:/a/one" },
    { id: "2", repo: "C:/a/one" },
    { id: "3", repo: "D:/b/two" },
    { id: "4" },
  ]
  assert.equal(context.repos(jobs).join("|"), "C:/a/one|D:/b/two")
  assert.equal(context.filterJobs(jobs, "D:/b/two").length, 1)
  assert.equal(context.filterJobs(jobs, "all").length, 4)
  assert.equal(context.shortRepo("C:/a/one"), "one")
})

test("repo chips escape and mark the filter", () => {
  const context = load()
  const out = context.repoChips([{ repo: "<img>" }, { repo: "ok" }], "ok")
  assert.ok(!out.includes("<img>"), out)
  assert.ok(out.includes("&lt;img&gt;"), out)
  assert.ok(out.includes('class="repo on"'), out)
})

test("a card shows its repo only when asked", () => {
  const context = load()
  const job = jobLike({ repo: "C:/work/velora" })
  assert.ok(!context.card(job, [], "", NOW).includes("repo-tag"))
  assert.ok(context.card(job, [], "", NOW, true).includes("velora"))
})
