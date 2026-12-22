# Contributing to CarbuLog

First of all, thank you for considering contributing to **CarbuLog**!

Contributions of all kinds are welcome, including bug reports, feature suggestions, documentation improvements, code changes and testing.

This document describes the guidelines for contributing to the project.

## 1. Before contributing

Before starting work, please:

- Read the project's [README](README.md).
- Check the existing [documentation](backend/docs/).
- Search existing issues and pull requests to avoid duplicate work.
- For significant changes, open an issue first to discuss the proposed solution.

For security vulnerabilities, please follow the instructions in [SECURITY.md](SECURITY.md) instead of opening a public issue.

## 2. Development environment

CarbuLog is developed using the following technologies:

| Component | Technologies |
|---|---|
| Android application | Kotlin, Jetpack Compose |
| Backend | Python, FastAPI |
| Database | MariaDB |
| ORM | SQLAlchemy |
| Migrations | Alembic |
| Containerization | Docker, Docker Compose |

Development requirements depend on the component being modified.

For backend development, refer to [Backend Documentation](backend/docs/).

For Android development, use Android Studio and the project's Gradle configuration.

## 3. Repository workflow

The project uses Git for version control.

The intended branch naming conventions are:

| Branch prefix | Purpose |
|---|---|
| `feat/` | New features |
| `fix/` | Bug fixes |
| `docs/` | Documentation changes |
| `refactor/` | Code refactoring |
| `test/` | Test-related changes |

Examples:

```text
feat/vehicle-sharing
fix/refresh-token
docs/api-reference
refactor/auth-service
test/vehicle-permissions
```

Keep changes focused and avoid mixing unrelated modifications in the same branch.

## 4. Commit messages

Write clear and descriptive commit messages.

The following prefixes are recommended:

| Prefix | Purpose |
|---|---|
| `feat:` | New feature |
| `fix:` | Bug fix |
| `docs:` | Documentation |
| `refactor:` | Code refactoring |
| `test:` | Tests |
| `chore:` | Maintenance and configuration |

Examples:

```text
feat: add vehicle sharing
fix: validate refresh token expiration
docs: update backend setup guide
test: add vehicle permission tests
```

## 5. Code guidelines

Contributions should follow the conventions already established in the relevant part of the project.

### General

- Keep code readable and maintainable.
- Prefer clear names for variables, functions and classes.
- Avoid unnecessary dependencies.
- Handle errors explicitly.
- Do not introduce unrelated changes.

### Backend

- Follow the existing FastAPI and SQLAlchemy architecture.
- Use Pydantic schemas for request and response validation.
- Keep business logic in the appropriate service layer.
- Use Alembic migrations for database schema changes.
- Enforce authentication and authorization where required.
- Add or update tests when changing application behavior.

### Android

- Follow the existing Kotlin and Jetpack Compose conventions.
- Keep UI components separate from application logic.
- Handle network errors and unavailable server connections.
- Preserve the project's synchronization and offline behavior.

## 6. Testing

Before submitting a contribution, run the tests relevant to the changes.

For backend modifications, the test suite can be executed using Docker Compose:

```bash
cd backend
sudo docker compose exec backend pytest -v
```

If the backend container is not running, start the development environment first:

```bash
sudo docker compose up --build -d
```

Database schema changes should also be checked using Alembic.

For Android modifications, verify that the project builds successfully and that the affected functionality works as expected.

Document any tests that could not be executed.

## 7. Pull requests

When submitting a pull request:

1. Explain what the change does.
2. Describe the reason for the change.
3. Reference any related issue.
4. Include relevant test results.
5. Update the documentation when necessary.
6. Keep the pull request focused on a single topic.

Before submitting, make sure your branch is up to date with the appropriate target branch.

Pull requests may be reviewed, discussed, modified or rejected before being merged.

## 8. Documentation

Documentation is an important part of CarbuLog.

When a contribution changes existing behavior, architecture, API endpoints, database structure or development procedures, update the corresponding documentation.

Do not document planned functionality as if it were already implemented.

## 9. Security

Never commit:

- `.env` files.
- Passwords, API keys or access tokens.
- Private certificates or cryptographic keys.
- Personal or production database data.

Use `.env.example` to document required environment variables without including real credentials.

For security-related issues, refer to [SECURITY.md](SECURITY.md).

## 10. License

By contributing to CarbuLog, you agree that your contributions will be distributed under the project's [MIT License](LICENSE).

Thank you for helping improve CarbuLog!