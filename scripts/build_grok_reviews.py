"""
build_grok_reviews.py
Generates 7 deep-dive architectural review documents for Category 5:
Grok Full-Stack Domain Clones in masterdocs/05-grok-domain-clones/.
"""

import os

GROK_PROJECTS = [
    {
        "slug": "grokbuildecommerceproject",
        "title": "GrokBuild E-Commerce — Full-Stack Marketplace Platform",
        "path": r"c:\Users\Owner\Desktop\grokbuildecommerceproject",
        "stack": "Node.js / Express, Prisma ORM, PostgreSQL, React (Vite), Docker Compose, Stripe",
        "summary": "Educational full-stack e-commerce marketplace: product catalog, category navigation, shopping cart sessions, checkout processing, and inventory adjustment.",
        "strengths": [
            "Extensive learning documentation including `JOURNAL.md` and `PHASE_PLANS.md` tracking architecture evolution.",
            "Containerized local developer environment via docker-compose (PostgreSQL 16 + Express API).",
            "Clear relational data model defined in Prisma schema."
        ],
        "deficiencies": [
            "Inventory stock deduction is vulnerable to concurrency race conditions: two simultaneous checkouts for the last item can both succeed, leading to negative stock.",
            "Prisma queries in route handlers lack transactional wrappers across multi-item checkout operations.",
            "Cart totals calculated without server-side revalidation of current item pricing.",
            "Missing pagination on product catalog listings."
        ],
        "improvements": {
            "arch": "Implement transactional checkout using Prisma `$transaction` with optimistic concurrency tokens (`version`) or raw SQL pessimistic row locking (`SELECT FOR UPDATE`).",
            "data": "Add database constraint `CHECK (stock >= 0)` to guarantee zero overselling at the database storage engine level.",
            "api": "Recalculate order line totals server-side during Stripe PaymentIntent creation, freezing prices in `OrderItem`.",
            "frontend": "Add optimistic cart badge updates and cart persistence across browser refreshes.",
            "devops": "Add automated seed data verifying 500+ product catalog load performance."
        },
        "diff_title": "Atomic Inventory Deduction with Optimistic Concurrency Token",
        "diff_before": """// backend/src/services/orderService.ts - Flawed: Race condition allows overselling
export async function createOrder(cartItems: CartItem[], userId: string) {
  for (const item of cartItems) {
    const product = await prisma.product.findUnique({ where: { id: item.productId } });
    if (product.stock < item.quantity) throw new Error('Out of stock');

    // Race window! Another order can decrement stock concurrently!
    await prisma.product.update({
      where: { id: item.productId },
      data: { stock: product.stock - item.quantity }
    });
  }
  return await prisma.order.create({ data: { userId, items: { create: cartItems } } });
}""",
        "diff_after": """// backend/src/services/orderService.ts - Hardened: Atomic Transaction with Condition Guard
export async function createOrder(cartItems: CartItem[], userId: string) {
  return await prisma.$transaction(async (tx) => {
    for (const item of cartItems) {
      // Atomic update with condition check: fails if stock is insufficient
      const updated = await tx.product.updateMany({
        where: {
          id: item.productId,
          stock: { gte: item.quantity } // Guaranteed non-negative
        },
        data: {
          stock: { decrement: item.quantity },
          version: { increment: 1 }
        }
      });

      if (updated.count === 0) {
        throw new ConflictError(`Insufficient stock for product ID: ${item.productId}`);
      }
    }

    return await tx.order.create({
      data: {
        userId,
        status: 'CONFIRMED',
        items: {
          create: cartItems.map(i => ({
            productId: i.productId,
            quantity: i.quantity,
            priceCents: i.priceCents
          }))
        }
      }
    });
  });
}"""
    },
    {
        "slug": "grokbuildsupportproject",
        "title": "GrokBuild Support — Customer Helpdesk & Knowledge Base",
        "path": r"c:\Users\Owner\Desktop\grokbuildsupportproject",
        "stack": "Node.js, Express, Prisma ORM, PostgreSQL, React, Tailwind CSS",
        "summary": "Customer service platform: ticket triage workflows, knowledge base articles, internal team collaboration notes, and SLA tracking.",
        "strengths": [
            "Clear role distinction (Customer, Agent, Admin).",
            "Knowledge base integration allowing agents to convert ticket resolutions into searchable articles.",
            "Detailed phase plans documenting engineering milestones."
        ],
        "deficiencies": [
            "Internal staff notes (`isInternal = true`) exposed in API responses when tickets are queried by customers.",
            "Article full-text search uses unindexed `contains` filters, resulting in full table scans.",
            "Agent ticket reassignment lacks concurrency control.",
            "No message queue for customer email notifications."
        ],
        "improvements": {
            "arch": "Implement strict DTO serialization filtering out internal staff notes based on requester role.",
            "data": "Add PostgreSQL full-text search with GIN index on article `(title, content)`.",
            "api": "Decouple email notifications to BullMQ background queue.",
            "frontend": "Add markdown preview for ticket comments and KB articles with DOMPurify sanitization.",
            "devops": "Add automated seed data with sample tickets and articles across 5 departments."
        },
        "diff_title": "Role-Based DTO Projection Guarding Internal Staff Notes",
        "diff_before": """// backend/src/controllers/ticketController.ts - Flawed: Exposes internal notes to customers
export async function getTicketDetails(req: Request, res: Response) {
  const { id } = req.params;
  // Security flaw: Returns all messages, including private internal staff discussions!
  const ticket = await prisma.ticket.findUnique({
    where: { id },
    include: { messages: true }
  });
  res.json({ success: true, data: ticket });
}""",
        "diff_after": """// backend/src/controllers/ticketController.ts - Hardened: Scoped Projection
export async function getTicketDetails(req: Request, res: Response) {
  const { id } = req.params;
  const isAgent = req.user.role === 'AGENT' || req.user.role === 'ADMIN';

  const ticket = await prisma.ticket.findUnique({
    where: { id },
    include: {
      messages: {
        where: isAgent ? {} : { isInternal: false }, // Strip internal notes for customers
        orderBy: { createdAt: 'asc' }
      }
    }
  });

  if (!ticket) return res.status(404).json({ error: 'Ticket not found' });
  if (!isAgent && ticket.customerId !== req.user.id) {
    return res.status(403).json({ error: 'Unauthorized' });
  }

  res.json({ success: true, data: ticket });
}"""
    },
    {
        "slug": "grokbuildhrproject",
        "title": "GrokBuild HR — People Operations & Directory Platform",
        "path": r"c:\Users\Owner\Desktop\grokbuildhrproject",
        "stack": "Node.js / Express, Prisma ORM, PostgreSQL, React (Vite), Docker Compose",
        "summary": "Human resources platform: employee directory, department structures, leave request approval workflows, and compensation tracking.",
        "strengths": [
            "Clean Prisma schema modeling departments, managers, and employee profiles.",
            "Leave request status workflow (Pending, Approved, Rejected, Cancelled).",
            "Educational journal tracking implementation decisions."
        ],
        "deficiencies": [
            "Employee salary and SSN/Tax ID stored unencrypted in PostgreSQL.",
            "Concurrent leave requests can bypass PTO balance limits, overdrawing balances into negative hours.",
            "Organizational reporting tree queries execute N+1 database roundtrips.",
            "Lack of audit logs on sensitive employee profile edits."
        ],
        "improvements": {
            "arch": "Implement application-level AES-256-GCM encryption for compensation and tax identifier columns.",
            "data": "Add database constraint `CHECK (ptoBalanceHours >= 0)`.",
            "api": "Use PostgreSQL Recursive CTE to fetch entire organizational chart in a single query.",
            "frontend": "Add interactive department hierarchy visualization.",
            "devops": "Add automated seed data verifying deep manager-report hierarchies."
        },
        "diff_title": "Recursive CTE for Single-Query Org Hierarchy Retrieval",
        "diff_before": """// backend/src/services/orgService.ts - Flawed: In-memory recursion with N+1 queries
export async function getReportingTree(managerId: string) {
  const reports = await prisma.employee.findMany({ where: { managerId } });
  for (const rep of reports) {
    // N+1 query loop for every manager level!
    (rep as any).subordinates = await getReportingTree(rep.id);
  }
  return reports;
}""",
        "diff_after": """// backend/src/services/orgService.ts - Hardened: PostgreSQL Recursive CTE
export async function getReportingTree(managerId: string) {
  const query = `
    WITH RECURSIVE org_tree AS (
      SELECT id, name, title, manager_id, 0 AS level, ARRAY[id] AS path
      FROM employees
      WHERE id = $1
      UNION ALL
      SELECT e.id, e.name, e.title, e.manager_id, ot.level + 1, ot.path || e.id
      FROM employees e
      JOIN org_tree ot ON e.manager_id = ot.id
    )
    SELECT * FROM org_tree ORDER BY path;
  `;
  return await prisma.$queryRawUnsafe(query, managerId);
}"""
    },
    {
        "slug": "grokbuildorderproject",
        "title": "GrokBuild Order — Fulfillment & Inventory Operations",
        "path": r"c:\Users\Owner\Desktop\grokbuildorderproject",
        "stack": "Node.js / Express, Prisma ORM, PostgreSQL, React, Docker Compose",
        "summary": "Operations and logistics platform: order processing, warehouse fulfillment picking, carrier tracking number assignment, and status transitions.",
        "strengths": [
            "Finite state machine modeling order fulfillment states (Pending, Processing, Picked, Shipped, Delivered).",
            "Warehouse location bin assignment.",
            "Containerized local Postgres setup."
        ],
        "deficiencies": [
            "Fulfillment state transitions lack validation: orders can jump illegally from Pending directly to Delivered.",
            "Missing idempotency checks on carrier tracking number assignment.",
            "Lack of transaction boundaries when updating order status and recording inventory adjustments.",
            "No webhook notifications dispatched on shipment status updates."
        ],
        "improvements": {
            "arch": "Enforce strict state machine transitions with validation guards.",
            "data": "Wrap status transition and inventory ledger updates in Prisma interactive transactions.",
            "api": "Implement outgoing webhook dispatcher notifying external storefronts on order state changes.",
            "frontend": "Add visual progress bar stepper for order tracking timeline.",
            "devops": "Add unit tests verifying invalid state transitions throw validation errors."
        },
        "diff_title": "Finite State Machine Validation for Order Fulfillment",
        "diff_before": """// backend/src/services/orderService.ts - Flawed: Unchecked status transitions
export async function updateOrderStatus(orderId: string, newStatus: string) {
  // Blind update: permits illegal transitions like DELIVERED -> PENDING!
  return await prisma.order.update({
    where: { id: orderId },
    data: { status: newStatus }
  });
}""",
        "diff_after": """// backend/src/services/orderService.ts - Hardened: Strict FSM Guard
const VALID_TRANSITIONS: Record<string, string[]> = {
  PENDING: ['PROCESSING', 'CANCELLED'],
  PROCESSING: ['PICKED', 'CANCELLED'],
  PICKED: ['SHIPPED', 'CANCELLED'],
  SHIPPED: ['DELIVERED', 'RETURNED'],
  DELIVERED: ['RETURNED'],
  CANCELLED: [],
  RETURNED: []
};

export async function transitionOrderStatus(orderId: string, nextStatus: string) {
  return await prisma.$transaction(async (tx) => {
    const order = await tx.order.findUnique({ where: { id: orderId } });
    if (!order) throw new NotFoundError('Order not found');

    const allowed = VALID_TRANSITIONS[order.status] || [];
    if (!allowed.includes(nextStatus)) {
      throw new ValidationError(`Illegal transition from '${order.status}' to '${nextStatus}'`);
    }

    const updated = await tx.order.update({
      where: { id: orderId },
      data: { status: nextStatus, updatedAt: new Date() }
    });

    await tx.orderAuditLog.create({
      data: { orderId, fromStatus: order.status, toStatus: nextStatus }
    });

    return updated;
  });
}"""
    },
    {
        "slug": "grokbuildmultitenantproject",
        "title": "GrokBuild Multi-Tenant — Enterprise SaaS Starter",
        "path": r"c:\Users\Owner\Desktop\grokbuildmultitenantproject",
        "stack": "Node.js / Express, Prisma ORM, PostgreSQL, React (Vite), Docker Compose, JWT",
        "summary": "Multi-tenant B2B SaaS architecture: organization workspaces, member invitations, tenant slug routing, and role-based permissions.",
        "strengths": [
            "Clear tenant boundary modeling with organizations and memberships.",
            "Subdomain / URL slug tenant resolution.",
            "Clean modular Express router structure."
        ],
        "deficiencies": [
            "Prisma queries rely on manual tenantId filtering without automated query client extension, leaving high risk of cross-tenant data leaks.",
            "Invitation tokens lack expiration and single-use invalidation.",
            "No rate limiting per tenant, allowing a single noisy tenant to starve shared server resources.",
            "Session caching lacks real-time role revocation invalidation."
        ],
        "improvements": {
            "arch": "Implement Prisma `$extends` multi-tenant query extension automatically injecting `where: { organizationId }` across all queries.",
            "data": "Add unique index on `(organizationId, slug)` for tenant-scoped resources.",
            "api": "Add tenant-level rate limiting middleware (Token Bucket per tenantId).",
            "frontend": "Add organization switcher dropdown with optimistic tenant context switching.",
            "devops": "Add automated security integration tests verifying cross-tenant isolation."
        },
        "diff_title": "Prisma Multi-Tenant Extension for Zero-Leak Query Scoping",
        "diff_before": """// backend/src/services/resourceService.ts - Flawed: Manual tenantId scoping
export async function getResources(orgId: string) {
  // Vulnerable to developer error in future endpoints if orgId is omitted!
  return await prisma.resource.findMany({
    where: { organizationId: orgId }
  });
}""",
        "diff_after": """// backend/src/lib/tenantPrisma.ts - Hardened: Automated Tenant Scoping
import { PrismaClient } from '@prisma/client';

export function createTenantPrisma(organizationId: string) {
  return new PrismaClient().$extends({
    query: {
      $allModels: {
        async $allOperations({ model, operation, args, query }) {
          // Automated tenant injection
          if ('where' in args && typeof args.where === 'object') {
            args.where = { ...args.where, organizationId };
          } else if (['create', 'createMany'].includes(operation)) {
            if ('data' in args) {
              if (Array.isArray(args.data)) {
                args.data = args.data.map(d => ({ ...d, organizationId }));
              } else {
                args.data = { ...args.data, organizationId };
              }
            }
          }
          return query(args);
        }
      }
    }
  });
}"""
    },
    {
        "slug": "grokbuildppmproject",
        "title": "GrokBuild PPM — Project Portfolio Management Platform",
        "path": r"c:\Users\Owner\Desktop\grokbuildppmproject",
        "stack": "Node.js / Express, Prisma ORM, PostgreSQL, React, Docker Compose",
        "summary": "Project portfolio management system: strategic portfolios, program initiatives, project health indicators (KPIs), budget allocations, and milestone tracking.",
        "strengths": [
            "Deep domain hierarchy (Portfolio -> Program -> Project -> Milestone -> Task).",
            "Budget variance tracking (Planned vs Actual spend).",
            "Comprehensive milestone status reporting."
        ],
        "deficiencies": [
            "Project health calculation runs unmemoized aggregation across all child milestones and tasks on every request.",
            "Budget allocations lack transactional integrity: allocating funds across programs can over-allocate beyond portfolio ceiling.",
            "Missing audit trail for strategic priority changes.",
            "Prisma queries lack composite indexing on `(portfolioId, status)`."
        ],
        "improvements": {
            "arch": "Pre-calculate and store project health scores asynchronously, updating via domain events on milestone changes.",
            "data": "Enforce database CHECK constraint `CHECK (allocatedAmount <= totalBudget)` inside transactional allocations.",
            "api": "Implement portfolio rollup KPI endpoint using single-query SQL aggregation.",
            "frontend": "Add interactive Gantt chart timeline view using `@tanstack/react-virtual` or Frappe Gantt.",
            "devops": "Add benchmark tests verifying sub-50ms portfolio dashboard load times."
        },
        "diff_title": "Atomic Portfolio Budget Allocation with Ceiling Guard",
        "diff_before": """// backend/src/services/budgetService.ts - Flawed: Non-atomic allocation check
export async function allocateBudget(portfolioId: string, programId: string, amount: number) {
  const portfolio = await prisma.portfolio.findUnique({ where: { id: portfolioId } });
  const existingAllocations = await prisma.program.aggregate({
    where: { portfolioId },
    _sum: { budget: true }
  });

  // Race window: Concurrent allocations can both pass and exceed total budget!
  if ((existingAllocations._sum.budget || 0) + amount > portfolio.totalBudget) {
    throw new Error('Exceeds portfolio budget');
  }

  return await prisma.program.update({
    where: { id: programId },
    data: { budget: amount }
  });
}""",
        "diff_after": """// backend/src/services/budgetService.ts - Hardened: Locked Transactional Allocation
export async function allocateBudget(portfolioId: string, programId: string, amount: number) {
  return await prisma.$transaction(async (tx) => {
    // Lock portfolio row to serialize concurrent budget allocations
    const [portfolio] = await tx.$queryRaw<Array<{ id: string; total_budget: number }>>`
      SELECT id, total_budget FROM portfolios WHERE id = ${portfolioId} FOR UPDATE
    `;

    const allocations = await tx.program.aggregate({
      where: { portfolioId, id: { not: programId } },
      _sum: { budget: true }
    });

    const totalAllocated = (allocations._sum.budget || 0) + amount;
    if (totalAllocated > portfolio.total_budget) {
      throw new ConflictError(`Allocation of ${amount} exceeds remaining budget (${portfolio.total_budget - (allocations._sum.budget || 0)})`);
    }

    return await tx.program.update({
      where: { id: programId },
      data: { budget: amount, updatedAt: new Date() }
    });
  });
}"""
    },
    {
        "slug": "grokbuildteamproject",
        "title": "GrokBuild Team — Team Project Management & Collaboration",
        "path": r"c:\Users\Owner\Desktop\grokbuildteamproject",
        "stack": "Node.js / Express, Prisma ORM, PostgreSQL, React (Vite), Docker Compose",
        "summary": "Team collaboration platform: project kanban boards, task assignments, activity streams, due date notifications, and team permissions.",
        "strengths": [
            "Clear kanban column and card architecture.",
            "Activity feed recording task creation, assignments, and status shifts.",
            "Containerized developer environment with docker-compose."
        ],
        "deficiencies": [
            "Task drag-and-drop position reordering triggers cascading integer updates.",
            "Simultaneous task status updates lack concurrency tokens, causing silent overwrites.",
            "Activity feed queries lack pagination, degrading dashboard performance.",
            "Missing foreign key index on `tasks(projectId, status)`."
        ],
        "improvements": {
            "arch": "Implement fractional indexing (Lexorank) for O(1) single-row card reordering.",
            "data": "Add optimistic concurrency token (`version`) to task updates.",
            "api": "Implement cursor-based pagination for project activity feeds.",
            "frontend": "Use React Query optimistic mutations for instantaneous drag-and-drop UI feedback.",
            "devops": "Add integration tests verifying activity feed generation on task mutations."
        },
        "diff_title": "Fractional Indexing & Optimistic Concurrency on Task Reorder",
        "diff_before": """// backend/src/services/taskService.ts - Flawed: O(N) integer shift cascading updates
export async function moveTask(taskId: string, targetColumnId: string, newIndex: number) {
  // Cascades updates across all cards in column!
  await prisma.task.updateMany({
    where: { columnId: targetColumnId, position: { gte: newIndex } },
    data: { position: { increment: 1 } }
  });

  return await prisma.task.update({
    where: { id: taskId },
    data: { columnId: targetColumnId, position: newIndex }
  });
}""",
        "diff_after": """// backend/src/services/taskService.ts - Hardened: Fractional Indexing (Single-Row Update)
export async function moveTask(taskId: string, targetColumnId: string, prevPos?: number, nextPos?: number, version?: number) {
  let newPosition: number;
  if (prevPos !== undefined && nextPos !== undefined) {
    newPosition = (prevPos + nextPos) / 2.0;
  } else if (prevPos !== undefined) {
    newPosition = prevPos + 1000.0;
  } else if (nextPos !== undefined) {
    newPosition = nextPos / 2.0;
  } else {
    newPosition = 1000.0;
  }

  // Exactly 1 row updated in database with version check!
  const updated = await prisma.task.updateMany({
    where: { id: taskId, ...(version !== undefined ? { version } : {}) },
    data: {
      columnId: targetColumnId,
      position: newPosition,
      version: { increment: 1 },
      updatedAt: new Date()
    }
  });

  if (updated.count === 0) {
    throw new ConflictError('Task was updated concurrently. Please refresh.');
  }

  return { taskId, position: newPosition };
}"""
    }
]

