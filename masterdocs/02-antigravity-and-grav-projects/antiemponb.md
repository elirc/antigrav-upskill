# Architectural Review & Improvement Proposal: AntiEmpOnb — Global Employee Onboarding Platform

**Document ID**: `ANTIGRAV-antiemponb`  
**Project Slug**: `antiemponb`  
**Location**: `c:\Users\Owner\Desktop\_Organized Desktop\07 Anti Projects\antiemponb`  
**Category**: 07 Anti Projects  
**Primary Tech Stack**: Node.js, Express, PostgreSQL, React (Vite), JWT Auth, Docker Compose  
**Current Maturity Level**: Active Antigravity / Grav Repository

---

## 1. Executive Summary

Multi-stage onboarding portal guiding international hires through document submission, tax forms, identity verification, and hardware provisioning.

This document provides a comprehensive technical audit of the codebase, evaluating its separation of concerns, multi-tenant boundaries, security surface area, and scalability characteristics. Concrete architectural refactorings and code blueprints are provided to elevate the codebase to enterprise production readiness.

---

## 2. Current Architecture & Strengths

### Strengths & Notable Patterns
- Structured multi-step wizard state machine (Invited -> Identity -> Tax -> Direct Deposit -> Review -> Approved).
- Environment configuration with `.env.example` and Docker Compose setup.
- Dedicated `docsclaude` documentation directory with architecture breakdowns.

---

## 3. Critical Deficiencies & Technical Debt

A detailed review of the implementation reveals several critical vulnerabilities, design bottlenecks, and architectural debt:

1. Sensitive employee PII (SSN/Tax IDs, passport scans, bank account details) stored in plaintext in the database.
2. File uploads accepted without MIME-type verification or virus scanning, risking malicious file execution.
3. Step transition endpoints do not enforce sequential order, allowing users to jump directly to 'Approved' state.
4. Authentication token stored in browser localStorage with no refresh rotation.

---

## 4. Targeted Concrete Improvements (Action Plan)

### A. Architecture & Modular Boundaries
- Implement envelope encryption for sensitive fields using AWS KMS or Node.js `crypto` with AES-256-GCM.

### B. Data Layer & Persistence
- Add strict check constraints on onboarding stage enum and state transitions.

### C. API & Security Layer
- Use pre-signed S3 upload URLs with direct-to-bucket upload and clamAV antivirus scan webhook.

### D. Frontend & Developer Experience
- Move JWT to secure HttpOnly cookies and add biometric/passkey (WebAuthn) support.

### E. DevOps, Reliability & Observability
- Add audit trail logging for any staff access to employee PII records.

---

## 5. Concrete Code Diff / Implementation Blueprint

### Field-Level PII Encryption Middleware (AES-256-GCM)

#### Before (Vulnerable / Flawed Implementation)
```typescript
// models/employeeModel.js - Flawed: Storing SSN and Bank Account in Plaintext
async function saveTaxDetails(employeeId, taxId, bankAccountNumber) {
  // PII stored as raw string in Postgres table — catastrophic compliance risk!
  return await db('employee_profiles')
    .where({ id: employeeId })
    .update({
      tax_id: taxId,
      bank_account_number: bankAccountNumber,
      updated_at: db.fn.now()
    });
}
```

#### After (Hardened Production Architecture)
```typescript
// models/employeeModel.js - Hardened: AES-256-GCM Field Encryption
import crypto from 'crypto';

const ALGORITHM = 'aes-256-gcm';
const KEY = Buffer.from(process.env.ENCRYPTION_KEY_HEX!, 'hex'); // 32-byte key

function encrypt(plaintext: string): { ciphertext: string; iv: string; tag: string } {
  const iv = crypto.randomBytes(12);
  const cipher = crypto.createCipheriv(ALGORITHM, KEY, iv);
  let encrypted = cipher.update(plaintext, 'utf8', 'hex');
  encrypted += cipher.final('hex');
  return { ciphertext: encrypted, iv: iv.toString('hex'), tag: cipher.getAuthTag().toString('hex') };
}

async function saveTaxDetails(employeeId: string, taxId: string, bankAccountNumber: string) {
  const encTax = encrypt(taxId);
  const encBank = encrypt(bankAccountNumber);

  return await db('employee_profiles')
    .where({ id: employeeId })
    .update({
      tax_id_encrypted: encTax.ciphertext,
      tax_id_iv: encTax.iv,
      tax_id_tag: encTax.tag,
      bank_account_encrypted: encBank.ciphertext,
      bank_account_iv: encBank.iv,
      bank_account_tag: encBank.tag,
      updated_at: db.fn.now()
    });
}
```

---

## 6. Verification Gates & Action Items

- [ ] Implement the architectural blueprint shown above.
- [ ] Run test suites and verify zero regressions.
- [ ] Verify security controls and tenant isolation under concurrent load testing.
