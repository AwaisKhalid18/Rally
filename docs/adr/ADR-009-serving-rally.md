# ADR-009 — Serving Rally: a WSGI server and static files

- **Status:** Proposed — needs sign-off by Awais and Fazeel
- **Date:** 2026-11-28
- **Decision owner:** Ali Tahir, implementing; raised because AGENTS.md §9 left hosting undecided
- **Drivers:** CON-01 (one external service), ASR-01, QA-04; AGENTS.md rule 10, ADR-008 S-03 and S-07

## Context

AGENTS.md §9 records "Hosting / WSGI server: **not decided**" as an open item, and
plan.md S16 AC1 assumes "local gunicorn" without one being chosen. Nothing forced the
question until now, because `manage.py runserver` does two jobs in development that
nothing does in production:

1. it **is** the HTTP server, and
2. it **serves `/static/`**, but only while `DEBUG = True`.

Run the project the way a deployment would, and the second job silently stops:

```
$ RALLY_DEBUG=0 python manage.py runserver 8099
  GET /sign-in/              -> 200
  GET /static/css/rally.css  -> 404
```

The pages answer and the stylesheet does not, so Rally would go live rendering as
unstyled HTML. `collectstatic` already works — `STATIC_ROOT` is configured and it
copies the file — but nothing then *serves* what it collected.

`runserver` is also explicitly not for production use: single-process, no request
limits, no hardening.

## Decision

Add two runtime dependencies, and no others:

| Package | Why this one |
| --- | --- |
| **waitress** | A pure-Python WSGI server that runs on **Windows**, which is where this project is developed and demonstrated. gunicorn does not. No compiler, no service manager, no configuration file. |
| **whitenoise** | Serves `STATIC_ROOT` from inside the application, so static files need no second server and no CDN. |

Rally is served with:

    python manage.py collectstatic --noinput
    waitress-serve --listen=0.0.0.0:8000 rally.wsgi:application

`WhiteNoiseMiddleware` goes directly after `SecurityMiddleware`, as its documentation
requires, and compresses and fingerprints files through Django's
`CompressedManifestStaticFilesStorage`.

Settings are also hardened when `DEBUG` is off: HSTS, SSL redirect, secure cookies, and
a **refusal to start** on the development `SECRET_KEY`. A deployment that forgets to set
a real key now fails loudly at boot instead of running with a key published in the
repository.

## Why this does not break the rules it looks like it breaks

**Rule 10** — "No new framework, database, external service or cross-module dependency
without an approved ADR." This is that ADR. Neither package is a framework, a database
or an external service: both run in-process, and the count of external services stays
at **one**, the email provider (CON-01).

**ADR-008 S-07** — "Same-origin only... every script, style and font is served by the
app." WhiteNoise is how that sentence becomes true in production. Without it the only
way to serve static files is a second web server or a CDN, and a CDN is what S-07
forbids.

**ADR-008 S-03** — "no CSS framework, no web fonts, no build step." WhiteNoise adds no
build step to development; `collectstatic` is a deployment command, the same one Django
has always had, and the stylesheet stays one hand-written file.

**ADR-001** — one deployable. Still one: the web app and its static files are served by
the same process, and the worker remains the same codebase run with a different command.

## Alternatives considered

| Option | Why not |
| --- | --- |
| **nginx or IIS in front** | Correct for a real deployment and still compatible with this decision, but it needs a hosting decision nobody has made, and it cannot be demonstrated on a laptop. WhiteNoise works in both places. |
| **gunicorn**, as plan.md S16 assumed | Does not run on Windows. The team develops and demonstrates on Windows, so the load test and the demo could not use it. |
| **`runserver --insecure`** | Serves static files with `DEBUG=0`, and Django's own documentation says never to use it in production. It would hide the problem rather than fix it. |
| **Commit `staticfiles/` and serve it some other way** | A build artefact in the repository, and still nothing serving it. |
| **Leave it undecided** | The app cannot be deployed. The open item has to close before a release. |

## Consequences

- Two more packages to install and keep current. Both are small, widely used and
  pure-Python.
- `collectstatic` becomes a required deployment step. It is in the README and in
  `ops/serve.ps1`.
- With `ManifestStaticFilesStorage`, a template referencing a static file that does not
  exist now fails at `collectstatic` rather than 404ing for a player. That is a
  deliberate trade: louder earlier.
- Setting `RALLY_SECRET_KEY` becomes mandatory for any non-debug run. This will break a
  careless deployment on purpose.
- The NFR-01 figure can finally be measured against a real WSGI server. The numbers in
  the S16 evidence were taken against `runserver` and should be re-taken.

## Open items

- **Where it is hosted** is still undecided; this ADR only makes Rally deployable
  anywhere that can run Python. TLS termination, the public hostname and
  `RALLY_ALLOWED_HOSTS` belong to that decision.
- **Re-run the load test** under waitress and replace the S16 figures.
