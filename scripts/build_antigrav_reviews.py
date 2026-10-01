"""
build_antigrav_reviews.py
Generates 9 deep-dive architectural review documents for Category 2:
Antigravity & Grav Projects in masterdocs/02-antigravity-and-grav-projects/.
"""

import os

ANTIGRAV_PROJECTS = [
    {
        "slug": "antihelpdesk",
        "title": "AntiHelpdesk — Multi-Tenant Helpdesk SaaS",
        "category": "07 Anti Projects",
        "path": r"c:\Users\Owner\Desktop\_Organized Desktop\07 Anti Projects\antihelpdesk",
        "stack": "Node.js / Express, Prisma ORM, PostgreSQL, React (Vite), Docker Compose, JWT",
        "summary": "Enterprise multi-tenant customer support platform designed with strict tenant data segregation, ticket life-cycle management, SLA tracking, and staff notes.",
        "strengths": [
            "Tenant isolation middleware attaching tenant context on incoming requests.",
            "Containerized development stack via docker-compose (PostgreSQL + API).",
            "Comprehensive role-based authorization (Admin, Agent, Customer).",
            "Internal staff collaboration notes segregated from customer visibility."
        ],
        "deficiencies": [
            "Prisma queries rely on manual `tenantId` parameter passing rather than automated Prisma client extensions or PostgreSQL Row-Level Security (RLS), leaving high risk of developer error leaking data.",
            "Ticket assignment lacks optimistic locking or distributed locks, creating race conditions during concurrent agent assignments.",
            "No message queue for customer email notifications, running email dispatches synchronously inside HTTP request cycles.",
            "Missing cursor-based pagination on ticket list endpoints, leading to slow response times as ticket volume grows."
        ],
        "improvements": {
            "arch": "Implement Prisma Client Extensions (`$extends`) to automatically inject `where: { tenantId }` across all model queries, eliminating human error in tenant scoping.",
            "data": "Add partial indexes on `tickets(tenantId, status) WHERE status != 'closed'` and composite index on `(tenantId, createdAt DESC)`.",
            "api": "Decouple email notifications into background Redis queue (BullMQ) to keep ticket reply endpoint latency under 50ms.",
            "frontend": "Add React Query optimistic ticket status updates with rollback on network failure.",
            "devops": "Introduce PostgreSQL Read Replica connection pooling using PgBouncer in Docker Compose."
        },
        "diff_title": "Prisma Multi-Tenant Extension (Zero-Leak Query Enforcement)",
        "diff_before": """// lib/prisma.ts - Flawed: Developer must remember to pass tenantId everywhere!
export async function getTicketsForTenant(tenantId: string, status?: string) {
  // If developer forgets 'tenantId', cross-tenant records are exposed!
  return await prisma.ticket.findMany({
    where: {
      tenantId, // Vulnerable to omission in new endpoints
      ...(status ? { status } : {})
    }
  });
}""",
        "diff_after": """// lib/prisma.ts - Hardened: Automated Tenant Scoping via Prisma Client Extension
import { PrismaClient } from '@prisma/client';

export function getScopedPrisma(tenantId: string) {
  const basePrisma = new PrismaClient();
  return basePrisma.$extends({
    query: {
      $allModels: {
        async $allOperations({ model, operation, args, query }) {
          // Automatically inject tenantId into all read, write, and delete queries
          if ('where' in args && typeof args.where === 'object') {
            args.where = { ...args.where, tenantId };
          } else if (['create', 'createMany'].includes(operation)) {
            if ('data' in args) {
              if (Array.isArray(args.data)) {
                args.data = args.data.map(d => ({ ...d, tenantId }));
              } else {
                args.data = { ...args.data, tenantId };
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
        "slug": "antiinv",
        "title": "AntiInv — Multi-Warehouse Inventory System",
        "category": "07 Anti Projects",
        "path": r"c:\Users\Owner\Desktop\_Organized Desktop\07 Anti Projects\antiinv",
        "stack": "Node.js, Express, PostgreSQL, Knex / Raw SQL, React, Docker Compose",
        "summary": "Real-time multi-location inventory ledger tracking stock movements, warehouse transfers, reorder thresholds, and low-stock alerts.",
        "strengths": [
            "Direct double-entry ledger design recording stock transfers between source and destination bins.",
            "Containerized local PostgreSQL environment.",
            "Clear frontend stock status tables with color-coded reorder indicators."
        ],
        "deficiencies": [
            "Lack of pessimistic row locks (`SELECT FOR UPDATE`) on stock adjustment operations allows simultaneous orders to oversell inventory into negative balances.",
            "Direct updates permitted on stock balance columns bypassing the immutable stock movement audit ledger.",
            "No idempotency key protection on transfer creation, risking duplicate stock movements upon network retry.",
            "Missing foreign key indexes on movement reference IDs and timestamps."
        ],
        "improvements": {
            "arch": "Adopt pure Event Sourcing / Immutable Ledger: calculate current stock as the materialized sum of movements with periodic snapshots.",
            "data": "Add database constraint `CHECK (current_quantity >= 0)` to prevent negative inventory at the storage engine level.",
            "api": "Require `Idempotency-Key` header on all inbound transfer and adjustment requests.",
            "frontend": "Implement virtualized table rendering (`@tanstack/react-virtual`) for catalogs with >1,000 SKUs.",
            "devops": "Add automated seed data verification script validating zero balance divergence."
        },
        "diff_title": "Atomic Stock Transfer Transaction with Idempotency Guard",
        "diff_before": """// services/transferService.js - Flawed: Race condition on source stock check
async function transferStock(sourceWarehouseId, targetWarehouseId, productId, quantity) {
  const sourceStock = await db('inventory')
    .where({ warehouse_id: sourceWarehouseId, product_id: productId })
    .first();

  if (sourceStock.quantity < quantity) throw new Error('Insufficient inventory');

  // Race condition: concurrent transfer can decrement between check and update!
  await db('inventory')
    .where({ id: sourceStock.id })
    .decrement('quantity', quantity);

  await db('inventory')
    .where({ warehouse_id: targetWarehouseId, product_id: productId })
    .increment('quantity', quantity);
}""",
        "diff_after": """// services/transferService.js - Hardened: Row-Locked Atomic Transfer with Ledger
async function transferStock(sourceWarehouseId, targetWarehouseId, productId, quantity, idempotencyKey) {
  return await db.transaction(async (trx) => {
    // 1. Idempotency Check
    const existing = await trx('stock_transfers').where({ idempotency_key: idempotencyKey }).first();
    if (existing) return existing;

    // 2. Lock Source Stock Row Pessimistically
    const sourceStock = await trx('inventory')
      .where({ warehouse_id: sourceWarehouseId, product_id: productId })
      .forUpdate()
      .first();

    if (!sourceStock || sourceStock.quantity < quantity) {
      throw new ConflictError(`Insufficient stock. Available: ${sourceStock?.quantity || 0}, Requested: ${quantity}`);
    }

    // 3. Decrement Source & Increment Target Atomically
    await trx('inventory').where({ id: sourceStock.id }).decrement('quantity', quantity);
    await trx('inventory')
      .where({ warehouse_id: targetWarehouseId, product_id: productId })
      .increment('quantity', quantity);

    // 4. Record Immutable Audit Ledger
    const [transfer] = await trx('stock_transfers').insert({
      idempotency_key: idempotencyKey,
      source_warehouse_id: sourceWarehouseId,
      target_warehouse_id: targetWarehouseId,
      product_id: productId,
      quantity,
      transferred_at: trx.fn.now()
    }).returning('*');

    return transfer;
  });
}"""
    },
    {
        "slug": "antiemponb",
        "title": "AntiEmpOnb — Global Employee Onboarding Platform",
        "category": "07 Anti Projects",
        "path": r"c:\Users\Owner\Desktop\_Organized Desktop\07 Anti Projects\antiemponb",
        "stack": "Node.js, Express, PostgreSQL, React (Vite), JWT Auth, Docker Compose",
        "summary": "Multi-stage onboarding portal guiding international hires through document submission, tax forms, identity verification, and hardware provisioning.",
        "strengths": [
            "Structured multi-step wizard state machine (Invited -> Identity -> Tax -> Direct Deposit -> Review -> Approved).",
            "Environment configuration with `.env.example` and Docker Compose setup.",
            "Dedicated `docsclaude` documentation directory with architecture breakdowns."
        ],
        "deficiencies": [
            "Sensitive employee PII (SSN/Tax IDs, passport scans, bank account details) stored in plaintext in the database.",
            "File uploads accepted without MIME-type verification or virus scanning, risking malicious file execution.",
            "Step transition endpoints do not enforce sequential order, allowing users to jump directly to 'Approved' state.",
            "Authentication token stored in browser localStorage with no refresh rotation."
        ],
        "improvements": {
            "arch": "Implement envelope encryption for sensitive fields using AWS KMS or Node.js `crypto` with AES-256-GCM.",
            "data": "Add strict check constraints on onboarding stage enum and state transitions.",
            "api": "Use pre-signed S3 upload URLs with direct-to-bucket upload and clamAV antivirus scan webhook.",
            "frontend": "Move JWT to secure HttpOnly cookies and add biometric/passkey (WebAuthn) support.",
            "devops": "Add audit trail logging for any staff access to employee PII records."
        },
        "diff_title": "Field-Level PII Encryption Middleware (AES-256-GCM)",
        "diff_before": """// models/employeeModel.js - Flawed: Storing SSN and Bank Account in Plaintext
async function saveTaxDetails(employeeId, taxId, bankAccountNumber) {
  // PII stored as raw string in Postgres table — catastrophic compliance risk!
  return await db('employee_profiles')
    .where({ id: employeeId })
    .update({
      tax_id: taxId,
      bank_account_number: bankAccountNumber,
      updated_at: db.fn.now()
    });
}""",
        "diff_after": """// models/employeeModel.js - Hardened: AES-256-GCM Field Encryption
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
}"""
    },
    {
        "slug": "antitestbuild",
        "title": "GlobalWorkforce OS — Enterprise EOR Platform Monorepo",
        "category": "07 Anti Projects",
        "path": r"c:\Users\Owner\Desktop\_Organized Desktop\07 Anti Projects\antitestbuild",
        "stack": "TypeScript, Turborepo / Monorepo (`apps`, `packages`, `docs`), Node.js, Next.js, PostgreSQL",
        "summary": "Modular enterprise Employer of Record (EOR) operations operating system coordinating international payroll, legal compliance, and multi-country tax withholding.",
        "strengths": [
            "Modern monorepo structure segregating shared domain models, utilities, and applications.",
            "Detailed README detailing the full global employment lifecycle and role breakdown.",
            "Comprehensive role hierarchy (System Admin, Country Partner, Corporate Client, Worker)."
        ],
        "deficiencies": [
            "Package dependency boundaries between `apps` and `packages` allow cyclical dependencies if not enforced with ESLint boundary rules.",
            "Payroll calculation engine lacks deterministic rounding and multi-currency exchange rate historical snapshots.",
            "Docker compose lacks distributed tracing or observability for multi-service communication.",
            "Country compliance rules hardcoded in logic rather than an extensible rule engine."
        ],
        "improvements": {
            "arch": "Adopt Clean Architecture / Ports & Adapters inside the core payroll package, separating calculation rules from persistence.",
            "data": "Introduce immutable `fx_rates` historical ledger with timestamp validity ranges (`valid_from`, `valid_to`).",
            "api": "Implement idempotency tokens for multi-worker payroll batch execution.",
            "frontend": "Extract shared UI components into `@globalworkforce/ui` package with Tailwind CSS.",
            "devops": "Add OpenTelemetry auto-instrumentation and Prometheus metrics exporting."
        },
        "diff_title": "Deterministic Multi-Currency Payroll Calculator with FX Historical Lock",
        "diff_before": """// packages/payroll/calc.ts - Flawed: Floating point math & dynamic live FX rate
export function calculateNetSalary(grossAmountUSD: number, countryTaxRate: number, liveFxRate: number) {
  // Floating point rounding error! Also liveFxRate changes while payroll runs!
  const taxes = grossAmountUSD * countryTaxRate;
  const netUSD = grossAmountUSD - taxes;
  return netUSD * liveFxRate;
}""",
        "diff_after": """// packages/payroll/calc.ts - Hardened: BigInt Cents & Historical Locked FX Rate
export interface PayrollCalculationInput {
  grossCents: bigint;
  countryTaxBasisPoints: bigint; // e.g. 2500 for 25.00%
  lockedFxRateMicroUnits: bigint; // e.g. 1.250000 -> 1250000n
}

export function calculateNetSalary(input: PayrollCalculationInput) {
  // Integer arithmetic: zero floating point drift
  const taxCents = (input.grossCents * input.countryTaxBasisPoints) / 10000n;
  const netCentsUSD = input.grossCents - taxCents;

  // Convert to local currency with micro-unit precision
  const netCentsLocal = (netCentsUSD * input.lockedFxRateMicroUnits) / 1000000n;

  return {
    grossCents: input.grossCents,
    taxCents,
    netCentsUSD,
    netCentsLocal
  };
}"""
    },
    {
        "slug": "vg",
        "title": "Velocity Grid (VG) — Employer-of-Record Core MVP",
        "category": "09 Grav And VG Projects",
        "path": r"c:\Users\Owner\Desktop\_Organized Desktop\09 Grav And VG Projects\vg",
        "stack": "Next.js 14 (App Router), Prisma ORM, PostgreSQL, Redis, Tailwind CSS, Docker Compose",
        "summary": "Full-stack EOR platform MVP with contract authoring, country partner validation, timesheet submission, and milestone-based invoice billing.",
        "strengths": [
            "Modern Next.js App Router architecture leveraging React Server Components (RSC) and Server Actions.",
            "Prisma schema with rich domain models covering Contracts, Invoices, Organizations, and Contractors.",
            "Clean visual dashboard with status indicators and document preview.",
            "Dockerized local dependencies (PostgreSQL 16, Redis 7)."
        ],
        "deficiencies": [
            "Server Actions lack comprehensive authorization checks, relying solely on client session presence without entity ownership verification.",
            "Direct file uploads stored on local file system rather than S3-compatible cloud storage, breaking horizontal scaling.",
            "Invoice generation executes non-atomic queries, risking invoice creation without corresponding billable items.",
            "Cache invalidation in Redis lacks standardized tagging (`revalidateTag`), causing stale dashboard metrics."
        ],
        "improvements": {
            "arch": "Enforce Server Action guard pattern wrapping actions with Zod validation, tenant context, and permission checks.",
            "data": "Wrap invoice finalization and balance debiting inside Prisma interactive transactions (`prisma.$transaction`).",
            "api": "Integrate S3 / MinIO pre-signed URLs for contract document storage.",
            "frontend": "Leverage React `useOptimistic` hook for smooth timesheet status updates.",
            "devops": "Add GitHub Actions CI pipeline running Prisma migrations and Playwright E2E tests."
        },
        "diff_title": "Secure Server Action Wrapper with Zod Validation & Tenant Guard",
        "diff_before": """// src/app/actions/contract.ts - Flawed: Missing authorization and input validation
'use server';
import { prisma } from '@/lib/prisma';

export async function updateContractStatus(contractId: string, newStatus: string) {
  // Vulnerability: No check that caller owns this contract or has Admin rights!
  await prisma.contract.update({
    where: { id: contractId },
    data: { status: newStatus }
  });
}""",
        "diff_after": """// src/app/actions/contract.ts - Hardened: Authenticated, Authorized & Validated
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
}"""
    },
    {
        "slug": "vgdemo",
        "title": "VG Demo — GlobalHire Lite Prototype",
        "category": "09 Grav And VG Projects",
        "path": r"c:\Users\Owner\Desktop\_Organized Desktop\09 Grav And VG Projects\VGdemo",
        "stack": "Node.js, Express, React, Tailwind CSS, SQLite / Mock DB",
        "summary": "Lightweight demonstration prototype showcasing contractor onboarding workflows, country-specific compliance checklists, and mock payroll preview.",
        "strengths": [
            "Quick setup and zero-friction execution for stakeholder demonstrations.",
            "Self-contained mock datasets simulating international payroll runs.",
            "Clean UI components simulating contractor timesheet approvals."
        ],
        "deficiencies": [
            "In-memory / SQLite mock persistence lacks transactional durability.",
            "No authentication or session security implemented in demo endpoints.",
            "Hardcoded exchange rates and country tax brackets.",
            "Missing error boundaries causing white-screen crashes on missing mock data."
        ],
        "improvements": {
            "arch": "Migrate demo state to lightweight SQLite with Knex migrations for persistent demo scenarios.",
            "data": "Add JSON schema validation on all mock data seeders.",
            "api": "Implement mock API latency simulation (300-800ms) to test loading skeletons.",
            "frontend": "Add React Error Boundary with fallback UI components.",
            "devops": "Provide Dockerfile for single-command demo container deployment."
        },
        "diff_title": "React Error Boundary & Skeleton State Fallback",
        "diff_before": """// src/components/PayrollSummary.jsx - Flawed: Crashes UI if data is missing
