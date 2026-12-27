# Changelog

All notable changes to KaamSathi. Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/);
versions follow [SemVer](https://semver.org/) once production releases are tagged (`v*` triggers the
production deploy, see docs/RUNBOOK.md → CI/CD). Architecture decisions: [docs/adr](docs/adr/README.md).

## [Unreleased]

### Security
- Dependency patch release (`docs/security/2026-12-dependency-patch.md`): Next.js 15.5.31,
  Django 5.2.20, cryptography 50.0.2, Pillow 13.0.0, zod 4.6.7, PostCSS 8.5.35 (incl. Next's bundled
  copy), es-toolkit 1.54.0, semver ≥7.8.6. `pnpm audit --prod` clean; one Pillow advisory without a
  fix remains (`ImageMath`, unused).

### Added
- **Workers request leave (बिदा) themselves:** `GET|POST /me/leaves` and `POST /me/leaves/{id}/cancel`
  (active employment only, no overlap with pending/approved leave, not inside an approved payroll
  period). The site's supervisors and the org's owner/admin/hr get an inbox notification; the worker
  hears about the approval or rejection by inbox and SMS. `LeaveRequest` gains `source`
  (employer/worker), `requested_by` and a `cancelled` status (migration `workforce.0003`). The web
  leave page and the supervisor app mark worker-requested items "Requested by worker"; the worker
  app's Work tab has a Leave shortcut with my requests, a request form and cancel.

### Added (launch hardening)
- **Automatic SMS failover** (RUNBOOK §7): with `SMS_FAILOVER_BACKEND=aakash`, an SMS whose primary
  gateway errors or times out is sent through Aakash in the same attempt (OTP login included, also
  in `SERVERLESS` mode). After `SMS_CIRCUIT_THRESHOLD` (3) primary failures in a row, new messages go
  straight to the failover for `SMS_CIRCUIT_SECONDS` (300). Each message is one `SMSMessage` row with
  the delivering gateway, `failed_over` and `attempts` (Celery retries used to add a row per try).
  Ops → System shows the gateways, circuit state and failovers in the last 24 h.
- **The free pilot ends after 90 days.** `Organization.pilot_started_on` / `pilot_ends_on` (set when
  an org gets `plan=pilot`; existing pilots backfilled from their creation date with at least 14
  days' notice). A daily beat task (`billing-pilot-expiry`, also run by the serverless cron) reminds
  owners/admins (inbox + SMS) and finance ops 14 days ahead, then moves the org to the standard
  plan (audited, everyone notified). Ops can extend a pilot (Billing → Subscriptions, audited with a
  note). The web billing page shows "Free pilot — N days left"; after the pilot the default price
  list reads "Standard" instead of "Pilot".

### Fixed (launch hardening)
- **Ops matching** lists only workers with a skill in the job's trade (algorithm `v2.2`): a
  non-cook with district and verified points no longer appears for a cook job.
- **Job openings filled** count only hires from the job who are still employed (`filled`; `left`
  counts hires who already ended): a job no longer shows "2 of 2" or flips to filled when one of the
  two has left. Web job list, detail and dashboard show "N of M filled · K left".
- Web leave page: a pending leave that overlaps an approved/paid payroll month no longer offers
  "Approve" (which then failed); it says the month's payroll is approved. Reject still works.
- **Free replacement** has rules: the leaver must have resigned, absconded or been dismissed for
  cause (`terminated`); an employer ending it without fault (`contract_end`, `other`) is charged.
  The replacement must join within `REPLACEMENT_HIRE_DAYS` (30) of the leaver's last day (it had no
  deadline). Web shows the conditions in the end-employment dialog; "Terminated" reads "Dismissed
  (for cause)".
- **Credential decisions** can't be flipped silently: changing an already verified/rejected
  credential needs a note and another staff member (or a superadmin), and is audited as
  `ops.credential.redecide` with the previous decider. The web review form asks for the reason.
- `GET /ops/audit` items carry `prev_hash` next to `hash`, as CONTRACT-EXTENSIONS promised.
- Bolau: the party who confirms a booking or raises a dispute no longer gets an inbox item/SMS
  about their own action (only the other side does; auto-confirm still tells both). Marking the
  payment already only told the other side. Suspending a Sipalu already withdraws their pending
  offers (verified, covered by a test).
