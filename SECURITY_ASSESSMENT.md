# NetPulse security assessment: Hands-on 9

The initial FastAPI/React workspace had no authentication or authorization.
This assessment does not cover the separate Django exercise.

| Area | Status | Controls and limitations |
| --- | --- | --- |
| Authentication | Implemented | Argon2 hashes, generic login failures and signed 30-minute HS256 tokens with required subject, issued-at and expiry. Active users are checked in the database on each request. |
| Authorization | Implemented | Reads require an active user; device registration and status updates require the current admin role. Health, login and local documentation remain public. |
| Validation | Improved; review ongoing | Pydantic checks device type, status, IPv4, nonblank bounded names/IDs and pagination. Validation responses omit submitted input. Review constraints as new fields are added. |
| SQL queries | Protected in reviewed paths | SQLAlchemy expressions bind values rather than interpolating user input. Search retains `LIKE` wildcard semantics. |
| XSS | Protected in reviewed views | React renders device and alert values as JSX text; no unsafe HTML rendering was found. Continue reviewing new views. |
| Error handling | Improved; review ongoing | Generic credential and permission errors, safe known device errors, and validation responses without input. Unexpected exceptions are logged with stack traces; do not include secrets in exception messages. |
| Secrets | Local control; deployment review needed | A random signing key is generated locally when absent; `.env` is ignored. The demo passwords must be supplied locally. Deployment requires secure secret distribution and HTTPS. |
| Logging | Review ongoing | Structured logs avoid request bodies and query strings and mask certain exact top-level keys. The redactor does not cover nested values, arbitrary keys, URL paths or exception text; never log secrets. |
| CORS | Restricted | Only localhost and 127.0.0.1 on port 5173 are allowed, with required methods and headers. CORS is not an authorization control. |
| Security headers | Implemented | Responses include nosniff, DENY and strict-origin-when-cross-origin. |

The simulated probe reads the device and does not change devices or create
alerts. Local HTTP, MFA, refresh tokens, revocation, password reset and
production rate limiting remain limitations.

The step 1 baseline was 30 backend tests passed with one Starlette/httpx
deprecation warning. The local database was backed up before adding the users
table; at that point all 20 devices and 6 alerts matched the backup. Counts are
local observations, not fixed requirements.

Final verification: 38 backend tests passed with the same deprecation warning;
the frontend build succeeded. Both demo logins and safe profiles returned 200,
missing/invalid tokens returned 401, and a viewer write returned 403. Repeated
seeding skipped existing accounts. Browser automation verified both role
controls, logout, refresh and a 390-pixel viewport. The local database retained
20 devices and 6 alerts and contained 2 active demo users. Admin writes were
tested in an isolated database, not against the local inventory.

An additional live API run against a temporary isolated database verified admin
registration (201) and status update (200), plus viewer-write 403 and missing
token 401. The local devices and alerts still matched the pre-auth backup.
Browser automation also simulated 403 and 401 responses: 403 retained the
session and showed a permission error, while 401 returned to the login screen.