export function PayrollSummary({ data }) {
  // If data is null or loading, accessing .total throws unhandled TypeError!
  return (
    <div className="card">
      <h3>Total Payroll: ${data.total.toFixed(2)}</h3>
      <p>Workers: {data.workers.length}</p>
    </div>
  );
}""",
        "diff_after": """// src/components/PayrollSummary.jsx - Hardened: Safe Skeleton & Boundary
export function PayrollSummary({ data, isLoading }) {
  if (isLoading) {
    return (
      <div className="card animate-pulse">
        <div className="h-6 bg-slate-200 rounded w-1/2 mb-2"></div>
        <div className="h-4 bg-slate-200 rounded w-1/4"></div>
      </div>
    );
  }

  if (!data || typeof data.total !== 'number') {
    return (
      <div className="card text-slate-500">
        <p>No payroll data available for this cycle.</p>
      </div>
    );
  }

  return (
    <div className="card">
      <h3 className="text-xl font-bold">${data.total.toLocaleString('en-US', { minimumFractionDigits: 2 })}</h3>
      <p className="text-sm text-slate-600">Active Workers: {data.workers?.length || 0}</p>
    </div>
  );
}"""
    },
    {
        "slug": "grav1pretalx",
        "title": "Grav1Pretalx — Conference Scheduling Engine",
        "category": "09 Grav And VG Projects",
        "path": r"c:\Users\Owner\Desktop\_Organized Desktop\09 Grav And VG Projects\grav1pretalx",
        "stack": "Python / Django, PostgreSQL, Celery, Redis",
        "summary": "Full-featured conference management system clone: Call for Papers (CfP), submission reviewing, schedule grid layout, and speaker management.",
        "strengths": [
            "Extensive conference domain modeling (Talks, Tracks, Rooms, Slots, Reviewers).",
            "Multi-stage review workflows with scoring rubrics and blind reviewing.",
            "Rich scheduling grid with clash detection between speakers and rooms."
        ],
        "deficiencies": [
            "Room/Slot assignment lacks database exclusion constraints, risking schedule double-bookings.",
            "Heavy ORM queries during schedule generation trigger N+1 database queries.",
            "Celery tasks lack retry backoff and result expiration in Redis.",
            "Email notifications dispatched synchronously in submission endpoints."
        ],
        "improvements": {
            "arch": "Enforce PostgreSQL Exclusion Constraints (`tstzrange`) on talk slot assignments.",
            "data": "Optimize schedule retrieval using `select_related` and `prefetch_related`.",
            "api": "Decouple email notifications via Celery background tasks with exponential backoff.",
            "frontend": "Implement interactive calendar drag-and-drop using FullCalendar or custom React grid.",
            "devops": "Add Celery Flower dashboard for background task monitoring."
        },
        "diff_title": "Schedule Conflict Prevention using Django Exclusion Constraint",
        "diff_before": """# models.py - Flawed: Relies solely on Python validation for double-booking
