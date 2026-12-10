# Marketplace submission package (v0.1.0)

Status: **prepared, not submitted** (needs `agy` validation and the owner's account details).

## Manifest fields (`plugin.json`)

| Field | Value | Ready |
| :--- | :--- | :--- |
| `name` | `latveria` (kebab-case) | ✅ |
| `displayName` | `Project Latveria` | ✅ |
| `description` | 144 chars, no leading host brand | ✅ |
| `version` | `0.1.0` | ✅ |
| `logo` | `assets/logo.svg` (256×256, transparent, 1:1) | ✅ |
| `suggestedPrompts` | 3 actionable prompts | ✅ |
| `author` | `{ "name": "Project Latveria" }` (placeholder) | ◐ update with publisher identity |
| `license` | `MIT` | ✅ |
| `keywords` | 5 lowercase keywords | ✅ |
| `repository` | `https://github.com/aditya-deokar/project-latveria` | ◐ add to manifest |
| `homepage` | not set | ☐ decide URL |

## Pre-submission checks

- [ ] `agy plugin validate --strict ./` → zero errors, no unresolved warnings. **Blocked: `agy` CLI not installed in this environment.**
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

- [ ] Decide the npm package name (`latveria-opencode` or `@latveria/opencode-plugin`) and npm account.
- [ ] `npm publish` from `.opencode/plugins/latveria/`.
- [ ] Verify `opencode plugin add <package>@0.1.0` and `opencode plugin list`.

## Notes

- CI (`/.github/workflows/ci.yml`) runs the validation step only when `agy` is available.
- Counsel review of the license/clean-room process remains a prerequisite for public release (ADR-0001).
