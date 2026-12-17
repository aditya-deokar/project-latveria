# Marketplace submission package (v0.4.0)

Status: **prepared, not submitted** (needs `agy` validation and the owner's account details). Some version references below are from earlier submission drafts; the current release is 0.4.0.

## Manifest fields (`plugin.json`)

| Field | Value | Ready |
| :--- | :--- | :--- |
| `name` | `latveria` (kebab-case) | ✅ |
| `displayName` | `Project Latveria` | ✅ |
| `description` | 144 chars, no leading host brand | ✅ |
| `version` | `0.4.0` | ✅ |
| `logo` | `assets/logo.svg` (256×256, transparent, 1:1) | ✅ |
| `suggestedPrompts` | 3 actionable prompts | ✅ |
| `author` | `{ "name": "Project Latveria", "url": "https://github.com/aditya-deokar" }` | ✅ publisher = GitHub profile |
| `license` | `MIT` | ✅ |
| `keywords` | 5 lowercase keywords | ✅ |
| `repository` | `https://github.com/aditya-deokar/project-latveria` | ✅ in manifest |
| `homepage` | `https://github.com/aditya-deokar/project-latveria` | ✅ in manifest |

## Pre-submission checks

- [x] `agy plugin validate --strict ./` → zero errors, no unresolved warnings. *(2026-12-11, `agy` 1.5.25.)*
- [x] `README.md` at plugin root (Marketplace detail content).
- [x] Logo legible on light and dark themes.
- [x] Name/displayName do not start with "Antigravity", "Gemini", "Claude" or "Cursor".
- [ ] Submit via the Antigravity Marketplace partner intake form:
      <https://forms.gle/2EX5RFYPoJe1UgxR9>
- [ ] After listing: add deep links to README.

## Deep links (after listing)

```text
antigravity://customizations/marketplaces/antigravity-plugins-partners/plugins/latveria
antigravity://plugin/latveria?marketplace=antigravity-plugins-partners
```

## OpenCode distribution

- [x] Decide the npm package name (`latveria-opencode`, first published at `0.1.0`; the current package version is `0.4.0` and its publish is pending).
- [x] `npm publish` from `.opencode/plugins/latveria/` (via automation token; revoke after use).
- [x] Verified `opencode plugin add latveria-opencode@0.1.0` into an isolated config.

## Notes

- CI (`/.github/workflows/ci.yml`) runs the validation step only when `agy` is available.
- Counsel review of the license/clean-room process remains a prerequisite for public release (ADR-0001).