class TalkSlot(models.Model):
    room = models.ForeignKey(Room, on_delete=models.CASCADE)
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()

    def clean(self):
        # Python check is subject to race conditions under concurrent edits!
        clash = TalkSlot.objects.filter(
            room=self.room,
            start_time__lt=self.end_time,
            end_time__gt=self.start_time
        ).exists()
        if clash:
            raise ValidationError("Room is already booked for this slot.")""",
        "diff_after": """# models.py - Hardened: PostgreSQL Engine-Level Exclusion Constraint
from django.contrib.postgres.constraints import ExclusionConstraint
from django.contrib.postgres.fields import DateTimeRangeField, RangeOperators
from django.db import models

class TalkSlot(models.Model):
    room = models.ForeignKey(Room, on_delete=models.CASCADE)
    time_range = DateTimeRangeField()

    class Meta:
        constraints = [
            ExclusionConstraint(
                name='exclude_overlapping_room_slots',
                expressions=[
                    ('room', RangeOperators.EQUAL),
                    ('time_range', RangeOperators.OVERLAPS),
                ],
            )
        ]"""
    },
    {
        "slug": "graveopenjspy",
        "title": "GraveOpenJSPy — OpenSlides Assembly & Voting Platform",
        "category": "09 Grav And VG Projects",
        "path": r"c:\Users\Owner\Desktop\_Organized Desktop\09 Grav And VG Projects\graveopenjspy",
        "stack": "Python / FastAPI, Node.js / TypeScript, PostgreSQL, WebSockets",
        "summary": "Democratic assembly management platform: parliamentary motions, electronic ballot voting, agenda management, and synchronized live projector views.",
        "strengths": [
            "Real-time synchronized projector display via WebSocket broadcasting.",
            "Rigorous parliamentary motion lifecycle (Submitted -> Seconded -> Debated -> Amended -> Voted).",
            "Electronic secret ballot voting algorithms."
        ],
        "deficiencies": [
            "Ballot voting endpoint lacks cryptographic anonymity separation: storing voter ID with vote choice violates secret ballot requirements.",
            "WebSocket broadcast fanout causes server CPU spikes during mass voting events (500+ concurrent attendees).",
            "Missing rate limiting on motion amendment submissions.",
            "Lack of transaction isolation during ballot tallying."
        ],
        "improvements": {
            "arch": "Implement zero-knowledge or blind signature voter token architecture to guarantee secret ballot integrity while preventing double-voting.",
            "data": "Tally votes using SQL atomic counters in a dedicated ballot box table disconnected from voter identity records.",
            "api": "Use Redis Pub/Sub with WebSocket connection clustering for high-throughput live tally broadcasts.",
            "frontend": "Implement live chart visualization of voting results with animated transitions.",
            "devops": "Add load testing scripts (k6) simulating 1,000 concurrent voters."
        },
        "diff_title": "Cryptographically Separated Anonymous Ballot Submission",
        "diff_before": """# services/vote_service.py - Flawed: Links voter directly to vote choice
