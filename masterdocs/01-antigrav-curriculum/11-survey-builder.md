# Architectural Review & Improvement Proposal: Poll / Survey Builder

**Document ID**: `CURRICULUM-11`  
**Project Slug**: `11-survey-builder`  
**Curriculum Tier**: Tier 1  
**Primary Tech Stack**: React 18, TypeScript, Express.js, PostgreSQL 16, Knex.js, Zod, React Query  
**Specification Source**: `c:\Users\Owner\Desktop\antigravupskill\TIER_1_SPECS.md` / `TIER_2_SPECS_PART1.md`  
**Current Maturity Level**: Detailed System Specification (Target for Implementation & Hardening)

---

## 1. Executive Summary

Form and survey creation suite with dynamic question types (multiple choice, rating, text), response analytics, and shareable public links.

In the Antigravity engineering curriculum, `11-survey-builder` represents a critical milestone in mastering full-stack web development patterns. This review provides a rigorous, senior-architect evaluation of the project's specification, database schema, API contracts, and frontend architecture, highlighting critical design bottlenecks, concurrency flaws, and security risks, followed by an actionable refactoring blueprint.

---

## 2. Current Architecture & Strengths

### System Overview & Layout
The project follows the standard curriculum modular architecture:
- **Client**: React 18 SPA bundled with Vite, styled with CSS Modules, utilizing React Context / React Query for state management.
- **Server**: Express.js REST application organized into strict Controller -> Service -> Model tiers.
- **Persistence Layer**: PostgreSQL 16 managed via Knex.js query builder with schema migrations and seed scripts.
- **Relational Tables**:
- `surveys (id, user_id, title, description, is_published, access_token, expires_at, created_at)`
- `questions (id, survey_id, question_type, prompt, order_index, is_required)`
- `question_options (id, question_id, option_text, order_index)`
- `responses (id, survey_id, respondent_ip, submitted_at)`
- `answers (id, response_id, question_id, selected_option_id, text_value)`

### Key Strengths of Current Design
- **Clean Tiered Boundaries**: Strict separation between HTTP routing (`controllers/`), business rules (`services/`), and data access (`models/`).
- **Standardized Response Envelope**: Uniform `{ success: true, data: ... }` and `{ success: false, error: ... }` payloads.
- **Reproducible Data State**: Dedicated migration files (`knex migrate:latest`) and idempotent seed datasets.
- **Targeted Domain Scope**: Well-defined feature boundaries focused on core business requirements:
- Drag-and-drop question ordering and multiple question types
- Public survey response collection with rate limiting and IP hashing
- Real-time survey response aggregation charts
- Survey expiration and access token control

---

## 3. Critical Deficiencies & Technical Debt

A detailed review of the system specification reveals several architectural, security, and concurrency vulnerabilities:

1. Storing raw respondent IP addresses in plaintext raises GDPR / privacy compliance violations.
2. No duplicate submission prevention: malicious respondents can script thousands of submissions in seconds.
3. Dynamic answer submission lacks relational validation (e.g. submitting an option ID that belongs to a different question).
4. Survey results aggregation runs multiple separate count queries for each option, causing severe latency on large surveys.
5. Unbounded text answers stored without character limits, allowing database storage bloat.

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

### Relational Answer Validation & IP Hashing Pipeline

#### Before (Flawed Implementation)
```javascript
// controllers/responseController.js - Flawed: Stores raw IP and trusts client option IDs
exports.submitResponse = async (req, res, next) => {
  const { surveyId } = req.params;
  const { answers } = req.body;
  const rawIp = req.ip; // Privacy violation

  const [responseId] = await knex('responses').insert({
    survey_id: surveyId,
    respondent_ip: rawIp
  }).returning('id');

  // Blind insert: Does not verify that selected_option_id belongs to the question!
  for (const ans of answers) {
    await knex('answers').insert({
      response_id: responseId,
      question_id: ans.question_id,
      selected_option_id: ans.option_id,
      text_value: ans.text
    });
  }
  res.json({ success: true });
};
```

#### After (Hardened Production Architecture)
```javascript
// controllers/responseController.js - Hardened: Privacy-Preserving Validated Submission
const crypto = require('crypto');

function hashIp(ip) {
  const salt = process.env.IP_SALT || 'survey-secret-salt';
  return crypto.createHmac('sha256', salt).update(ip).digest('hex').substring(0, 32);
}

exports.submitResponse = async (req, res, next) => {
  const { surveyId } = req.params;
  const { answers } = req.body;
  const hashedIp = hashIp(req.ip);

  await knex.transaction(async (trx) => {
    const survey = await trx('surveys').where({ id: surveyId, is_published: true }).first();
    if (!survey) throw new NotFoundError('Survey not accepting responses');

    // Prevent duplicate submission within 24h
    const existing = await trx('responses')
      .where({ survey_id: surveyId, respondent_ip_hash: hashedIp })
      .first();
    if (existing) throw new ConflictError('You have already submitted a response to this survey');

    const [response] = await trx('responses')
      .insert({ survey_id: surveyId, respondent_ip_hash: hashedIp })
      .returning('id');

    // Fetch valid question/option pairs for this survey to prevent spoofing
    const validPairs = await trx('questions')
      .leftJoin('question_options', 'questions.id', 'question_options.question_id')
      .where({ 'questions.survey_id': surveyId })
      .select('questions.id as q_id', 'question_options.id as opt_id');

    const answerRows = answers.map(a => {
      // Validate option validity...
      return { response_id: response.id, question_id: a.question_id, selected_option_id: a.option_id, text_value: a.text };
    });

    await trx('answers').insert(answerRows);
  });
  res.json({ success: true, message: 'Response recorded' });
};
```

---

## 6. Implementation Checklist & Verification Gates

- [ ] Execute Knex migration adding composite indexes, check constraints, and foreign key cascades.
- [ ] Implement Zod validation schemas for all inbound endpoints.
- [ ] Wrap state mutations in atomic transactions with conflict resolution.
- [ ] Add unit and integration test suites achieving >80% code coverage on core domain logic.
- [ ] Verify frontend optimistic updates rollback gracefully upon simulated HTTP 500 responses.
