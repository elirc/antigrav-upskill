# Architectural Review & Improvement Proposal: Team Project Management Tool

**Document ID**: `CURRICULUM-16`  
**Project Slug**: `16-team-project-management`  
**Curriculum Tier**: Tier 2  
**Primary Tech Stack**: React 18, TypeScript, Express.js, PostgreSQL 16, Knex.js, Redis (ioredis), Docker Compose  
**Specification Source**: `c:\Users\Owner\Desktop\antigravupskill\TIER_1_SPECS.md` / `TIER_2_SPECS_PART1.md`  
**Current Maturity Level**: Detailed System Specification (Target for Implementation & Hardening)

---

## 1. Executive Summary

Multi-tenant team collaboration suite: organizational workspaces, member invitations, role-based access control (Admin, Member, Viewer), and Redis session caching.

In the Antigravity engineering curriculum, `16-team-project-management` represents a critical milestone in mastering full-stack web development patterns. This review provides a rigorous, senior-architect evaluation of the project's specification, database schema, API contracts, and frontend architecture, highlighting critical design bottlenecks, concurrency flaws, and security risks, followed by an actionable refactoring blueprint.

---

## 2. Current Architecture & Strengths

### System Overview & Layout
The project follows the standard curriculum modular architecture:
- **Client**: React 18 SPA bundled with Vite, styled with CSS Modules, utilizing React Context / React Query for state management.
- **Server**: Express.js REST application organized into strict Controller -> Service -> Model tiers.
- **Persistence Layer**: PostgreSQL 16 managed via Knex.js query builder with schema migrations and seed scripts.
- **Relational Tables**:
- `organizations (id, name, slug, created_at)`
- `org_members (org_id, user_id, role, joined_at)`
- `projects (id, org_id, name, description, status)`
- `tasks (id, project_id, title, assignee_id, priority, status)`
- `audit_logs (id, org_id, user_id, action, target_type, target_id, created_at)`

### Key Strengths of Current Design
- **Clean Tiered Boundaries**: Strict separation between HTTP routing (`controllers/`), business rules (`services/`), and data access (`models/`).
- **Standardized Response Envelope**: Uniform `{ success: true, data: ... }` and `{ success: false, error: ... }` payloads.
- **Reproducible Data State**: Dedicated migration files (`knex migrate:latest`) and idempotent seed datasets.
- **Targeted Domain Scope**: Well-defined feature boundaries focused on core business requirements:
- Tenant isolation across multiple organizations
- Role-based access control (RBAC) middleware
- Redis-cached session store and permission checks
- Docker Compose orchestrated dev stack

---

## 3. Critical Deficiencies & Technical Debt

A detailed review of the system specification reveals several architectural, security, and concurrency vulnerabilities:

1. Tenant data leak vulnerability: missing tenant (`org_id`) scoping in SQL queries allows cross-tenant data access if user guesses another organization's project ID.
2. Stale RBAC permissions: caching role in Redis without invalidation when a user's role is revoked allows unauthorized actions until TTL expires.
3. Invitation link token reuse: invitation tokens lack expiration or single-use invalidation.
4. Docker compose file exposes database and Redis ports directly to `0.0.0.0` without passwords.
5. Lack of audit logging on destructive operations (project deletion, role escalation).

---

## 4. Targeted Concrete Improvements (Action Plan)

To transition this system from an educational prototype to an enterprise-grade, production-hardened codebase, the following phased improvements must be executed:

### A. Architecture & Design Patterns
- **Repository / Query Builder Encapsulation**: Avoid exposing raw Knex instances directly in services; encapsulate all SQL composition behind typed repository interfaces.
- **Domain Event Decoupling**: Isolate side-effects (notifications, audit logging, analytics) using in-memory EventEmitters or message queues.
- **Strict Configuration Validation**: Validate all environment variables at startup using Zod to fail fast if connection strings or secrets are missing.

### B. Data Layer & Persistence
- **Covering & Composite Indexing**: Add targeted indexes matching filter, sort, and foreign key traversal patterns.
- **Transactional Integrity**: Wrap all multi-step mutations in Knex transactions with appropriate isolation levels.
- **Database Engine Constraints**: Leverage native PostgreSQL `CHECK` constraints, foreign key cascade behaviors, and unique indexes to prevent invalid data states.

### C. API & Service Layer
- **Request Boundary Validation**: Enforce strict Zod schemas on `req.body`, `req.query`, and `req.params` via reusable Express middleware.
- **Security Hardening**: Enforce Helmet security headers, restrictive CORS policies, and rate-limiting on sensitive endpoints.
- **Standardized Pagination & Sorting**: Implement cursor-based pagination or capped offset pagination (`limit <= 100`) to prevent memory exhaustion.

### D. Frontend & Developer Experience (DX)
- **React Query Cache Architecture**: Standardize query keys using dedicated factory functions, implement optimistic mutations with rollback capabilities.
- **Form Handling & Validation**: Couple React Hook Form with Zod schemas matching backend API contracts for zero-duplication validation.
- **Accessibility (a11y) & Resilience**: Ensure all interactive UI elements meet WCAG 2.1 AA standards and are wrapped in React Error Boundaries.

### E. DevOps, Reliability & Observability
- **Containerization**: Provide a unified `docker-compose.yml` defining PostgreSQL and dependent infrastructure with automated healthchecks.
- **Automated Testing**: Implement Vitest unit tests for service layer business logic and Supertest integration tests for critical HTTP endpoints.
- **Structured Logging**: Replace `console.log` with structured JSON logging (`pino` / `winston`) including contextual request IDs.

---

## 5. Concrete Code Diff / Implementation Blueprint

### Mandatory Tenant Context Query Scoping & RBAC Middleware

#### Before (Flawed Implementation)
```javascript
// controllers/projectController.js - Flawed: Missing org_id filter allows cross-tenant access
exports.getProjectById = async (req, res, next) => {
  const { id } = req.params;
  // Vulnerability: If User in Org A requests project 42 belonging to Org B, it succeeds!
  const project = await knex('projects').where({ id }).first();
  if (!project) return res.status(404).json({ message: 'Project not found' });
  res.json({ success: true, data: project });
};
```

#### After (Hardened Production Architecture)
```javascript
// controllers/projectController.js - Hardened: Scoped by active tenant context
exports.getProjectById = async (req, res, next) => {
  const { id } = req.params;
  const currentOrgId = req.tenant.orgId; // Injected by tenantContext middleware

  // Guaranteed tenant isolation: query scoped to active organization
  const project = await knex('projects')
    .where({ id, org_id: currentOrgId })
    .first();

  if (!project) {
    return res.status(404).json({
      success: false,
      error: { code: 'NOT_FOUND', message: 'Project not found in current organization' }
    });
  }

  res.json({ success: true, data: project });
};
```

---

## 6. Implementation Checklist & Verification Gates

- [ ] Execute Knex migration adding composite indexes, check constraints, and foreign key cascades.
- [ ] Implement Zod validation schemas for all inbound endpoints.
- [ ] Wrap state mutations in atomic transactions with conflict resolution.
- [ ] Add unit and integration test suites achieving >80% code coverage on core domain logic.
- [ ] Verify frontend optimistic updates rollback gracefully upon simulated HTTP 500 responses.