async def cast_vote(voter_id: int, poll_id: int, choice: str):
    # Privacy violation: Voter identity is directly tied to their ballot in the DB!
    await db.execute(
        "INSERT INTO votes (poll_id, voter_id, choice) VALUES (:poll, :voter, :choice)",
        {"poll": poll_id, "voter": voter_id, "choice": choice}
    )""",
        "diff_after": """# services/vote_service.py - Hardened: Separated Voter Eligibility & Anonymous Ballot Box
async def cast_vote(voter_id: int, poll_id: int, choice: str):
    async with db.transaction():
        # 1. Record voter participation (prevents double voting)
        has_voted = await db.fetch_one(
            "SELECT 1 FROM voter_participation WHERE poll_id = :p AND voter_id = :v FOR UPDATE",
            {"p": poll_id, "v": voter_id}
        )
        if has_voted:
            raise HTTPException(status_code=409, detail="Vote already cast for this ballot")

        await db.execute(
            "INSERT INTO voter_participation (poll_id, voter_id, voted_at) VALUES (:p, :v, NOW())",
            {"p": poll_id, "v": voter_id}
        )

        # 2. Insert ballot into anonymous ballot box with NO voter_id link
        await db.execute(
            "INSERT INTO anonymous_ballots (poll_id, choice, nonce) VALUES (:p, :c, gen_random_uuid())",
            {"p": poll_id, "c": choice}
        )"""
    },
    {
        "slug": "gravreviewboardjspy",
        "title": "GravReviewBoard — Collaborative Code Review System",
        "category": "09 Grav And VG Projects",
        "path": r"c:\Users\Owner\Desktop\_Organized Desktop\09 Grav And VG Projects\gravreviewboardjspy",
        "stack": "Python / Django, TypeScript, PostgreSQL, Git CLI, Diff parser",
        "summary": "Code review and patch collaboration suite: unified diff parser, per-line inline comments, review status workflows, and Git repository hooks.",
        "strengths": [
            "High-fidelity unified and side-by-side git diff rendering.",
            "Granular per-line and multi-line code comment threads.",
            "Integration hooks for automated CI verification checks."
        ],
        "deficiencies": [
            "Diff parsing runs synchronously in request lifecycle: massive diffs (>10,000 lines) freeze the server process.",
            "Git command execution is vulnerable to command injection if repository paths or branch names are unescaped.",
            "Lack of diff caching: re-rendering identical commits parses raw patches repeatedly.",
            "Missing WebSocket sync: new inline comments require manual page reload."
        ],
        "improvements": {
            "arch": "Decouple diff parsing to background worker with Redis caching of rendered diff syntax chunks.",
            "data": "Store parsed diff AST in PostgreSQL JSONB with GIN indexing.",
            "api": "Use `execFile` or native libgit2 bindings (`pygit2` / `nodegit`) rather than raw shell commands to eliminate injection risks.",
            "frontend": "Virtualize diff line rendering using `@tanstack/react-virtual` to render 50k line diffs at 60 FPS.",
            "devops": "Add automated benchmark testing for diff rendering performance."
        },
        "diff_title": "Safe Git Execution & Diff Cache Architecture",
        "diff_before": """# utils/git.py - Flawed: Vulnerable to shell injection
