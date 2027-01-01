# GomboTech — Portfolio of Anand Jaiswal

[![CI](https://github.com/anandgombo/gombotech-portfolio/actions/workflows/ci.yml/badge.svg)](https://github.com/anandgombo/gombotech-portfolio/actions/workflows/ci.yml)

Personal portfolio of **Anand Jaiswal** (brand: **GomboTech**) — Full-Stack Developer | AI Engineer | Microsoft Dynamics 365 Developer.

**Live:** https://gombotech-portfolio.onrender.com · **GitHub:** https://github.com/anandgombo

![GomboTech portfolio home page](static/img/projects/gombotech-portfolio.jpg)

Built with Django 5.2 LTS, Django REST Framework, PostgreSQL (SQLite locally), hand-written CSS and vanilla JS — no front-end framework or build step. Server-rendered HTML with SEO metadata, sitemap, robots.txt, JSON-LD Person schema, a secured contact form and a live GitHub dashboard.

## Features

- Premium responsive single-page portfolio: hero, about, technical skills, Microsoft Dynamics 365, projects, live GitHub dashboard, Microsoft Learn, education, resume, contact
- Dark / light theme (saved to localStorage, respects OS preference)
- Accessible: skip link, focus styles, 44px touch targets, `prefers-reduced-motion`, WCAG AA contrast in both themes, 12px minimum for UI text
- **Microsoft Dynamics 365 section**: Finance & Operations, Supply Chain, Finance, Procurement & sourcing, Inventory, Product information management, Lifecycle Services, X++ fundamentals, Visual Studio & SSRS, a multi-site manufacturing case study, and the 170+ Microsoft Learn badges (shown only while the count is marked verified). Presented as learning and project-based knowledge, not client experience
- **Live GitHub dashboard** (`GET https://api.github.com/users/anandgombo/repos` plus a public contribution-calendar mirror): public repositories, descriptions, languages, stars, forks, last push dates, contribution heatmap, language filter chips and profile statistics — all from real API data, cached for an hour with a 7-day stale fallback and a 5-minute back-off when GitHub is unreachable or rate-limited. Nothing is hard-coded: when the API has never been reachable the section shows a plain link to the profile instead
- Interactive project cards with screenshots (bundled `static/img/projects/<slug>.jpg` or an uploaded image, else a drawn motif) and a native `<dialog>` detail view (technologies, modules/features, honest status labels, links only when set)
- Project showcase covers 15 projects, **all live** with verified repo + live demo links: LEMON CODE, LEMON ERP, TodoFlow, AI Resume Analyzer, AI Customer Support Chatbot, this portfolio, and nine Django demo apps (Gombo AI, AI Job Search Automation, Django E-Commerce Platform, ERP Management System, Supermarket Management System, Banking Management System, Hotel Management System, College Management System, Exam Seating Management System)
- Project filters: status and technology chips (built from published projects only) refine the grid, announce the visible count via a live region, and offer a Clear filters button; the bar is hidden without JavaScript so every card stays visible
- Resume section with inline PDF preview, download and "last updated" date; PDF generated only from verified facts
- Contact form: server-side validation, signed timestamp token (minimum fill time), honeypot, per-IP rate limiting, optional SMTP delivery, messages always stored in admin
- Microsoft Learn badges shown only when the badge count is marked verified in admin
- Django admin for all content: site profile, skill categories (with inline skills), projects, learning items, education, resumes, contact messages
- REST API (read-only): `/api/v1/profile/`, `/api/v1/projects/`, `/api/v1/skills/`, `/api/v1/learning/`, `/api/v1/education/`, plus `/api/v1/projects/<slug>/status/` (a server-side readiness check of the project's Render URL, so the project dialog can show "demo server is starting up" while a sleeping free instance boots)
- Security headers middleware (CSP, Permissions-Policy), `nosniff`, referrer policy, COOP, X-Frame-Options
- SEO: canonical, Open Graph, Twitter cards, JSON-LD, `/sitemap.xml`, `/robots.txt`, `site.webmanifest`, raster icons and OG cover
- Health check at `/healthz/`

## Quick start (local)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env        # optional for local; defaults work
python manage.py migrate
python manage.py seed_portfolio   # idempotent; syncs projects, preserves other admin edits
python manage.py createsuperuser
python manage.py runserver
```

Open http://127.0.0.1:8000/ — admin at http://127.0.0.1:8000/admin/

Local uses SQLite (`db.sqlite3`) and console email. Set `DATABASE_URL` for PostgreSQL.

## Content management

Everything public is edited in `/admin/` without touching code:

| Model | What it controls |
| --- | --- |
| Site profile | Name, brand, headline, hero/about text, email, GitHub/LinkedIn/Microsoft Learn URLs, badge count (+ "Badge count verified" checkbox), SEO title/description |
| Skill categories (+ inline skills) | Category cards and skill descriptions (no percentages) |
| Projects | Title, tagline, description, technologies (comma-separated), highlights (one per line), status (In Development / Completed / Live / Concept), motif, year, repo URL, live URL, demo username, demo password, screenshot, featured, published, order |
| Learning items | Microsoft Learn / Power Platform / Azure & AI focus cards, optional credential URL and badge image |
| Education | Degree, institution, period label or status label, description (no marks/CGPA) |
| Resumes | Upload a PDF (max 5 MB). Mark one active; its `updated_on` date is shown on the site |
| Contact messages | Stored submissions with read flag and email delivery status |

`python manage.py seed_portfolio --refresh-resume` regenerates the baseline resume PDF from verified facts.

`seed_portfolio` runs on every deploy. It creates the profile, skills, learning items, education and resume only when they are missing (admin edits are kept), while the **projects** list is synced from `PROJECTS` in the command so the live links and public demo logins always match the current deployments. Demo accounts are throwaway logins created by each project's own seed data and are shown on the project card and in the detail dialog.

## Tests

```powershell
.\.venv\Scripts\python.exe manage.py test portfolio
```

97 tests cover home rendering, the GitHub dashboard (payload normalisation, fork filtering, http(s)-only homepage links, Sunday-first heatmap grouping, fresh cache, stale fallback, negative-cache back-off, live and fallback rendering), the Dynamics 365 section, project filter helper and filter bar markup (published-only statuses/technologies, hidden-by-default bar, card data attributes, single-status and empty cases), honest content gating (unverified badge hidden, unpublished items hidden, JSON-LD escaping), custom 404, resume preview/download and single-active invariant, robots/sitemap/healthz, security headers, admin pages, models, API, project sync and demo-login display (card, detail dialog, API), the live-demo readiness probe (status-code mapping, caching, self-host guard) and its dialog note, seed idempotency, and the contact form (validation, token timing/expiry/tampering, honeypot, message length/links, rate limiting, email success/failure).

## Environment variables

See `.env.example`. Key ones: `DEBUG`, `SECRET_KEY` (32+ random chars required when `DEBUG=False`; Render's generated 44-char value is fine), `ALLOWED_HOSTS`, `SITE_URL`, `CSRF_TRUSTED_ORIGINS`, `DATABASE_URL`, `SERVE_MEDIA`, `CONTACT_*`, `EMAIL_*`, `TRUST_X_FORWARDED_FOR` (only enable behind a proxy you control).

When `DEBUG=False`, settings enforce HTTPS redirect, secure cookies, HSTS (preload off by default) and hashed/compressed static files via WhiteNoise.

## Deployment

Included: `Dockerfile`, `.dockerignore`, `render.yaml` (Render blueprint: free web service + free PostgreSQL), `.env.example`, `requirements.txt`, `.gitignore`.

### Option A — Render (free tier)

1. Push this repository to GitHub.
2. Render dashboard → New → Blueprint → pick the repo (uses `render.yaml`), or create a Web Service + PostgreSQL manually with:
   - Build: `pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate --noinput && python manage.py seed_portfolio`
   - Start: `gunicorn gombotech.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --timeout 60`
   - Health check path: `/healthz/`
3. Set `SITE_URL` to your `https://<service>.onrender.com`, and `ALLOWED_HOSTS` / `CSRF_TRUSTED_ORIGINS` to the same host (HTTPS).
4. Run `python manage.py createsuperuser` in the Render shell, then update content in admin.

Free-tier caveats: the web service sleeps after ~15 minutes idle and the first request while it boots gets Render's 502 Bad Gateway page for 1-3 minutes; the free PostgreSQL instance expires after ~30 days; the filesystem is ephemeral, so an uploaded resume PDF in `/media` is lost on redeploy — the seed step regenerates the baseline PDF from `portfolio/documents/` on each deploy, and you can re-upload in admin (or attach a persistent disk on a paid plan). Render provides HTTPS automatically.

### Option B — Docker anywhere

```bash
docker build -t gombotech-portfolio .
docker run -p 8000:8000 -e DEBUG=False -e SECRET_KEY=<32+ random chars> -e SITE_URL=https://your.domain -e ALLOWED_HOSTS=your.domain gombotech-portfolio
```

## Project structure

```
gombotech/            settings, urls, wsgi/asgi
portfolio/            models, admin, forms, views, services, api, github, sitemaps, middleware, resume_builder
portfolio/management/commands/seed_portfolio.py
portfolio/documents/  baseline resume PDF generated from verified facts
portfolio/tests/      test suite
templates/            base.html, 404.html, portfolio/home.html + partials (hero, about, skills, dynamics, projects, github, learning, education, resume, contact)
static/               css/main.css, js/main.js, fonts (self-hosted OFL), img (incl. projects/ screenshots), site.webmanifest
.github/workflows/    ci.yml (checks, tests, production build step), keep-alive.yml (pings demo services every 10 minutes)
```

## Continuous integration

`.github/workflows/ci.yml` runs on every push to `master` and on pull requests: Django system check, `makemigrations --check --dry-run`, the full `portfolio` test suite, and the same production-mode build commands Render runs (`collectstatic`, `migrate`, `seed_portfolio`) with `DEBUG=False`.

## Optional: higher GitHub API limit

The dashboard works without any token (60 requests/hour per IP, cached for an hour). For 5,000 requests/hour, set a read-only environment variable `GITHUB_TOKEN` on the host — it is only sent to `api.github.com` and never reaches the browser. Without it, the stale copy or the profile-link fallback is used.

## Honesty notes

- All 15 seeded projects are live deployments on Render; each card links to its GitHub repository and live URL. Nothing is fabricated: the links and demo logins are checked against the running services. The screenshots in `static/img/projects/` were captured from those pages.
- Nine of them are Django demo apps, each in its own repository (`anandgombo/<slug>`) on a free Render web service with a `/healthz/` endpoint that seeds a demo account on deploy. Render's free plan sleeps after inactivity, so the first visit can take up to a minute to wake.
- Demo credentials shown on the site are public, throwaway demo accounts (LEMON CODE `admin` / `Lemon-Demo-KMSJPEAf`, LEMON ERP `admin` / `LemonERP@2026`, TodoFlow `demo` / `TodoFlow@2026`, the nine demo apps `demo` / `Demo@2026`). Projects without a login say so instead.
- The "170+" Microsoft Learn badge claim is shown only while **Badge count verified** is ticked for the site profile; untick it in admin to hide the number everywhere.
- GitHub numbers (repositories, stars, forks, contributions) are never typed by hand — they come from the live API and the section falls back to a profile link when the API is unavailable.
- No employment history, marks or CGPA are invented.

## License

[MIT](LICENSE) © Anand Jaiswal
