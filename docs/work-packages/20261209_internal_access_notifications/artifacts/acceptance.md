# Internal access HTTP and SMTP acceptance

On 2026-12-09 at 21:10 UTC, three real HTTPS actions produced three recipient inbox items and three SMTP messages. A separately signed-in administrator and another account each saw an empty inbox. The recipient's unread count matched the number of visible items at every stage. The [stage results](acceptance-results.json) show the opt-out, re-enable and duplicate outcomes.

The actual grant and removal messages contained the administrator's reason in their text and HTML parts. The removal reason included an ampersand and literal angle brackets. The decoded text and rendered HTML preserved both. The acceptance receipt identified the current statement version and arrived while the membership preference was off. All three messages addressed only the affected account and the links used the configured synthetic origin.

## Reproduce

Run the [probe](acceptance_probe.py) in a WEPPcloud container with the candidate source at `/workdir/wepppy`, a writable scratch directory at `/visual`, and a Docker-internal fixture network. Provide a disposable PostgreSQL 16 database named `access_visual` owned by `visual` on service `postgres`, a disposable Redis service on `redis`, and synthetic application secrets. Use `SQLALCHEMY_DATABASE_URI=postgresql://visual@postgres/access_visual`, `REDIS_HOST=redis`, and the test deployment profile. The script checks the database identity, creates its own schema and account sessions, and removes those resources after execution.

    docker exec -w /workdir/wepppy -e PYTHONPATH=/workdir/wepppy access-visual-web python docs/work-packages/20261209_internal_access_notifications/artifacts/acceptance_probe.py

The probe configures Flask-Mail to use a loopback SMTP receiver before initializing the application. It submits CSRF-protected requests over HTTPS to the ordinary admin membership, acknowledgment and Profile preference routes. The capture code parses the multipart message delivered over SMTP and exports decoded HTML to `/visual/acceptance` for the browser screenshots. Only aggregate evidence and screenshots are retained. Native inbox clients and public relay delivery are outside this local qualification.

The isolated container used image `wepppy-grype-candidate:cc335e36555a` and the task worktree on top of commit `1283f92393da9745fe08502e0e1d8db5d18a02ab`. The feature changes were present as working-tree edits.
