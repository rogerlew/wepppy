# Deployment and account readback

Checked December 6, 2026 UTC. Each installation resolves the exact deployment-local identity `dev-agent@example.com`. Forest and wepp.cloud keep separate account and authorization records.

| Installation | Application and account outcome |
| --- | --- |
| Forest | Serving source `41b0c57159ab5089a12b712a50c975e08da4f131`, migration `8bf54a19e326`. Account 9 holds one durable `full-feature-access` membership and the current Internal acknowledgment. |
| wepp.cloud | The protected receipt identifies running image source `601e7d34ed87133ec6c32a4d6754065e654b692e`. The host checkout is `0bd23d9811ed88bfd85d2110178acc68f48d78ea`, and the database is at migration `b730d48ae926`. Account 5750 has the ordinary User role. It signed in to the public application and acknowledged `internal-2026-10-01` on its own Profile. The application release and Root-administered grant are pending. |
| Forest1 | Serving source `29868fe65b13e3efa4d61cdd89551510706bb519`, migration `e7a1c9d204bf`. The new account 8 has the ordinary User role. The public browser completed the CAP prompt, but the login POST returned the CAPTCHA verification error. Subject-session acknowledgment, release and Admin grant remain pending. |

The two new accounts were absent before provisioning. The operator generated an independent credential on each target in its protected `docker/secrets/dev-agent.env`, created the confirmed local login through the Flask-Security datastore, and assigned its existing User role. Passwords, cookies and tokens were excluded from these receipts. Separate read-only PostgreSQL queries confirmed account identity, roles, statement records and memberships.

## Forest

The deployment parent was `17a57ad32a18706bf08ebdcf566bce45dad5af0b`. All runtime feature files in the deployed patch matched `20c01e4897df345fa7e69fdc3a7bdd830a6033cf`. The isolated PostgreSQL rehearsal ran the production Flask migration against a copy of Forest’s schema and prior group definitions. It produced ten registered groups and zero memberships in that empty-account test. The live migration added the tenth group and retained all 13 memberships and 27 prior events.

The existing Forest Compose launcher restarted WEPPcloud, rq-engine, query-engine, browse, download and D-Tale. Public web and rq-engine health returned HTTP 200. The default, batch and fork/archive worker container IDs and start times matched before and after cutover while model jobs continued.

In a genuine browser session, account 9 used its existing Admin authority to grant itself the umbrella through the normal CSRF-protected Admin route. A user token minted before that operation passed the serving RQ JWT, scope and account checks. With that same token, all nine registered feature decisions and group entitlements matched before the grant, immediately after the grant, and after replacing the nine temporary individual grants. The final database readback showed one permanent umbrella for account 9 and all four other-account memberships retained. The immutable grant event recorded actor 9 and subject 9. Verification completed at 04:08:28 UTC.

Forest’s operator evidence is under `/var/tmp/wepp-feature-rollout.ZEY8Go01`, including the targeted pre-migration backup, migration and worker readbacks and sanitized decision comparisons. To revoke the new authority, an authenticated Admin removes the single umbrella membership in Admin → Feature Access. To restore the exact preceding nine-grant state, record the nine direct grants before removing the umbrella. For an application rollback, revert the scoped deployment commit and reload the same six consumers. Keep the additive definition and audit history.

### Forest service recovery on December 6

At 04:38 UTC, Docker recorded removal of the serving containers. By 04:49:51 UTC, 26 services were running on their previous image references and both Go build helpers had exited successfully. Forest served the same application commit, `41b0c57159ab5089a12b712a50c975e08da4f131`. Both WEPP executables matched their revision 3 sidecars. PostgreSQL recovered on `docker_forest-postgres-ssd`. A database readback confirmed migration `8bf54a19e326` and the existing durable membership.

The first restart resolved Redis to an older checkout. The operator corrected the launcher to mount `/home/workdir/wepppy-eu-run-recovery/.docker-data/redis` and the prior PostgreSQL backup directory at `/home/workdir/wepppy-eu-run-recovery/.docker-data/postgres-backups`. At 04:48:55 UTC Redis replayed the prior base and incremental files from AOF generation 77. The batch queue then held two queued jobs, two deferred jobs and four entries in the started registry.

All six default, four batch and one fork/archive RQ workers registered under their new container hostnames. A Palouse scenario and a catalog job began running. Public proxy health, rq-engine health, the web home page, the Palouse guide and the revision 3 release notes passed HTTP 200 and content checks. The sanitized host receipt is `/var/tmp/wepp-feature-rollout.ZEY8Go01/forest-incident-recovery-receipt.json`. The study owner reconciles individual interrupted scenarios separately.

