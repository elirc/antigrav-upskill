# Architectural Review & Improvement Proposal: Velocity Grid (VG) — Employer-of-Record Core MVP

**Document ID**: `ANTIGRAV-vg`  
**Project Slug**: `vg`  
**Location**: `c:\Users\Owner\Desktop\_Organized Desktop\09 Grav And VG Projects\vg`  
**Category**: 09 Grav And VG Projects  
**Primary Tech Stack**: Next.js 14 (App Router), Prisma ORM, PostgreSQL, Redis, Tailwind CSS, Docker Compose  
**Current Maturity Level**: Active Antigravity / Grav Repository

---

## 1. Executive Summary

Full-stack EOR platform MVP with contract authoring, country partner validation, timesheet submission, and milestone-based invoice billing.

This document provides a comprehensive technical audit of the codebase, evaluating its separation of concerns, multi-tenant boundaries, security surface area, and scalability characteristics. Concrete architectural refactorings and code blueprints are provided to elevate the codebase to enterprise production readiness.

---

## 2. Current Architecture & Strengths

### Strengths & Notable Patterns
- Modern Next.js App Router architecture leveraging React Server Components (RSC) and Server Actions.
- Prisma schema with rich domain models covering Contracts, Invoices, Organizations, and Contractors.
- Clean visual dashboard with status indicators and document preview.
- Dockerized local dependencies (PostgreSQL 16, Redis 7).

---

## 3. Critical Deficiencies & Technical Debt

A detailed review of the implementation reveals several critical vulnerabilities, design bottlenecks, and architectural debt:

1. Server Actions lack comprehensive authorization checks, relying solely on client session presence without entity ownership verification.
2. Direct file uploads stored on local file system rather than S3-compatible cloud storage, breaking horizontal scaling.
3. Invoice generation executes non-atomic queries, risking invoice creation without corresponding billable items.
4. Cache invalidation in Redis lacks standardized tagging (`revalidateTag`), causing stale dashboard metrics.

---

## 4. Targeted Concrete Improvements (Action Plan)

### A. Architecture & Modular Boundaries
- Enforce Server Action guard pattern wrapping actions with Zod validation, tenant context, and permission checks.

### B. Data Layer & Persistence
- Wrap invoice finalization and balance debiting inside Prisma interactive transactions (`prisma.$transaction`).

### C. API & Security Layer
- Integrate S3 / MinIO pre-signed URLs for contract document storage.

### D. Frontend & Developer Experience
- Leverage React `useOptimistic` hook for smooth timesheet status updates.

### E. DevOps, Reliability & Observability
- Add GitHub Actions CI pipeline running Prisma migrations and Playwright E2E tests.

---

## 5. Concrete Code Diff / Implementation Blueprint

### Secure Server Action Wrapper with Zod Validation & Tenant Guard

#### Before (Vulnerable / Flawed Implementation)
```typescript
// src/app/actions/contract.ts - Flawed: Missing authorization and input validation
'use server';
import { prisma } from '@/lib/prisma';

export async function updateContractStatus(contractId: string, newStatus: string) {
  // Vulnerability: No check that caller owns this contract or has Admin rights!
  await prisma.contract.update({
    where: { id: contractId },
    data: { status: newStatus }
  });
}
```

#### After (Hardened Production Architecture)
```typescript
// src/app/actions/contract.ts - Hardened: Authenticated, Authorized & Validated
'use server';
import { prisma } from '@/lib/prisma';
import { getAuthenticatedSession } from '@/lib/auth';
import { z } from 'zod';

const UpdateStatusSchema = z.object({
  contractId: z.string().uuid(),
  status: z.enum(['DRAFT', 'ACTIVE', 'PAUSED', 'TERMINATED'])
});

export async function updateContractStatus(rawInput: unknown) {
  const session = await getAuthenticatedSession();
  if (!session || !session.orgId) throw new Error('Unauthorized');

  const { contractId, status } = UpdateStatusSchema.parse(rawInput);

  // Verify ownership & RBAC
  const contract = await prisma.contract.findFirst({
    where: { id: contractId, organizationId: session.orgId }
  });
  if (!contract) throw new Error('Contract not found or unauthorized');

  return await prisma.contract.update({
    where: { id: contractId },
    data: { status, updatedAt: new Date() }
  });
}
```

---

## 6. Verification Gates & Action Items

- [ ] Implement the architectural blueprint shown above.
- [ ] Run test suites and verify zero regressions.
- [ ] Verify security controls and tenant isolation under concurrent load testing.