- `GET /me/addresses` and `GET /me/favourites` are paginated like every other list (they returned
  bare arrays). Web and mobile read the envelope and ask for `page_size=100`; both still accept a
  plain list.
- Sipalu service area: a base point straight from a phone's GPS (more than 6 decimals) was
  rejected; it is now rounded to the 2 decimals that are stored (onboarding and `PATCH /me/sipalu`).
- Bolau KPI `time_to_accept_minutes_median` leaves out instant bookings (accepted by the system at
  0 minutes, which halved the median).
- Bolau booking-fee gateways that aren't set up answer "Khalti booking-fee payments are not set up
  yet." (in Nepali too) instead of the payouts wording "This payout provider is not configured."

### Fixed
- **Payroll:** an edit that would make net pay negative is refused, and a negative-net payslip can't
  be approved; TDS taxes the festival (Dashain) allowance and overtime once at the marginal rate
  instead of annualising them (Dashain-month example: 4,417 → 1,600); a run can be drafted any time
  but approved only after its month ends (web "New run" defaults to the last completed month);
  Recalculate refreshes payment methods (the bank file was empty); peski recovery respects each
  advance's monthly amount.
- **Billing:** charges for organisations on the pilot plan are recorded as waived (free pilot, as
  promised in GO_TO_MARKET); no subscription charge in a month with no active workers; moving an org
  to a paid plan ends the pilot.
- **Hajiri and hiring:** attendance for future dates is refused on every write path; OT above the
  weekly cap can't be approved and payroll never pays beyond it; offers carry SSF enrolment into the
  employment; employments can't be ended with a future date; a new team member is notified; the
  onboarding form asks for the owner's name when the account has none.
- **Bolau and privacy:** erasing a Sipalu takes them off Bolau (handle replaced, profile scrubbed,
  open bookings cancelled and households told); privacy export and deletion cover Bolau data for
  households and Sipalu; a verified Sipalu's name and ID details are locked (contact support);
  suspension cancels unanswered booking requests and withdraws offers, and accepting re-checks the
  Sipalu can still take work; deciding a booking dispute restores the booking and tells both parties
  without naming staff; search understands everyday words (bijuli, बिजुली, dhara, bhanse …, seeded by
  `seed_reference`); the web Sipalu wizard ends with a "Take bookings" switch.
- Web login: people with no organization (households, Sipalu, new businesses) choose where to go
  (book a Sipalu, Sipalu profile, set up a business) instead of always landing on business setup;
  while Bolau is off they go straight to business setup as before.
- Switching the `bolau` flag off reaches the public home page within 30 s: the flag is no longer read
  through Next's data cache, which kept serving the last 200 once the endpoint answered 404.
- Ops overview shows the open-jobs and verification cards only to roles that may load them (support
  and finance saw an error card).
- Audit log: `TRUNCATE` is blocked by a statement trigger (a full wipe used to verify as a fresh
  chain); the Django admin can't delete audit rows.
- `check --deploy` refuses production settings that pass Django's own checks but break the service:
  missing field-encryption keys (E001), console SMS without `OTP_SHOW_CODE` (E002), serverless without
  `CRON_SECRET` (E003); warns on an empty `BFF_PROXY_SECRET` (W002).
- An MFA login token signs in once; rejecting a worker's identity needs a reason.
- Employers can onboard by worker id only someone with a history at their organization, and must
  hire a worker in their open pipeline from Candidates.
- Unknown Passport codes, Sipalu handles, help articles and booking pages answer **404** again. The
  route-level `loading.tsx` skeletons added with the loading feedback made Next.js commit a 200
  before `notFound()` ran (hidden, unverified Sipalu answered 200 too); they are removed, the top
  progress bar still shows the page is loading.
- Date-dependent tests: the mobile passport "expires soon" and Bolau book-button tests no longer
  break as the calendar moves; the Bolau E2E matches the Sipalu link exactly (the card's Book button
  is labelled with the name too).

### Added
- **Browse Sipalus**: header link (desktop and phone menu, Bolau on) to the full list on
  `/bolau#results`; `/sipalu` now opens that list instead of a 404; a "Browse all verified Sipalu"
  button in the home hero; every Sipalu card (home, /bolau, favourites) has a Book button straight
  to `/bolau/book/<handle>`.
