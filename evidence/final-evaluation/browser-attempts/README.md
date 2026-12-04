# Protected browser verification attempts

Checks IA5-02, IA6-U1 and E3-01 exercised the existing Flutter release on Windows 11 using an isolated SQLite database with one fictional class and 12 learners. The release bundle fingerprint starts with `464f24bcc11e`. Firefox 159.0 was supplied by Playwright 1.65.0. JSON records use UTC timestamps. The course display timezone is Asia/Manila.

| Attempt | Expected result | Actual observation | Disposition |
|---|---|---|---|
| December 3 installation policy | A clean browser rejects an untrusted issuer, and a dedicated profile accepts the configured test CA | The negative check passed. The protected document still failed issuer verification. | Use profile-local trust. [Original attempt](../browser/failure.json) |
| December 4, 21:15 sandboxed smoke test | The Firefox tab opens `about:blank` | Firefox's content subprocess failed with Windows `SpawnTarget` error -2147024809. | Subsequent browser verification used the approved command execution context with the browser's normal process sandbox. |
| December 4 automation policy | The Playwright profile loads the project CA through its automation policy preference | The protected document still failed issuer verification. | Seed only the per-run CA in the new profile's NSS database before launch. [Retest](2026-12-04-automation-policy-failure.json) |
| December 4 profile trust and dropdown | TLS validates, and the browser selects the third finalized absence | The browser reported TLS 1.3 from the project CA. The “Absent” option was exposed as a menuitem and the original text locator timed out. | Select the accessible menuitem by role and name. [Trial](2026-12-04-menuitem-selector-failure.json) · [Observed menu semantics](2026-12-04-menuitem-selector-semantics.json) |
| December 4 follow-up form | The supervisor records an intervention follow-up | Ten browser checks passed, including protected attendance, reporting, faults and role validation. The supervisor acknowledged the case. The programmatic form fill left Flutter's note empty and the follow-up request did not start. | Click the field and send sequential keyboard input before submitting. [Trial](2026-12-04-follow-up-input-failure.json) · [Observed validation](2026-12-04-follow-up-input-failure.png) |

The final procedure uses `python -m scripts.evaluate --output-dir evidence/new-evaluation` from a prepared repository. Use a new output folder for each run. [Controlled deployment instructions](../../../deployment/README.md)
