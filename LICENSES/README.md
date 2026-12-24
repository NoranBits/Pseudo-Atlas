# Versioned license transitions

The root LICENSE is always the selected license for the current edition. Its legal Change Date is effective under BUSL-1.1 regardless of CI. [RELEASES.json](RELEASES.json) records immutable source commits. The scheduled job checks registered dates and creates a separate `license/<edition>-apache-2.0` branch from the exact matured source, changing only first-party license/notice and its direct README license label. It never rewrites main, tags, or visibility. Unverified or conflicting history is blocked. The job deliberately skips private repositories to avoid Actions-minute spending; an external timed fallback is scheduled. GitHub may disable inactive public schedules.

For each owner-approved future release, run before publishing:
```sh
python LICENSES/register_edition.py prepare --edition <version> --release-date YYYY-MM-DD
# Review and commit that edition's source and LICENSE.
python LICENSES/register_edition.py register --edition <version> --release-date YYYY-MM-DD --commit <exact-edition-commit-sha>
# Review and commit the registry plus generated cron entries.
```
The date is computed from the actual planned release day plus four calendar years (February 29 fallback is February 28 in a non-leap anniversary). If publication date changes, review the candidate before release; never extend an existing issued edition's date. GitHub Actions only materializes the applicable license; publication still requires separate owner authorization.
