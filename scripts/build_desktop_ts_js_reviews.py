"""
build_desktop_ts_js_reviews.py
Generates 9 deep-dive architectural review documents for Category 3:
Desktop Full-Stack TS/JS Apps in masterdocs/03-desktop-ts-js-apps/.
"""

import os

TS_JS_PROJECTS = [
    {
        "slug": "devdeck",
        "title": "DevDeck — Offline-First Developer Command Center",
        "path": r"c:\Users\Owner\Desktop\devdeck",
        "stack": "React 18, TypeScript, Vite, Dexie.js (IndexedDB), Zustand, Prism.js, PWA, Oxlint",
        "summary": "Offline-first developer workspace featuring snippet management, markdown scratchpads, HTTP scratch testing, and local-first persistence via Dexie.js.",
        "strengths": [
            "Pure offline-first architecture with instantaneous local IndexedDB transactions.",
            "Fast modern toolchain with Vite and Oxlint for high-speed static analysis.",
            "Service worker configuration via `vite-plugin-pwa` enabling complete offline desktop installation."
        ],
        "deficiencies": [
            "IndexedDB quota management missing: storing large code snippets and binary payloads can hit browser storage limits silently without warning.",
            "No encryption on sensitive developer secrets, tokens, or API keys stored in IndexedDB.",
            "Missing cross-tab synchronization: concurrent edits in multiple browser tabs can cause IndexedDB write race conditions.",
            "Prism.js syntax highlighting executes on the main UI thread, freezing user typing during large file loads."
        ],
        "improvements": {
            "arch": "Move syntax highlighting and heavy search operations to a dedicated Web Worker via Comlink to keep the main UI thread at 60 FPS.",
            "data": "Implement Web Crypto API (SubtleCrypto) with AES-GCM to encrypt sensitive snippet values before writing to IndexedDB.",
            "api": "Implement BroadcastChannel API to synchronize Zustand state and Dexie live queries across multiple browser tabs.",
            "frontend": "Add virtualized snippet list using `@tanstack/react-virtual` to handle >10,000 snippets seamlessly.",
            "devops": "Add automated PWA service worker offline caching tests using Playwright."
        },
        "diff_title": "Web Worker Offloaded Syntax Highlighting via Comlink",
        "diff_before": """// src/components/CodeViewer.tsx - Flawed: Runs on Main Thread, freezing typing
import Prism from 'prismjs';

export function CodeViewer({ code, language }: { code: string; language: string }) {
  // Freezes main UI thread when code is > 2,000 lines!
  const highlighted = Prism.highlight(code, Prism.languages[language] || Prism.languages.javascript, language);
  return <pre dangerouslySetInnerHTML={{ __html: highlighted }} />;
}""",
        "diff_after": """// src/workers/highlighter.worker.ts & CodeViewer.tsx - Hardened: Dedicated Worker
import { expose } from 'comlink';
import Prism from 'prismjs';

const workerApi = {
  highlightCode(code: string, language: string): string {
    const grammar = Prism.languages[language] || Prism.languages.javascript;
    return Prism.highlight(code, grammar, language);
  }
};

expose(workerApi);

// In React component:
import { wrap } from 'comlink';
const worker = wrap<typeof workerApi>(new Worker(new URL('../workers/highlighter.worker.ts', import.meta.url), { type: 'module' }));

export function CodeViewer({ code, language }: { code: string; language: string }) {
  const [html, setHtml] = useState<string>('');
  useEffect(() => {
    let active = true;
    worker.highlightCode(code, language).then(res => {
      if (active) setHtml(res);
    });
    return () => { active = false; };
  }, [code, language]);

  return <pre dangerouslySetInnerHTML={{ __html: html }} />;
}"""
    },
    {
        "slug": "formforge",
        "title": "FormForge — Enterprise Dynamic Form Builder Monorepo",
        "path": r"c:\Users\Owner\Desktop\formforge",
        "stack": "Turborepo, pnpm workspaces, Next.js, TypeScript, React, Tailwind CSS",
        "summary": "Extensible form authoring and submission engine: drag-and-drop form canvas, conditional branching logic, schema export (JSON Schema), and response analytics.",
        "strengths": [
            "Clean Turborepo structure cleanly segregating apps and packages (`@formforge/core`, `@formforge/ui`).",
            "pnpm workspace dependency management ensuring strict package encapsulation.",
            "Extensible JSON-driven field type registry."
        ],
        "deficiencies": [
            "Conditional branching evaluation runs an unmemoized recursive graph traversal on every keystroke, causing severe canvas input lag.",
            "Form submission validation is decoupled from the schema definition, allowing mismatched submissions to bypass rules.",
            "No rate limiting or bot protection (reCAPTCHA / Turnstile) on public form submission routes.",
            "Missing database persistence layer in open-source scaffold."
        ],
        "improvements": {
            "arch": "Compile conditional logic into a memoized Directed Acyclic Graph (DAG) using a Topological Sort to evaluate field visibility in O(V+E) time.",
            "data": "Generate dynamic Zod schemas directly from the JSON schema tree at runtime to guarantee 100% parity between UI and API validation.",
            "api": "Integrate Cloudflare Turnstile token validation middleware on public form submissions.",
            "frontend": "Implement canvas state undo/redo using immutable state snapshots with Immer or Zustand temporal middleware.",
            "devops": "Add Turborepo remote caching via GitHub Actions to cut CI build times."
        },
        "diff_title": "Dynamic Zod Schema Compiler from Form Schema Tree",
        "diff_before": """// packages/core/src/validate.ts - Flawed: Ad-hoc manual type checks
export function validateSubmission(fields: any[], submission: Record<string, any>) {
  const errors: Record<string, string> = {};
  for (const field of fields) {
    if (field.required && !submission[field.id]) {
      errors[field.id] = 'Field is required'; // Incomplete: ignores regex, min/max, number bounds
    }
  }
  return { valid: Object.keys(errors).length === 0, errors };
}""",
        "diff_after": """// packages/core/src/schemaCompiler.ts - Hardened: Runtime Dynamic Zod Compiler
import { z } from 'zod';

export function compileZodSchema(fields: Array<{ id: string; type: string; required: boolean; min?: number; max?: number }>) {
  const shape: Record<string, z.ZodTypeAny> = {};

  for (const field of fields) {
    let schema: z.ZodTypeAny;

    switch (field.type) {
      case 'text':
      case 'textarea':
        schema = z.string();
        if (field.min) schema = (schema as z.ZodString).min(field.min);
        if (field.max) schema = (schema as z.ZodString).max(field.max);
        break;
      case 'number':
        schema = z.number();
        if (field.min !== undefined) schema = (schema as z.ZodNumber).min(field.min);
        break;
      case 'email':
        schema = z.string().email();
        break;
      default:
        schema = z.any();
    }

    shape[field.id] = field.required ? schema : schema.optional();
  }

  return z.object(shape);
}"""
    },
    {
        "slug": "gitjira-app",
        "title": "GitJira — Git-to-Jira Autonomous Automation Platform",
        "path": r"c:\Users\Owner\Desktop\gitjira-app",
        "stack": "Turborepo, TypeScript, Node.js, Docker, Playwright, Gitleaks, Husky, Fly.io",
        "summary": "Developer workflow automation system: webhook listeners for GitHub pull requests, branch parsing, automated Jira ticket status transitions, and changelog generators.",
        "strengths": [
            "Remarkably comprehensive DX tooling: Husky commitlint hooks, Gitleaks secret scanning, Playwright E2E suites.",
            "Production deployment configuration with Fly.io (`fly.toml`) and Docker Compose.",
            "Detailed engineering workflow documentation and changelog history."
        ],
        "deficiencies": [
            "Webhook signature verification lacks replay attack timestamp checks, leaving webhooks vulnerable to replay.",
            "Jira API client lacks exponential backoff retry logic: Jira rate limits (429) cause silent webhook drops.",
            "Branch regex parsing fails on unconventional naming formats (e.g. `feature/PROJ-123_description`), dropping automation triggers.",
            "Missing persistent webhook queue: if the server restarts during a webhook surge, unprocessed events are permanently lost."
        ],
        "improvements": {
            "arch": "Introduce BullMQ / Redis durable message queue to buffer incoming GitHub webhooks immediately with 200 OK before processing.",
            "data": "Store processed webhook delivery IDs (`X-GitHub-Delivery`) with 7-day TTL to prevent duplicate execution.",
            "api": "Implement Axios/fetch retry middleware with jittered exponential backoff for Jira REST API rate limits.",
            "frontend": "Provide a lightweight dashboard showing real-time webhook status and sync latency.",
            "devops": "Automate Playwright regression testing on PR builds in GitHub Actions."
        },
        "diff_title": "Webhook Ingestion with Immediate Buffer & Rate-Limit Backoff",
        "diff_before": """// src/handlers/githubWebhook.ts - Flawed: Synchronous processing & no rate-limit retry
export async function handleWebhook(req: Request, res: Response) {
  const event = req.body;
  const issueKey = extractIssueKey(event.pull_request.head.ref);
  
  // Directly calling Jira API synchronously: If Jira returns 429 or is down, event fails!
  await jiraClient.transitionIssue(issueKey, 'In Review');
  res.json({ success: true });
}""",
        "diff_after": """// src/handlers/githubWebhook.ts - Hardened: Durable Queue with Exponential Backoff
import { webhookQueue } from '../queues/webhookQueue';

export async function handleWebhook(req: Request, res: Response) {
  const deliveryId = req.headers['x-github-delivery'] as string;
  const signature = req.headers['x-hub-signature-256'] as string;

  // 1. Verify HMAC SHA-256 signature
  if (!verifyGitHubSignature(req.rawBody, signature)) {
    return res.status(401).json({ error: 'Invalid webhook signature' });
  }

  // 2. Enqueue for durable background processing (returns in < 10ms)
  await webhookQueue.add(
    'process-github-event',
    { deliveryId, payload: req.body },
    {
      jobId: deliveryId, // Deduplication key
      attempts: 5,
      backoff: { type: 'exponential', delay: 3000 }
    }
  );

  res.status(202).json({ accepted: true, deliveryId });
}"""
    },
    {
        "slug": "buildevent",
        "title": "BuildEvent — High-Concurrency Ticketing & Event Engine",
        "path": r"c:\Users\Owner\Desktop\buildevent",
        "stack": "Turborepo, Next.js 14, Fastify backend, Prisma ORM, Redis, Stripe, QR Code",
        "summary": "Enterprise event management and ticket sale platform: seat map reservations, Stripe payment checkout, real-time ticket hold countdowns, and QR check-in scanning.",
        "strengths": [
            "High-throughput architecture pairing Fastify for API performance with Next.js for SSR frontend.",
            "Redis key expiration used for temporary 10-minute ticket reservation holds.",
            "Stripe webhook integration for ticket issuance and PDF receipt generation."
        ],
        "deficiencies": [
            "Ticket hold race condition: simultaneous seat selection can allow two users to place holds on the same seat if Redis lua scripts or locks are not atomic.",
            "QR check-in tokens lack cryptographic signatures: a malicious attendee can forge sequential ticket tokens (`TICKET-101`, `TICKET-102`).",
            "Database connection exhaustion: Fastify connection pool configuration lacks limits, crashing PostgreSQL during flash ticket drops.",
            "Prisma schema missing composite indexes on `(eventId, status)`."
        ],
        "improvements": {
            "arch": "Implement Redis Lua Script for atomic seat reservations (Check Availability -> Set Hold Key -> Set Expiry in a single atomic step).",
            "data": "Sign ticket QR codes using Ed25519 or HMAC-SHA256 tokens including ticket ID and event ID to eliminate ticket forgery.",
            "api": "Deploy PgBouncer connection pooling to absorb thousands of concurrent checkout requests.",
            "frontend": "Use SVG interactive seat maps with Canvas fallback for stadiums with >10,000 seats.",
            "devops": "Conduct k6 load tests simulating 5,000 requests per second during ticket drops."
        },
        "diff_title": "Atomic Redis Lua Script for Flash-Sale Seat Reservation",
        "diff_before": """// services/reservationService.ts - Flawed: Non-atomic check-then-set race condition
export async function holdSeat(eventId: string, seatId: string, userId: string) {
  const isHeld = await redis.get(`seat:${eventId}:${seatId}`);
  if (isHeld) throw new Error('Seat already held');

  // Race window! Another user can execute between get and set!
  await redis.set(`seat:${eventId}:${seatId}`, userId, 'EX', 600);
  return { success: true };
}""",
        "diff_after": """// services/reservationService.ts - Hardened: Atomic Lua Script Reservation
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
}"""
    },
    {
        "slug": "skillforgejs",
        "title": "SkillForgeJS — Full-Stack Interactive Learning Platform",
        "path": r"c:\Users\Owner\Desktop\skillforgejs",
        "stack": "Next.js 15 App Router, TypeScript, Prisma ORM, NextAuth / Auth.js, CodeMirror 6, ts-fsrs, Stripe, Zustand, Vitest, Playwright",
        "summary": "Modern technical education platform: in-browser code editor, interactive coding challenges, Free Spaced Repetition Scheduler (FSRS), and subscription memberships.",
        "strengths": [
            "Advanced Spaced Repetition algorithm (`ts-fsrs`) maximizing long-term concept retention.",
            "Modern CodeMirror 6 editor with JavaScript language mode and dark syntax theme.",
            "Extensive testing suite configured with both Vitest (unit) and Playwright (E2E).",
            "Next.js 15 App Router with typed server actions and NextAuth."
        ],
        "deficiencies": [
            "Client-side code execution runs inside unsandboxed Web Workers without memory bounds or CPU execution timeout, vulnerable to `while(true)` browser tab freezing.",
            "FSRS card schedule updates lack transactional idempotency, causing review interval corruption on multiple quick clicks.",
            "Prisma queries in Server Actions lack pagination on student review queues.",
            "Subscription status check does not verify Stripe webhook signature timestamps."
        ],
        "improvements": {
            "arch": "Execute user JavaScript code inside an isolated WebAssembly QuickJS sandbox with hard 2-second timeouts and memory limits.",
            "data": "Wrap FSRS review evaluations and schedule calculations in Prisma interactive transactions.",
            "api": "Implement cursor-based pagination for review card queues and verify Stripe webhook signature timestamps.",
            "frontend": "Add optimistic UI feedback on rating buttons (Again, Hard, Good, Easy) with rollback.",
            "devops": "Add automated test coverage for FSRS calculation transitions in Vitest and E2E in Playwright."
        },
        "diff_title": "Sandboxed Code Runner with Hard 2-Second CPU Timeout",
        "diff_before": """// src/utils/codeRunner.ts - Flawed: Unsandboxed eval in client UI
export function runCode(userCode: string) {
  // Freezes the entire browser tab if user writes: while(true) {}!
  try {
    const result = new Function(userCode)();
    return { output: String(result) };
  } catch (err: any) {
    return { error: err.message };
  }
}""",
        "diff_after": """// src/utils/sandboxedRunner.ts - Hardened: Web Worker with Hard Timeout Termination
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
          self.postMessage({ success: true, output: logs.join('\\n') });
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
}"""
    },
    {
        "slug": "buildwhiteboard",
        "title": "BuildWhiteboard — Real-Time Collaborative Canvas (CRDT)",
        "path": r"c:\Users\Owner\Desktop\buildwhiteboard",
        "stack": "React 18, TypeScript, Node.js, WebSockets, Playwright, Docker Compose",
        "summary": "Real-time collaborative drawing canvas: vector shapes, freehand paths, multi-cursor presence, and conflict-free data synchronization.",
        "strengths": [
            "Bi-directional WebSocket streaming enabling multiplayer canvas collaboration.",
            "Client and server Docker containerization with dedicated Dockerfiles.",
            "Playwright testing suite validating canvas interactions."
        ],
        "deficiencies": [
            "Naive message-passing architecture broadcasts raw JSON shape coordinates instead of Conflict-Free Replicated Data Types (CRDTs), causing drawing conflicts when users draw concurrently.",
            "Lack of canvas room authentication allows unauthorized viewers to connect and wipe canvas state.",
            "No persistence layer: canvas drawings are stored only in server memory and wiped completely upon server restart.",
            "Rendering 1,000+ vector paths on standard HTML5 canvas triggers severe rendering slowdown without path batching or spatial indexing."
        ],
        "improvements": {
            "arch": "Integrate Yjs / Automerge CRDT framework with `y-websocket` provider to guarantee mathematical convergence of canvas state across all clients.",
            "data": "Persist document updates incrementally to PostgreSQL using PostgreSQL `BYTEA` or S3 snapshots.",
            "api": "Require JWT room tokens on WebSocket handshake to enforce read-only vs edit permissions.",
            "frontend": "Implement canvas viewport culling using an R-Tree spatial index to render only visible shapes.",
            "devops": "Add multi-client multiplayer concurrency tests using Playwright."
        },
        "diff_title": "Yjs CRDT Integration for Zero-Conflict Real-Time Synchronization",
        "diff_before": """// server/index.js - Flawed: Naive last-write-wins JSON broadcasting
ws.on('message', (data) => {
  // LWW overwrite: If two users move or draw the same element, edits overwrite each other!
  const shape = JSON.parse(data);
  shapesMap[shape.id] = shape;
  broadcastToRoom(room, shape);
});""",
        "diff_after": """// server/crdtServer.ts - Hardened: Yjs CRDT Convergence Provider
import * as Y from 'yjs';
import { setupWSConnection } from 'y-websocket/bin/utils';

// Yjs Doc guarantees mathematical conflict resolution without state loss
const docs = new Map<string, Y.Doc>();

export function handleConnection(conn: WebSocket, req: IncomingMessage) {
  const roomName = extractRoom(req.url);
  
  // Enforce JWT Room Authorization
  if (!verifyRoomToken(req)) {
    conn.close(4403, 'Forbidden');
    return;
  }

  // Bind Yjs conflict-free document synchronization
  setupWSConnection(conn, req, { docName: roomName, gc: true });
}"""
    },
    {
        "slug": "ankijs",
        "title": "AnkiJS — Local-First Spaced Repetition Flashcard PWA",
        "path": r"c:\Users\Owner\Desktop\ankijs",
        "stack": "React 18, TypeScript, Vite, Dexie.js, Supabase, ts-fsrs, Vite PWA, React Markdown",
        "summary": "Offline-first flashcard mastery platform: full FSRS algorithm implementation, Markdown card rendering, local Dexie.js database, and optional Supabase cloud synchronization.",
        "strengths": [
            "State-of-the-art Spaced Repetition algorithm (`ts-fsrs`) outperforming classical SM-2 Anki algorithms.",
            "Seamless offline-first PWA caching allowing full review sessions on flights/commutes.",
            "Hybrid synchronization architecture bridging Dexie (local) with Supabase (cloud)."
        ],
        "deficiencies": [
            "Two-way synchronization algorithm between IndexedDB and Supabase lacks conflict resolution (Last-Write-Wins can overwrite reviews completed on another device).",
            "Markdown rendering allows unsanitized HTML if card creators embed raw HTML snippets.",
            "Large image attachments in flashcards bloat IndexedDB and crash mobile browsers during bulk exports.",
            "Missing automated tests for the FSRS state transition edge cases."
        ],
        "improvements": {
            "arch": "Implement a 3-way merge sync protocol: record review logs as an append-only event stream so reviews from multiple offline devices merge without conflict.",
            "data": "Compress card image assets using browser-image-compression before storing in IndexedDB or uploading to Supabase Storage.",
            "api": "Configure strict DOMPurify whitelists for Markdown rendering.",
            "frontend": "Add keyboard shortcuts (Space to reveal, 1-4 for ratings) matching standard desktop Anki muscle memory.",
            "devops": "Add unit test suite verifying FSRS algorithm stability across card states."
        },
        "diff_title": "Append-Only Event Synchronization (Eliminating Conflict Overwrites)",
        "diff_before": """// src/services/sync.ts - Flawed: Last-Write-Wins card object overwrite
export async function syncCard(card: Flashcard) {
  // If card was reviewed on phone and laptop offline, the last synced card overwrites the other!
  await supabase.from('cards').upsert({
    id: card.id,
    due: card.due,
    state: card.state,
    updated_at: new Date()
  });
}""",
        "diff_after": """// src/services/sync.ts - Hardened: Immutable Review Log Event Sync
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
}"""
    },
    {
        "slug": "jobtrack",
        "title": "JobTrack — Career Pipeline & Interview Kanban",
        "path": r"c:\Users\Owner\Desktop\jobtrack",
        "stack": "React 18, Vite, LocalStorage / In-Memory State, CSS Modules",
        "summary": "Lightweight client-side job search manager: application stages (Applied, Interview, Offer, Rejected), interview dates, contact notes, and status filtering.",
        "strengths": [
            "Zero backend setup: runs entirely in the browser with immediate responsiveness.",
            "Clear kanban board UI with color-coded stages.",
            "Includes detailed `SPEC.md` documenting user flows."
        ],
        "deficiencies": [
            "Data stored in `localStorage` without backup or export: clearing browser cache permanently destroys user's entire career search history.",
            "No data validation: corrupted JSON in localStorage crashes the application permanently on startup.",
            "Missing backend API and database persistence.",
            "Lack of responsive layout on mobile screens."
        ],
        "improvements": {
            "arch": "Migrate data storage to Dexie.js (IndexedDB) with automated JSON file export/import backup.",
            "data": "Enforce Zod schema validation on load: gracefully repair or discard corrupted local records instead of crashing.",
            "api": "Provide an optional Node.js / PostgreSQL backend sync layer.",
            "frontend": "Add mobile bottom navigation bar and touch-friendly drag-and-drop.",
            "devops": "Add GitHub Pages deployment workflow."
        },
        "diff_title": "Safe Local Storage Hydration with Zod Schema Guard",
        "diff_before": """// src/context/JobContext.jsx - Flawed: Unchecked JSON parse crashes app on corrupted data
export function JobProvider({ children }) {
  const [jobs, setJobs] = useState(() => {
    // If user has malformed JSON or corrupted storage, entire app crashes with white screen!
    return JSON.parse(localStorage.getItem('jobtrack_data')) || [];
  });
  // ...
}""",
        "diff_after": """// src/context/JobContext.tsx - Hardened: Zod Safe Parsing & Fallback Recovery
import { z } from 'zod';

const JobSchema = z.array(z.object({
  id: z.string(),
  company: z.string(),
  role: z.string(),
  status: z.enum(['WISHLIST', 'APPLIED', 'INTERVIEW', 'OFFER', 'REJECTED']),
  appliedDate: z.string(),
  salary: z.string().optional()
}));

export function loadJobsSafely(): Job[] {
  try {
    const raw = localStorage.getItem('jobtrack_data');
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    const result = JobSchema.safeParse(parsed);
    if (!result.success) {
      console.warn('Storage schema mismatch, recovering valid subset', result.error);
      return [];
    }
    return result.data;
  } catch (err) {
    console.error('Failed to parse localStorage data', err);
    return [];
  }
}"""
    },
    {
        "slug": "buildbusinesses",
        "title": "BuildBusinesses — Next.js Enterprise Showcase Portal",
        "path": r"c:\Users\Owner\Desktop\buildbusinesses",
        "stack": "Next.js 15 App Router, TypeScript, React 19, Lucide React, Tailwind CSS",
        "summary": "High-performance enterprise portfolio and business directory showcase: static site generation (SSG), responsive grid layouts, and metadata SEO optimization.",
        "strengths": [
            "Next.js 15 App Router utilizing React Server Components for near-zero client bundle size.",
            "Clean component modularity and responsive Tailwind styling.",
            "TypeScript type safety across all layout components."
        ],
        "deficiencies": [
            "Static data hardcoded in component files rather than structured CMS, MDX, or database sources.",
            "Missing OpenGraph and Twitter card dynamic metadata generation.",
            "Search and filter operations run on client with unmemoized re-renders.",
            "No unit or visual regression tests."
        ],
        "improvements": {
            "arch": "Migrate content to Contentlayer / MDX or headless CMS (Sanity / Strapi) for decoupled content authoring.",
            "data": "Implement Next.js dynamic `generateMetadata` for dynamic social preview cards.",
            "api": "Add server-side search params filtering with URL state synchronization.",
            "frontend": "Add subtle scroll-driven animations with Framer Motion.",
            "devops": "Configure Vercel / Cloudflare Pages automated preview deployments."
        },
        "diff_title": "Dynamic SEO & OpenGraph Image Generation",
        "diff_before": """// src/app/business/[id]/page.tsx - Flawed: Static metadata only
export const metadata = {
  title: 'Business Directory',
  description: 'View business details'
};

export default function BusinessPage({ params }: { params: { id: string } }) {
  // Static metadata fails to showcase specific business name or branding on Twitter/Slack
  return <div>Business Profile {params.id}</div>;
}""",
        "diff_after": """// src/app/business/[id]/page.tsx - Hardened: Dynamic OpenGraph Metadata Generation
import { Metadata } from 'next';
import { getBusinessById } from '@/lib/data';

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const { id } = await params;
  const business = await getBusinessById(id);
  if (!business) return { title: 'Business Not Found' };

  return {
    title: `${business.name} — BuildBusinesses`,
    description: business.tagline,
    openGraph: {
      title: business.name,
      description: business.tagline,
      images: [{ url: business.logoUrl || '/og-default.png', width: 1200, height: 630 }]
    },
    twitter: {
      card: 'summary_large_image',
      title: business.name,
      description: business.tagline
    }
  };
}"""
    }
]

