# Forum-Project-Stage-CC

[![API CI](https://github.com/ITA-Dnipro/PL4855/actions/workflows/api.yml/badge.svg?branch=develop)](https://github.com/ITA-Dnipro/PL4855/actions/workflows/api.yml)
[![codecov](https://codecov.io/gh/ITA-Dnipro/PL4855/branch/develop/graph/badge.svg)](https://codecov.io/gh/ITA-Dnipro/PL4855)
[![Dependabot](https://img.shields.io/badge/dependabot-enabled-025E8C?logo=dependabot)](.github/dependabot.yml)

Forum Project Stage CC Template Repo

**Project Vision Statement:**

*"Empowering Innovation: Bridging Startups and Investors for Ukraine's Economic Growth"*

**Overview:**

In the dynamic world of entrepreneurship, the path from a transformative idea to a successful venture is often complex and challenging. Our WebAPI application, developed using the Django Rest Framework, is designed to be a cornerstone in simplifying this journey. We aim to create a robust and secure digital platform that caters to two pivotal groups in the business ecosystem: innovative startups with compelling ideas and forward-thinking investors seeking valuable opportunities.

**Goals:**

1. **Fostering Collaborative Opportunities:** Our platform bridges startups and investors, enabling startups to showcase their groundbreaking proposals and investors to discover and engage with high-potential ventures.

2. **Seamless User Experience:** We prioritize intuitive navigation and interaction, ensuring that startups and investors can easily connect, communicate, and collaborate.

3. **Secure and Trustworthy Environment:** Security is at the forefront of our development, ensuring the confidentiality and integrity of all shared information and communications.

4. **Supporting Economic Growth:** By aligning startups with the right investors, our platform not only cultivates individual business success but also contributes significantly to the growth and diversification of Ukraine's economy.

**Commitment:**

We are committed to delivering a platform that is not just a marketplace for ideas and investments but a thriving community that nurtures innovation fosters economic development, and supports the aspirations of entrepreneurs and investors alike. Our vision is to see a world where every transformative idea has the opportunity to flourish and where investors can confidently fuel the engines of progress and innovation.

![image](https://github.com/mehalyna/Forum-Project-Stage-CC/assets/39273210/54b0de76-f6e3-4bf3-bf38-fb5bf1d1d63d)



## Database Schema

The initial database schema is designed for PostgreSQL and follows
relational database normalization principles.

It consists of seven core tables: users, startup profiles, investor
profiles, projects, saved projects, industries, and locations.

The schema supports user roles, startup and investor profiles,
project management, and investment opportunity tracking.
Messaging and notifications are planned for future sprints.

### Entity Relationship Diagram (ERD)

![Database Schema](docs/database-schema.png)



### Basic Epics

0. **As a user of the platform**, I want the ability to represent both as a startup and as an investor company, so that I can engage in the platform's ecosystem from both perspectives using a single account.

   - Features:
     - implement the functionality for users to select and switch roles.

2. **As a startup company,** I want to create a profile on the platform, so that I can present my ideas and proposals to potential investors.
   
   - Features:
     -  user registration functionality for startups.
     -  profile setup page where startups can add details about their company and ideas.

3. **As an investor,** I want to view profiles of startups, so that I can find promising ideas to invest in.
   
   - Features:
     -  feature for investors to browse and filter startup profiles.
     -  viewing functionality for detailed startup profiles.

4. **As a startup company,** I want to update my project information, so that I can keep potential investors informed about our progress and milestones.
   
   - Features:
     -  functionality for startups to edit and update their project information.
     -  system to notify investors about updates to startups they are following.

5. **As an investor,** I want to be able to contact startups directly through the platform, so that I can discuss investment opportunities.
   
   - Features:
     -  secure messaging system within the platform for communication between startups and investors.
     -  privacy and security measures to protect the communication.

6. **As a startup company,** I want to receive notifications about interested investors, so that I can engage with them promptly.
   
   - Features:
     -  notification functionality for startups when an investor shows interest or contacts them.
     -  dashboard for startups to view and manage investor interactions.

7. **As an investor,** I want to save and track startups that interest me, so that I can manage my investment opportunities effectively.
   
   - Features:
     -  feature for investors to save and track startups.
     -  dashboard for investors to manage their saved startups and investment activities.

### Additional Features

- **Security and Data Protection**: Ensure that user data, especially sensitive financial information, is securely handled.
  
- **User Feedback System**: Create a system for users to provide feedback on the platform, contributing to continuous improvement.

- **Analytical Tools**: Implement analytical tools for startups to understand investor engagement and for investors to analyze startup potential.

### Agile Considerations

- Each user story can be broken down into smaller tasks and developed in sprints.
- Regular feedback from both user groups (startups and investors) should be incorporated.


## Password reset API

### Request a reset link

`POST /api/auth/password-reset/` (no authentication required)

```json
{ "email": "user@example.com" }
```

| Status | When |
| --- | --- |
| `200` | The email is valid. The response is the same whether or not the account exists. |
| `400` | The email is missing or has an invalid format. |
| `429` | More than 5 requests per hour from one IP address or for one email. |

Response `200`:

```json
{ "detail": "If the email exists, you will receive reset instructions." }
```

If the account exists, the user receives an email with this link:

```text
{FRONTEND_URL}/reset-password?uid=<uid>&token=<token>
```

- `uid` is the user ID encoded in base64.
- `token` is valid for 1 hour and stops working after the password is changed.

Settings in `project/settings.py`: `FRONTEND_URL`, `PASSWORD_RESET_TIMEOUT` and
`DEFAULT_THROTTLE_RATES` (`password_reset` is the limit per IP address,
`password_reset_email` is the limit per email). `FRONTEND_URL` can be set with an
environment variable, the default is `http://localhost:5173`.

Each issued token is recorded in the `password_reset_audit` table: only the user
and the time, never the token itself.

### Reset email

The email has an HTML and a plain-text version. The templates are in
`users/templates/users/emails/` and receive these variables:

| Variable | Value |
| --- | --- |
| `user_name` | The email address of the account. |
| `reset_link` | The full link to the reset page. |
| `expiry_minutes` | `PASSWORD_RESET_TIMEOUT` in minutes. |

#### Test emails locally

By default emails are not actually sent: they are printed in the terminal where
`runserver` is running (with Docker, use `docker compose logs -f backend`).

1. Create a user, for example with `python manage.py createsuperuser`.
2. Start the server and request a reset for that user:

   ```bash
   curl -X POST http://localhost:8000/api/auth/password-reset/ \
     -H "Content-Type: application/json" \
     -d '{"email": "user@example.com"}'
   ```

3. Find the email in the terminal. The Ukrainian text is encoded, but the link is
   visible in the HTML part, after `href=3D`. To open it, replace `=3D` with `=`
   and `&amp;` with `&`, and join lines that were split with a `=` at the end.

#### Send emails through a provider

For staging, set these environment variables. Amazon SES works through its SMTP
interface, with SMTP credentials created in the SES console.

| Variable | Value |
| --- | --- |
| `EMAIL_BACKEND` | `django.core.mail.backends.smtp.EmailBackend` |
| `EMAIL_HOST` | SMTP server address, required for SMTP. |
| `EMAIL_PORT` | Default `587`. |
| `EMAIL_USE_TLS` | `1` (default) uses STARTTLS, `0` turns it off. |
| `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` | Provider credentials. |
| `DEFAULT_FROM_EMAIL` | Sender address, must be verified with the provider. |
| `REPLY_TO_EMAIL` | Address for replies, optional. |

With Docker Compose, put them in `.env` (see `env.example`). Without Docker,
export them in the terminal: `manage.py` does not read `.env`. Never commit real
credentials.

## Code Quality and Development Tools

### Python Tools

The project uses the following tools to maintain consistent code quality:

- **Black** — automatic Python code formatting.
- **isort** — automatic import sorting.
- **Flake8** — Python code linting.
- **pre-commit** — automated checks before Git commits.
- **end-of-file-fixer** — ensures that non-empty text files end with a single newline.

### Installation

Install the development tools in your activated virtual environment:

```bash
pip install black==26.12.0 isort==9.0.2 flake8==7.5.0 pre-commit==4.7.0
```

### Running Checks Manually

Run the following commands from the project root.

Automatically sort imports and format Python code:

```bash
isort .
black .
```

Check code without modifying files:

```bash
isort --check-only .
black --check .
flake8 .
```

### Pre-commit Hooks

Install Git hooks after cloning the repository:

```bash
pre-commit install
```

Run checks on staged files:

```bash
pre-commit run
```

Run checks on all tracked files:

```bash
pre-commit run --all-files
```

If any hook fails, fix the reported issues, stage the
updated files, and retry the commit.

## Local development with Docker

### Prerequisites

- Docker Desktop or Docker Engine with Docker Compose v2.
- The backend scaffold is merged: `manage.py`, `requirements.txt`, and
  `project/settings.py` are at the repository root.
- To run the frontend, the Vite scaffold must be merged into `frontend/`,
  including `package.json` and an npm `dev` script.

The proposed image versions are Python 3.12, Node.js 22, PostgreSQL 16. Confirm the versions and compatibility with the team.
PostgreSQL major version changes require reviewing the volume
layout and migration strategy.

### Configuration and startup

From the repository root, create `.env` from `env.example`:

PowerShell:

```powershell
Copy-Item env.example .env
```

Linux / macOS / Git Bash:

```bash
cp env.example .env
```

Replace the example secrets with local development values. Never commit `.env`.

Start Django and PostgreSQL:

```bash
docker compose config --quiet
docker compose up --build
```

The backend waits for PostgreSQL to become healthy, attempts migrations, then
starts the Django development server. Migration failures are logged and the
server is still attempted; resolve failures before using DB-dependent endpoints.

The Docker-specific `project/docker_settings.py` inherits the existing Django
settings and overrides database and local environment settings. Compose selects
it via `DJANGO_SETTINGS_MODULE`. Regular non-Docker Django settings are unchanged.
`requirements-docker.txt` installs existing Python requirements and the PostgreSQL
driver without changing the scaffold's dependency file.

### Frontend

Until the frontend scaffold is merged, the frontend profile is disabled so that
backend development is not blocked by missing React files. Once ready, run:

```bash
docker compose --profile frontend up --build
```

Alternatively, uncomment `COMPOSE_PROFILES=frontend` in `.env` so ordinary
`docker compose up --build` starts the frontend too. If the team chooses Yarn or
another package manager instead of npm, adapt `Dockerfile.frontend` accordingly.

- Django: http://localhost:8000/admin/ (or `/api/health/` once implemented).
- Vite: http://localhost:5173 (once enabled).
- PostgreSQL: `db:5432` within the Compose network.

The browser-side API URL is `http://localhost:8000` by default and is passed as
`VITE_API_URL`. Coordinate CORS/CSRF configuration or a Vite proxy with the
frontend/backend owners before cross-origin API calls are introduced.

### Verification

In another terminal, verify that containers are running and inspect logs:

```bash
docker compose ps
docker compose logs backend
docker compose logs db
docker compose exec backend python manage.py check
```

Verify the actual Django connection to PostgreSQL (expected output: `(1,)`):

```bash
docker compose exec backend python manage.py shell -c "from django.db import connection; assert connection.vendor == 'postgresql'; c = connection.cursor(); c.execute('SELECT 1'); print(c.fetchone())"
```

Check the Django admin page in a browser, or the health endpoint once it exists.
When the frontend scaffold is ready, enable the profile, open the frontend URL,
and inspect `docker compose logs frontend`.

To rerun migrations:

```bash
docker compose exec backend python manage.py migrate --noinput
```

### Development and troubleshooting

Source code is bind-mounted for live development. Backend Python dependencies
are installed inside the image; frontend dependencies use a separate anonymous
volume. After changing dependency files, rebuild with the active profiles and
renew anonymous volumes, for example:

```bash
docker compose --profile frontend up --build --renew-anon-volumes
```

This preserves the named PostgreSQL data volume. Stop all services without
removing database data:

```bash
docker compose --profile frontend down
```

Do not use `down -v` unless you intend to erase local database data. If host ports
are occupied, change `BACKEND_PORT` or `FRONTEND_PORT` in `.env`. Changing database
credentials in `.env` does not modify an already initialized database role.

These Dockerfiles are for local development, not production deployment.

## Authentication API

### Log in

`POST /api/auth/login/`

Send the user's email and password. `remember` is optional and defaults to `false`.

```json
{ "email": "user@example.com", "password": "P@ssw0rd", "remember": true }
```

If the email and password are correct, you get `200` with two JWT tokens and
basic info about the user:

```json
{
  "access": "<jwt-access>",
  "refresh": "<jwt-refresh>",
  "user": { "id": 1, "email": "user@example.com", "role": "startup" }
}
```

The access token lives 15 minutes and the refresh token lives 1 day. With
`"remember": true` the refresh token lives 30 days. Send the access token in the
`Authorization: Bearer <access>` header.

Possible errors:

- `400` means the request body is invalid, for example the email is missing or
  is not a valid address. The response tells you which field is wrong.
- `401` means the email or password is wrong. The message is the same in both
  cases, so it does not reveal whether the account exists. Inactive accounts get
  the same answer.
- `429` means too many attempts. After 5 failed logins with the same email, that
  email is locked for 15 minutes, even with the correct password. On top of that,
  one IP address can send at most 10 login requests per minute. For this IP
  limit the `Retry-After` header tells you how many seconds to wait. The lockout
  response has no `Retry-After`, just try again after 15 minutes.

To try it locally:

```bash
curl -X POST http://localhost:8000/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "P@ssw0rd"}'
```

## Continuous integration and code coverage

The [API CI](.github/workflows/api.yml) workflow runs on every pull request and
on pushes to `main` and `develop`. It installs `requirements.txt` and
`requirements-dev.txt`, runs `python manage.py check`, runs the test suite with
`pytest` and `pytest-cov`, saves the coverage report as the `coverage-report`
build artifact, and uploads `coverage.xml` to
[Codecov](https://codecov.io/gh/ITA-Dnipro/PL4855).

The Codecov upload uses the `CODECOV_TOKEN` repository secret (Settings → Secrets and variables → Actions). Never commit the token.

### Running tests and coverage locally

```bash
pip install -r requirements.txt -r requirements-dev.txt
export DJANGO_SECRET_KEY=local-dev-secret-key   # PowerShell: $env:DJANGO_SECRET_KEY="..."
pytest                        # all tests
pytest -m models              # only model tests (markers: models, api)
scripts/run_coverage.sh       # PowerShell: .\scripts\run_coverage.ps1
```

`run_coverage` prints a summary with missing lines and writes `coverage.xml`
and `htmlcov/index.html`. It sets a local `DJANGO_SECRET_KEY` if none is set.

Tests live in each app's `tests.py` and in the top-level `tests/` folder
(`test_*.py`). The pytest settings and markers are in `pyproject.toml`.
Unknown markers fail the run (`--strict-markers`), so register new ones there.

Coverage settings (sources and excluded files) are in `pyproject.toml`.

## Dependency updates (Dependabot)

[Dependabot](.github/dependabot.yml) checks for updates weekly and opens pull
requests against the default branch for:

| Ecosystem      | Directory   | Files                                  |
|----------------|-------------|----------------------------------------|
| GitHub Actions | `/`         | `.github/workflows/*.yml`              |
| pip            | `/`         | `requirements.txt`                     |
| npm            | `/frontend` | `frontend/package.json` (once merged)  |

Dependabot pull requests go through the same CI as any other change. Review the
changelog, wait for the checks to pass, and merge them like regular PRs. Major
version bumps can need code changes; coordinate them with the team.

## Security

- **Secrets.** Never commit `.env`, tokens, or passwords. Use `env.example` for
  placeholders and GitHub Actions secrets for CI.
- **Dependabot alerts and security updates.** Enable them in **Settings →
  Code security** so GitHub reports vulnerable dependencies and opens fix PRs
  automatically.
- **Reporting a vulnerability.** Do not open a public issue. Report it
  privately via **Security → Report a vulnerability** (GitHub private
  vulnerability reporting) or contact the maintainers directly.
