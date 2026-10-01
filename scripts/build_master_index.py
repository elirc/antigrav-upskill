"""
build_master_index.py
Generates masterdocs/README.md with a comprehensive inventory table,
cross-cutting architectural findings, and systemic engineering recommendations.
"""

import os

MASTER_README = """# Master Engineering Audit & Project Review Directory

> **Comprehensive Architectural Audit, Technical Debt Review, and Actionable Improvement Blueprints for Every Project on this Local Machine.**

This master documentation hub provides a systematic, senior-architectural review of all **59 codebases and system specifications** discovered across the Antigravity local development environment. Each project has a dedicated, deep-dive review document containing executive summaries, current strengths, critical deficiencies, concrete action plans across 5 engineering dimensions, and before/after code refactoring blueprints.

---

## Master Directory Taxonomy

The 59 projects are organized into 5 primary categories inside `masterdocs/`:

```
masterdocs/
├── README.md                                    # Master Directory & Systemic Architectural Audit (this file)
├── 01-antigrav-curriculum/                      # 20 Tier 1 & Tier 2 Curriculum Project Specifications
│   ├── 01-task-manager.md ... 20-multivendor-ecommerce.md
├── 02-antigravity-and-grav-projects/            # 9 Native Antigravity & Grav Systems
│   ├── antihelpdesk.md ... gravreviewboardjspy.md
├── 03-desktop-ts-js-apps/                       # 9 Standalone Desktop TypeScript / JavaScript Apps
│   ├── devdeck.md ... buildbusinesses.md
├── 04-desktop-dotnet-systems/                   # 14 Desktop .NET Clean Architecture & Enterprise Systems
│   ├── campusops.md ... nethris.md
└── 05-grok-domain-clones/                       # 7 Grok Full-Stack Educational Domain Clones
    ├── grokbuildecommerceproject.md ... grokbuildteamproject.md
```

---

## 1. Complete Project Inventory Matrix

| # | Project Name | Category | Primary Tech Stack | Review Document Link | Key Architectural Focus |
|---|---|---|---|---|---|
| **01** | Personal Task Manager | Antigrav Curriculum | React, Express, Knex, Postgres | [01-task-manager.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/01-antigrav-curriculum/01-task-manager.md) | Query pagination, indexes, Zod validation |
| **02** | Contact Book | Antigrav Curriculum | React, Express, Knex, Postgres | [02-contact-book.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/01-antigrav-curriculum/02-contact-book.md) | Relational transactions, JSON aggregation |
| **03** | Expense Tracker | Antigrav Curriculum | React, Express, Knex, Chart.js | [03-expense-tracker.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/01-antigrav-curriculum/03-expense-tracker.md) | Server SQL rollups, integer currency cents |
| **04** | Markdown Notes App | Antigrav Curriculum | React, Express, Knex, DOMPurify | [04-notes-app.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/01-antigrav-curriculum/04-notes-app.md) | Optimistic concurrency, DOMPurify XSS guard |
| **05** | Recipe Manager | Antigrav Curriculum | React, Express, Knex, JWT | [05-recipe-manager.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/01-antigrav-curriculum/05-recipe-manager.md) | IDOR authorization middleware, HttpOnly cookies |
| **06** | Bookmark Manager | Antigrav Curriculum | React, Express, Knex, Zod | [06-bookmark-manager.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/01-antigrav-curriculum/06-bookmark-manager.md) | SSRF defense, asynchronous scraping |
| **07** | Blog Platform | Antigrav Curriculum | React, Express, Knex, Postgres | [07-blog-platform.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/01-antigrav-curriculum/07-blog-platform.md) | Recursive CTE comments, atomic slug uniqueness |
| **08** | Kanban Board | Antigrav Curriculum | React, Express, Knex, dnd-kit | [08-kanban-board.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/01-antigrav-curriculum/08-kanban-board.md) | Fractional Lexorank ordering, single-row update |
| **09** | Job Application Tracker | Antigrav Curriculum | React, Express, Knex, Zod | [09-job-tracker.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/01-antigrav-curriculum/09-job-tracker.md) | Finite state machine, salary validation |
| **10** | Inventory Management System | Antigrav Curriculum | React, Express, Knex, Postgres | [10-inventory-system.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/01-antigrav-curriculum/10-inventory-system.md) | Pessimistic row locking, immutable ledger |
| **11** | Poll / Survey Builder | Antigrav Curriculum | React, Express, Knex, Postgres | [11-survey-builder.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/01-antigrav-curriculum/11-survey-builder.md) | Privacy-preserving IP hashing, spam guard |
| **12** | Multi-User Chat App | Antigrav Curriculum | React, Express, Knex, Postgres | [12-chat-app.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/01-antigrav-curriculum/12-chat-app.md) | EventEmitter long-polling, presence debounce |
| **13** | E-Commerce Storefront | Antigrav Curriculum | React, Express, Knex, Postgres | [13-ecommerce-store.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/01-antigrav-curriculum/13-ecommerce-store.md) | Atomic transactional checkout, price freeze |
| **14** | Appointment Booking System | Antigrav Curriculum | React, Express, Knex, date-fns | [14-appointment-booking.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/01-antigrav-curriculum/14-appointment-booking.md) | PostgreSQL Exclusion Constraints, zero double-booking |
| **15** | REST API Testing Tool | Antigrav Curriculum | React, Express, Knex, Axios | [15-api-tester.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/01-antigrav-curriculum/15-api-tester.md) | SSRF proxy guard, bounded response buffers |
| **16** | Team Project Management | Antigrav Curriculum | React, Express, Postgres, Redis | [16-team-project-management.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/01-antigrav-curriculum/16-team-project-management.md) | Multi-tenant query scoping, RBAC Redis cache |
| **17** | Customer Support Ticket System | Antigrav Curriculum | React, Express, BullMQ, Redis | [17-customer-support-ticket.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/01-antigrav-curriculum/17-customer-support-ticket.md) | BullMQ job deduplication, SLA business days |
| **18** | Learning Management System | Antigrav Curriculum | React, Express, MinIO S3, BullMQ | [18-learning-management-system.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/01-antigrav-curriculum/18-learning-management-system.md) | Pre-signed S3 upload/download URLs, media security |
| **19** | Real-Time Chat Application | Antigrav Curriculum | React, Socket.io, Redis Adapter | [19-realtime-chat.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/01-antigrav-curriculum/19-realtime-chat.md) | Handshake JWT auth, Socket.io Redis adapter |
| **20** | Multi-Vendor Marketplace | Antigrav Curriculum | React, Express, Stripe Connect | [20-multivendor-ecommerce.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/01-antigrav-curriculum/20-multivendor-ecommerce.md) | Idempotent Stripe webhooks, split payouts |
| **21** | AntiHelpdesk | Antigravity Native | Express, Prisma, Postgres, React | [antihelpdesk.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/02-antigravity-and-grav-projects/antihelpdesk.md) | Prisma multi-tenant client extension |
| **22** | AntiInv | Antigravity Native | Express, Knex, Postgres, React | [antiinv.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/02-antigravity-and-grav-projects/antiinv.md) | Row-locked transfer transactions, audit ledger |
| **23** | AntiEmpOnb | Antigravity Native | Express, Postgres, React, Docker | [antiemponb.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/02-antigravity-and-grav-projects/antiemponb.md) | AES-256-GCM PII field encryption |
| **24** | GlobalWorkforce OS | Antigravity Native | Turborepo, Next.js, Postgres | [antitestbuild.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/02-antigravity-and-grav-projects/antitestbuild.md) | Deterministic BigInt payroll math, FX lock |
| **25** | Velocity Grid (VG) | Antigravity Native | Next.js 14, Prisma, Redis | [vg.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/02-antigravity-and-grav-projects/vg.md) | Server Action tenant guards, Zod validation |
| **26** | VG Demo (GlobalHire) | Antigravity Native | Node.js, Express, React | [vgdemo.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/02-antigravity-and-grav-projects/vgdemo.md) | React Error Boundaries, loading skeletons |
| **27** | Grav1Pretalx | Antigravity Native | Python / Django, Postgres, Celery | [grav1pretalx.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/02-antigravity-and-grav-projects/grav1pretalx.md) | PostgreSQL Exclusion Constraints on rooms |
| **28** | GraveOpenJSPy | Antigravity Native | FastAPI, TypeScript, WebSockets | [graveopenjspy.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/02-antigravity-and-grav-projects/graveopenjspy.md) | Secret ballot anonymity separation |
| **29** | GravReviewBoard | Antigravity Native | Python, TypeScript, Git CLI | [gravreviewboardjspy.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/02-antigravity-and-grav-projects/gravreviewboardjspy.md) | Safe subprocess git diffing, diff chunk cache |
| **30** | DevDeck | Desktop TS/JS | React 18, Vite, Dexie, Zustand | [devdeck.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/03-desktop-ts-js-apps/devdeck.md) | Web Worker syntax highlighting, Web Crypto |
| **31** | FormForge | Desktop TS/JS | Turborepo, Next.js, Tailwind | [formforge.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/03-desktop-ts-js-apps/formforge.md) | Dynamic runtime Zod schema compilation |
| **32** | GitJira | Desktop TS/JS | Turborepo, Node, Playwright, Fly | [gitjira-app.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/03-desktop-ts-js-apps/gitjira-app.md) | Durable webhook buffer, Jira rate-limit backoff |
| **33** | BuildEvent | Desktop TS/JS | Next.js 14, Fastify, Redis, Stripe | [buildevent.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/03-desktop-ts-js-apps/buildevent.md) | Atomic Redis Lua script seat hold |
| **34** | SkillForgeJS | Desktop TS/JS | Next.js 15, Prisma, CodeMirror, FSRS | [skillforgejs.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/03-desktop-ts-js-apps/skillforgejs.md) | Sandboxed Web Worker runner, CPU hard timeout |
| **35** | BuildWhiteboard | Desktop TS/JS | React 18, WebSockets, Docker | [buildwhiteboard.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/03-desktop-ts-js-apps/buildwhiteboard.md) | Yjs CRDT conflict-free canvas convergence |
| **36** | AnkiJS | Desktop TS/JS | React 18, Dexie, Supabase, FSRS | [ankijs.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/03-desktop-ts-js-apps/ankijs.md) | Append-only review log event synchronization |
| **37** | JobTrack | Desktop TS/JS | React 18, Vite, LocalStorage | [jobtrack.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/03-desktop-ts-js-apps/jobtrack.md) | Zod safe parsing on localStorage hydration |
| **38** | BuildBusinesses | Desktop TS/JS | Next.js 15 App Router, React 19 | [buildbusinesses.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/03-desktop-ts-js-apps/buildbusinesses.md) | Dynamic OpenGraph metadata, SSG |
| **39** | CampusOps | Desktop .NET | .NET 8, Clean Arch, EF Core | [campusops.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/04-desktop-dotnet-systems/campusops.md) | MediatR CQRS, optimistic concurrency tokens |
| **40** | MeterForge | Desktop .NET | .NET 8, Clean Arch, EF Core | [meterforge.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/04-desktop-dotnet-systems/meterforge.md) | System.Threading.Channels batch ingestion buffer |
| **41** | GlobeHire | Desktop .NET | .NET 8, Clean Arch, EF Core | [globehire.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/04-desktop-dotnet-systems/globehire.md) | EF Core Global Query Filters for multi-tenancy |
| **42** | BorrowBox | Desktop .NET | .NET 8, Clean Arch, EF Core | [borrowbox.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/04-desktop-dotnet-systems/borrowbox.md) | DDD Aggregate Root encapsulation, loan locks |
| **43** | NetAiOps | Desktop .NET | .NET 8, Semantic Kernel, pgvector | [netairag.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/04-desktop-dotnet-systems/netairag.md) | Streaming token responses via SSE / IAsyncEnumerable |
| **44** | NetAuth0 | Desktop .NET | .NET 8, OpenIddict, Redis | [netauth.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/04-desktop-dotnet-systems/netauth.md) | Refresh token family reuse detection |
| **45** | NetDropbox | Desktop .NET | .NET 8, EF Core, MinIO S3 | [netdrop.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/04-desktop-dotnet-systems/netdrop.md) | Pre-signed S3 multipart direct browser upload |
| **46** | NetIntercom | Desktop .NET | .NET 8, SignalR, Hangfire | [netintercom.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/04-desktop-dotnet-systems/netintercom.md) | Redis SignalR backplane, verified visitor identity |
| **47** | NetLinear | Desktop .NET | .NET 8, MediatR, CQRS | [netlinear.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/04-desktop-dotnet-systems/netlinear.md) | Fractional Lexorank ordering, single-row update |
| **48** | NetNotion | Desktop .NET | .NET 8, EF Core, Postgres JSONB | [netnotion.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/04-desktop-dotnet-systems/netnotion.md) | Materialized permission paths, Yjs CRDT |
| **49** | NetShopifyLite | Desktop .NET | .NET 8, Clean Arch, Stripe | [netshop.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/04-desktop-dotnet-systems/netshop.md) | Transactional Outbox pattern, reliable messaging |
| **50** | NetRamp | Desktop .NET | .NET 8, Minimal APIs, EF Core | [netramp.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/04-desktop-dotnet-systems/netramp.md) | Distributed Redis lock on corporate card limit |
| **51** | NetStripe | Desktop .NET | .NET 8, Minimal APIs, EF Core | [netstripe.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/04-desktop-dotnet-systems/netstripe.md) | Banker's rounding on subscription proration |
| **52** | NetHRIS | Desktop .NET | .NET 8, ASP.NET Core, EF Core | [nethris.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/04-desktop-dotnet-systems/nethris.md) | Row-locked PTO balance deduction, PII DTOs |
| **53** | Grok E-Commerce | Grok Domain Clone | Express, Prisma, Postgres, React | [grokbuildecommerceproject.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/05-grok-domain-clones/grokbuildecommerceproject.md) | Atomic inventory deduction condition guard |
| **54** | Grok Support | Grok Domain Clone | Express, Prisma, Postgres, React | [grokbuildsupportproject.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/05-grok-domain-clones/grokbuildsupportproject.md) | Role-based DTO projection shielding notes |
| **55** | Grok HR | Grok Domain Clone | Express, Prisma, Postgres, React | [grokbuildhrproject.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/05-grok-domain-clones/grokbuildhrproject.md) | Recursive CTE for single-query org tree |
| **56** | Grok Order | Grok Domain Clone | Express, Prisma, Postgres, React | [grokbuildorderproject.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/05-grok-domain-clones/grokbuildorderproject.md) | Strict FSM validation for fulfillment lifecycle |
| **57** | Grok Multi-Tenant | Grok Domain Clone | Express, Prisma, Postgres, React | [grokbuildmultitenantproject.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/05-grok-domain-clones/grokbuildmultitenantproject.md) | Prisma multi-tenant automated query extension |
| **58** | Grok PPM | Grok Domain Clone | Express, Prisma, Postgres, React | [grokbuildppmproject.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/05-grok-domain-clones/grokbuildppmproject.md) | Row-locked portfolio budget ceiling guard |
| **59** | Grok Team | Grok Domain Clone | Express, Prisma, Postgres, React | [grokbuildteamproject.md](file:///c:/Users/Owner/Desktop/antigravupskill/masterdocs/05-grok-domain-clones/grokbuildteamproject.md) | Fractional Lexorank reordering & version tokens |

---

## 2. Cross-Cutting Technical Debt & Systemic Engineering Vulnerabilities

Across the audit of all 59 projects, five fundamental architectural anti-patterns recurred across multiple codebases:

### A. Concurrency Collisions & Inventory Race Conditions
- **Occurrence**: Identified in e-commerce checkouts (`01-task-manager`, `10-inventory-system`, `13-ecommerce-store`, `antiinv`, `buildevent`, `netshop`, `grokbuildecommerceproject`).
- **Failure Mode**: The application code reads available stock (`if stock >= qty`), and then issues an `UPDATE` in a separate statement. Under concurrent user checkout, both requests pass the `if` check and decrement, driving stock into negative balances.
- **Systemic Remedy**: Enforce database-level `CHECK (stock >= 0)` constraints combined with either **Pessimistic Row Locking** (`SELECT ... FOR UPDATE` / `forUpdate()`) or **Conditional Atomic Updates** (`UPDATE ... WHERE stock >= :qty`).

### B. Multi-Tenancy Data Leak Vectors
- **Occurrence**: Found across all multi-tenant systems (`16-team-project-management`, `antihelpdesk`, `globehire`, `grokbuildmultitenantproject`).
- **Failure Mode**: Multi-tenant scoping was implemented by manually writing `where: { tenantId }` in every controller or service. A single forgotten `tenantId` by a developer exposes cross-tenant records across the entire SaaS platform.
- **Systemic Remedy**: Enforce automated engine-level query scoping:
  - In Node/Prisma: Use Prisma Client Extensions (`$extends`) to automatically inject the active tenant context into all reads, writes, and deletes.
  - In .NET / EF Core: Use Global Query Filters (`modelBuilder.Entity<T>().HasQueryFilter(e => e.TenantId == _tenant.Id)`).
  - In PostgreSQL: Use native Row-Level Security (RLS) policies with session tenant variables (`SET LOCAL app.current_tenant_id = '...'`).

### C. Authentication Hygiene & Token Security
- **Occurrence**: Widespread across early curriculum projects and frontend apps (`05-recipe-manager`, `antiemponb`, `jobtrack`).
- **Failure Mode**: Storing sensitive JWT tokens in browser `localStorage` leaves tokens vulnerable to XSS exfiltration. Furthermore, refresh tokens lacked reuse detection, and sensitive PII (SSNs, bank account details) was stored unencrypted in plaintext database tables.
- **Systemic Remedy**:
  - Migrate all session tokens to `HttpOnly`, `SameSite=Lax`, `Secure` cookies.
  - Implement Refresh Token Family tracking: if an old refresh token is reused, immediately revoke all tokens in that family.
  - Apply application-level AES-256-GCM envelope encryption on sensitive PII columns.

### D. Reordering Cascades & O(N) Table Rewrites
- **Occurrence**: Present in all kanban boards and task managers (`08-kanban-board`, `netlinear`, `grokbuildteamproject`).
- **Failure Mode**: Reordering cards used integer positions (`position = 1, 2, 3...`). Moving a card from position 50 to position 1 required shifting 49 other rows in the database, locking the entire column and creating massive write amplification.
- **Systemic Remedy**: Adopt **Fractional Indexing (Lexorank)**: assign floating-point or lexicographical strings (e.g. midpoint between `"a"` and `"b"` is `"an"`). Moving an item modifies exactly 1 row in O(1) time without updating neighbors.

### E. Server Thread Starvation & Large Payload Sinks
- **Occurrence**: Detected in file storage, video platforms, and diff viewers (`18-learning-management-system`, `netdrop`, `gravreviewboardjspy`).
- **Failure Mode**: Proxying large file streams (500MB videos or 1GB file uploads) directly through Node.js Express or ASP.NET Core server processes exhausts network bandwidth, consumes socket pools, and blocks the event loop.
- **Systemic Remedy**: Offload all heavy media and document streaming to object storage (MinIO / AWS S3) via **Pre-Signed Direct Upload and Download URLs**, keeping the application server strictly as a lightweight authorization coordinator.

---

## 3. Recommended Engineering Growth Roadmap

To extract maximum technical learning from these projects, prioritize implementation and hardening in the following sequence:

```mermaid
graph TD
    T0["1. Foundation Mastery<br/>(Task Manager, Contact Book, Expense Tracker)"] --> T1["2. Auth & Concurrency Hardening<br/>(Recipe Manager, Inventory, Kanban Lexorank)"]
    T1 --> T2["3. Multi-Tenancy & Distributed Jobs<br/>(Team PM, BullMQ Ticket Helpdesk, MinIO LMS)"]
    T2 --> T3["4. Enterprise Architecture<br/>(CampusOps, MeterForge, NetLinear, NetAuth0)"]
    T3 --> T4["5. High-Scale Capstones<br/>(Velocity Grid EOR, BuildEvent Fastify, Realtime CRDT)"]
```

1. **Sprint 1: Database Invariants & Concurrency**: Complete `10-inventory-system` and `08-kanban-board` to master PostgreSQL row locks (`FOR UPDATE`), check constraints, and Lexorank fractional indexing.
2. **Sprint 2: Zero-Leak Multi-Tenancy**: Harden `antihelpdesk` and `globehire` using Prisma Client Extensions and EF Core Global Query Filters.
3. **Sprint 3: Enterprise Event-Driven Architecture**: Implement the Transactional Outbox pattern in `netshop` and high-throughput channel buffering in `meterforge`.
4. **Sprint 4: Real-Time Multiplayer Collaboration**: Study and implement Yjs CRDT canvas synchronization in `buildwhiteboard` and `netnotion`.
"""

def build_index():
    dest = os.path.join("masterdocs", "README.md")
    with open(dest, "w", encoding="utf-8") as f:
        f.write(MASTER_README.strip() + "\n")
    print(f"Generated: {dest}")

if __name__ == "__main__":
    build_index()
