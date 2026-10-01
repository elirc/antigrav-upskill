# Architectural Review & Improvement Proposal: BuildEvent — High-Concurrency Ticketing & Event Engine

**Document ID**: `TSJS-buildevent`  
**Project Slug**: `buildevent`  
**Location**: `c:\Users\Owner\Desktop\buildevent`  
**Category**: Desktop Full-Stack TS/JS Apps  
**Primary Tech Stack**: Turborepo, Next.js 14, Fastify backend, Prisma ORM, Redis, Stripe, QR Code  
**Current Maturity Level**: Active Application / Monorepo Codebase

---

## 1. Executive Summary

Enterprise event management and ticket sale platform: seat map reservations, Stripe payment checkout, real-time ticket hold countdowns, and QR check-in scanning.

This document delivers an in-depth architectural and code review of `buildevent`, assessing its frontend architecture, state management hygiene, security boundaries, performance bottlenecks, and operational reliability. Concrete refactoring blueprints and code diffs are provided to guide immediate enhancements.

---

## 2. Current Architecture & Strengths

### Strengths & Notable Patterns
- High-throughput architecture pairing Fastify for API performance with Next.js for SSR frontend.
- Redis key expiration used for temporary 10-minute ticket reservation holds.
- Stripe webhook integration for ticket issuance and PDF receipt generation.

---

## 3. Critical Deficiencies & Technical Debt

A rigorous analysis of the current implementation highlights several vulnerabilities and technical limitations:

1. Ticket hold race condition: simultaneous seat selection can allow two users to place holds on the same seat if Redis lua scripts or locks are not atomic.
2. QR check-in tokens lack cryptographic signatures: a malicious attendee can forge sequential ticket tokens (`TICKET-101`, `TICKET-102`).
3. Database connection exhaustion: Fastify connection pool configuration lacks limits, crashing PostgreSQL during flash ticket drops.
4. Prisma schema missing composite indexes on `(eventId, status)`.

---

## 4. Targeted Concrete Improvements (Action Plan)

### A. Architecture & State Management
- Implement Redis Lua Script for atomic seat reservations (Check Availability -> Set Hold Key -> Set Expiry in a single atomic step).

### B. Data Layer & Storage Hygiene
- Sign ticket QR codes using Ed25519 or HMAC-SHA256 tokens including ticket ID and event ID to eliminate ticket forgery.

### C. API & Security Layer
- Deploy PgBouncer connection pooling to absorb thousands of concurrent checkout requests.

### D. Frontend & Developer Experience (DX)
- Use SVG interactive seat maps with Canvas fallback for stadiums with >10,000 seats.

### E. DevOps, Testing & Reliability
- Conduct k6 load tests simulating 5,000 requests per second during ticket drops.

---

## 5. Concrete Code Diff / Implementation Blueprint

### Atomic Redis Lua Script for Flash-Sale Seat Reservation

#### Before (Vulnerable / Flawed Implementation)
```typescript
// services/reservationService.ts - Flawed: Non-atomic check-then-set race condition
export async function holdSeat(eventId: string, seatId: string, userId: string) {
  const isHeld = await redis.get(`seat:${eventId}:${seatId}`);
  if (isHeld) throw new Error('Seat already held');

  // Race window! Another user can execute between get and set!
  await redis.set(`seat:${eventId}:${seatId}`, userId, 'EX', 600);
  return { success: true };
}
```

#### After (Hardened Production Architecture)
```typescript
// services/reservationService.ts - Hardened: Atomic Lua Script Reservation
const HOLD_LUA_SCRIPT = `
  local key = KEYS[1]
  local userId = ARGV[1]
  local ttl = ARGV[2]

  if redis.call('EXISTS', key) == 1 then
    return 0 -- Seat already reserved
  else
    redis.call('SET', key, userId, 'EX', ttl)
    return 1 -- Hold acquired successfully
  end
`;

export async function holdSeat(eventId: string, seatId: string, userId: string) {
  const result = await redis.eval(
    HOLD_LUA_SCRIPT,
    1,
    `seat:${eventId}:${seatId}`,
    userId,
    600 // 10 minute hold
  );

  if (result === 0) {
    throw new ConflictError('Seat has just been selected by another attendee');
  }

  return { success: true, heldUntil: Date.now() + 600000 };
}
```

---

## 6. Verification Gates & Action Items

- [ ] Execute the refactoring blueprint shown in Section 5.
- [ ] Verify test suite execution (Vitest / Playwright).
- [ ] Measure and confirm performance improvements under simulated latency.
