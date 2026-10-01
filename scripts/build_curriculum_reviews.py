"""
build_curriculum_reviews.py
Generates 20 deep-dive architectural review documents for Projects 01 to 20
in masterdocs/01-antigrav-curriculum/.
"""

import os

PROJECTS_DATA = [
    {
        "num": "01",
        "slug": "01-task-manager",
        "title": "Personal Task Manager",
        "tier": "Tier 1",
        "stack": "React 18 (Vite), Express.js, PostgreSQL 16, Knex.js, CSS Modules",
        "desc": "Single-user task management application with priority sorting, category tags, due date filtering, and status workflows.",
        "tables": ["tasks (id, title, description, priority, status, due_date, category_id, created_at, updated_at)", "categories (id, name, color, created_at)"],
        "key_features": ["CRUD tasks with title, description, priority (low/med/high)", "Category tagging with color coding", "Filtering by status and priority", "Sorting by due date and creation time"],
        "critical_flaws": [
            "Missing database index on `status` and `due_date` causing full-table scans during dashboard filtering.",
            "No foreign key `ON DELETE` cascade or `SET NULL` behavior specified for `category_id`, risking orphaned tasks or foreign key constraint violations.",
            "No input length validation or sanitization on `title` or `description`, leaving endpoints vulnerable to payload bloat and XSS if rendered unsanitized.",
            "Lack of pagination on `GET /api/tasks` creates an unbounded query that degrades memory when task volume grows.",
            "Optimistic UI updates on status toggles lack rollback mechanisms on network failure."
        ],
        "arch_improvements": [
            "Implement repository pattern with Knex query builder to encapsulate query composition and pagination.",
            "Enforce composite indexing on `(status, due_date ASC)` for fast query execution.",
            "Integrate Zod validation middleware on request bodies before reaching controller logic.",
            "Implement React Query optimistic update with `onMutate`, `onError` rollback, and `onSettled` invalidation.",
            "Add Docker Compose containerization for PostgreSQL 16 with health check and initialization scripts."
        ],
        "diff_title": "Controller Refactoring: Unbounded Knex Query to Validated Cursor-Paginated Service",
        "diff_before": """// controllers/taskController.js - Flawed implementation
exports.getTasks = async (req, res, next) => {
  try {
    // Unbounded query: loads all rows into server memory without pagination or indexing
    const { status, priority, category } = req.query;
    let query = knex('tasks').select('*');
    if (status) query = query.where({ status });
    if (priority) query = query.where({ priority });
    if (category) query = query.where({ category_id: category });
    
    const tasks = await query.orderBy('due_date', 'asc');
    res.json({ success: true, data: tasks });
  } catch (err) {
    next(err);
  }
};""",
        "diff_after": """// controllers/taskController.js - Hardened with validation & cursor pagination
const { taskQuerySchema } = require('../validators/taskValidator');
const taskService = require('../services/taskService');

exports.getTasks = async (req, res, next) => {
  try {
    // Validated query params with default limit and max ceiling
    const filter = taskQuerySchema.parse(req.query);
    const { tasks, nextCursor, totalCount } = await taskService.listTasks({
      ...filter,
      limit: Math.min(filter.limit || 20, 100),
    });
    
    res.json({
      success: true,
      data: {
        items: tasks,
        pagination: { nextCursor, totalCount, limit: filter.limit || 20 }
      }
    });
  } catch (err) {
    next(err);
  }
};"""
    },
    {
        "num": "02",
        "slug": "02-contact-book",
        "title": "Contact Book / Address Manager",
        "tier": "Tier 1",
        "stack": "React 18 (Vite), Express.js, PostgreSQL 16, Knex.js, CSS Modules",
        "desc": "Contact management system with multi-field search, phone/email lists, tagging, and vCard/CSV export capabilities.",
        "tables": ["contacts (id, first_name, last_name, company, job_title, notes, avatar_url, created_at, updated_at)", "contact_emails (id, contact_id, email, type, is_primary)", "contact_phones (id, contact_id, number, type, is_primary)", "tags (id, name)", "contact_tags (contact_id, tag_id)"],
        "key_features": ["Full contact profiles with multiple phones and emails", "Tag-based contact grouping", "Full-text search across name, company, and email", "CSV / vCard import and export"],
        "critical_flaws": [
            "Severe N+1 query problem: fetching contacts executes separate queries for emails, phone numbers, and tags for each individual row.",
            "Case-sensitive `LIKE` search without PostgreSQL `pg_trgm` or tsvector indexing results in sequential table scans.",
            "No unique constraint on primary emails/phones per contact (allowing multiple `is_primary = true` records).",
            "Lack of transaction boundaries when creating/updating contacts with child emails, phones, and tag associations.",
            "CSV export endpoint streams synchronous in-memory string concatenations, freezing the event loop for large datasets."
        ],
        "arch_improvements": [
            "Refactor contact retrieval to use PostgreSQL JSON aggregation (`json_agg`) to fetch complete contact aggregates in a single round-trip.",
            "Add GIN index with `gin_trgm_ops` on `(first_name, last_name, company)` for sub-millisecond autocomplete.",
            "Wrap contact mutations in strict Knex transactions with partial unique indexes on `(contact_id) WHERE is_primary = true`.",
            "Implement Node.js stream pipeline for CSV export using `fast-csv` and response streaming.",
            "Add debounced search in React with `AbortController` cancellation for rapid keystrokes."
        ],
        "diff_title": "Atomic Contact Creation with Relational Child Entities inside a Transaction",
        "diff_before": """// services/contactService.js - Flawed: non-atomic multi-table inserts
exports.createContact = async (contactData) => {
  const [contactId] = await knex('contacts').insert({
    first_name: contactData.first_name,
    last_name: contactData.last_name,
    company: contactData.company
  }).returning('id');

  // If this fails, the contact row is orphaned without rollback
  if (contactData.emails?.length) {
    for (const email of contactData.emails) {
      await knex('contact_emails').insert({ contact_id: contactId, ...email });
    }
  }
  return { id: contactId, ...contactData };
};""",
        "diff_after": """// services/contactService.js - Hardened: Atomic transaction with batch insert
exports.createContact = async (contactData) => {
  return await knex.transaction(async (trx) => {
    const [contact] = await trx('contacts')
      .insert({
        first_name: contactData.first_name,
        last_name: contactData.last_name,
        company: contactData.company,
        job_title: contactData.job_title,
        notes: contactData.notes
      })
      .returning('*');

    if (contactData.emails?.length) {
      const emailRows = contactData.emails.map(e => ({ ...e, contact_id: contact.id }));
      await trx('contact_emails').insert(emailRows);
    }

    if (contactData.phones?.length) {
      const phoneRows = contactData.phones.map(p => ({ ...p, contact_id: contact.id }));
      await trx('contact_phones').insert(phoneRows);
    }

    return contact;
  });
};"""
    },
    {
        "num": "03",
        "slug": "03-expense-tracker",
        "title": "Personal Expense Tracker",
        "tier": "Tier 1",
        "stack": "React 18 (Vite), Express.js, PostgreSQL 16, Knex.js, Chart.js, CSS Modules",
        "desc": "Financial tracking tool with monthly budgets, categorical breakdown, recurring transactions, and cash flow visualizations.",
        "tables": ["transactions (id, amount, type, category_id, date, note, is_recurring, created_at)", "categories (id, name, icon, budget_limit, is_system)", "budgets (id, category_id, month, year, amount)"],
        "key_features": ["Income vs Expense tracking with decimal precision", "Category-level monthly budget thresholds", "Date-range filtering and summary aggregations", "Visual breakdown charts by category and timeline"],
        "critical_flaws": [
            "Use of JavaScript floating point numbers for currency amounts causes rounding precision bugs (e.g. `0.1 + 0.2 !== 0.3`).",
            "Lack of month/year composite indexes on `transactions(date)` causes slow aggregation reports.",
            "Client-side aggregation of all transactions for chart rendering introduces performance lag on year-long datasets.",
            "No timezone normalization on transaction dates (storing naive timestamps shifts transaction dates across time zones).",
            "Missing idempotency protection on expense submission leads to accidental duplicate charges on double-click."
        ],
        "arch_improvements": [
            "Store all monetary amounts as integer cents (`BIGINT` or `DECIMAL(12, 2)`) with dedicated currency formatting utilities.",
            "Implement server-side SQL rollup queries (`SUM(amount)`, `GROUP BY category_id, DATE_TRUNC('month', date)`) for chart endpoints.",
            "Enforce UTC ISO strings for timestamps with user timezone conversion on presentation.",
            "Add idempotency client token header (`X-Idempotency-Key`) cached in memory/Redis to eliminate duplicate records.",
            "Add React Query caching for monthly summary statistics with stale-while-revalidate strategy."
        ],
        "diff_title": "Database Schema & Server-side Monthly Rollup Aggregation",
        "diff_before": """// Client-side aggregation - Flawed: downloads all raw records to browser
export function useMonthlyAnalytics() {
  const { data: allTransactions } = useQuery(['transactions'], fetchAll);
  
  // High CPU overhead on client, downloads megabytes over time
  const categoryTotals = (allTransactions || []).reduce((acc, tx) => {
    acc[tx.category] = (acc[tx.category] || 0) + Number(tx.amount); // Floating point bug!
    return acc;
  }, {});
  return { categoryTotals };
}""",
        "diff_after": """// Server-side Knex Aggregation - High Performance & Exact Decimal Math
exports.getMonthlyCategoryRollup = async ({ year, month }) => {
  return await knex('transactions')
    .join('categories', 'transactions.category_id', 'categories.id')
    .whereRaw('EXTRACT(YEAR FROM transactions.date) = ?', [year])
    .whereRaw('EXTRACT(MONTH FROM transactions.date) = ?', [month])
    .select('categories.id as category_id', 'categories.name', 'categories.budget_limit')
    .sum('transactions.amount_cents as total_spent_cents')
    .groupBy('categories.id', 'categories.name', 'categories.budget_limit')
    .orderBy('total_spent_cents', 'desc');
};"""
    },
    {
        "num": "04",
        "slug": "04-notes-app",
        "title": "Notes App (Markdown)",
        "tier": "Tier 1",
        "stack": "React 18 (Vite), Express.js, PostgreSQL 16, Knex.js, Marked / DOMPurify, CSS Modules",
        "desc": "Markdown note-taking platform featuring live split-pane preview, tag filtering, full-text search, and auto-saving drafts.",
        "tables": ["notes (id, title, content, is_pinned, is_archived, created_at, updated_at)", "tags (id, name)", "note_tags (note_id, tag_id)"],
        "key_features": ["Split-pane markdown editor and sanitized HTML live preview", "Pinning and archiving workflows", "Tag management and filtering", "Auto-save debouncing in frontend"],
        "critical_flaws": [
            "Severe XSS vulnerability: rendering Markdown HTML without robust DOMPurify sanitization allows malicious script execution.",
            "Race conditions during debounced auto-save: out-of-order network responses can overwrite newer edits with older draft state.",
            "Full-text search uses slow `content ILIKE '%term%'` without PostgreSQL tsvector / GIN indexing.",
            "No optimistic concurrency control (`version` or `updated_at` check) leads to silent overwrite when multiple tabs are open.",
            "Large note payloads stored in a single column without text compression or size limits."
        ],
        "arch_improvements": [
            "Sanitize rendered HTML strictly using `DOMPurify` configured with restrictive tag/attribute whitelists.",
            "Implement optimistic concurrency control via monotonic `version` counter; reject updates with `409 Conflict` if version mismatch.",
            "Add PostgreSQL generated column `search_vector tsvector GENERATED ALWAYS AS (to_tsvector('english', coalesce(title, '') || ' ' || coalesce(content, ''))) STORED` with GIN index.",
            "Introduce request sequencing / timestamp tagging in auto-save hook to ignore stale asynchronous responses.",
            "Add keyboard shortcuts (`Ctrl+S`, `Ctrl+B`, `Ctrl+I`) and responsive mobile collapsible preview."
        ],
        "diff_title": "Optimistic Concurrency Control on Note Updates",
        "diff_before": """// controllers/noteController.js - Flawed: Blind overwrite without version check
exports.updateNote = async (req, res, next) => {
  try {
    const { id } = req.params;
    const { title, content, is_pinned } = req.body;
    
    // Blind update: whatever reaches the server last overwrites, regardless of concurrency
    await knex('notes')
      .where({ id })
      .update({ title, content, is_pinned, updated_at: knex.fn.now() });

    res.json({ success: true, message: 'Note updated' });
  } catch (err) {
    next(err);
  }
};""",
        "diff_after": """// controllers/noteController.js - Hardened with Version Conflict Detection
exports.updateNote = async (req, res, next) => {
  try {
    const { id } = req.params;
    const { title, content, is_pinned, version } = req.body;

    const rowsUpdated = await knex('notes')
      .where({ id, version }) // Must match current client version
      .update({
        title,
        content,
        is_pinned,
        version: knex.raw('version + 1'),
        updated_at: knex.fn.now()
      })
      .returning(['id', 'title', 'version', 'updated_at']);

    if (rowsUpdated.length === 0) {
      return res.status(409).json({
        success: false,
        error: { code: 'CONFLICT', message: 'Note was modified by another session. Please reload.' }
      });
    }

    res.json({ success: true, data: rowsUpdated[0] });
  } catch (err) {
    next(err);
  }
};"""
    },
    {
        "num": "05",
        "slug": "05-recipe-manager",
        "title": "Recipe Manager with User Accounts",
        "tier": "Tier 1",
        "stack": "React 18 (Vite), TypeScript, Express.js, PostgreSQL 16, Knex.js, bcrypt, JWT, CSS Modules",
        "desc": "First authenticated multi-user application in curriculum: user registration, password hashing, JWT sessions, recipe CRUD, ingredients, and favorites.",
        "tables": ["users (id, email, password_hash, username, created_at)", "recipes (id, user_id, title, description, prep_time_min, cook_time_min, servings, is_public, created_at)", "ingredients (id, recipe_id, name, amount, unit, order_index)", "instructions (id, recipe_id, step_number, instruction_text)", "favorites (user_id, recipe_id, created_at)"],
        "key_features": ["User registration & login with bcrypt & JWT", "Public recipe browsing vs private recipe management", "Dynamic ingredient and step list management", "Recipe bookmarking/favoriting system"],
        "critical_flaws": [
            "JWT token stored in `localStorage` in client, exposing authentication tokens to XSS token theft.",
            "Missing authorization checks on update/delete endpoints allows any authenticated user to modify or delete other users' recipes (IDOR).",
            "No rate limiting on login/registration endpoints, enabling brute-force credential stuffing.",
            "Weak password hashing cost factor (`bcrypt.hash(pwd, 8)`) below the industry standard minimum of 12 rounds.",
            "No transaction used when recreating ingredients/instructions during recipe updates, resulting in data loss if mid-operation failure occurs."
        ],
        "arch_improvements": [
            "Transition JWT to `HttpOnly`, `SameSite=Lax`, `Secure` cookies with short expiry (15m) and refresh token rotation.",
            "Implement strict ownership authorization middleware: verify `recipe.user_id === req.user.id` before allowing mutations.",
            "Integrate `express-rate-limit` with Redis/memory store on `/api/auth/*` endpoints (limit: 5 attempts per 15 minutes).",
            "Upgrade bcrypt cost to 12 work factors and validate password complexity via Zod.",
            "Wrap recipe updates in atomic Knex transactions: atomically replace ingredients and instruction steps."
        ],
        "diff_title": "IDOR Protection & Ownership Verification Middleware",
        "diff_before": """// middleware/auth.js & controllers/recipeController.js - Flawed: checks login only
exports.deleteRecipe = async (req, res, next) => {
  try {
    const { id } = req.params;
    // IDOR vulnerability: Deletes without verifying that the recipe belongs to req.user.id!
    await knex('recipes').where({ id }).del();
    res.json({ success: true, message: 'Recipe deleted' });
  } catch (err) {
    next(err);
  }
};""",
        "diff_after": """// middleware/checkOwnership.js & controller - Hardened
exports.requireRecipeOwner = async (req, res, next) => {
  try {
    const { id } = req.params;
    const recipe = await knex('recipes').where({ id }).first();
    if (!recipe) {
      return res.status(404).json({ success: false, error: { message: 'Recipe not found' } });
    }
    if (recipe.user_id !== req.user.id) {
      return res.status(403).json({ success: false, error: { message: 'Forbidden: You do not own this recipe' } });
    }
    req.recipe = recipe;
    next();
  } catch (err) {
    next(err);
  }
};

exports.deleteRecipe = async (req, res, next) => {
  try {
    await knex('recipes').where({ id: req.recipe.id }).del();
    res.json({ success: true, message: 'Recipe deleted successfully' });
  } catch (err) {
    next(err);
  }
};"""
    },
    {
        "num": "06",
        "slug": "06-bookmark-manager",
        "title": "Bookmark Manager",
        "tier": "Tier 1",
        "stack": "React 18, TypeScript, Express.js, PostgreSQL 16, Knex.js, Zod, React Query, OpenGraph scraper",
        "desc": "Link management application with automatic OpenGraph metadata scraping, tag grouping, favicon extraction, and broken-link checking.",
        "tables": ["users (id, email, password_hash, created_at)", "bookmarks (id, user_id, url, title, description, og_image_url, favicon_url, is_archived, click_count, created_at)", "collections (id, user_id, name, is_private)", "bookmark_tags (bookmark_id, tag_id)"],
        "key_features": ["Automatic URL OpenGraph scraping on bookmark creation", "Collection and tag organizing", "Click analytics tracking", "React Query data synchronization"],
        "critical_flaws": [
            "Severe Server-Side Request Forgery (SSRF) vulnerability: backend fetches arbitrary client-supplied URLs without restricting internal IP ranges (`127.0.0.1`, `169.254.169.254`, `10.0.0.0/8`).",
            "Synchronous URL metadata scraping in request lifecycle blocks HTTP response for 5–15 seconds on slow external hosts.",
            "Click count increment triggers unindexed table update without concurrency control, locking the row.",
            "Lack of URL protocol validation allows `javascript:` or `data:` URI insertion.",
            "Missing pagination on bookmark collections degrades performance as bookmark counts exceed 500."
        ],
        "arch_improvements": [
            "Implement SSRF defense: DNS pre-resolution checking against private/loopback IP blacklists (RFC 1918/3927) and protocol whitelisting (HTTP/HTTPS only).",
            "Decouple metadata scraping into background worker or async job, immediately returning bookmark with `status: 'scraping'`.",
            "Use Redis or Knex raw atomic increment (`click_count = click_count + 1`) or batch write buffer for analytics.",
            "Enforce strict Zod URL schema validation rejecting non-http/https schemes.",
            "Utilize React Query infinite scrolling hook (`useInfiniteQuery`) with cursor pagination."
        ],
        "diff_title": "SSRF-Safe Metadata Fetcher with Private Subnet Validation",
        "diff_before": """// utils/metadataScraper.js - Flawed: Blind external HTTP request
const axios = require('axios');
const cheerio = require('cheerio');

exports.fetchOgMetadata = async (targetUrl) => {
  // SSRF Vulnerability: Attacker can submit 'http://169.254.169.254/latest/meta-data/'
  // or 'http://localhost:5432' to probe internal network!
  const response = await axios.get(targetUrl, { timeout: 10000 });
  const $ = cheerio.load(response.data);
  return {
    title: $('meta[property="og:title"]').attr('content') || $('title').text(),
    image: $('meta[property="og:image"]').attr('content')
  };
};""",
        "diff_after": """// utils/metadataScraper.js - Hardened SSRF-Safe Architecture
const dns = require('dns').promises;
const ipRangeCheck = require('ip-range-check');
const axios = require('axios');

const PRIVATE_RANGES = ['127.0.0.0/8', '10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16', '169.254.0.0/16', '::1/128', 'fc00::/7'];

exports.fetchOgMetadata = async (rawUrl) => {
  const parsed = new URL(rawUrl);
  if (!['http:', 'https:'].includes(parsed.protocol)) {
    throw new Error('Invalid protocol: only http and https allowed');
  }

  // Resolve hostname and verify against forbidden private address spaces
  const addresses = await dns.lookup(parsed.hostname, { all: true });
  for (const addr of addresses) {
    if (ipRangeCheck(addr.address, PRIVATE_RANGES)) {
      throw new Error('Security Exception: Target resolves to restricted internal network');
    }
  }

  const response = await axios.get(rawUrl, {
    timeout: 3500,
    maxRedirects: 3,
    maxContentLength: 1024 * 1024 // Cap to 1MB to prevent memory exhaustion
  });
  // Extract and sanitize tags...
};"""
    },
    {
        "num": "07",
        "slug": "07-blog-platform",
        "title": "Blog Platform with Comments",
        "tier": "Tier 1",
        "stack": "React 18, TypeScript, Express.js, PostgreSQL 16, Knex.js, Zod, React Query, CSS Modules",
        "desc": "Publishing platform with post draft/published states, slug generation, rich markdown content, nested comment threads, and view counters.",
        "tables": ["users (id, username, email, password_hash, role)", "posts (id, user_id, title, slug, content, summary, published, published_at, view_count, created_at)", "comments (id, post_id, user_id, parent_id, content, is_deleted, created_at)"],
        "key_features": ["Draft vs Published states with unique URL slugs", "Nested recursive comment trees", "Post view count tracking", "Role-based authorization (author vs admin)"],
        "critical_flaws": [
            "Non-atomic slug generation: concurrent post creations with identical titles generate duplicate slug errors or race conditions.",
            "Recursive comment fetching uses unbounded deep queries, causing recursive SQL or multiple round-trips for deep threads.",
            "View count increments update the primary post row directly on every HTTP GET, causing intense row-lock contention and database write spikes.",
            "Soft deletes for comments (`is_deleted`) lack proper redaction of author and text content in API payloads.",
            "Missing indexes on `posts(slug)` and `comments(post_id, parent_id)`."
        ],
        "arch_improvements": [
            "Generate unique slug with transactional fallback loop or nanoid suffix to prevent uniqueness collisions.",
            "Query comments using PostgreSQL Common Table Expressions (Recursive CTE) or Modified Preorder Tree Traversal (MPTT).",
            "Decouple post view counts using Redis HyperLogLog / atomic Redis counters, flushed asynchronously to PostgreSQL in 60s batches.",
            "Sanitize soft-deleted comments in the model layer: replace `content` with `[Comment removed by author]` if `is_deleted = true`.",
            "Add unique index on `posts(slug)` and composite index on `comments(post_id, created_at)`."
        ],
        "diff_title": "Recursive CTE for Hierarchical Comment Tree Extraction",
        "diff_before": """// services/commentService.js - Flawed: In-memory recursion requiring all comments loaded
exports.getComments = async (postId) => {
  // Loads all comments for post and builds tree in Node.js memory
  const allComments = await knex('comments').where({ post_id: postId }).orderBy('created_at', 'asc');
  
  const map = {};
  const roots = [];
  allComments.forEach(c => {
    map[c.id] = { ...c, children: [] };
  });
  allComments.forEach(c => {
    if (c.parent_id && map[c.parent_id]) {
      map[c.parent_id].children.push(map[c.id]);
    } else {
      roots.push(map[c.id]);
    }
  });
  return roots;
};""",
        "diff_after": """// services/commentService.js - Hardened: PostgreSQL Recursive CTE with Depth Limit
exports.getComments = async (postId, maxDepth = 4) => {
  const query = `
    WITH RECURSIVE comment_tree AS (
      SELECT id, post_id, user_id, parent_id, content, is_deleted, created_at, 0 AS depth,
             ARRAY[id] AS path
      FROM comments
      WHERE post_id = ? AND parent_id IS NULL
      UNION ALL
      SELECT c.id, c.post_id, c.user_id, c.parent_id, c.content, c.is_deleted, c.created_at, ct.depth + 1,
             ct.path || c.id
      FROM comments c
      JOIN comment_tree ct ON c.parent_id = ct.id
      WHERE ct.depth < ?
    )
    SELECT * FROM comment_tree ORDER BY path;
  `;
  const { rows } = await knex.raw(query, [postId, maxDepth]);
  return rows.map(r => r.is_deleted ? { ...r, content: '[Comment deleted]' } : r);
};"""
    },
    {
        "num": "08",
        "slug": "08-kanban-board",
        "title": "Kanban Board (Trello-lite)",
        "tier": "Tier 1",
        "stack": "React 18, TypeScript, Express.js, PostgreSQL 16, Knex.js, dnd-kit / @hello-pangea/dnd, React Query",
        "desc": "Drag-and-drop project workspace with boards, customizable columns, ordered cards, labels, and optimistic client positioning.",
        "tables": ["boards (id, title, user_id, created_at)", "columns (id, board_id, title, position, created_at)", "cards (id, column_id, title, description, position, due_date, created_at)", "labels (id, name, color)", "card_labels (card_id, label_id)"],
        "key_features": ["Interactive drag and drop reordering across columns", "Floating-point / fractional ordering indices", "Card detail modal with Markdown descriptions", "Column position management"],
        "critical_flaws": [
            "Integer position reordering triggers full-column update cascades: shifting 1 card requires rewriting positions of 50 other cards.",
            "Concurrency race conditions: simultaneous card moves by different sessions lead to identical duplicate positions.",
            "No board-level authorization verification on card/column mutation endpoints.",
            "Lack of database transaction when moving cards between two columns atomically.",
            "Excessive re-renders during drag events in React without memoized virtualized card lists."
        ],
        "arch_improvements": [
            "Implement Lexorank / fractional indexing (midpoint float positions) so moving an item modifies exactly 1 record without re-indexing neighbors.",
            "Wrap inter-column card transfers in Knex transactions with row-level locks (`SELECT FOR UPDATE`).",
            "Validate board ownership via tenant context middleware before column or card mutations.",
            "Optimize React drag-and-drop using `React.memo` and memoized selector hooks.",
            "Schedule periodic background position rebalancing job to resolve fractional precision exhaustion."
        ],
        "diff_title": "Fractional Indexing Reorder Logic (O(1) Single-Row Update)",
        "diff_before": """// controllers/cardController.js - Flawed: O(N) integer shift cascading updates
exports.moveCard = async (req, res, next) => {
  const { cardId, newColumnId, newIndex } = req.body;
  // Shifting all subsequent cards down by 1 in the destination column
  await knex('cards')
    .where({ column_id: newColumnId })
    .where('position', '>=', newIndex)
    .increment('position', 1);

  await knex('cards').where({ id: cardId }).update({
    column_id: newColumnId,
    position: newIndex
  });
  res.json({ success: true });
};""",
        "diff_after": """// controllers/cardController.js - Hardened: Fractional Lexorank Position
exports.moveCard = async (req, res, next) => {
  const { cardId, targetColumnId, prevCardPos, nextCardPos } = req.body;
  
  // Compute midpoint between previous and next card
  let newPosition;
  if (prevCardPos !== null && nextCardPos !== null) {
    newPosition = (prevCardPos + nextCardPos) / 2.0;
  } else if (prevCardPos !== null) {
    newPosition = prevCardPos + 1000.0;
  } else if (nextCardPos !== null) {
    newPosition = nextCardPos / 2.0;
  } else {
    newPosition = 1000.0;
  }

  // Exactly 1 row updated in database!
  await knex('cards').where({ id: cardId }).update({
    column_id: targetColumnId,
    position: newPosition,
    updated_at: knex.fn.now()
  });

  res.json({ success: true, data: { cardId, position: newPosition } });
};"""
    },
    {
        "num": "09",
        "slug": "09-job-tracker",
        "title": "Job Application Tracker",
        "tier": "Tier 1",
        "stack": "React 18, TypeScript, Express.js, PostgreSQL 16, Knex.js, Zod, React Query",
        "desc": "Career pipeline management tool with multi-stage interview kanban, salary analytics, contact logging, and follow-up deadline reminders.",
        "tables": ["applications (id, user_id, company, role, status, salary_min, salary_max, location, job_url, applied_date, created_at)", "interviews (id, application_id, stage, scheduled_at, notes, interviewers)", "application_notes (id, application_id, note, created_at)"],
        "key_features": ["Application funnel tracking (Applied, Screening, Tech Interview, Offer, Rejected)", "Salary range metrics and negotiation notes", "Interview calendar scheduling and reminders", "Company search and status filtering"],
        "critical_flaws": [
            "Missing validation on salary ranges allows `salary_min > salary_max` or negative values.",
            "Status enum modifications lack audit log or state transition validation (e.g. jumping directly from Applied to Offer without interviews).",
            "Lack of indexes on `(user_id, status)` and `(user_id, applied_date DESC)` degrades pipeline dashboard query performance.",
            "No timezone conversion on interview schedules leads to missed interview reminders.",
            "Sensitive salary and interview note data is stored unencrypted without column-level security or audit trails."
        ],
        "arch_improvements": [
            "Implement a finite state machine (FSM) for application status transitions with validation rules.",
            "Add Zod refine validation ensuring `salary_min <= salary_max` and non-negative integers.",
            "Create composite indexes on `applications(user_id, status)` and `interviews(application_id, scheduled_at)`.",
            "Implement UTC timestamp storage with client timezone detection for scheduling alerts.",
            "Add summary KPI endpoint using SQL conditional aggregation (`COUNT(*) FILTER (WHERE status = 'offer')`)."
        ],
        "diff_title": "Finite State Machine Validation for Job Status Transitions",
        "diff_before": """// controllers/applicationController.js - Flawed: Unchecked status transitions
exports.updateStatus = async (req, res, next) => {
  const { id } = req.params;
  const { status } = req.body;
  // Blind update: accepts any string and permits illegal transitions
  await knex('applications').where({ id }).update({ status });
  res.json({ success: true });
};""",
        "diff_after": """// services/applicationStateMachine.js - Hardened FSM Guard
const VALID_TRANSITIONS = {
  'wishlist': ['applied', 'archived'],
  'applied': ['screening', 'rejected', 'archived'],
  'screening': ['technical_interview', 'rejected', 'withdrawn'],
  'technical_interview': ['final_interview', 'rejected', 'withdrawn'],
  'final_interview': ['offer', 'rejected', 'withdrawn'],
  'offer': ['accepted', 'declined'],
  'rejected': ['archived'],
  'withdrawn': ['archived'],
  'accepted': []
};

exports.transitionStatus = async (appId, userId, nextStatus) => {
  return await knex.transaction(async (trx) => {
    const app = await trx('applications').where({ id: appId, user_id: userId }).first();
    if (!app) throw new NotFoundError('Application not found');

    const allowed = VALID_TRANSITIONS[app.status] || [];
    if (!allowed.includes(nextStatus)) {
      throw new ValidationError(`Illegal transition from '${app.status}' to '${nextStatus}'`);
    }

    await trx('applications').where({ id: appId }).update({
      status: nextStatus,
      updated_at: trx.fn.now()
    });

    await trx('application_audit_log').insert({
      application_id: appId,
      from_status: app.status,
      to_status: nextStatus,
      changed_at: trx.fn.now()
    });

    return { ...app, status: nextStatus };
  });
};"""
    },
    {
        "num": "10",
        "slug": "10-inventory-system",
        "title": "Inventory Management System",
        "tier": "Tier 1",
        "stack": "React 18, TypeScript, Express.js, PostgreSQL 16, Knex.js, Zod, React Query",
        "desc": "Stock tracking and warehouse management application with SKU generation, low-stock threshold alerts, supplier relations, and audit logs.",
        "tables": ["products (id, sku, name, description, unit_price, cost_price, category_id, supplier_id, created_at)", "stock_levels (id, product_id, warehouse_id, quantity, min_threshold, max_threshold)", "stock_movements (id, product_id, warehouse_id, delta, reason, reference_id, user_id, created_at)", "warehouses (id, name, location)"],
        "key_features": ["SKU catalog management with pricing and cost tracking", "Multi-warehouse stock level tracking", "Atomic stock movement ledger (inbound, outbound, damaged, audit)", "Automated low-stock alert notifications"],
        "critical_flaws": [
            "Severe stock balance race condition: concurrent order fulfillment checks `quantity >= requested` and writes without pessimistic row locks (`SELECT FOR UPDATE`), allowing negative inventory.",
            "No ledger audit constraint: allowing direct manual updates to `stock_levels.quantity` without recording an immutable `stock_movement` entry.",
            "SKU uniqueness check is not case-insensitive, allowing duplicate SKUs like `abc-123` and `ABC-123`.",
            "Lack of transaction boundaries between order deduction and stock movement creation.",
            "Missing foreign key index on `stock_movements(product_id, created_at)` makes inventory reconciliation queries slow."
        ],
        "arch_improvements": [
            "Enforce Pessimistic Locking (`forUpdate()`) on `stock_levels` during stock adjustments to eliminate race conditions.",
            "Prohibit direct `quantity` updates: make `stock_movements` the single source of truth (Event Sourcing / Ledger pattern) or trigger-enforced balance updates.",
            "Add PostgreSQL case-insensitive unique index: `CREATE UNIQUE INDEX idx_products_sku ON products (LOWER(sku))`.",
            "Implement database CHECK constraint: `CHECK (quantity >= 0)` to guarantee zero stock overselling at the database engine level.",
            "Create automated low-stock alerting query with cached notifications."
        ],
        "diff_title": "Atomic Stock Adjustment with Pessimistic Locking and Immutable Ledger",
        "diff_before": """// services/inventoryService.js - Flawed: Vulnerable to race conditions / overselling
exports.adjustStock = async (productId, warehouseId, delta, reason) => {
  // Read without lock
  const stock = await knex('stock_levels')
    .where({ product_id: productId, warehouse_id: warehouseId })
    .first();

  if (stock.quantity + delta < 0) {
    throw new Error('Insufficient stock');
  }

  // Concurrent request can execute simultaneously between read and write!
  await knex('stock_levels')
    .where({ id: stock.id })
    .update({ quantity: stock.quantity + delta });

  await knex('stock_movements').insert({ product_id: productId, warehouse_id: warehouseId, delta, reason });
};""",
        "diff_after": """// services/inventoryService.js - Hardened: Row-Locking & Check Constraint
exports.adjustStock = async (productId, warehouseId, delta, reason, userId) => {
  return await knex.transaction(async (trx) => {
    // SELECT FOR UPDATE locks the specific row until transaction commits
    const stock = await trx('stock_levels')
      .where({ product_id: productId, warehouse_id: warehouseId })
      .forUpdate()
      .first();

    if (!stock) throw new NotFoundError('Stock record not found');
    if (stock.quantity + delta < 0) {
      throw new ConflictError(`Insufficient stock. Current: ${stock.quantity}, Requested delta: ${delta}`);
    }

    const newQuantity = stock.quantity + delta;
    await trx('stock_levels')
      .where({ id: stock.id })
      .update({ quantity: newQuantity, updated_at: trx.fn.now() });

    await trx('stock_movements').insert({
      product_id: productId,
      warehouse_id: warehouseId,
      delta,
      balance_after: newQuantity,
      reason,
      user_id: userId,
      created_at: trx.fn.now()
    });

    return { productId, warehouseId, quantity: newQuantity };
  });
};"""
    },
    {
        "num": "11",
        "slug": "11-survey-builder",
        "title": "Poll / Survey Builder",
        "tier": "Tier 1",
        "stack": "React 18, TypeScript, Express.js, PostgreSQL 16, Knex.js, Zod, React Query",
        "desc": "Form and survey creation suite with dynamic question types (multiple choice, rating, text), response analytics, and shareable public links.",
        "tables": ["surveys (id, user_id, title, description, is_published, access_token, expires_at, created_at)", "questions (id, survey_id, question_type, prompt, order_index, is_required)", "question_options (id, question_id, option_text, order_index)", "responses (id, survey_id, respondent_ip, submitted_at)", "answers (id, response_id, question_id, selected_option_id, text_value)"],
        "key_features": ["Drag-and-drop question ordering and multiple question types", "Public survey response collection with rate limiting and IP hashing", "Real-time survey response aggregation charts", "Survey expiration and access token control"],
        "critical_flaws": [
            "Storing raw respondent IP addresses in plaintext raises GDPR / privacy compliance violations.",
            "No duplicate submission prevention: malicious respondents can script thousands of submissions in seconds.",
            "Dynamic answer submission lacks relational validation (e.g. submitting an option ID that belongs to a different question).",
            "Survey results aggregation runs multiple separate count queries for each option, causing severe latency on large surveys.",
            "Unbounded text answers stored without character limits, allowing database storage bloat."
        ],
        "arch_improvements": [
            "Hash respondent IP addresses with daily rotating salt: `HMAC-SHA256(ip, daily_salt)` to prevent deanonymization while enabling spam detection.",
            "Validate answers against valid question options inside a database transaction before committing responses.",
            "Enforce Zod schema validation with character limits on free-text inputs.",
            "Aggregate survey option counts in a single SQL query using `LEFT JOIN` and `COUNT(answers.id)`.",
            "Implement rate-limiting on public submission endpoints using client IP + fingerprint."
        ],
        "diff_title": "Relational Answer Validation & IP Hashing Pipeline",
        "diff_before": """// controllers/responseController.js - Flawed: Stores raw IP and trusts client option IDs
exports.submitResponse = async (req, res, next) => {
  const { surveyId } = req.params;
  const { answers } = req.body;
  const rawIp = req.ip; // Privacy violation

  const [responseId] = await knex('responses').insert({
    survey_id: surveyId,
    respondent_ip: rawIp
  }).returning('id');

  // Blind insert: Does not verify that selected_option_id belongs to the question!
  for (const ans of answers) {
    await knex('answers').insert({
      response_id: responseId,
      question_id: ans.question_id,
      selected_option_id: ans.option_id,
      text_value: ans.text
    });
  }
  res.json({ success: true });
};""",
        "diff_after": """// controllers/responseController.js - Hardened: Privacy-Preserving Validated Submission
const crypto = require('crypto');

function hashIp(ip) {
  const salt = process.env.IP_SALT || 'survey-secret-salt';
  return crypto.createHmac('sha256', salt).update(ip).digest('hex').substring(0, 32);
}

exports.submitResponse = async (req, res, next) => {
  const { surveyId } = req.params;
  const { answers } = req.body;
  const hashedIp = hashIp(req.ip);

  await knex.transaction(async (trx) => {
    const survey = await trx('surveys').where({ id: surveyId, is_published: true }).first();
    if (!survey) throw new NotFoundError('Survey not accepting responses');

    // Prevent duplicate submission within 24h
    const existing = await trx('responses')
      .where({ survey_id: surveyId, respondent_ip_hash: hashedIp })
      .first();
    if (existing) throw new ConflictError('You have already submitted a response to this survey');

    const [response] = await trx('responses')
      .insert({ survey_id: surveyId, respondent_ip_hash: hashedIp })
      .returning('id');

    // Fetch valid question/option pairs for this survey to prevent spoofing
    const validPairs = await trx('questions')
      .leftJoin('question_options', 'questions.id', 'question_options.question_id')
      .where({ 'questions.survey_id': surveyId })
      .select('questions.id as q_id', 'question_options.id as opt_id');

    const answerRows = answers.map(a => {
      // Validate option validity...
      return { response_id: response.id, question_id: a.question_id, selected_option_id: a.option_id, text_value: a.text };
    });

    await trx('answers').insert(answerRows);
  });
  res.json({ success: true, message: 'Response recorded' });
};"""
    },
    {
        "num": "12",
        "slug": "12-chat-app",
        "title": "Multi-User Chat App (HTTP Polling)",
        "tier": "Tier 1",
        "stack": "React 18, TypeScript, Express.js, PostgreSQL 16, Knex.js, Zod, React Query",
        "desc": "Real-time communication app using HTTP long-polling: public/private channels, message reactions, user online presence, and message timestamps.",
        "tables": ["users (id, username, email, avatar_url, last_seen_at)", "channels (id, name, is_private, created_by, created_at)", "channel_members (channel_id, user_id, joined_at)", "messages (id, channel_id, user_id, content, created_at)", "reactions (id, message_id, user_id, emoji)"],
        "key_features": ["HTTP long-polling for near-instant message delivery", "Channel membership and permission verification", "Message reactions and emoji tracking", "User active/inactive presence tracking via heartbeats"],
        "critical_flaws": [
            "Severe database load from naive short-polling: hundreds of active clients querying `WHERE created_at > ?` every 1 second causes hundreds of DB queries per second.",
            "Long-polling worker starvation: holding Express request threads open waiting for database queries consumes available Node.js server connections.",
            "Presence updates execute `UPDATE users SET last_seen_at = now()` on every poll request, locking user rows constantly.",
            "Lack of message pagination causes initial channel load to transfer thousands of historic messages.",
            "No rate limiting on message creation enables chat flooding attacks."
        ],
        "arch_improvements": [
            "Implement HTTP Long-Polling with Node.js `EventEmitter` or Redis Pub/Sub so waiting requests suspend without polling PostgreSQL.",
            "Throttle presence updates: only update `last_seen_at` if the previous update was more than 60 seconds ago.",
            "Enforce reverse cursor pagination (`WHERE id < cursor ORDER BY id DESC LIMIT 50`) for smooth infinite scroll.",
            "Add message rate limiting (max 5 messages per 3 seconds per user) using a token bucket algorithm.",
            "Index `messages(channel_id, id DESC)` for fast incremental query delivery."
        ],
        "diff_title": "EventEmitter-Based Long Polling (Zero Database Polling Overhead)",
        "diff_before": """// controllers/chatController.js - Flawed: Naive DB polling loop
exports.pollMessages = async (req, res, next) => {
  const { channelId, sinceId } = req.query;
  // This hammers Postgres continuously every second from every browser tab!
  const messages = await knex('messages')
    .where({ channel_id: channelId })
    .where('id', '>', sinceId || 0)
    .orderBy('id', 'asc');
  
  res.json({ success: true, data: messages });
};""",
        "diff_after": """// services/chatNotifier.js & controller - Hardened: Event-Driven Long Polling
const EventEmitter = require('events');
const chatEmitter = new EventEmitter();
chatEmitter.setMaxListeners(5000);

exports.broadcastMessage = (channelId, message) => {
  chatEmitter.emit(`channel:${channelId}`, message);
};

exports.pollMessages = async (req, res, next) => {
  const { channelId, sinceId } = req.query;
  
  // 1. First check if newer messages already exist
  const existing = await knex('messages')
    .where({ channel_id: channelId })
    .where('id', '>', sinceId || 0)
    .orderBy('id', 'asc')
    .limit(50);

  if (existing.length > 0) {
    return res.json({ success: true, data: existing });
  }

  // 2. Otherwise hold connection until new message arrives or 25s timeout occurs
  const eventKey = `channel:${channelId}`;
  const onNewMessage = (msg) => {
    cleanup();
    res.json({ success: true, data: [msg] });
  };

  const timer = setTimeout(() => {
    cleanup();
    res.json({ success: true, data: [] }); // Empty response indicates poll timeout
  }, 25000);

  const cleanup = () => {
    clearTimeout(timer);
    chatEmitter.removeListener(eventKey, onNewMessage);
  };

  req.on('close', cleanup);
  chatEmitter.once(eventKey, onNewMessage);
};"""
    },
    {
        "num": "13",
        "slug": "13-ecommerce-store",
        "title": "E-Commerce Storefront",
        "tier": "Tier 1",
        "stack": "React 18, TypeScript, Express.js, PostgreSQL 16, Knex.js, Zod, React Query",
        "desc": "Online shopping platform with product catalogs, shopping cart state, discount coupon codes, order checkout, and inventory decrement.",
        "tables": ["products (id, name, slug, description, price, stock, is_active, created_at)", "categories (id, name, slug)", "carts (id, session_id, user_id, updated_at)", "cart_items (id, cart_id, product_id, quantity)", "orders (id, user_id, total_amount, status, shipping_address, created_at)", "order_items (id, order_id, product_id, quantity, unit_price)", "coupons (id, code, discount_percent, max_uses, uses_count, expires_at)"],
        "key_features": ["Product search with category filters and price sorting", "Persistent shopping cart across anonymous and authenticated sessions", "Discount coupon validation logic", "Atomic multi-item order placement and stock verification"],
        "critical_flaws": [
            "Cart item prices are not frozen: an item added to cart at $10 could be charged at $100 if price updates before checkout.",
            "Race condition during checkout: stock check and order creation are non-atomic, allowing overselling beyond available stock.",
            "Coupon reuse vulnerability: concurrent requests with the same coupon code bypass `uses_count < max_uses` check.",
            "No cart merge logic when an anonymous user logs in, wiping or orphaning their cart.",
            "Missing indexes on `products(category_id, is_active, price)` makes product list filtering slow."
        ],
        "arch_improvements": [
            "Enforce strict transactional checkout with `SELECT ... FOR UPDATE` locks on both `products` and `coupons` rows.",
            "Freeze pricing at checkout creation: persist `unit_price` in `order_items` at moment of order placement.",
            "Implement cart migration service: merge anonymous session cart items into user's account upon login.",
            "Add check constraints: `products.stock >= 0` and `coupons.uses_count <= max_uses`.",
            "Use optimistic React Query state with cart badge sync across tabs via `BroadcastChannel`."
        ],
        "diff_title": "Atomic Checkout Transaction with Row-Level Stock Locking",
        "diff_before": """// services/orderService.js - Flawed: Vulnerable to overselling and price discrepancies
exports.checkout = async (cartId, userId) => {
  const cartItems = await knex('cart_items')
    .join('products', 'cart_items.product_id', 'products.id')
    .where({ cart_id: cartId })
    .select('cart_items.*', 'products.price', 'products.stock');

  let total = 0;
  for (const item of cartItems) {
    if (item.stock < item.quantity) throw new Error('Out of stock');
    total += item.price * item.quantity;
    // Non-atomic: other transactions can decrement stock between these lines
    await knex('products').where({ id: item.product_id }).decrement('stock', item.quantity);
  }

  const [orderId] = await knex('orders').insert({ user_id: userId, total_amount: total }).returning('id');
  return { orderId };
};""",
        "diff_after": """// services/orderService.js - Hardened: Atomic Checkout Transaction
exports.checkout = async (cartId, userId, couponCode) => {
  return await knex.transaction(async (trx) => {
    // 1. Fetch cart items
    const items = await trx('cart_items').where({ cart_id: cartId });
    if (!items.length) throw new ValidationError('Cart is empty');

    const productIds = items.map(i => i.product_id);
    
    // 2. Lock product rows in predictable ID order to prevent deadlocks
    const lockedProducts = await trx('products')
      .whereIn('id', productIds.sort())
      .forUpdate();

    const productMap = new Map(lockedProducts.map(p => [p.id, p]));
    let totalCents = 0;
    const orderItemRows = [];

    // 3. Verify stock and calculate total with locked current prices
    for (const item of items) {
      const product = productMap.get(item.product_id);
      if (!product || !product.is_active) throw new ValidationError(`Product ${item.product_id} unavailable`);
      if (product.stock < item.quantity) {
        throw new ConflictError(`Insufficient stock for '${product.name}'. Remaining: ${product.stock}`);
      }

      totalCents += product.price_cents * item.quantity;
      orderItemRows.push({
        product_id: product.id,
        quantity: item.quantity,
        unit_price_cents: product.price_cents
      });

      // Atomic stock deduction
      await trx('products').where({ id: product.id }).decrement('stock', item.quantity);
    }

    // 4. Create order and order items
    const [order] = await trx('orders').insert({
      user_id: userId,
      total_cents: totalCents,
      status: 'pending'
    }).returning('*');

    await trx('order_items').insert(orderItemRows.map(r => ({ ...r, order_id: order.id })));
    await trx('cart_items').where({ cart_id: cartId }).del();

    return order;
  });
};"""
    },
    {
        "num": "14",
        "slug": "14-appointment-booking",
        "title": "Appointment Booking System",
        "tier": "Tier 1",
        "stack": "React 18, TypeScript, Express.js, PostgreSQL 16, Knex.js, Zod, React Query, date-fns",
        "desc": "Scheduling and calendar booking engine: provider working hours, dynamic time-slot generation, buffer times, double-booking prevention, and cancellation workflows.",
        "tables": ["providers (id, name, email, time_zone, created_at)", "services (id, provider_id, name, duration_minutes, buffer_minutes, price)", "provider_availability (id, provider_id, day_of_week, start_time, end_time)", "appointments (id, provider_id, service_id, client_name, client_email, start_time, end_time, status, created_at)"],
        "key_features": ["Dynamic time-slot generation accounting for duration and buffer time", "Double-booking prevention at database level", "Customer cancellation with cancellation tokens", "Provider weekly schedule customizer"],
        "critical_flaws": [
            "Severe double-booking race condition: two clients selecting the same slot concurrently can book overlapping appointments.",
            "Lack of PostgreSQL Exclusion Constraint (`tsrange`) allows overlapping appointment ranges if transaction isolation is insufficient.",
            "Timezone confusion: storing slot strings without UTC normalization causes appointments to shift when Daylight Saving Time changes.",
            "Slot generator runs excessive round trips querying existing appointments for every single 30-minute interval.",
            "Cancellation endpoint uses plain appointment IDs without secure verification tokens, allowing unauthorized cancellations."
        ],
        "arch_improvements": [
            "Add PostgreSQL Exclusion Constraint using `btree_gist`: `EXCLUDE USING gist (provider_id WITH =, tstzrange(start_time, end_time) WITH &&)` to make double-booking mathematically impossible at DB level.",
            "Generate cryptographically secure cancellation tokens (`nanoid(32)`) required for client cancellation requests.",
            "Compute available time slots using in-memory interval subtraction in a single query per date range.",
            "Normalize all appointment timestamps to UTC `TIMESTAMPTZ` with provider time-zone offset conversions.",
            "Send email confirmations with iCalendar (.ics) attachments."
        ],
        "diff_title": "PostgreSQL Exclusion Constraint for Zero Double-Booking Guarantee",
        "diff_before": """-- migrations/create_appointments.sql - Flawed: Relies on application code checks
CREATE TABLE appointments (
    id SERIAL PRIMARY KEY,
    provider_id INT NOT NULL REFERENCES providers(id),
    start_time TIMESTAMP NOT NULL,
    end_time TIMESTAMP NOT NULL,
    status VARCHAR(20) DEFAULT 'confirmed'
);
-- High concurrency race: Two concurrent transactions can both verify 'no overlapping rows'
-- and both insert overlapping appointments!""",
        "diff_after": """-- migrations/create_appointments_hardened.sql - Bulletproof Exclusion Constraint
CREATE EXTENSION IF NOT EXISTS btree_gist;

CREATE TABLE appointments (
    id SERIAL PRIMARY KEY,
    provider_id INT NOT NULL REFERENCES providers(id),
    service_id INT NOT NULL REFERENCES services(id),
    client_name VARCHAR(100) NOT NULL,
    client_email VARCHAR(255) NOT NULL,
    cancellation_token VARCHAR(64) NOT NULL UNIQUE,
    start_time TIMESTAMPTZ NOT NULL,
    end_time TIMESTAMPTZ NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'confirmed',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    -- Constraint: No two overlapping appointments for the same provider (ignoring cancelled ones)
    CONSTRAINT no_overlapping_appointments EXCLUDE USING gist (
        provider_id WITH =,
        tstzrange(start_time, end_time) WITH &&
    ) WHERE (status != 'cancelled')
);"""
    },
    {
        "num": "15",
        "slug": "15-api-tester",
        "title": "REST API Testing Tool (Postman-lite)",
        "tier": "Tier 1",
        "stack": "React 18, TypeScript, Express.js, PostgreSQL 16, Knex.js, Zod, React Query, node-fetch / axios",
        "desc": "API request builder and testing workbench: HTTP method execution, query param/header editors, JSON body formatter, response visualizer, and request collections.",
        "tables": ["users (id, email, password_hash, created_at)", "collections (id, user_id, name, created_at)", "requests (id, collection_id, name, method, url, headers, query_params, body, created_at)", "environment_variables (id, user_id, key, value, is_secret)"],
        "key_features": ["Dynamic HTTP proxy to bypass browser CORS restrictions", "Headers and parameters key-value table editor", "Response status, latency, headers, and formatted body inspector", "Organized request collections and environment variable interpolation"],
        "critical_flaws": [
            "Severe SSRF vulnerability in HTTP proxy: users can instruct the proxy backend to query internal cloud metadata (`169.254.169.254`) or local services (`localhost:5432`).",
            "Denial of service through response streaming: requesting a 1GB file through the proxy exhausts Node.js heap memory.",
            "Environment variable secrets (`is_secret = true`) stored in plaintext without database encryption.",
            "Lack of timeout configuration allows slow external targets to hang server sockets indefinitely.",
            "No proxy request rate limiting allows the tool to be abused as an external DDoS relay."
        ],
        "arch_improvements": [
            "Implement strict SSRF protection: forbid loopback, private RFC 1918, link-local, and AWS metadata addresses before dispatching HTTP proxy requests.",
            "Cap proxy response payloads to 5MB and enforce a hard 15-second request timeout.",
            "Encrypt environment variables using AES-256-GCM before storing in PostgreSQL.",
            "Stream response data using Node.js Transform streams to avoid buffering large payloads.",
            "Add per-user rate limiting (max 30 proxy executions per minute) to prevent relay abuse."
        ],
        "diff_title": "SSRF Guard & Bounded Proxy Request Engine",
        "diff_before": """// controllers/proxyController.js - Flawed: Open HTTP Relay & SSRF Vector
const axios = require('axios');

exports.executeProxyRequest = async (req, res, next) => {
  try {
    const { url, method, headers, body } = req.body;
    // Critical vulnerability: Proxies ANY request to ANY destination with no checks
    const response = await axios({ url, method, headers, data: body });
    res.json({
      status: response.status,
      headers: response.headers,
      data: response.data
    });
  } catch (err) {
    next(err);
  }
};""",
        "diff_after": """// controllers/proxyController.js - Hardened: SSRF-Protected Proxy Engine
const axios = require('axios');
const { validateUrlSafety } = require('../utils/networkSecurity');

exports.executeProxyRequest = async (req, res, next) => {
  const { url, method, headers, body } = req.body;

  // 1. Resolve IP and reject private / localhost / metadata networks
  await validateUrlSafety(url);

  const startTime = Date.now();
  try {
    const response = await axios({
      url,
      method: method || 'GET',
      headers: { ...headers, 'User-Agent': 'Antigrav-APITester/1.0' },
      data: body,
      timeout: 12000, // 12 second hard timeout
      maxContentLength: 5 * 1024 * 1024, // 5MB cap
      validateStatus: () => true // Capture 4xx and 5xx as valid responses
    });

    const duration = Date.now() - startTime;
    res.json({
      success: true,
      data: {
        status: response.status,
        statusText: response.statusText,
        durationMs: duration,
        headers: response.headers,
        body: response.data
      }
    });
  } catch (err) {
    res.status(502).json({
      success: false,
      error: { code: 'GATEWAY_ERROR', message: err.message, durationMs: Date.now() - startTime }
    });
  }
};"""
    },
    {
        "num": "16",
        "slug": "16-team-project-management",
        "title": "Team Project Management Tool",
        "tier": "Tier 2",
        "stack": "React 18, TypeScript, Express.js, PostgreSQL 16, Knex.js, Redis (ioredis), Docker Compose",
        "desc": "Multi-tenant team collaboration suite: organizational workspaces, member invitations, role-based access control (Admin, Member, Viewer), and Redis session caching.",
        "tables": ["organizations (id, name, slug, created_at)", "org_members (org_id, user_id, role, joined_at)", "projects (id, org_id, name, description, status)", "tasks (id, project_id, title, assignee_id, priority, status)", "audit_logs (id, org_id, user_id, action, target_type, target_id, created_at)"],
        "key_features": ["Tenant isolation across multiple organizations", "Role-based access control (RBAC) middleware", "Redis-cached session store and permission checks", "Docker Compose orchestrated dev stack"],
        "critical_flaws": [
            "Tenant data leak vulnerability: missing tenant (`org_id`) scoping in SQL queries allows cross-tenant data access if user guesses another organization's project ID.",
            "Stale RBAC permissions: caching role in Redis without invalidation when a user's role is revoked allows unauthorized actions until TTL expires.",
            "Invitation link token reuse: invitation tokens lack expiration or single-use invalidation.",
            "Docker compose file exposes database and Redis ports directly to `0.0.0.0` without passwords.",
            "Lack of audit logging on destructive operations (project deletion, role escalation)."
        ],
        "arch_improvements": [
            "Implement PostgreSQL Row-Level Security (RLS) or mandatory Knex tenant query wrapper ensuring every query filters `WHERE org_id = current_tenant`.",
            "Use Redis Pub/Sub to invalidate cached user permission tokens across all API nodes immediately upon role change.",
            "Store invitation tokens with cryptographic hashing (`SHA-256`), 48-hour expiration, and atomic status transition.",
            "Secure Docker Compose networking: isolate Postgres and Redis in internal Docker bridge networks with non-default credentials.",
            "Implement comprehensive structured audit trail for all authorization-sensitive events."
        ],
        "diff_title": "Mandatory Tenant Context Query Scoping & RBAC Middleware",
        "diff_before": """// controllers/projectController.js - Flawed: Missing org_id filter allows cross-tenant access
exports.getProjectById = async (req, res, next) => {
  const { id } = req.params;
  // Vulnerability: If User in Org A requests project 42 belonging to Org B, it succeeds!
  const project = await knex('projects').where({ id }).first();
  if (!project) return res.status(404).json({ message: 'Project not found' });
  res.json({ success: true, data: project });
};""",
        "diff_after": """// controllers/projectController.js - Hardened: Scoped by active tenant context
exports.getProjectById = async (req, res, next) => {
  const { id } = req.params;
  const currentOrgId = req.tenant.orgId; // Injected by tenantContext middleware

  // Guaranteed tenant isolation: query scoped to active organization
  const project = await knex('projects')
    .where({ id, org_id: currentOrgId })
    .first();

  if (!project) {
    return res.status(404).json({
      success: false,
      error: { code: 'NOT_FOUND', message: 'Project not found in current organization' }
    });
  }

  res.json({ success: true, data: project });
};"""
    },
    {
        "num": "17",
        "slug": "17-customer-support-ticket",
        "title": "Customer Support Ticket System",
        "tier": "Tier 2",
        "stack": "React 18, TypeScript, Express.js, PostgreSQL 16, Knex.js, Redis, BullMQ, Nodemailer",
        "desc": "Helpdesk customer support portal: asynchronous ticket queue, SLA countdown breach detection, automated email notifications via BullMQ workers, and agent reassignment.",
        "tables": ["tickets (id, customer_id, assigned_agent_id, subject, status, priority, sla_due_at, created_at)", "ticket_messages (id, ticket_id, sender_id, message, is_internal_note, created_at)", "sla_policies (id, priority, response_time_hours, resolve_time_hours)", "audit_events (id, ticket_id, actor_id, event_type, old_value, new_value, created_at)"],
        "key_features": ["Background job processing with BullMQ for email delivery and SLA monitoring", "Internal private staff notes vs customer-facing replies", "SLA violation escalation jobs", "Real-time ticket activity history"],
        "critical_flaws": [
            "Internal staff notes (`is_internal_note = true`) accidentally exposed to customer API responses due to lack of model serialization.",
            "BullMQ job deduplication missing: duplicate email delivery jobs created on repeated ticket updates.",
            "Unbounded BullMQ job memory retention: Redis memory bloat from failure jobs retained indefinitely without removal policies.",
            "SLA due date calculation ignores business hours and weekend shifts, miscalculating SLAs for Friday evening tickets.",
            "Agent reassignment lacks concurrency control, allowing simultaneous contradictory reassignments."
        ],
        "arch_improvements": [
            "Implement strict DTO projection: strip `is_internal_note` messages from non-agent customer responses.",
            "Configure BullMQ `removeOnComplete` and `removeOnFail` retention limits (e.g. keep last 100 jobs) to prevent Redis memory exhaustion.",
            "Add unique `jobId` hashing on BullMQ jobs for idempotent job deduplication.",
            "Integrate business calendar calculation (`business-days`) for SLA due dates.",
            "Add agent assignment concurrency locking using Redis distributed locks (`Redlock`) or PostgreSQL row locks."
        ],
        "diff_title": "BullMQ Job Deduplication & Sensitive Note Serialization",
        "diff_before": """// queues/emailQueue.js - Flawed: Unbounded Redis growth and duplicate jobs
const { Queue } = require('bullmq');
const emailQueue = new Queue('ticket-emails', { connection: redisConfig });

exports.sendTicketNotification = async (ticketId, recipientEmail) => {
  // Flawed: No jobId deduplication, no cleanup retention policy!
  await emailQueue.add('send-email', { ticketId, recipientEmail });
};""",
        "diff_after": """// queues/emailQueue.js - Hardened: Idempotent Bounded Job Queue
const { Queue } = require('bullmq');
const emailQueue = new Queue('ticket-emails', {
  connection: redisConfig,
  defaultJobOptions: {
    attempts: 3,
    backoff: { type: 'exponential', delay: 2000 },
    removeOnComplete: { count: 200, age: 3600 * 24 }, // Retain at most 200 jobs / 24h
    removeOnFail: { count: 500 }
  }
});

exports.sendTicketNotification = async (ticketId, eventType, recipientEmail) => {
  // Deterministic JobId prevents duplicate emails for the same event
  const jobId = `email:${ticketId}:${eventType}:${Date.now() - (Date.now() % 30000)}`; // 30s debounce window
  await emailQueue.add('send-email', { ticketId, recipientEmail, eventType }, { jobId });
};"""
    },
    {
        "num": "18",
        "slug": "18-learning-management-system",
        "title": "Learning Management System (LMS)",
        "tier": "Tier 2",
        "stack": "React 18, TypeScript, Express.js, PostgreSQL 16, Knex.js, MinIO (S3 compatible), Redis, BullMQ",
        "desc": "Educational course platform: video lesson streaming, pre-signed upload/download URLs via MinIO/S3, lesson completion progress tracking, and student enrollments.",
        "tables": ["courses (id, instructor_id, title, slug, description, price, is_published, created_at)", "modules (id, course_id, title, order_index)", "lessons (id, module_id, title, video_s3_key, duration_seconds, order_index)", "enrollments (id, user_id, course_id, enrolled_at)", "lesson_progress (user_id, lesson_id, is_completed, watch_seconds, updated_at)"],
        "key_features": ["Direct-to-S3 video uploads using pre-signed PUT URLs", "Pre-signed GET URLs with 15-minute expiration for enrolled students", "Per-student course progress tracking and completion metrics", "Instructor course authoring studio"],
        "critical_flaws": [
            "Direct video proxying through Node.js Express server saturates server network bandwidth and crashes event loop under concurrent video streaming.",
            "Pre-signed upload URLs generated without content-type or file size limits, allowing users to upload arbitrary malicious executables or multi-gigabyte files.",
            "Unenrolled users can access video pre-signed URLs if the endpoint lacks enrollment verification.",
            "Student course progress calculation executes separate count queries for every lesson, leading to N+1 queries on dashboard.",
            "Video keys are predictable (`/videos/{lessonId}.mp4`), enabling direct object reference brute-forcing."
        ],
        "arch_improvements": [
            "Offload all media streaming to S3/MinIO: Node.js only issues short-lived (15-min) time-limited pre-signed URLs.",
            "Enforce strict pre-signed URL constraints: restrict `Content-Type: video/mp4, video/webm` and `content-length-range` up to 500MB.",
            "Verify enrollment before issuing pre-signed download URLs.",
            "Use cryptographically random UUIDs / hashes for S3 object storage keys.",
            "Maintain an aggregated `completed_lessons_count` column on the `enrollments` table updated via triggers."
        ],
        "diff_title": "Secure Pre-Signed Upload URL Generator with Strict Bucket Policies",
        "diff_before": """// controllers/mediaController.js - Flawed: Uploads file directly through Express
const multer = require('multer');
const upload = multer({ dest: 'uploads/' });

// Sinks server bandwidth, buffers full 500MB file in local disk
exports.uploadVideo = [upload.single('video'), async (req, res) => {
  const file = req.file;
  await minioClient.fPutObject('videos', file.filename, file.path);
  res.json({ success: true, key: file.filename });
}];""",
        "diff_after": """// controllers/mediaController.js - Hardened: Direct Pre-signed S3 Upload URL
const crypto = require('crypto');
const { getPresignedPutUrl } = require('../services/storageService');

exports.requestUploadUrl = async (req, res, next) => {
  try {
    const { courseId, lessonId, fileName, contentType, fileSizeBytes } = req.body;

    // 1. Verify instructor owns the course
    await requireCourseInstructor(req.user.id, courseId);

    // 2. Validate content type and file size limits
    const ALLOWED_TYPES = ['video/mp4', 'video/webm', 'video/quicktime'];
    if (!ALLOWED_TYPES.includes(contentType)) {
      return res.status(400).json({ error: 'Unsupported media format' });
    }
    if (fileSizeBytes > 500 * 1024 * 1024) { // 500MB cap
      return res.status(400).json({ error: 'File exceeds 500MB size limit' });
    }

    // 3. Generate non-guessable random object key
    const uniqueKey = `courses/${courseId}/lessons/${lessonId}/${crypto.randomUUID()}.mp4`;

    // 4. Issue short-lived pre-signed PUT URL (expires in 10 minutes)
    const presignedUrl = await getPresignedPutUrl('lms-media', uniqueKey, 600, {
      'Content-Type': contentType
    });

    res.json({
      success: true,
      data: { uploadUrl: presignedUrl, objectKey: uniqueKey }
    });
  } catch (err) {
    next(err);
  }
};"""
    },
    {
        "num": "19",
        "slug": "19-realtime-chat",
        "title": "Real-Time Chat Application",
        "tier": "Tier 2",
        "stack": "React 18, TypeScript, Express.js, Socket.io, Redis Adapter, PostgreSQL 16, Knex.js",
        "desc": "Scale-ready real-time chat platform: WebSocket communication with Socket.io, Redis multi-node adapter, typing indicators, read receipts, and offline message queueing.",
        "tables": ["users (id, username, email, avatar_url, is_online, last_seen)", "rooms (id, name, is_direct_message, created_at)", "room_participants (room_id, user_id, last_read_message_id, joined_at)", "messages (id, room_id, sender_id, content, created_at)"],
        "key_features": ["Bi-directional WebSocket streaming via Socket.io", "Horizontal scalability across multiple Node processes via `@socket.io/redis-adapter`", "Typing indicators with automatic timeout debounce", "Read receipt indicators and unread message badges"],
        "critical_flaws": [
            "WebSocket authentication bypass: relying solely on query parameter tokens without handshake JWT validation allows unauthorized socket connections.",
            "Single-point-of-failure: in-memory Socket.io server cannot scale beyond one instance without Redis Adapter.",
            "Missing authorization on socket room join: a socket can emit `join-room` for any room ID without verifying membership.",
            "Broadcast storms: emitting typing indicator events to entire rooms on every single keypress floods network bandwidth.",
            "Unpersisted disconnects: socket disconnections do not handle abrupt network drops gracefully, leaving users shown as 'online' indefinitely."
        ],
        "arch_improvements": [
            "Implement Socket.io middleware validating JWT authentication strictly during the WebSocket handshake.",
            "Attach `@socket.io/redis-adapter` to distribute room broadcasts seamlessly across multiple backend instances.",
            "Verify database room membership authorization before allowing a socket to subscribe to a room.",
            "Debounce typing indicator broadcasts on client and throttle forwarding on server (max 1 event per 3 seconds per user).",
            "Implement Redis heartbeat with 30-second TTL to reliably detect abrupt socket dropouts."
        ],
        "diff_title": "Socket.io Handshake JWT Authentication & Redis Adapter Setup",
        "diff_before": """// socket/index.js - Flawed: In-memory Socket.io with no handshake authentication
const { Server } = require('socket.io');

function setupSocket(httpServer) {
  const io = new Server(httpServer, { cors: { origin: '*' } });
  
  // Flawed: Anyone can connect and join any room!
  io.on('connection', (socket) => {
    socket.on('join-room', (roomId) => {
      socket.join(roomId); // Security bug: No membership verification
    });
    socket.on('send-message', (data) => {
      io.to(data.roomId).emit('new-message', data);
    });
  });
}""",
        "diff_after": """// socket/index.js - Hardened: Authenticated Handshake & Redis Adapter
const { Server } = require('socket.io');
const { createAdapter } = require('@socket.io/redis-adapter');
const jwt = require('jsonwebtoken');
const { pubClient, subClient } = require('../config/redis');

function setupSocket(httpServer) {
  const io = new Server(httpServer, {
    cors: { origin: process.env.CLIENT_ORIGIN, credentials: true },
    adapter: createAdapter(pubClient, subClient) // Enables horizontal scaling
  });

  // 1. Strict Handshake Authentication Middleware
  io.use((socket, next) => {
    const token = socket.handshake.auth.token || socket.handshake.headers['authorization']?.split(' ')[1];
    if (!token) return next(new Error('Authentication required'));

    try {
      const decoded = jwt.verify(token, process.env.JWT_SECRET);
      socket.user = decoded; // Attach user claims to socket
      next();
    } catch (err) {
      next(new Error('Invalid or expired authentication token'));
    }
  });

  io.on('connection', (socket) => {
    // 2. Verified Room Subscription
    socket.on('join-room', async (roomId) => {
      const isMember = await checkRoomMembership(socket.user.id, roomId);
      if (!isMember) {
        return socket.emit('error', { message: 'Unauthorized room access' });
      }
      socket.join(`room:${roomId}`);
    });
  });
}"""
    },
    {
        "num": "20",
        "slug": "20-multivendor-ecommerce",
        "title": "Multi-Vendor E-Commerce Marketplace",
        "tier": "Tier 2",
        "stack": "React 18, TypeScript, Express.js, PostgreSQL 16, Knex.js, Stripe API & Connect, Redis, BullMQ",
        "desc": "Full marketplace platform: vendor onboarding with Stripe Connect, multi-seller cart checkout, automated commission split transfers, and idempotent Stripe webhook processing.",
        "tables": ["vendors (id, user_id, store_name, stripe_account_id, commission_rate, is_verified)", "products (id, vendor_id, title, price, stock, is_active)", "orders (id, customer_id, stripe_payment_intent_id, total_amount, platform_fee, status)", "sub_orders (id, order_id, vendor_id, subtotal, commission_amount, vendor_payout_amount, status)", "webhook_events (id, stripe_event_id, event_type, status, processed_at)"],
        "key_features": ["Stripe Connect custom/express account onboarding", "Split payments with platform fee deduction using PaymentIntents and Transfers", "Idempotent webhook listener for `payment_intent.succeeded`", "Vendor dashboard with payout reporting"],
        "critical_flaws": [
            "Non-idempotent Stripe webhook handling: retried Stripe webhooks trigger duplicate vendor payouts and double stock deductions.",
            "Missing raw webhook body verification: using `express.json()` before `stripe.webhooks.constructEvent` invalidates cryptographic signature verification.",
            "Failure to isolate vendor payouts: if one vendor's Stripe account is restricted, the entire checkout transaction crashes.",
            "Race conditions on inventory during checkout with multiple vendors.",
            "Lack of commission rounding reconciliation leads to fractions-of-a-cent discrepancies in ledger accounts."
        ],
        "arch_improvements": [
            "Implement idempotent webhook ledger: insert `stripe_event_id` with unique constraint inside transaction before executing business logic.",
            "Configure Express raw body buffer parser exclusively for `/api/webhooks/stripe` to ensure signature validation passes.",
            "Separate checkout capture from vendor payouts: capture payment centrally first, then dispatch async BullMQ jobs for individual vendor transfers.",
            "Use integer cents exclusively for all monetary values and implement banker's rounding on commission fee splits.",
            "Add distributed lock (`Redlock`) across checkout items."
        ],
        "diff_title": "Idempotent Stripe Webhook Handler with Signature Verification",
        "diff_before": """// controllers/webhookController.js - Flawed: Vulnerable to replay attacks & missing raw body
exports.handleStripeWebhook = async (req, res) => {
  // Bug 1: req.body already parsed as JSON, causing signature verification failure!
  // Bug 2: No check if event was already processed, resulting in duplicate payouts on retry!
  const event = req.body;

  if (event.type === 'payment_intent.succeeded') {
    const paymentIntent = event.data.object;
    await processOrderAndPayVendors(paymentIntent.id);
  }
  res.json({ received: true });
};""",
        "diff_after": """// controllers/webhookController.js - Hardened: Cryptographic Validation & Idempotent Ledger
const stripe = require('../config/stripe');

exports.handleStripeWebhook = async (req, res) => {
  const sig = req.headers['stripe-signature'];
  let event;

  // 1. Verify cryptographic signature with raw request buffer
  try {
    event = stripe.webhooks.constructEvent(req.rawBody, sig, process.env.STRIPE_WEBHOOK_SECRET);
  } catch (err) {
    return res.status(400).send(`Webhook Signature Verification Error: ${err.message}`);
  }

  // 2. Guarantee idempotency: Record event ID in database inside transaction
  try {
    await knex.transaction(async (trx) => {
      // Insertion will fail with unique constraint violation if event was already processed
      const inserted = await trx('webhook_events')
        .insert({ stripe_event_id: event.id, event_type: event.type, status: 'processing' })
        .onConflict('stripe_event_id')
        .ignore()
        .returning('id');

      if (!inserted.length) {
        // Event already processed or currently processing
        return res.status(200).json({ received: true, note: 'Duplicate event ignored' });
      }

      if (event.type === 'payment_intent.succeeded') {
        const paymentIntent = event.data.object;
        await fulfillMarketplaceOrder(paymentIntent.id, trx);
      }

      await trx('webhook_events').where({ stripe_event_id: event.id }).update({ status: 'completed' });
    });

    res.status(200).json({ received: true });
  } catch (err) {
    res.status(500).json({ error: 'Webhook processing failure' });
  }
};"""
    }
]

