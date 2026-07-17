# Security Notes

## Data boundary

- This repository uses synthetic warehouse documentation, inventory records, and evaluation queries.
- No confidential, customer, employee, or production company data is included.

## Secrets

- API keys and JWT secrets are stored only in local `.env` files.
- `.env` files are ignored by Git; `.env.example` files contain placeholders only.
- Docker images do not contain API keys. Compose reads runtime values from `backend/.env`.
- Do not paste keys into source files, screenshots, logs, issues, or commits.

## AI provider controls

- Gemini is the default provider.
- OpenAI is disabled by default through `ALLOW_OPENAI=false`.
- `OPENAI_API_KEY` is blank and not required.
- OpenAI requests are rejected unless the provider, allow flag, and key are all explicitly configured.

## Application access

- Backend APIs use JWT authentication.
- The Angular frontend applies route guards and role-aware navigation.
- Backend role checks remain the security boundary; hiding a frontend button is not authorization by itself.
- Demo credentials are intended only for isolated local portfolio testing and must not be reused in production.

## Production hardening checklist

- Replace demo credentials and `JWT_SECRET` with managed secrets.
- Restrict CORS to the deployed frontend origin.
- Enable TLS at the ingress or reverse proxy.
- Add request throttling, audit logging, key rotation, and centralized monitoring.
- Apply MongoDB authentication, network isolation, backups, and least-privilege users.
- Scan dependencies and container images before deployment.
