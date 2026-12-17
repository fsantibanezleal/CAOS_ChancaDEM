# Deploy

One deploy place per product, written in `deploy/TARGET`: for ChancaDEM it is `pages`, GitHub Pages, a static site with
every artifact committed, no secret and no server at request time (ADR-0055). The custom domain is
`chancadem.fasl-work.com` (`frontend/public/CNAME`, one canonical hostname, required on main). `scripts/check_deploy_place.py`
fails a product that carries the files of two places; a product that composes a static VPS site with a separately bounded
service declares a structured `target: vps-static+vps-service` record instead, which ChancaDEM does not need. The one-time
Pages setup (enable Actions as the source, set the domain, the DNS record, enforce HTTPS) is in
[`deploy/pages.md`](../../deploy/pages.md).

## Before a deploy

Locally: the pipeline tests, the canonical bake when the science changed (`data-pipeline/run.py`, and `run.py models`
when the engine changed), then in `frontend/` `npm run build`, `npm test` and `npm run gate`. The gate
(`caos-shell-gate`) serves `dist/` as Pages would, with no fallback, and walks every route, tab and case at five sizes, in
both themes and both languages, and requires Focus mode in the App (ADR-0070). A person reads its captures, written under
`frontend/` in `gate-output/shots`: the gate measures, it does not judge content.

The site's payload is `frontend/dist`, built by `npm run build`: it generates the contract types and checks they are current,
type-checks, bundles and materialises the routes. `frontend/scripts/copy-data.mjs` runs first (the `prebuild` step) and copies
exactly the files the index declares, so a file removed from the bake never lingers in the site.

## The deploy

Since template 0.15.019 the site is built once. The `checks` job of `.github/workflows/ci.yml` installs the web
dependencies, builds the site at the base path `/` (main refuses to build without the own-domain `frontend/public/CNAME`),
runs the unit tests and the web baseline on that build, and on `main` uploads `frontend/dist` as the Pages artifact. After
`checks` and `guards` pass on `main`, the `deploy` job calls `.github/workflows/deploy-pages.yml` in the same workflow run.
That workflow deploys the validated artifact and then runs the live check. It never installs dependencies, rebuilds,
trains, rebakes or recomputes (ADR-0069, ADR-0074). Before 0.19.001 a separate Deploy Pages run followed a successful CI
run and built the site a second time.

## The live check

`scripts/check_live.py --url <site> --sha <commit>` retries for a bounded time while the host's cache catches up and
requires: `build.json` names the pushed commit; every route (`""`, `introduction`, `app`, `methodology`,
`implementation`, `experiments`, `benchmark`) answers 200 with HTML, with and without its trailing slash; a file that does
not exist answers 404; and the artifact index answers JSON. After the deploy, the gate also runs against the deployed
origin: `npm run gate -- --url https://chancadem.fasl-work.com`.

## CI

`.github/workflows/ci.yml`, on `develop` and `main` (ADR-0074, cheap checks on committed files; no pipeline test suite, no
training stack, no bake). A `checks` job: lint, the workflow files parse, contract 2 (`check_artifacts.py`), the version, the
SDD, the notebooks (static), the README areas, animated SVGs, the deploy place, the technology table against the pinned
dependencies, the contract versions against the base, the contract catalog, the readiness document, every committed
document against its schema, and the list of rows still served by a provider (allowed on `develop`, an error on `main`); then,
in the same job, the build, the unit tests (the contract both ways, the engine parity, the artifact layer) and the web
baseline, and on `main` the Pages artifact upload. A `product-plants` job runs the planted-defect suite (`tests/adversarial`)
on `develop` when a push changes a guard. A `guards` job: base integrity, template residue, document paths, content
standards, the CI budget. A `deploy` job on `main` calls the Pages workflow. Every step runs under `bash -eo pipefail`.
`python scripts/ci_local.py` runs the same `run:` steps locally, read from the workflow.

The measurement behind this choice is the lane gate (every case is live-eligible, [architecture 03](03_the-gate.md)) and the
committed artifacts' size: `data/derived` holds 65 files, 285678 bytes (2026-10-27).