- **Web loading feedback**: a brand-blue → yellow progress bar along the top while the next page
  loads (`components/providers/nav-progress.tsx`, `lib/nav-progress.ts`); a bilingual pill when the
  browser is offline, back online, or a request/page change takes over 4 s
  (`components/providers/network-status.tsx`); the Bolau button shows "Searching…" until the new results render, and jumps to them on `/bolau`.
- **Mobile loading feedback**: themed shimmer skeletons (`lib/core/widgets/skeleton.dart`: card
  list, detail, compact section; static under reduced motion, one localized "Loading…" announcement)
  replace the content spinners in `AsyncBody`, `FeatureAsyncBody`, `FeatureAsyncSection` and five
  screens, fading into the data. A slow-network hint (`lib/core/api/api_activity.dart` +
  `NetworkActivityIndicator`): thin top line and "Slow connection…" pill after 1.5 s in flight,
  "No internet connection" when a request cannot reach the server. Button/submit spinners stay.

- **Managed deploy path**: web on Vercel (`web/vercel.json`, region `sin1`) and backend on Railway,
  defined as code in `.railway/railway.ts` (api with pre-deploy migrations, Celery worker, single
  beat, Postgres 16, Redis, private media bucket). Walkthrough: `docs/deploy/RAILWAY_VERCEL.md`.
  Gunicorn binds `$PORT`. New `AWS_S3_ADDRESSING_STYLE` setting for virtual-hosted buckets.

- **Free deploy path** (`docs/deploy/VERCEL_FREE.md`): API on Vercel Hobby (`backend/vercel.json`,
  build step `scripts/vercel_build.py` migrates on production deploys only) with Neon, Upstash and
  Cloudflare R2. New `SERVERLESS` mode: Celery tasks run inline after commit (failures go to
  FailedTask, not the request); future-dated tasks become `DeferredTask` rows; the beat schedule is
  driven by `GET|POST /api/v1/internal/cron` (`CRON_SECRET`, `apps/core/cron.py`, `manage.py
  run_cron`), timed by cron-job.org, `.github/workflows/cron.yml` and a daily Vercel Cron.
  `DB_DISABLE_SERVER_SIDE_CURSORS` for pooled Postgres; `RELEASE` falls back to the Vercel commit.

- **Client analytics**: web `page_view` (route templates only: ids and person handles masked,
  `lib/telemetry-page.ts`), `otp_requested`, Bolau `search_performed` (never the free-text query),
  employer `onboarding_step`; mobile `lib/core/telemetry.dart` (release builds) sends `app_open`,
  screen views, `otp_requested`, `login_success` and Bolau search. Draft privacy policy discloses
  first-party usage statistics (en/ne).

- `MEDIA_STORAGE=database` (`apps/core/db_storage.py`, `StoredFile`): uploads kept in Postgres for
  hosts without a writable disk (Vercel free tier), same signed links; public logos via
  `PublicMediaView`. `manage.py export_db_media [--apply]` copies them to disk/S3 when moving to a
  VPS. The free deploy no longer needs Cloudflare R2.

### Changed
- `OTP_SHOW_CODE=true` (test sites only): the OTP request returns the real random code, and the web
  and mobile login screens show it as a tap-to-use "Test code". `check --deploy` warns
  (`kaamsathi.W001`) while it is on.
- Web: **light is the default theme** for everyone (no longer follows the OS dark setting); dark
  only when chosen with the toggle (remembered per browser).
- Backups refuse to run without `BACKUP_PASSPHRASE` (prod compose `:?` + `backup.sh`); dumps hold
  ID photos and personal data and are never written unencrypted.
- `docs/PRODUCTION_CHECKLIST.md` re-verified: stale "known gaps" moved to resolved; hosting added
  as a launch blocker. B007 (monochrome logo) marked done; it had shipped in `web/public/brand`.

### Fixed
- The web BFF now relays each user's IP to the API (`X-KaamSathi-Client-IP`, trusted only with the
  shared `BFF_PROXY_SECRET`; `apps/core/proxy_ip.py`). Previously, web OTP requests, logins and
  sessions were throttled and audited under the web server's address. `BFF_PROXY_SECRET` is now
  required in `deploy/.env.prod`.

- **Billing** (`apps/billing`): price plans (pilot, starter, growth, business, enterprise) with
  per-organization subscriptions; subscription charges priced from the org's plan (pilot keeps the
  phase-1 terms: Rs 150/active worker, minimum Rs 3,000, placement Rs 5,000).
