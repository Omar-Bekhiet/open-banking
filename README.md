# Open Banking gateway (ECE4307, case study 4)

One gateway lets a partner app read balances from two fake banks. It checks
customer consent, translates each bank's format into one standard format, and
logs every request. All data is made up.

| Folder | What it is | Port |
|---|---|---|
| `web` | Client: one page served by NGINX | 8080 on your laptop, 80 on AWS |
| `gateway` | Server: consent, bank adapters, audit log | 8000 |
| `bank-a` | Fake bank that replies in JSON | 9001 |
| `bank-b` | Fake bank that replies in XML, in piasters | 9002 |
| `db` | PostgreSQL tables | 5432 |

## Run it

    docker compose up -d --build

Open http://localhost:8080. To run the checks:

    python smoke_test.py

To stop it (the database starts empty next time):

    docker compose down

## Requests

All need an `X-Partner-Id` header, except `/health`, `/api/ready` and `/api/audit`.

| Request | Result |
|---|---|
| `GET /api/accounts/{bank}/{id}/balance` | 200, or 403 without consent |
| `POST /api/consents` | Give consent |
| `DELETE /api/consents` | Withdraw consent |
| `GET /api/audit` | Latest 10 requests |
| `GET /health` | This copy is running (load balancer check) |
| `GET /api/ready` | The database works too (smoke test) |

## Put it on AWS

In AWS CloudShell (us-east-1), signed in as an admin IAM user, not root:

    bash aws/setup.sh

`aws/main.yaml` describes everything it creates. Delete it all afterwards with
`bash aws/cleanup.sh`.

## Settings the gateway needs on AWS

The template sets these for you.

`DB_HOST`, `DB_PASSWORD` (from Secrets Manager) and `DB_SSLMODE=require`.
Optional: `DB_NAME`, `DB_USER`, `DB_PORT`. The bank addresses can stay unset if
the banks run in the same ECS task as the gateway.

## Simplified for the demo

The partner is only a name in a header, not a secure login, and the audit log is
open to anyone. A real system would use OAuth2 tokens and mTLS, and restrict the log.