TEMPLATE = """# Architectural Review & Improvement Proposal: {title}

**Document ID**: `GROK-{slug}`  
**Project Slug**: `{slug}`  
**Location**: `{path}`  
**Category**: Grok Full-Stack Domain Clones  
**Primary Tech Stack**: {stack}  
**Current Maturity Level**: Active Educational Full-Stack Repository

---

## 1. Executive Summary

{summary}

This document provides a comprehensive technical review of `{slug}`, assessing its full-stack architecture, Prisma schema design, state management patterns, concurrency guarantees, and enterprise scalability. Actionable architectural refactorings and code blueprints are provided to elevate the project to senior engineering standards.

---

## 2. Current Architecture & Strengths

### Strengths & Notable Patterns
{strengths_md}

---

## 3. Critical Deficiencies & Technical Debt

A rigorous analysis of the current implementation reveals key vulnerabilities and technical debt:

{deficiencies_md}

---

## 4. Targeted Concrete Improvements (Action Plan)

### A. Architecture & Modular Boundaries
- {arch_imp}

### B. Data Layer & Prisma Hygiene
- {data_imp}

### C. API & Concurrency Protection
- {api_imp}

### D. Frontend & Developer Experience
- {frontend_imp}

### E. DevOps, Reliability & Observability
- {devops_imp}

---

## 5. Concrete Code Diff / Implementation Blueprint

### {diff_title}

#### Before (Vulnerable / Flawed Implementation)
```typescript
{diff_before}
```

#### After (Hardened Production Architecture)
```typescript
{diff_after}
```

---

## 6. Verification Gates & Action Items

- [ ] Execute the refactoring blueprint shown in Section 5.
- [ ] Run test suites and verify zero regressions.
- [ ] Conduct concurrent stress tests to confirm elimination of race conditions.
"""