import os

def get_git_diff(repo_path, branch_name):
    # Critical security bug: Shell injection if branch_name contains malicious metacharacters
    cmd = f"git -C {repo_path} diff main..{branch_name}"
    return os.popen(cmd).read()""",
        "diff_after": """# utils/git.py - Hardened: Safe Subprocess Execution with Hash Caching
import subprocess
import hashlib
from django.core.cache import cache

def get_git_diff_safe(repo_path: str, commit_a: str, commit_b: str) -> str:
    cache_key = f"diff:{hashlib.sha256(f'{repo_path}:{commit_a}:{commit_b}'.encode()).hexdigest()}"
    cached_diff = cache.get(cache_key)
    if cached_diff is not None:
        return cached_diff

    # subprocess.run with argument list guarantees zero shell command injection
    result = subprocess.run(
        ["git", "-C", repo_path, "diff", "--no-color", commit_a, commit_b],
        capture_output=True,
        text=True,
        timeout=15, # Hard timeout
        check=True
    )

    diff_content = result.stdout
    cache.set(cache_key, diff_content, timeout=86400 * 7) # Cache immutable commit diff for 7 days
    return diff_content"""
    }
]

TEMPLATE = """# Architectural Review & Improvement Proposal: {title}

**Document ID**: `ANTIGRAV-{slug}`  
**Project Slug**: `{slug}`  
**Location**: `{path}`  
**Category**: {category}  
**Primary Tech Stack**: {stack}  
**Current Maturity Level**: Active Antigravity / Grav Repository

