# SA8 and IA5 · Secure attendance integration

## Security architecture case

The browser requests attendance and follow-up actions over the tested deployment origin. The API verifies the account, role and class scope before accessing the database. Signed-in writes require the session and a CSRF token. The application records authorized actions and delivery outcomes with safe identifiers. The backend owns the protected configuration and encryption key.

| Asset or threat | Design decision | Verification and residual risk |
|---|---|---|
| Student roster/status or follow-up exposed outside its permitted class/role | Minimize stored fields and checks on each server request. Keep real attendance and staff notes out of classroom data. | Use fictional class and wrong-role cases. An authorized user could still misuse access or record an incorrect note. |
| Password recovered from storage | Verify Argon2id password hashes. Reset credentials using the authorized recovery process. | Review hashing and test login/expiry/logout. The host and local configuration still need access controls. |
| Browser session stolen or a forged write submitted | Use server-managed opaque sessions, HttpOnly and SameSite cookies, Secure cookies under HTTPS, and CSRF checks on writes. | Validate HTTPS certificate and expiration, inspect cookie attributes safely, confirm wrong-role and malformed request handling. |
| Shared report read or changed | Use AES-GCM with backend-held key, authenticated envelope metadata and expiry. Store the accepted envelope identifier to reject replay. | Repeat invalid, altered, expired and replay tests with safe status codes. Key theft or endpoint compromise remains outside transport/envelope protection. |
| Logs disclose secrets | Use allowlisted action, status and correlation fields. Review a staged submission for protected data. | Retain redacted requests, results and error categories. Avoid printing request credential values or copying runtime configuration. |

[Full security design](../../docs/security/security-design.md) · [Trust boundary diagram](../../docs/architecture/boundary-and-data-flow.md) · [Environment example](../../.env.example) · [OpenAPI contract](../../docs/api/openapi.json)

## Activity 1 · Five protection choices and interpretation

| Proposal | Objective and selected control | Assumption |
|---|---|---|
| Store a reversibly encrypted password | Verify the supplied password with Argon2id. Store a salted hash and support authorized reset. | An authorized administrator can reset accounts, and the password policy is explainable. |
| Attach an ordinary hash to detect malicious report changes | Authenticate the protected report with AES-GCM. A justified MAC or signature can fit a future integrity-only requirement. | Only the trusted backend receives the encryption key. |
| Put the report key into Flutter | Keep decryption on the backend and allow only authorized report requests. | The compiled client is accessible to its users. |
| Accept any TLS certificate | Validate chain and hostname against the trusted CA. | The administrator renews the local certificate and the client trusts only the controlled CA for the exercise. |
| Sign every visible status label | Use the authenticated API and auditable server state changes. | Accountability is to authorized application staff within the bounded workflow. |

**Observed.** The role model has defined permissions and the project stores a protected report configuration outside Flutter. Earlier tests recorded a successful fresh protected exchange, a failed altered envelope, a failed duplicate submission and invalidated-session rejection. The table records control choices for a design activity.

**Interpretation.** Password hashing verifies identity without preserving a recoverable password. AES-GCM has a different purpose: its recipient needs readable plaintext, and needs to know whether the ciphertext and metadata survive authentication. Using it for the report exercise supports the material's protected-exchange requirement. TLS adds protected transport and server identity, which matter even if one application's payload is already encrypted. Server-side access control still determines who can request that payload. Disclosure of the key could defeat confidentiality and forgery resistance, and disabling certificate checks would weaken server identity. Privacy also depends on what an authorized endpoint sends and records, so selective logging and data minimization remain useful.

**Recommendation.** Defend each control by its actual protection objective. Check expiration, relevant authorization and replay every time the report format or configuration changes. Carry forward the threat summary and limitations with the source. [Control selection reference](../../docs/security/activities.md)

## Activity 2 · Secure exchange review and interpretation

The sender accepts an authorized request and constructs a minimized attendance report. The receiver verifies the key version and candidate envelope, authentication tag, time window and reuse record before accepting the exchange. Attach the allowed request shape and actual status. The paired routes and data schemas are in OpenAPI. [Security test source](../../backend/tests/test_security.py)

| Controlled outcome | Recorded result |
|---|---|
| Invalid credentials or revoked session | Rejected, 401 |
| Unauthorized origin or incorrect CSRF | Rejected, 403 |
| Altered ciphertext | Rejected, 422 |
| Fresh authentic payload | Accepted, 200 |
| Replay | Rejected, 409 |
| Logout | Accepted, 200. Revoked session subsequently rejected. |
| Trusted TLS and wrong certificate trust | Separate HTTPS client accepted the local CA chain and rejected untrusted connection. |

**Observed.** Eight in-process security scenarios passed on December 3. On December 4 the HTTPS API client accepted the per-run CA, rejected the untrusted connection, observed Secure and HttpOnly cookies, and received 200 for the protected report exchange. Firefox passed 11 checks including untrusted certificate rejection, verified TLS 1.3 and an actual Flutter attendance workflow over HTTPS. The earlier failure and fix are retained. [Current exchange results](../../evidence/submission-checks/security.json) · [HTTPS API verification](../../evidence/final-evaluation/browser-verified/tls.json) · [Browser results](../../evidence/final-evaluation/browser-verified/browser/results.json) · [Prior failures](../../evidence/final-evaluation/browser-attempts/README.md)

**Interpretation.** The report exercise distinguishes authentic fresh reports from altered or repeated envelopes. The browser run independently shows that the Flutter client can reach the actual API from a protected origin and recover from an unavailable service. The temporary Firefox profile required its own explicit test CA trust. Certificate expiry, changed endpoints and changes to browser trust stores can affect a later release.

**Recommendation.** Repeat the review against the selected submission build. Check the code and configuration example for secret use, run positive and adverse cases, preserve observed status codes and confirm that safe logs contain no passwords, cookies, private keys or personal records. Report remaining deployment and participant checks in the [evidence map](../00-START-HERE/Evidence-Map.md).