- New charge kinds `verification_fee`, `training_commission`, `partner_referral_fee`; partner and
  training-provider revenue is billed to the partner (`Charge.payer_partner`) — workers are never billed
  (enforced by a database constraint).
- VAT invoices: monthly draft generation from unpaid charges (`manage.py generate_invoices`, task
  `apps.billing.tasks.generate_monthly_invoices`), gap-free numbering per BS fiscal year
  (`KS-2083/84-000123`, restarting each Shrawan 1), configurable `VAT_RATE` (13%), bilingual PDF,
  manual payment recording, credit notes, void; IRD CBMS adapter stub (disabled). Employer
  `/app/billing` shows invoices and the plan; ops console `/ops/billing`. All actions audited.
- **Product analytics** (`apps/telemetry`): first-party events with a no-PII property allowlist,
  `POST /telemetry/events` (batched, throttled), server-side `track()` for registration, onboarding,
  job published, stage changes, placement, first hajiri and payroll approval; ops funnels and weekly
  retention with k-anonymity 5 (`/ops/analytics`); 400-day purge task
  (`apps.telemetry.tasks.purge_old_events`); web `lib/telemetry.ts` batching helper.
- **CI/CD**: bandit, gitleaks, trivy (filesystem + images), CodeQL, validated OpenAPI schema artifact,
  Playwright E2E + axe accessibility job on the docker-compose stack; `deploy.yml` builds and pushes
  images to GHCR, deploys staging over SSH on `main` and production on `v*` tags behind a manual
  approval with automatic rollback.
- Playwright E2E suite (`web/e2e`, `pnpm e2e`): employer, ops and passport journeys plus axe scans.
- ADRs 0001–0010 and this changelog.
- Security, trust operations, worker growth, enterprise integrations, mobility and mobile work from
  `docs/CONTRACT-EXTENSIONS.md` (staff roles + MFA, sessions, idempotency, audit hash chain, uploads
  scanning, KYB, risk flags, support cases, external work history, worker interest, matching v2,
  timesheets, org API + webhooks, notification inbox + push, foreign-employment document vault,
  KPIs/heatmap/career) — checkpointed in `fbe62da`.

## 2026-10-07 — Encryption at rest and extension skeletons (`4be518e`)

### Added
- Field-level encryption for citizenship/NID/bank/PAN numbers with blind-index hashes and key
  rotation (`apps/core/crypto.py`); production refuses to run without keys.
- Organization KYB fields, worker preferred districts / service radius.
- Skeleton apps `risk`, `support`, `experience`, `timesheets`, `integrations`, `mobility` and
  `docs/CONTRACT-EXTENSIONS.md`.

## 2026-10-07 — Ecosystem and production hardening (`1e0adeb`)

### Added
- Phase 1 completion: profile-view log, verification levels and reliability score, disputes,
  worker→employer ratings, naike crews and referral rewards, privacy export/deletion.
- Phase 2: credentials and public Skill Passport, training and shortage engine, bilingual
  appointment letters, SSF filing, compliance score, contractors, payroll payouts (bank file + wallet
  adapters), shift roster, employer analytics.
- Phase 3: partner API with consent grants and access log, verified-earnings financial profile,
  partner offers and referrals (partners carry all lending), labour-market insights with k-anonymity.
- Production: private signed document URLs, `deploy/` stack (Caddy, backups, restore drill),
  RUNBOOK and SECURITY docs, Devanagari-shaped PDFs, Android release signing.

### Fixed
- Audit log client IP can no longer be spoofed through `X-Forwarded-For`.

## 2026-10-07 — Ecosystem pre-wiring (`3b0ad20`)

### Added
- Registered ecosystem app skeletons, navigation entries and `docs/CONTRACT-ECOSYSTEM.md`.

## 2026-10-07 — Phase 1: hire, manage, payroll, ops console (`cfc6648`)

### Added
- Django API, Next.js employer portal and ops console, Flutter supervisor/worker app per
  `docs/CONTRACT.md`: job openings and candidate pipeline, employments, hajiri (attendance), leave,
  peski (advances), BS-month payroll with SSF/TDS and payslips, ops verification and matching,
  placement and subscription charges.
- `seed_demo`, 187 backend tests, Docker/compose, Makefile and CI.
