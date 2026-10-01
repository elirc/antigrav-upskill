# Architectural Review & Improvement Proposal: SkillForgeJS — Full-Stack Interactive Learning Platform

**Document ID**: `TSJS-skillforgejs`  
**Project Slug**: `skillforgejs`  
**Location**: `c:\Users\Owner\Desktop\skillforgejs`  
**Category**: Desktop Full-Stack TS/JS Apps  
**Primary Tech Stack**: Next.js 15 App Router, TypeScript, Prisma ORM, NextAuth / Auth.js, CodeMirror 6, ts-fsrs, Stripe, Zustand, Vitest, Playwright  
**Current Maturity Level**: Active Application / Monorepo Codebase

---

## 1. Executive Summary

Modern technical education platform: in-browser code editor, interactive coding challenges, Free Spaced Repetition Scheduler (FSRS), and subscription memberships.

This document delivers an in-depth architectural and code review of `skillforgejs`, assessing its frontend architecture, state management hygiene, security boundaries, performance bottlenecks, and operational reliability. Concrete refactoring blueprints and code diffs are provided to guide immediate enhancements.

---

## 2. Current Architecture & Strengths

### Strengths & Notable Patterns
- Advanced Spaced Repetition algorithm (`ts-fsrs`) maximizing long-term concept retention.
- Modern CodeMirror 6 editor with JavaScript language mode and dark syntax theme.
- Extensive testing suite configured with both Vitest (unit) and Playwright (E2E).
- Next.js 15 App Router with typed server actions and NextAuth.

---

## 3. Critical Deficiencies & Technical Debt

A rigorous analysis of the current implementation highlights several vulnerabilities and technical limitations:

1. Client-side code execution runs inside unsandboxed Web Workers without memory bounds or CPU execution timeout, vulnerable to `while(true)` browser tab freezing.
2. FSRS card schedule updates lack transactional idempotency, causing review interval corruption on multiple quick clicks.
3. Prisma queries in Server Actions lack pagination on student review queues.
4. Subscription status check does not verify Stripe webhook signature timestamps.

---

## 4. Targeted Concrete Improvements (Action Plan)

### A. Architecture & State Management
- Execute user JavaScript code inside an isolated WebAssembly QuickJS sandbox with hard 2-second timeouts and memory limits.

### B. Data Layer & Storage Hygiene
- Wrap FSRS review evaluations and schedule calculations in Prisma interactive transactions.

### C. API & Security Layer
- Implement cursor-based pagination for review card queues and verify Stripe webhook signature timestamps.

### D. Frontend & Developer Experience (DX)
- Add optimistic UI feedback on rating buttons (Again, Hard, Good, Easy) with rollback.

### E. DevOps, Testing & Reliability
- Add automated test coverage for FSRS calculation transitions in Vitest and E2E in Playwright.

---

## 5. Concrete Code Diff / Implementation Blueprint

### Sandboxed Code Runner with Hard 2-Second CPU Timeout

#### Before (Vulnerable / Flawed Implementation)
```typescript
// src/utils/codeRunner.ts - Flawed: Unsandboxed eval in client UI
export function runCode(userCode: string) {
  // Freezes the entire browser tab if user writes: while(true) {}!
  try {
    const result = new Function(userCode)();
    return { output: String(result) };
  } catch (err: any) {
    return { error: err.message };
  }
}
```

#### After (Hardened Production Architecture)
```typescript
// src/utils/sandboxedRunner.ts - Hardened: Web Worker with Hard Timeout Termination
export function executeSandboxed(code: string, timeoutMs: number = 2000): Promise<{ output: string; error?: string }> {
  return new Promise((resolve) => {
    // Blob worker for zero-install execution sandbox
    const workerScript = `
      self.onmessage = function(e) {
        try {
          const logs = [];
          const customConsole = { log: (...args) => logs.push(args.join(' ')) };
          const fn = new Function('console', e.data);
          fn(customConsole);
          self.postMessage({ success: true, output: logs.join('\n') });
        } catch (err) {
          self.postMessage({ success: false, error: err.message });
        }
      };
    `;

    const blob = new Blob([workerScript], { type: 'application/javascript' });
    const worker = new Worker(URL.createObjectURL(blob));

    const timer = setTimeout(() => {
      worker.terminate(); // Forcefully kills infinite loops
      resolve({ output: '', error: 'Execution Timeout: Code exceeded 2 seconds' });
    }, timeoutMs);

    worker.onmessage = (e) => {
      clearTimeout(timer);
      worker.terminate();
      resolve(e.data.success ? { output: e.data.output } : { output: '', error: e.data.error });
    };

    worker.postMessage(code);
  });
}
```

---

## 6. Verification Gates & Action Items

- [ ] Execute the refactoring blueprint shown in Section 5.
- [ ] Verify test suite execution (Vitest / Playwright).
- [ ] Measure and confirm performance improvements under simulated latency.
