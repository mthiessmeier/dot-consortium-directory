# DOT Consortium Directory

Zero-dependency static HTML/CSS/JS directory of FMCSA DOT drug & alcohol testing consortiums (C/TPAs) and new-authority compliance partners, built for owner-operators and small trucking fleets.

## Structure
- `data/`: Verified JSON datasets (live FMCSA Motor Carrier Census state counts, verified provider pricing, affiliate link registry, site config, nightly publishing queue & log).
- `scripts/build_site.py`: Rebuilds all static HTML pages, `sitemap.xml`, and `robots.txt` into `docs/`.
- `scripts/publish_nightly_page.py`: Pops the next queued state or guide page from `data/page_queue.json`, logs it to `data/publish_log.json`, and rebuilds `docs/`. Supports `--dry-run`.
- `scripts/verify_site.py`: Validates all JSON files, internal links across `docs/`, JSON-LD schema, and checks for placeholder text.
- `docs/`: Publishable static site ready for GitHub Pages (`/docs` branch folder) or Cloudflare Pages.

## Quick Commands
```bash
python3 scripts/build_site.py
python3 scripts/verify_site.py
python3 scripts/publish_nightly_page.py --dry-run
```

## Deploying & Swapping Affiliate Links
1. Update `base_url` in `data/site_config.json` once your GitHub Pages or custom domain URL is live.
2. Add your approved referral URLs into `tracking_url` inside `data/affiliates.json`.
3. Run `python3 scripts/build_site.py` and commit `docs/`.
