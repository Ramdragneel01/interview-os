# Operations

## Runtime Safety

- Restrict allowed hosts with `INTERVIEW_OS_ALLOWED_HOSTS`.
- Control payload sizes with `INTERVIEW_OS_MAX_PAYLOAD_BYTES`.
- Enable HSTS behind TLS with `INTERVIEW_OS_ENABLE_HSTS=true`.

## Interview Lifecycle

1. Create interview kit.
2. Start candidate session.
3. Add scored response records.
4. Finalize session and capture recommendation.

## Data Durability

SQLite data path is controlled by `INTERVIEW_OS_DB_PATH`. Use regular backups/snapshots in production.