## Production release and grant

Production’s account database on wepp1 serves the wepp.cloud deployment. wepp2 and wepp3 are worker hosts. A separate release tree, `f7394f4da03b69320af2221b59c302267352cef1`, applies only the 16 feature paths to the clean production predecessor. It excludes the Palouse release.

The wepp1 Docker filesystem had 1.4 GiB free and zero build cache. Its active common image is 7.48 GB and contains individual 2.1 GB and 1.62 GB layers. Its installed full deployment plan builds eight services. The canonical build uses `--no-cache`. The second filesystem has 205 GiB free, but Docker uses the first. The protection and rollback status of existing images precludes treating their reported reclaimable space as available build space.

The installed wepp2 and wepp3 build-only plans have 206 GiB and 39 GiB of Docker space. They cover the common worker and WEPPcloudR images, or the dedicated worker image, respectively. Neither covers the complete wepp1 image selection. The supported off-host import requires a complete, matching source receipt. The targeted web plan covers only WEPPcloud and rq-engine and currently fails closed for common-image activation. [Production deployment policy](../../../infrastructure/production-deployment-policy.md) · [Source-host receipt requirements](../../../infrastructure/dependency-security-evidence.md#reusing-a-source-hosts-retained-images)

At 04:59 UTC, after separate operator-authorized space recovery, wepp1 had 48.3 GiB available. The operator retained and read back a five-table backup under `/geodata/feature-access-release.ax1tvcue`. The canonical retained build rejected the feature-only commit before building images or fencing queues with `Publication source is not current remote master`. The gate requires the exact current remote master SHA and its successful governance workflow. Remote master at the time was `bb8d33dff52803f96f0892993e8e45ce9908f618`; its 307-file difference from the production checkout included Palouse model binaries and a preset. The operator restored the original checkout. Readback confirmed the preceding web image `sha256:bb040b9e27f1584f2b862ec067704c4ed63e6ce4e5bbe8c82adb93a8d60a50d0` and preceding migration. A future integrated production release needs operator approval for its full contents. [Trusted publication and release](../../../standards/integration-history-governance.md#trusted-baseline-and-release)

The owner deferred production activation and the permanent grant to the next planned integrated wepp.cloud release. Include account 5750 in that release’s post-migration readback. The production baseline authorizes this page and its membership transaction through the Root role. After the release and migration, a genuinely signed-in production administrator with Root can select **dev-agent@example.com → Full feature access → Add membership**, enter the automation purpose and leave expiry blank. Recheck the subject’s Profile and effective access with an existing user token. The current account has no production grant. [Production Admin → Feature Access](https://wepp.cloud/weppcloud/admin/feature-access)

## Forest1 and other installations

Forest1 serves a separately configured, older common image. A feature-only transplant conflicts in the authorization schema, Admin route, Profile template and web adapter. Its migration graph also predates account identity, notifications and additional group migrations. Reusing the new migration ID with a different predecessor would misrepresent the installed schema on a future normal upgrade. Its targeted web deployment omits additional authorization consumers. The web container lacked the documented internal CAP verification URL. A read-only request from the container could not connect to the public-host fallback, while the internal CAP service responded. Resolve the baseline port and migration graph, validate the public login and deploy through its installed homelab preset before granting the account. [Homelab deployment reference](../../../infrastructure/homelab-tailscale.md)

For other installations that provision this account, use the ordinary authenticated Admin grant followed by the subject’s own Profile acknowledgment. No Kubernetes rollout or cluster account was verified from this environment.

## Production deployment disk recovery

On December 6 the operator moved two November 14 evidence bundles from the wepp1 root filesystem to the owner-private NAS directory `/geodata/wc1/.deployment-evidence/wepp1`. Each contained 89 files (23,571,693,902 and 23,571,593,714 bytes). Full SHA-256 and metadata comparisons passed on both copies before replacing the original directories with links. The original paths still resolve. The host retains both per-file manifests and the completion receipt under `~/.local/state/wepp1-reclaim-_ad9bgj8/`.

Two November 18 rollback image archives already existed on the NAS. Their SHA-256 digests matched the original transfer manifest before replacing the root-resident copies with links. The measured increase in available root space across recovery was 51,159,576,576 bytes, from 1.38 to 49.03 GiB at 04:56 UTC. Docker's serving images, volumes and swap were outside the recovery. The longer-term plan is to migrate `/workdir` to `/ssd1`. [Production deployment policy](../../../infrastructure/production-deployment-policy.md)
