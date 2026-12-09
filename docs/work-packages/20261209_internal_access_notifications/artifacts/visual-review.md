# Profile, inbox and transactional email visual review

Reviewed 2026-12-09 at 21:11 UTC in Chromium. The screenshots show production route and template output from an isolated WEPPcloud application with synthetic accounts. Each new email image comes from the HTML part of a message delivered to the fixture SMTP server. The comparison email uses the existing password-reset template. All images use the default light theme. Native Outlook and other email clients were outside this browser review.

## Screenshots

| Surface | Desktop | Mobile |
| --- | --- | --- |
| Profile | [First viewport](screenshots/profile-overview.png) · [Full page](screenshots/profile-1366.png) | [Full page](screenshots/profile-390.png) · [Notification preference](screenshots/profile-notifications-390.png) |
| Administrator’s membership decision | [Form](screenshots/admin-1366.png) | [Form](screenshots/admin-390.png) |
| Recipient’s inbox | [Three messages](screenshots/inbox-1366.png) | [Three messages](screenshots/inbox-390.png) |
| Password reset, existing reference | [Email](screenshots/reference-980.png) | [Email](screenshots/reference-390.png) |
| Group addition | [Email](screenshots/added-980.png) | [Email](screenshots/added-390.png) |
| Statement acceptance | [Email](screenshots/accepted-980.png) | [Email](screenshots/accepted-390.png) |
| Group removal | [Email](screenshots/removed-980.png) | [Email](screenshots/removed-390.png) |

## What was checked

The Profile's cards share the same heading treatment, padding and left alignment. At 1366 pixels the contents list sits to the right of the cards and remains 16 pixels from the top after a keyboard jump to Notifications. At 390 and 320 pixels it appears above the cards. Every link matches a visible heading on both a PowerUser account and an ordinary account. The notification checkbox sits beside its wrapping label. The administrator's reason field keeps its disclosure directly below the input on both form widths.

The email reviewer compared the wordmark, heading, group reason, primary action, fallback link and gutters with the password reset. All four messages use a 600-pixel card at a 980-pixel viewport, a 366-pixel card at 390 and a 296-pixel card at 320. The addition and removal preserve the administrator's explanation, including literal angle brackets. The acknowledgment version reads in full. None of the tested surfaces produced horizontal document scrolling. [Browser measurements](layout-measurements.json)

The first pass found a stacked membership checkbox, a 17-pixel Profile overflow at 320, an 85-pixel admin form overflow at 390 and a broken line in the statement version. The linked captures were regenerated after fixing the controls, grid, optional date fields and receipt wording.

## Reproducing the captures

Run the fixtures inside the development WEPPcloud image with the candidate checkout mounted at `/workdir/wepppy`, the native `/workdir/wepppyo3` dependency available and a writable host temporary directory mounted at `/visual`. Use a private Docker network, with no published ports, containing a PostgreSQL 16 container named `postgres` on that network and Redis 7 named `redis`. Use database `access_visual` and role `visual` on that disposable PostgreSQL instance. Set `WEPPCLOUD_DEPLOYMENT_PROFILE=test`, `SQLALCHEMY_DATABASE_URI=postgresql://visual@postgres/access_visual`, `REDIS_HOST=redis`, `DOMAIN=wepp.example.test`, an empty `SITE_PREFIX` and fixture values for `SECRET_KEY` and `SECURITY_PASSWORD_SALT`. The scripts refuse a different database URI.

From the root of the candidate checkout in the image, run both scripts. The acceptance probe starts its own loopback SMTP listener. The Profile fixture exports the signed-in pages and the password reset template.

```bash
artifacts=docs/work-packages/20261209_internal_access_notifications/artifacts
python "$artifacts/render_profile_fixture.py"
python "$artifacts/acceptance_probe.py"
```

On the host, supply the shared temporary directory and the output directory. The browser loads the checkout's static assets, including the normal built Pure CSS vendor assets. Set `CHROMIUM_EXECUTABLE` to the local Chromium binary if Playwright uses a separate browser cache.

```bash
artifacts=docs/work-packages/20261209_internal_access_notifications/artifacts
python "$artifacts/capture_layouts.py" "$fixture_output" "$artifacts/screenshots" \
    profile profile-basic admin reference added accepted removed inbox
```