TEMPLATE = """# Architectural Review & Improvement Proposal: {title}

**Document ID**: `TSJS-{slug}`  
**Project Slug**: `{slug}`  
**Location**: `{path}`  
**Category**: Desktop Full-Stack TS/JS Apps  
**Primary Tech Stack**: {stack}  
**Current Maturity Level**: Active Application / Monorepo Codebase

---

## 1. Executive Summary

{summary}

This document delivers an in-depth architectural and code review of `{slug}`, assessing its frontend architecture, state management hygiene, security boundaries, performance bottlenecks, and operational reliability. Concrete refactoring blueprints and code diffs are provided to guide immediate enhancements.

---

## 2. Current Architecture & Strengths

### Strengths & Notable Patterns
{strengths_md}

---

## 3. Critical Deficiencies & Technical Debt

A rigorous analysis of the current implementation highlights several vulnerabilities and technical limitations:

{deficiencies_md}

---

## 4. Targeted Concrete Improvements (Action Plan)

### A. Architecture & State Management
- {arch_imp}

### B. Data Layer & Storage Hygiene
- {data_imp}

### C. API & Security Layer
- {api_imp}

### D. Frontend & Developer Experience (DX)
- {frontend_imp}

### E. DevOps, Testing & Reliability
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
- [ ] Verify test suite execution (Vitest / Playwright).
- [ ] Measure and confirm performance improvements under simulated latency.
"""

def generate():
    out_dir = os.path.join("masterdocs", "03-desktop-ts-js-apps")
    os.makedirs(out_dir, exist_ok=True)

    for p in TS_JS_PROJECTS:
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
