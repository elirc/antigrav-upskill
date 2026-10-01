# Architectural Review & Improvement Proposal: NetStripe — Subscription Billing & Invoicing Engine

**Document ID**: `DOTNET-netstripe`  
**Project Slug**: `netstripe`  
**Location**: `c:\Users\Owner\Desktop\.netstripe`  
**Category**: Desktop .NET Clean Architecture Systems  
**Primary Tech Stack**: .NET 8, Minimal APIs, EF Core, PostgreSQL, React  
**Current Maturity Level**: Production Architecture / Multi-Project .NET Solution

---

## 1. Executive Summary

Stripe Billing and Chargebee clone: recurring subscription management, tiered seat licenses, proration calculations on plan upgrades, and automated dunning workflows.

This document delivers a thorough technical audit of `netstripe`, evaluating its domain modeling, clean architecture boundaries, concurrency resilience, database query efficiency, and enterprise security posture. Concrete code diffs and architectural patterns are provided to elevate the solution to enterprise production readiness.

---

## 2. Current Architecture & Strengths

### Strengths & Notable Patterns
- Lightweight and clean Minimal API architecture.
- Subscription lifecycle states (Trialing, Active, PastDue, Canceled).
- Proration calculation formulas for mid-billing-cycle upgrades.

---

## 3. Critical Deficiencies & Technical Debt

A rigorous examination of the solution structure reveals several key areas requiring architectural hardening:

1. Proration calculations use naive integer division, dropping cents and causing rounding imbalances in financial ledgers.
2. Dunning retry worker lacks exponential backoff, hammering failed cards repeatedly on consecutive days.
3. Webhook handlers lack idempotency protection against duplicate event delivery.
4. Missing indexes on `Subscriptions(CustomerId, Status, CurrentPeriodEnd)`.

---

## 4. Targeted Concrete Improvements (Action Plan)

### A. Architecture & Clean Boundaries
- Implement State Machine pattern using Stateless library to strictly govern subscription lifecycle transitions.

### B. Data Layer, EF Core & Concurrency
- Enforce banker's rounding (`MidpointRounding.ToEven`) on all proration calculations.

### C. API & Enterprise Security Layer
- Add Idempotent Webhook event consumer checking event IDs against database before processing.

### D. Frontend & Integration
- Provide subscription timeline visualization showing renewal dates and upcoming prorations.

### E. DevOps, Reliability & Observability
- Add unit test suite verifying proration math across leap years and month boundaries.

---

## 5. Concrete Code Diff / Implementation Blueprint

### Precise Proration Calculator with Banker's Rounding

#### Before (Vulnerable / Flawed Implementation)
```csharp
// Services/BillingService.cs - Flawed: Floating point math & missing rounding policy
public decimal CalculateProration(decimal oldPlanPrice, decimal newPlanPrice, int daysRemaining, int totalDays)
{
    // Floating point math causes rounding discrepancies!
    double unusedRefund = (double)oldPlanPrice * ((double)daysRemaining / totalDays);
    double newCharge = (double)newPlanPrice * ((double)daysRemaining / totalDays);
    return (decimal)(newCharge - unusedRefund);
}
```

#### After (Hardened Production Architecture)
```csharp
// Services/BillingService.cs - Hardened: Exact Decimal Math & Banker's Rounding
public decimal CalculateProration(decimal oldPlanPrice, decimal newPlanPrice, int daysRemaining, int totalDays)
{
    if (totalDays <= 0) throw new ArgumentException("Total days must be positive.");

    // High precision decimal ratio
    decimal ratio = (decimal)daysRemaining / totalDays;

    decimal unusedRefund = Math.Round(oldPlanPrice * ratio, 2, MidpointRounding.ToEven);
    decimal newCharge = Math.Round(newPlanPrice * ratio, 2, MidpointRounding.ToEven);

    return newCharge - unusedRefund;
}
```

---

## 6. Verification Gates & Action Items

- [ ] Implement the architectural refactor shown in Section 5.
- [ ] Run `dotnet test` and verify all unit and integration tests pass.
- [ ] Execute concurrent stress testing to confirm absence of race conditions.
