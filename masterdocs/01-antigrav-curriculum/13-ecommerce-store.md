# Architectural Review & Improvement Proposal: E-Commerce Storefront

**Document ID**: `CURRICULUM-13`  
**Project Slug**: `13-ecommerce-store`  
**Curriculum Tier**: Tier 1  
**Primary Tech Stack**: React 18, TypeScript, Express.js, PostgreSQL 16, Knex.js, Zod, React Query  
**Specification Source**: `c:\Users\Owner\Desktop\antigravupskill\TIER_1_SPECS.md` / `TIER_2_SPECS_PART1.md`  
**Current Maturity Level**: Detailed System Specification (Target for Implementation & Hardening)

---

## 1. Executive Summary

Online shopping platform with product catalogs, shopping cart state, discount coupon codes, order checkout, and inventory decrement.

In the Antigravity engineering curriculum, `13-ecommerce-store` represents a critical milestone in mastering full-stack web development patterns. This review provides a rigorous, senior-architect evaluation of the project's specification, database schema, API contracts, and frontend architecture, highlighting critical design bottlenecks, concurrency flaws, and security risks, followed by an actionable refactoring blueprint.

---

## 2. Current Architecture & Strengths

### System Overview & Layout
The project follows the standard curriculum modular architecture:
- **Client**: React 18 SPA bundled with Vite, styled with CSS Modules, utilizing React Context / React Query for state management.
- **Server**: Express.js REST application organized into strict Controller -> Service -> Model tiers.
- **Persistence Layer**: PostgreSQL 16 managed via Knex.js query builder with schema migrations and seed scripts.
- **Relational Tables**:
- `products (id, name, slug, description, price, stock, is_active, created_at)`
- `categories (id, name, slug)`
- `carts (id, session_id, user_id, updated_at)`
- `cart_items (id, cart_id, product_id, quantity)`
- `orders (id, user_id, total_amount, status, shipping_address, created_at)`
- `order_items (id, order_id, product_id, quantity, unit_price)`
- `coupons (id, code, discount_percent, max_uses, uses_count, expires_at)`

### Key Strengths of Current Design
- **Clean Tiered Boundaries**: Strict separation between HTTP routing (`controllers/`), business rules (`services/`), and data access (`models/`).
- **Standardized Response Envelope**: Uniform `{ success: true, data: ... }` and `{ success: false, error: ... }` payloads.
- **Reproducible Data State**: Dedicated migration files (`knex migrate:latest`) and idempotent seed datasets.
- **Targeted Domain Scope**: Well-defined feature boundaries focused on core business requirements:
- Product search with category filters and price sorting
- Persistent shopping cart across anonymous and authenticated sessions
- Discount coupon validation logic
- Atomic multi-item order placement and stock verification

---

## 3. Critical Deficiencies & Technical Debt

A detailed review of the system specification reveals several architectural, security, and concurrency vulnerabilities:

1. Cart item prices are not frozen: an item added to cart at $10 could be charged at $100 if price updates before checkout.
2. Race condition during checkout: stock check and order creation are non-atomic, allowing overselling beyond available stock.
3. Coupon reuse vulnerability: concurrent requests with the same coupon code bypass `uses_count < max_uses` check.
4. No cart merge logic when an anonymous user logs in, wiping or orphaning their cart.
5. Missing indexes on `products(category_id, is_active, price)` makes product list filtering slow.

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

### Atomic Checkout Transaction with Row-Level Stock Locking

#### Before (Flawed Implementation)
```javascript
// services/orderService.js - Flawed: Vulnerable to overselling and price discrepancies
exports.checkout = async (cartId, userId) => {
  const cartItems = await knex('cart_items')
    .join('products', 'cart_items.product_id', 'products.id')
    .where({ cart_id: cartId })
    .select('cart_items.*', 'products.price', 'products.stock');

  let total = 0;
  for (const item of cartItems) {
    if (item.stock < item.quantity) throw new Error('Out of stock');
    total += item.price * item.quantity;
    // Non-atomic: other transactions can decrement stock between these lines
    await knex('products').where({ id: item.product_id }).decrement('stock', item.quantity);
  }

  const [orderId] = await knex('orders').insert({ user_id: userId, total_amount: total }).returning('id');
  return { orderId };
};
```

#### After (Hardened Production Architecture)
```javascript
// services/orderService.js - Hardened: Atomic Checkout Transaction
exports.checkout = async (cartId, userId, couponCode) => {
  return await knex.transaction(async (trx) => {
    // 1. Fetch cart items
    const items = await trx('cart_items').where({ cart_id: cartId });
    if (!items.length) throw new ValidationError('Cart is empty');

    const productIds = items.map(i => i.product_id);
    
    // 2. Lock product rows in predictable ID order to prevent deadlocks
    const lockedProducts = await trx('products')
      .whereIn('id', productIds.sort())
      .forUpdate();

    const productMap = new Map(lockedProducts.map(p => [p.id, p]));
    let totalCents = 0;
    const orderItemRows = [];

    // 3. Verify stock and calculate total with locked current prices
    for (const item of items) {
      const product = productMap.get(item.product_id);
      if (!product || !product.is_active) throw new ValidationError(`Product ${item.product_id} unavailable`);
      if (product.stock < item.quantity) {
        throw new ConflictError(`Insufficient stock for '${product.name}'. Remaining: ${product.stock}`);
      }

      totalCents += product.price_cents * item.quantity;
      orderItemRows.push({
        product_id: product.id,
        quantity: item.quantity,
        unit_price_cents: product.price_cents
      });

      // Atomic stock deduction
      await trx('products').where({ id: product.id }).decrement('stock', item.quantity);
    }

    // 4. Create order and order items
    const [order] = await trx('orders').insert({
      user_id: userId,
      total_cents: totalCents,
      status: 'pending'
    }).returning('*');

    await trx('order_items').insert(orderItemRows.map(r => ({ ...r, order_id: order.id })));
    await trx('cart_items').where({ cart_id: cartId }).del();

    return order;
  });
};
```

---

## 6. Implementation Checklist & Verification Gates

- [ ] Execute Knex migration adding composite indexes, check constraints, and foreign key cascades.
- [ ] Implement Zod validation schemas for all inbound endpoints.
- [ ] Wrap state mutations in atomic transactions with conflict resolution.
- [ ] Add unit and integration test suites achieving >80% code coverage on core domain logic.
- [ ] Verify frontend optimistic updates rollback gracefully upon simulated HTTP 500 responses.
