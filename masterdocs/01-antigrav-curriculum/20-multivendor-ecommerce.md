# Architectural Review & Improvement Proposal: Multi-Vendor E-Commerce Marketplace

**Document ID**: `CURRICULUM-20`  
**Project Slug**: `20-multivendor-ecommerce`  
**Curriculum Tier**: Tier 2  
**Primary Tech Stack**: React 18, TypeScript, Express.js, PostgreSQL 16, Knex.js, Stripe API & Connect, Redis, BullMQ  
**Specification Source**: `c:\Users\Owner\Desktop\antigravupskill\TIER_1_SPECS.md` / `TIER_2_SPECS_PART1.md`  
**Current Maturity Level**: Detailed System Specification (Target for Implementation & Hardening)

---

## 1. Executive Summary

Full marketplace platform: vendor onboarding with Stripe Connect, multi-seller cart checkout, automated commission split transfers, and idempotent Stripe webhook processing.

In the Antigravity engineering curriculum, `20-multivendor-ecommerce` represents a critical milestone in mastering full-stack web development patterns. This review provides a rigorous, senior-architect evaluation of the project's specification, database schema, API contracts, and frontend architecture, highlighting critical design bottlenecks, concurrency flaws, and security risks, followed by an actionable refactoring blueprint.

---

## 2. Current Architecture & Strengths

### System Overview & Layout
The project follows the standard curriculum modular architecture:
- **Client**: React 18 SPA bundled with Vite, styled with CSS Modules, utilizing React Context / React Query for state management.
- **Server**: Express.js REST application organized into strict Controller -> Service -> Model tiers.
- **Persistence Layer**: PostgreSQL 16 managed via Knex.js query builder with schema migrations and seed scripts.
- **Relational Tables**:
- `vendors (id, user_id, store_name, stripe_account_id, commission_rate, is_verified)`
- `products (id, vendor_id, title, price, stock, is_active)`
- `orders (id, customer_id, stripe_payment_intent_id, total_amount, platform_fee, status)`
- `sub_orders (id, order_id, vendor_id, subtotal, commission_amount, vendor_payout_amount, status)`
- `webhook_events (id, stripe_event_id, event_type, status, processed_at)`

### Key Strengths of Current Design
- **Clean Tiered Boundaries**: Strict separation between HTTP routing (`controllers/`), business rules (`services/`), and data access (`models/`).
- **Standardized Response Envelope**: Uniform `{ success: true, data: ... }` and `{ success: false, error: ... }` payloads.
- **Reproducible Data State**: Dedicated migration files (`knex migrate:latest`) and idempotent seed datasets.
- **Targeted Domain Scope**: Well-defined feature boundaries focused on core business requirements:
- Stripe Connect custom/express account onboarding
- Split payments with platform fee deduction using PaymentIntents and Transfers
- Idempotent webhook listener for `payment_intent.succeeded`
- Vendor dashboard with payout reporting

---

## 3. Critical Deficiencies & Technical Debt

A detailed review of the system specification reveals several architectural, security, and concurrency vulnerabilities:

1. Non-idempotent Stripe webhook handling: retried Stripe webhooks trigger duplicate vendor payouts and double stock deductions.
2. Missing raw webhook body verification: using `express.json()` before `stripe.webhooks.constructEvent` invalidates cryptographic signature verification.
3. Failure to isolate vendor payouts: if one vendor's Stripe account is restricted, the entire checkout transaction crashes.
4. Race conditions on inventory during checkout with multiple vendors.
5. Lack of commission rounding reconciliation leads to fractions-of-a-cent discrepancies in ledger accounts.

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

### Idempotent Stripe Webhook Handler with Signature Verification

#### Before (Flawed Implementation)
```javascript
// controllers/webhookController.js - Flawed: Vulnerable to replay attacks & missing raw body
exports.handleStripeWebhook = async (req, res) => {
  // Bug 1: req.body already parsed as JSON, causing signature verification failure!
  // Bug 2: No check if event was already processed, resulting in duplicate payouts on retry!
  const event = req.body;

  if (event.type === 'payment_intent.succeeded') {
    const paymentIntent = event.data.object;
    await processOrderAndPayVendors(paymentIntent.id);
  }
  res.json({ received: true });
};
```

#### After (Hardened Production Architecture)
```javascript
// controllers/webhookController.js - Hardened: Cryptographic Validation & Idempotent Ledger
const stripe = require('../config/stripe');

exports.handleStripeWebhook = async (req, res) => {
  const sig = req.headers['stripe-signature'];
  let event;

  // 1. Verify cryptographic signature with raw request buffer
  try {
    event = stripe.webhooks.constructEvent(req.rawBody, sig, process.env.STRIPE_WEBHOOK_SECRET);
  } catch (err) {
    return res.status(400).send(`Webhook Signature Verification Error: ${err.message}`);
  }

  // 2. Guarantee idempotency: Record event ID in database inside transaction
  try {
    await knex.transaction(async (trx) => {
      // Insertion will fail with unique constraint violation if event was already processed
      const inserted = await trx('webhook_events')
        .insert({ stripe_event_id: event.id, event_type: event.type, status: 'processing' })
        .onConflict('stripe_event_id')
        .ignore()
        .returning('id');

      if (!inserted.length) {
        // Event already processed or currently processing
        return res.status(200).json({ received: true, note: 'Duplicate event ignored' });
      }

      if (event.type === 'payment_intent.succeeded') {
        const paymentIntent = event.data.object;
        await fulfillMarketplaceOrder(paymentIntent.id, trx);
      }

      await trx('webhook_events').where({ stripe_event_id: event.id }).update({ status: 'completed' });
    });

    res.status(200).json({ received: true });
  } catch (err) {
    res.status(500).json({ error: 'Webhook processing failure' });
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
