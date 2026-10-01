# Architectural Review & Improvement Proposal: Recipe Manager with User Accounts

**Document ID**: `CURRICULUM-05`  
**Project Slug**: `05-recipe-manager`  
**Curriculum Tier**: Tier 1  
**Primary Tech Stack**: React 18 (Vite), TypeScript, Express.js, PostgreSQL 16, Knex.js, bcrypt, JWT, CSS Modules  
**Specification Source**: `c:\Users\Owner\Desktop\antigravupskill\TIER_1_SPECS.md` / `TIER_2_SPECS_PART1.md`  
**Current Maturity Level**: Detailed System Specification (Target for Implementation & Hardening)

---

## 1. Executive Summary

First authenticated multi-user application in curriculum: user registration, password hashing, JWT sessions, recipe CRUD, ingredients, and favorites.

In the Antigravity engineering curriculum, `05-recipe-manager` represents a critical milestone in mastering full-stack web development patterns. This review provides a rigorous, senior-architect evaluation of the project's specification, database schema, API contracts, and frontend architecture, highlighting critical design bottlenecks, concurrency flaws, and security risks, followed by an actionable refactoring blueprint.

---

## 2. Current Architecture & Strengths

### System Overview & Layout
The project follows the standard curriculum modular architecture:
- **Client**: React 18 SPA bundled with Vite, styled with CSS Modules, utilizing React Context / React Query for state management.
- **Server**: Express.js REST application organized into strict Controller -> Service -> Model tiers.
- **Persistence Layer**: PostgreSQL 16 managed via Knex.js query builder with schema migrations and seed scripts.
- **Relational Tables**:
- `users (id, email, password_hash, username, created_at)`
- `recipes (id, user_id, title, description, prep_time_min, cook_time_min, servings, is_public, created_at)`
- `ingredients (id, recipe_id, name, amount, unit, order_index)`
- `instructions (id, recipe_id, step_number, instruction_text)`
- `favorites (user_id, recipe_id, created_at)`

### Key Strengths of Current Design
- **Clean Tiered Boundaries**: Strict separation between HTTP routing (`controllers/`), business rules (`services/`), and data access (`models/`).
- **Standardized Response Envelope**: Uniform `{ success: true, data: ... }` and `{ success: false, error: ... }` payloads.
- **Reproducible Data State**: Dedicated migration files (`knex migrate:latest`) and idempotent seed datasets.
- **Targeted Domain Scope**: Well-defined feature boundaries focused on core business requirements:
- User registration & login with bcrypt & JWT
- Public recipe browsing vs private recipe management
- Dynamic ingredient and step list management
- Recipe bookmarking/favoriting system

---

## 3. Critical Deficiencies & Technical Debt

A detailed review of the system specification reveals several architectural, security, and concurrency vulnerabilities:

1. JWT token stored in `localStorage` in client, exposing authentication tokens to XSS token theft.
2. Missing authorization checks on update/delete endpoints allows any authenticated user to modify or delete other users' recipes (IDOR).
3. No rate limiting on login/registration endpoints, enabling brute-force credential stuffing.
4. Weak password hashing cost factor (`bcrypt.hash(pwd, 8)`) below the industry standard minimum of 12 rounds.
5. No transaction used when recreating ingredients/instructions during recipe updates, resulting in data loss if mid-operation failure occurs.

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

### IDOR Protection & Ownership Verification Middleware

#### Before (Flawed Implementation)
```javascript
// middleware/auth.js & controllers/recipeController.js - Flawed: checks login only
exports.deleteRecipe = async (req, res, next) => {
  try {
    const { id } = req.params;
    // IDOR vulnerability: Deletes without verifying that the recipe belongs to req.user.id!
    await knex('recipes').where({ id }).del();
    res.json({ success: true, message: 'Recipe deleted' });
  } catch (err) {
    next(err);
  }
};
```

#### After (Hardened Production Architecture)
```javascript
// middleware/checkOwnership.js & controller - Hardened
exports.requireRecipeOwner = async (req, res, next) => {
  try {
    const { id } = req.params;
    const recipe = await knex('recipes').where({ id }).first();
    if (!recipe) {
      return res.status(404).json({ success: false, error: { message: 'Recipe not found' } });
    }
    if (recipe.user_id !== req.user.id) {
      return res.status(403).json({ success: false, error: { message: 'Forbidden: You do not own this recipe' } });
    }
    req.recipe = recipe;
    next();
  } catch (err) {
    next(err);
  }
};

exports.deleteRecipe = async (req, res, next) => {
  try {
    await knex('recipes').where({ id: req.recipe.id }).del();
    res.json({ success: true, message: 'Recipe deleted successfully' });
  } catch (err) {
    next(err);
  }
};
```

---

## 6. Implementation Checklist & Verification Gates

- [ ] Execute Knex migration adding composite indexes, check constraints, and foreign key cascades.
- [ ] Implement Zod validation schemas for all inbound endpoints.
- [ ] Wrap state mutations in atomic transactions with conflict resolution.
- [ ] Add unit and integration test suites achieving >80% code coverage on core domain logic.
- [ ] Verify frontend optimistic updates rollback gracefully upon simulated HTTP 500 responses.
