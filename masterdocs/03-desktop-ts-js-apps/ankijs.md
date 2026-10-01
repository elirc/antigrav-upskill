# Architectural Review & Improvement Proposal: AnkiJS — Local-First Spaced Repetition Flashcard PWA

**Document ID**: `TSJS-ankijs`  
**Project Slug**: `ankijs`  
**Location**: `c:\Users\Owner\Desktop\ankijs`  
**Category**: Desktop Full-Stack TS/JS Apps  
**Primary Tech Stack**: React 18, TypeScript, Vite, Dexie.js, Supabase, ts-fsrs, Vite PWA, React Markdown  
**Current Maturity Level**: Active Application / Monorepo Codebase

---

## 1. Executive Summary

Offline-first flashcard mastery platform: full FSRS algorithm implementation, Markdown card rendering, local Dexie.js database, and optional Supabase cloud synchronization.

This document delivers an in-depth architectural and code review of `ankijs`, assessing its frontend architecture, state management hygiene, security boundaries, performance bottlenecks, and operational reliability. Concrete refactoring blueprints and code diffs are provided to guide immediate enhancements.

---

## 2. Current Architecture & Strengths

### Strengths & Notable Patterns
- State-of-the-art Spaced Repetition algorithm (`ts-fsrs`) outperforming classical SM-2 Anki algorithms.
- Seamless offline-first PWA caching allowing full review sessions on flights/commutes.
- Hybrid synchronization architecture bridging Dexie (local) with Supabase (cloud).

---

## 3. Critical Deficiencies & Technical Debt

A rigorous analysis of the current implementation highlights several vulnerabilities and technical limitations:

1. Two-way synchronization algorithm between IndexedDB and Supabase lacks conflict resolution (Last-Write-Wins can overwrite reviews completed on another device).
2. Markdown rendering allows unsanitized HTML if card creators embed raw HTML snippets.
3. Large image attachments in flashcards bloat IndexedDB and crash mobile browsers during bulk exports.
4. Missing automated tests for the FSRS state transition edge cases.

---

## 4. Targeted Concrete Improvements (Action Plan)

### A. Architecture & State Management
- Implement a 3-way merge sync protocol: record review logs as an append-only event stream so reviews from multiple offline devices merge without conflict.

### B. Data Layer & Storage Hygiene
- Compress card image assets using browser-image-compression before storing in IndexedDB or uploading to Supabase Storage.

### C. API & Security Layer
- Configure strict DOMPurify whitelists for Markdown rendering.

### D. Frontend & Developer Experience (DX)
- Add keyboard shortcuts (Space to reveal, 1-4 for ratings) matching standard desktop Anki muscle memory.

### E. DevOps, Testing & Reliability
- Add unit test suite verifying FSRS algorithm stability across card states.

---

## 5. Concrete Code Diff / Implementation Blueprint

### Append-Only Event Synchronization (Eliminating Conflict Overwrites)

#### Before (Vulnerable / Flawed Implementation)
```typescript
// src/services/sync.ts - Flawed: Last-Write-Wins card object overwrite
export async function syncCard(card: Flashcard) {
  // If card was reviewed on phone and laptop offline, the last synced card overwrites the other!
  await supabase.from('cards').upsert({
    id: card.id,
    due: card.due,
    state: card.state,
    updated_at: new Date()
  });
}
```

#### After (Hardened Production Architecture)
```typescript
// src/services/sync.ts - Hardened: Immutable Review Log Event Sync
export async function syncReviews(reviewLogs: ReviewLog[]) {
  // Syncs immutable review events: both phone and laptop reviews are preserved and recalculated
  const { error } = await supabase.from('review_logs').upsert(
    reviewLogs.map(r => ({
      id: r.id,
      card_id: r.cardId,
      rating: r.rating,
      elapsed_days: r.elapsedDays,
      reviewed_at: r.reviewedAt
    })),
    { onConflict: 'id', ignoreDuplicates: true }
  );

  if (error) throw error;
}
```

---

## 6. Verification Gates & Action Items

- [ ] Execute the refactoring blueprint shown in Section 5.
- [ ] Verify test suite execution (Vitest / Playwright).
- [ ] Measure and confirm performance improvements under simulated latency.