def generate():
    out_dir = os.path.join("masterdocs", "05-grok-domain-clones")
    os.makedirs(out_dir, exist_ok=True)

    for p in GROK_PROJECTS:
        strengths_md = "\n".join(f"- {s}" for s in p["strengths"])
        deficiencies_md = "\n".join(f"{idx+1}. {d}" for idx, d in enumerate(p["deficiencies"]))

        content = TEMPLATE
        subs = {
            "{title}": p["title"],
            "{slug}": p["slug"],
            "{path}": p["path"],
            "{stack}": p["stack"],
            "{summary}": p["summary"],
            "{strengths_md}": strengths_md,
            "{deficiencies_md}": deficiencies_md,
            "{arch_imp}": p["improvements"]["arch"],
            "{data_imp}": p["improvements"]["data"],
            "{api_imp}": p["improvements"]["api"],
            "{frontend_imp}": p["improvements"]["frontend"],
            "{devops_imp}": p["improvements"]["devops"],
            "{diff_title}": p["diff_title"],
            "{diff_before}": p["diff_before"].strip(),
            "{diff_after}": p["diff_after"].strip(),
        }
        for k, v in subs.items():
            content = content.replace(k, v)

        filename = os.path.join(out_dir, f"{p['slug']}.md")
        with open(filename, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"Generated: {filename}")

if __name__ == "__main__":
    generate()