---

## 1. Executive Summary

{summary}

This document provides a comprehensive technical audit of the codebase, evaluating its separation of concerns, multi-tenant boundaries, security surface area, and scalability characteristics. Concrete architectural refactorings and code blueprints are provided to elevate the codebase to enterprise production readiness.

---

## 2. Current Architecture & Strengths

### Strengths & Notable Patterns
{strengths_md}

---

## 3. Critical Deficiencies & Technical Debt

A detailed review of the implementation reveals several critical vulnerabilities, design bottlenecks, and architectural debt:

{deficiencies_md}

---

## 4. Targeted Concrete Improvements (Action Plan)

### A. Architecture & Modular Boundaries
- {arch_imp}

### B. Data Layer & Persistence
- {data_imp}

### C. API & Security Layer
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

- [ ] Implement the architectural blueprint shown above.
- [ ] Run test suites and verify zero regressions.
- [ ] Verify security controls and tenant isolation under concurrent load testing.
"""

def generate():
    out_dir = os.path.join("masterdocs", "02-antigravity-and-grav-projects")
    os.makedirs(out_dir, exist_ok=True)

    for p in ANTIGRAV_PROJECTS:
        strengths_md = "\n".join(f"- {s}" for s in p["strengths"])
        deficiencies_md = "\n".join(f"{idx+1}. {d}" for idx, d in enumerate(p["deficiencies"]))

        content = TEMPLATE
        subs = {
            "{title}": p["title"],
            "{slug}": p["slug"],
            "{path}": p["path"],
            "{category}": p["category"],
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