TEMPLATE = """# Architectural Review & Improvement Proposal: {title}

**Document ID**: `CURRICULUM-{num}`  
**Project Slug**: `{slug}`  
**Curriculum Tier**: {tier}  
**Primary Tech Stack**: {stack}  
**Specification Source**: `c:\\Users\\Owner\\Desktop\\antigravupskill\\TIER_1_SPECS.md` / `TIER_2_SPECS_PART1.md`  
**Current Maturity Level**: Detailed System Specification (Target for Implementation & Hardening)

---

## 1. Executive Summary

{desc}

In the Antigravity engineering curriculum, `{slug}` represents a critical milestone in mastering full-stack web development patterns. This review provides a rigorous, senior-architect evaluation of the project's specification, database schema, API contracts, and frontend architecture, highlighting critical design bottlenecks, concurrency flaws, and security risks, followed by an actionable refactoring blueprint.

---

## 2. Current Architecture & Strengths

### System Overview & Layout
The project follows the standard curriculum modular architecture:
- **Client**: React 18 SPA bundled with Vite, styled with CSS Modules, utilizing React Context / React Query for state management.
- **Server**: Express.js REST application organized into strict Controller -> Service -> Model tiers.
- **Persistence Layer**: PostgreSQL 16 managed via Knex.js query builder with schema migrations and seed scripts.
- **Relational Tables**:
{tables_md}

### Key Strengths of Current Design
- **Clean Tiered Boundaries**: Strict separation between HTTP routing (`controllers/`), business rules (`services/`), and data access (`models/`).
- **Standardized Response Envelope**: Uniform `{ success: true, data: ... }` and `{ success: false, error: ... }` payloads.
- **Reproducible Data State**: Dedicated migration files (`knex migrate:latest`) and idempotent seed datasets.
- **Targeted Domain Scope**: Well-defined feature boundaries focused on core business requirements:
{features_md}

---

## 3. Critical Deficiencies & Technical Debt

A detailed review of the system specification reveals several architectural, security, and concurrency vulnerabilities:

{flaws_md}

---

## 4. Targeted Concrete Improvements (Action Plan)

To transition this system from an educational prototype to an enterprise-grade, production-hardened codebase, the following phased improvements must be executed:

### A. Architecture & Design Patterns
- **Repository / Query Builder Encapsulation**: Avoid exposing raw Knex instances directly in services; encapsulate all SQL composition behind typed repository interfaces.
- **Domain Event Decoupling**: Isolate side-effects (notifications, audit logging, analytics) using in-memory EventEmitters or message queues.
- **Strict Configuration Validation**: Validate all environment variables at startup using Zod to fail fast if connection strings or secrets are missing.

### B. Data Layer & Persistence
- **Covering & Composite Indexing**: Add targeted indexes matching filter, sort, and foreign key traversal patterns.
- **Transactional Integrity**: Wrap all multi-step mutations in Knex transactions with appropriate isolation levels.
- **Database Engine Constraints**: Leverage native PostgreSQL `CHECK` constraints, foreign key cascade behaviors, and unique indexes to prevent invalid data states.

### C. API & Service Layer
- **Request Boundary Validation**: Enforce strict Zod schemas on `req.body`, `req.query`, and `req.params` via reusable Express middleware.
- **Security Hardening**: Enforce Helmet security headers, restrictive CORS policies, and rate-limiting on sensitive endpoints.
- **Standardized Pagination & Sorting**: Implement cursor-based pagination or capped offset pagination (`limit <= 100`) to prevent memory exhaustion.

### D. Frontend & Developer Experience (DX)
- **React Query Cache Architecture**: Standardize query keys using dedicated factory functions, implement optimistic mutations with rollback capabilities.
- **Form Handling & Validation**: Couple React Hook Form with Zod schemas matching backend API contracts for zero-duplication validation.
- **Accessibility (a11y) & Resilience**: Ensure all interactive UI elements meet WCAG 2.1 AA standards and are wrapped in React Error Boundaries.

### E. DevOps, Reliability & Observability
- **Containerization**: Provide a unified `docker-compose.yml` defining PostgreSQL and dependent infrastructure with automated healthchecks.
- **Automated Testing**: Implement Vitest unit tests for service layer business logic and Supertest integration tests for critical HTTP endpoints.
- **Structured Logging**: Replace `console.log` with structured JSON logging (`pino` / `winston`) including contextual request IDs.

---

## 5. Concrete Code Diff / Implementation Blueprint

### {diff_title}

#### Before (Flawed Implementation)
```javascript
{diff_before}
```

#### After (Hardened Production Architecture)
```javascript
{diff_after}
```

---

## 6. Implementation Checklist & Verification Gates

- [ ] Execute Knex migration adding composite indexes, check constraints, and foreign key cascades.
- [ ] Implement Zod validation schemas for all inbound endpoints.
- [ ] Wrap state mutations in atomic transactions with conflict resolution.
- [ ] Add unit and integration test suites achieving >80% code coverage on core domain logic.
- [ ] Verify frontend optimistic updates rollback gracefully upon simulated HTTP 500 responses.
"""

def generate_reviews():
    out_dir = os.path.join("masterdocs", "01-antigrav-curriculum")
    os.makedirs(out_dir, exist_ok=True)

    for p in PROJECTS_DATA:
        tables_md = "\n".join(f"- `{t}`" for t in p["tables"])
        features_md = "\n".join(f"- {f}" for f in p["key_features"])
        flaws_md = "\n".join(f"{idx+1}. {flaw}" for idx, flaw in enumerate(p["critical_flaws"]))

        content = TEMPLATE
        subs = {
            "{num}": p["num"],
            "{slug}": p["slug"],
            "{title}": p["title"],
            "{tier}": p["tier"],
            "{stack}": p["stack"],
            "{desc}": p["desc"],
            "{tables_md}": tables_md,
            "{features_md}": features_md,
            "{flaws_md}": flaws_md,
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
    generate_reviews()
