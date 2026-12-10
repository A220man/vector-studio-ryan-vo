# Product development plan

Each round completes one feature or repair. Future items are planned, not implemented claims.

## Current round

session-analyzer

## Roadmap

### project-skeleton — Project skeleton with FastAPI backend and React frontend

Status: done

Acceptance:
- FastAPI app starts and serves health endpoint
- React app builds and serves frontend
- Docker compose brings up backend, frontend, and Keycloak
- Basic OIDC authentication flow configured

Implementation: `backend/app/main.py`, `backend/app/core/config.py`, `backend/app/api/health.py`, `backend/requirements.txt`, `frontend/package.json`, `frontend/src/main.tsx`, `frontend/src/App.tsx`, `docker-compose.yaml`, `Dockerfile.backend`, `Dockerfile.frontend`

Tests: `backend/tests/test_health.py`, `frontend/src/App.test.tsx`

### auth-oidc — OIDC authentication with Keycloak

Status: done

Acceptance:
- Login redirects to Keycloak
- Callback exchanges code for tokens
- Protected endpoints require valid token
- Logout clears session

Implementation: `backend/app/core/auth.py`, `backend/app/core/models.py`, `backend/app/api/auth.py`, `backend/app/api/configs.py`, `frontend/src/hooks/AuthContext.tsx`, `frontend/src/components/Callback.tsx`, `frontend/src/components/Configs.tsx`, `frontend/src/api/client.ts`, `frontend/src/App.tsx`

Tests: `backend/tests/test_auth_configs.py`, `frontend/src/App.test.tsx`

### agent-config-manager — AI agent configuration management (core domain engine)

Status: done

Acceptance:
- Create/read/update/delete agent configurations
- Validate hook schemas and configurations
- Import/export configurations
- Search and filter configurations

Implementation: `backend/app/core/models.py - AgentConfig model`, `backend/app/api/configs.py - CRUD endpoints with validation`, `backend/tests/test_auth_configs.py - TestConfigCRUD tests`

Tests: `backend/tests/test_auth_configs.py::TestConfigCRUD::test_create_config`, `backend/tests/test_auth_configs.py::TestConfigCRUD::test_create_config_invalid_json`, `backend/tests/test_auth_configs.py::TestConfigCRUD::test_list_configs`, `backend/tests/test_auth_configs.py::TestConfigCRUD::test_list_configs_with_search`, `backend/tests/test_auth_configs.py::TestConfigCRUD::test_list_configs_pagination`, `backend/tests/test_auth_configs.py::TestConfigCRUD::test_get_config`, `backend/tests/test_auth_configs.py::TestConfigCRUD::test_get_config_not_found`, `backend/tests/test_auth_configs.py::TestConfigCRUD::test_update_config`, `backend/tests/test_auth_configs.py::TestConfigCRUD::test_update_config_partial`, `backend/tests/test_auth_configs.py::TestConfigCRUD::test_update_config_invalid_json`, `backend/tests/test_auth_configs.py::TestConfigCRUD::test_delete_config`, `backend/tests/test_auth_configs.py::TestConfigCRUD::test_user_isolation`

### hook-validation-engine — Hook schema validation engine

Status: done

Acceptance:
- Validate Agent Plugins schema compliance
- Detect CRLF/line ending issues
- Check hook event ordering and conflicts
- Report validation errors with actionable messages

Implementation: `backend/app/core/hook_validation.py - validate_hook_schema, _check_ordering_and_conflicts, _duplicate_top_level_keys`, `backend/app/api/configs.py - POST /configs/{config_id}/validate`

Tests: `backend/tests/test_auth_configs.py::TestHookValidation`, `backend/tests/test_auth_configs.py::TestHookOrderingConflicts`

### session-analyzer — Session transcript analysis workflow

Status: in_progress

Acceptance:
- Parse transcript files
- Extract hook execution patterns
- Identify skipped/failed hooks
- Generate session quality report

Implementation: `backend/app/core/transcript_parser.py - parse_transcript, HookEvent, extract_hook_execution_patterns, detect_skipped_hooks`

Tests: `backend/tests/test_transcript_parser.py - TestHookEvent, TestParseTranscript, TestExtractHookExecutionPatterns, TestDetectSkippedHooks`

