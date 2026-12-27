# Security release 2026-12 — dependency patch

Branch `security/2026-12-dependency-patch` (from `main` @ `a323e1b`). No application behaviour
changes; dependency upgrades only, plus one dev-tooling fix in its own commit.

## Upgrades

| Package | From | To | Why this version |
|---|---|---|---|
| next | 15.5.27 | **15.5.31** | latest 15.5.x; stays on 15 (no Next 16 major) |
| eslint-config-next | 15.5.27 | 15.5.31 | matches next |
| zod | 4.6.5 | 4.6.7 | ≥4.6.6 fixes GHSA-mrhx-c7xc-m3w5 |
| postcss (direct + Next's bundled copy via pnpm override `postcss@^8`) | 8.5.29 / 8.4.31 | 8.5.35 | ≥8.5.23 fixes all four PostCSS advisories |
| es-toolkit (via recharts, override `es-toolkit@^1`) | 1.52.0 | 1.54.0 | ≥1.53.1 |
| semver (via sharp, override `semver@^7`) | 7.8.5 | ≥7.8.6 | ReDoS |
| Django | 5.2.18 | **5.2.20** | latest 5.2 LTS patch; fixes 11 advisories |
| cryptography | 46.0.2 | **50.0.2** | major upgrade required: GHSA-537c-gmf6-5ccf (statically linked OpenSSL in PyPI wheels < 48.0.1) affects every wheel install; PYSEC-2026-3552/3553/3554 need ≥49/50. Latest patch of the lowest line that fixes all |
| Pillow | 12.3.0 | **13.0.0** | major upgrade required: 42 of 43 advisories fixed only in 13.0.0 (12.3.0 is the last 12.x). reportlab 5.0.1 compatible (`pip check` clean) |

Advisory identifiers were taken from `pnpm audit --prod` (GitHub Advisory Database) and `pip-audit`
(PyPI/OSV); the two Next.js advisories with the highest severity were read on the GitHub Advisory
Database and the upstream `vercel/next.js` advisory pages.

## Exposure of the live test site (before this patch)

The test site `kaamsathi-web.vercel.app` ran Next.js 15.5.27.

- **GHSA-2464-fhr4-w9xw** (critical, RCE in Image Optimization "when SVG files are used", via an
  upstream image library). The advisory's own workaround is `sharp` ≥ 0.35.5; the lockfile already
  resolved `sharp@0.35.5`. SVG optimisation is disabled (`dangerouslyAllowSVG` not set; the live
  `/_next/image` returns 400 for an SVG source). The app uses `next/image` in one component
  (`components/signature/image-slot.tsx`). Assessment: **likely not exploitable, not confirmed**; the
  advisory does not say whether Vercel's managed image optimisation is affected.
- **GHSA-p3m5-59mp-jv5r** (high, DoS via Server Actions): **not applicable** — the app has no Server
  Actions (`"use server"` appears nowhere).
- GHSA-7qx7-33qx-rqx2, GHSA-f3mh-rxg3-f5g2, GHSA-pc58-hwjq-p385 (moderate, fixed in 15.5.29):
  applicability not verified; fixed by 15.5.31.
- PostCSS, semver: build-time tooling (no user-supplied CSS is processed). zod: client-side
  validation. es-toolkit: `compat.template` is not called with user input. Low exposure; patched.
- Django, cryptography, Pillow run on the API, which processes uploads (ID photos, documents) with
  Pillow — exposure assumed; patched.

## Verification (2026-12-25)

| Check | Result |
|---|---|
| `pnpm audit --prod` | **No known vulnerabilities** (was 12: 1 critical, 5 high, 6 moderate) |
| `pip-audit -r backend/requirements.txt` | 1 remaining (see below); was 67 across Django, cryptography, Pillow |
| `bandit` high severity | 0 |
| Backend `pytest` | 1,002 passed + 1 new regression test (Postgres 14 throwaway cluster — Docker Desktop was unresponsive; CI runs Postgres 16) |
| `makemigrations --check`, `check --deploy` (prod settings, dummy secrets) | no changes · no issues |
| OpenAPI schema (`spectacular --validate`) | valid; identical to the pre-patch schema apart from the version line |
| Web `tsc`, `eslint`, translations check, `vitest` | clean · clean · 5,594 keys · 239 passed |
| Web production build (`next build`) | compiled with Next.js 15.5.31 |
| Playwright E2E (16 specs incl. axe) | 16 passed against the production build |
| Mobile `flutter analyze` / `flutter test` | no issues / 626 passed (mobile dependencies unchanged) |

### Re-verification on PostgreSQL 16 (2026-12-27)

CI and production run Postgres 16, so the suites were rerun on a throwaway PostgreSQL 16.16 cluster
(Docker Desktop still unresponsive):

| Check | Result |
|---|---|
| Backend `pytest`, `main` @ `a323e1b` (baseline, old pins) | 1,002 passed |
| Backend `pytest`, this branch | 1,003 passed — same as Postgres 14; no PG14/PG16 difference |
| `migrate` on an empty database, `makemigrations --check`, `ruff check`, `ruff format --check` | clean |
| `pip-audit` / `pnpm audit --prod` (rerun) | 1 (Pillow, below) / none |

**Major-upgrade compatibility checks**

- *cryptography 46.0.2 → 50.0.2.* Fernet tokens and a rotated (older) key written by 46 decrypt and
  `rotate()` under 50, and the reverse also works, so rolling back does not strand encrypted fields.
  An RSA PKCS#8 key (as in the FCM service account) loads in both versions and gives byte-identical
  RS256 signatures, so push-notification JWT signing does not change.
- *Pillow 12.3.0 → 13.0.0.* The only Pillow call site is upload re-encoding
  (`apps/core/uploads.py::_reencode_image`: `open`/`verify`/`exif_transpose`/`thumbnail`/`convert`/`save`).
  Seven inputs (EXIF-rotated JPEG, RGBA PNG, CMYK JPEG, 5000×3000 JPEG, WebP, truncated JPEG,
  non-image) gave identical output in both versions: same format, size and mode, EXIF/ICC stripped,
  damaged files rejected. reportlab 5.0.1 works with Pillow 13 (`pip check` clean; payslip PDF tests pass).

## Remaining exposure

- **Pillow CVE-2026-137940** (GHSA-rr9w-vmjp-9cg9): `ImageMath` integer divide/modulo crash; no fixed
  release exists yet. Still unfixed on 2026-12-27 (13.0.0 is the
  latest release). **Applicability:** not reachable. `ImageMath` is only invoked by an explicit call
  to `ImageMath.lambda_eval`/`unsafe_eval`; neither KaamSathi (`backend/apps`, `backend/config`) nor
  reportlab references it, and no image operation used on uploads goes through it.
  **Mitigation in place:** uploads are size-checked (≤60 MP) before decoding, verified, re-encoded
  and stripped of metadata. **Action:** upgrade when a fixed Pillow ships (Dependabot / `pip-audit` in CI
  will flag it); block any future use of `ImageMath` with user-controlled input in review.
- Live site stays on 15.5.27 until this branch is pushed and Vercel redeploys (owner approval).

## Also on this branch (separate commit)

`seed_demo` crashed on a fresh database in Poush 2083 because it hard-coded day 30 of the previous
BS month (Mangsir 2083 has 29 days). Fixed to use the month's real last day; regression test
`backend/tests/test_seed_demo.py` (fails before the fix, passes after).
