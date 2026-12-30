# Changelog

## 1.14.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.13.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.12.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.11.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.10.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.9.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.8.1 — hook-validation-engine (work-in-progress checkpoint)

### Added
- Hook event ordering and conflict detection in `app/core/hook_validation.py`:
  - declaration-order check against the canonical event order
  - `on_success`/`on_error` terminal-outcome conflict
  - duplicate top-level event key detection
- `TestHookOrderingConflicts` covering ordering, conflicts, duplicates and the valid case

### Fixed
- `auth_client` fixture now calls `init_db()`, so hook validation tests no longer fail with `no such table: users`
- Tests that expected invalid schemas to be stored now assert create-time rejection (422)

### Known issues
- Validation errors are strings only; no error codes/severity. See STATUS.md.
## 1.8.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.7.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.6.1 — hook-validation-engine

### Added
- Hook schema validation engine (`app/core/hook_validation.py`)
  - CRLF line ending detection
  - Valid hook event name validation (on_start, on_end, on_error, on_success, on_step, on_step_end)
  - Missing required event detection
  - Null schema handling
  - Report validation errors with actionable messages

### Changed
- `app/api/configs.py`: Added `HookSchema` Pydantic model, `validate_hook_schema` import, and `POST /configs/{config_id}/validate` endpoint
- `app/core/models.py`: Added `HookSchema` SQLAlchemy model
- `backend/tests/test_auth_configs.py`: Added `TestHookValidation` class with 6 test cases

### Fixed
- None
# Changelog

## 1.6.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.5.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.4.0 — work-in-progress checkpoint

### Fixed
- Backend tests: Updated invalid JSON tests to expect Pydantic v2's 422 status code and error detail format
- Frontend build: Fixed JSX parsing error in Configs component JSON example hint
- All 20 backend tests and 2 frontend tests now pass

Partial code published for continued development. Known issues: STATUS.md.

### Added
- JSON validation for agent configuration `config_data` field (Pydantic field_validator on create/update)
- Improved API error handling: validation error details now surfaced to frontend
- Frontend form hint for JSON format requirement

### Fixed
- Generic "Failed to save configuration" error now shows actual validation message

Partial code published for continued development. Known issues: STATUS.md.
## 1.2.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.1.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.0.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-10-20

### Added
- Initial project skeleton with FastAPI backend and React frontend
- Docker Compose setup with Keycloak, backend, and frontend services
- Health check endpoints (/health/, /health/db)
- OIDC authentication flow with Keycloak (authorization code + PKCE)
- React dashboard with login, callback, and settings pages
- Role-based access control (viewer, operator, admin)
- Comprehensive README with architecture diagram
- MIT License
- .env.example with all configuration options
- Keycloak realm export with pre-configured client and roles
- Backend tests for health endpoints
- Frontend test for App component

### Security
- Non-root Docker users
- HttpOnly cookies for session management
- PKCE for OIDC flow
- CORS restricted to configured origins
- No hardcoded secrets

## [1.1.0] - 2026-10-23

### Added
- Complete OIDC authentication with Keycloak token exchange
- Backend auth service with JWKS caching and RS256 token validation
- User model with Keycloak ID, roles, and session management
- Protected API endpoints with Bearer token authentication
- Agent configuration CRUD API (create, read, update, delete, list, search)
- Frontend Configs page with full CRUD UI
- AuthContext token exchange and access token storage
- Typed API client with automatic token injection
- Backend tests for auth endpoints and auth service
- Frontend build and tests pass

### Fixed
- datetime.utcnow() deprecation warnings (use timezone-aware datetime.now(timezone.utc))
- TypeScript strict mode compliance in React components