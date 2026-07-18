# TIER 1: Detailed Project Specs (Projects 1–15)

> **Purpose**: Each project folder is a self-contained full-stack app for learning. They do not need to run in production — the goal is to produce real, readable, well-structured codebases that teach junior-to-mid-level web development patterns.

---

## Global Conventions (Apply to ALL 15 Projects)

### Tech Stack

| Layer | Technology |
|---|---|
| **Runtime** | Node.js (v20+) |
| **Language** | JavaScript (Projects 1–4), TypeScript (Projects 5–15) |
| **Frontend** | React 18 (Vite) |
| **Backend** | Express.js |
| **Database** | PostgreSQL 16 |
| **Query Builder** | Knex.js (raw SQL for complex queries) |
| **Validation** | Zod (Projects 6+) |
| **HTTP Client** | Axios (frontend), node-fetch (backend) |
| **Styling** | CSS Modules |
| **State** | React Context + useReducer (simple), React Query (Projects 6+) |

### Folder Structure Convention

Every project follows this structure:

```
project-name/
├── client/                    # React frontend (Vite)
│   ├── public/
│   ├── src/
│   │   ├── assets/            # Images, icons, fonts
│   │   ├── components/        # Reusable UI components
│   │   │   └── ui/            # Generic UI primitives (Button, Modal, Input, etc.)
│   │   ├── features/          # Feature-specific components grouped by domain
│   │   │   └── [feature]/
│   │   │       ├── components/
│   │   │       ├── hooks/
│   │   │       └── utils/
│   │   ├── hooks/             # Shared custom hooks
│   │   ├── layouts/           # Page layout wrappers
│   │   ├── pages/             # Route-level page components
│   │   ├── services/          # API client functions (axios calls)
│   │   ├── context/           # React Context providers
│   │   ├── utils/             # Shared utilities
│   │   ├── types/             # TypeScript types (Projects 5+)
│   │   ├── App.jsx            # Root component with routes
│   │   ├── main.jsx           # Entry point
│   │   └── index.css          # Global styles + CSS variables
│   ├── package.json
│   └── vite.config.js
├── server/                    # Express backend
│   ├── src/
│   │   ├── config/            # DB connection, env config
│   │   ├── controllers/       # Route handlers (thin — delegate to services)
│   │   ├── services/          # Business logic layer
│   │   ├── models/            # Knex query functions (data access layer)
│   │   ├── middleware/        # Auth, error handling, validation
│   │   ├── routes/            # Express route definitions
│   │   ├── utils/             # Helpers, formatters
│   │   ├── validators/        # Zod schemas (Projects 6+)
│   │   ├── types/             # TypeScript types (Projects 5+)
│   │   └── app.js             # Express app setup
│   ├── db/
│   │   ├── migrations/        # Knex migration files
│   │   └── seeds/             # Seed data for development
│   ├── knexfile.js
│   └── package.json
├── .env.example
└── README.md                  # Architecture overview + ADRs
```

### Code Style Rules

- **Controllers** are thin — they parse the request, call a service, and return the response. No business logic.
- **Services** contain all business logic, call models for data access.
- **Models** are pure data access — Knex queries only, no business logic.
- **Every function** has a JSDoc comment explaining what it does and why.
- **Error handling** uses a centralized error middleware with custom error classes (`AppError`, `NotFoundError`, `ValidationError`).
- **HTTP responses** follow a consistent envelope: `{ success: true, data: {...} }` or `{ success: false, error: { message, code } }`.
- **Environment variables** are loaded from `.env` via `dotenv` and validated at startup.

### Database Conventions

- All tables have `id` (serial primary key), `created_at` (timestamp, default now), `updated_at` (timestamp, default now).
- Use `snake_case` for all column and table names.
- Foreign keys are named `[referenced_table_singular]_id` (e.g., `user_id`).
- Soft deletes use `deleted_at` (nullable timestamp) where specified.
- All migrations are reversible (have proper `down` functions).
- Seed files create realistic sample data (5–20 records per table).

---
---

# PROJECT 1: Personal Task Manager

**Folder**: `01-task-manager/`

## Learning Objectives
- Express server setup and routing
- Knex.js configuration, migrations, and seeds
- Basic CRUD API design (RESTful conventions)
- React component structure and state management (useState, useEffect)
- Fetching data from an API (useEffect + axios)
- CSS Modules basics
- Error handling patterns (try/catch, error middleware)

## Features

1. **Task CRUD** — Create, read, update, delete tasks
2. **Task fields** — Title (required), description (optional), priority (low/medium/high), due date (optional), status (todo/in_progress/done)
3. **Filter tasks** — By status, by priority
4. **Sort tasks** — By due date, by priority, by created date
5. **Mark complete** — Toggle task completion with visual strike-through
6. **Overdue highlighting** — Tasks past due date shown in red
7. **Empty states** — Friendly messages when no tasks exist or filters return nothing
8. **Form validation** — Client-side: title required, due date must be future. Server-side: same + sanitize inputs

## Database Schema

### `tasks`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `title` | `varchar(255)` | NOT NULL |
| `description` | `text` | nullable |
| `priority` | `varchar(20)` | NOT NULL, DEFAULT 'medium', CHECK IN ('low', 'medium', 'high') |
| `status` | `varchar(20)` | NOT NULL, DEFAULT 'todo', CHECK IN ('todo', 'in_progress', 'done') |
| `due_date` | `date` | nullable |
| `completed_at` | `timestamp` | nullable |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

## API Endpoints

| Method | Path | Description | Query Params |
|---|---|---|---|
| `GET` | `/api/tasks` | List all tasks | `?status=todo&priority=high&sort=due_date&order=asc` |
| `GET` | `/api/tasks/:id` | Get single task | — |
| `POST` | `/api/tasks` | Create task | — |
| `PUT` | `/api/tasks/:id` | Update task | — |
| `PATCH` | `/api/tasks/:id/toggle` | Toggle completion | — |
| `DELETE` | `/api/tasks/:id` | Delete task | — |
| `GET` | `/api/tasks/stats` | Get task counts by status | — |

## Frontend Pages & Components

### Pages
- **`TasksPage`** — Main page showing task list with filters and create button

### Components
```
components/
├── ui/
│   ├── Button.jsx
│   ├── Input.jsx
│   ├── Select.jsx
│   ├── Badge.jsx          # For priority/status labels
│   ├── Modal.jsx
│   └── EmptyState.jsx
features/
└── tasks/
    ├── components/
    │   ├── TaskList.jsx        # Renders list of TaskCards
    │   ├── TaskCard.jsx        # Single task with actions
    │   ├── TaskForm.jsx        # Create/edit form (used in modal)
    │   ├── TaskFilters.jsx     # Status + priority filter dropdowns
    │   └── TaskStats.jsx       # Summary counts at top
    ├── hooks/
    │   └── useTasks.js         # Custom hook: fetch, create, update, delete tasks
    └── utils/
        └── taskHelpers.js      # isOverdue(), formatDueDate(), etc.
```

### Key UI Details
- Task cards show colored priority badge (green/yellow/red)
- Completed tasks have a line-through title and muted styling
- Filter bar sits above the task list with dropdowns
- Create task opens a modal with the form
- Stats bar shows: "3 todo · 2 in progress · 5 done"

## Seed Data
- 12 tasks across all statuses and priorities
- 3 overdue tasks, 2 due today, 4 due in the future, 3 with no due date

---
---

# PROJECT 2: Contact Book / Address Manager

**Folder**: `02-contact-book/`

## Learning Objectives
- Many-to-many relationships (contacts ↔ tags via junction table)
- Knex joins (inner join, left join)
- Server-side pagination with total count
- Debounced search input
- Query string parsing for filters, sort, pagination
- Column sorting UI pattern

## Features

1. **Contact CRUD** — Name, email, phone, company, address (street, city, state, zip, country), notes
2. **Tags** — Create tags, assign multiple tags to contacts, filter by tag
3. **Search** — Real-time search by name, email, or company (debounced 300ms)
4. **Pagination** — Server-side, 20 per page, with page numbers and "Showing X–Y of Z"
5. **Sort by columns** — Click column headers to sort asc/desc (name, email, company, created date)
6. **Contact detail view** — Full info page with edit capability
7. **Bulk delete** — Select multiple contacts via checkboxes, delete all selected
8. **Import/Export CSV** — Export all contacts as CSV, import from CSV file

## Database Schema

### `contacts`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `first_name` | `varchar(100)` | NOT NULL |
| `last_name` | `varchar(100)` | NOT NULL |
| `email` | `varchar(255)` | nullable, UNIQUE when not null |
| `phone` | `varchar(30)` | nullable |
| `company` | `varchar(255)` | nullable |
| `street_address` | `varchar(255)` | nullable |
| `city` | `varchar(100)` | nullable |
| `state` | `varchar(100)` | nullable |
| `zip_code` | `varchar(20)` | nullable |
| `country` | `varchar(100)` | nullable |
| `notes` | `text` | nullable |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `tags`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `name` | `varchar(50)` | NOT NULL, UNIQUE |
| `color` | `varchar(7)` | NOT NULL, DEFAULT '#6366f1' (hex color) |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `contact_tags`
| Column | Type | Constraints |
|---|---|---|
| `contact_id` | `integer` | NOT NULL, FK → contacts(id) ON DELETE CASCADE |
| `tag_id` | `integer` | NOT NULL, FK → tags(id) ON DELETE CASCADE |
| | | PRIMARY KEY (contact_id, tag_id) |

## API Endpoints

| Method | Path | Description | Query Params |
|---|---|---|---|
| `GET` | `/api/contacts` | List contacts (paginated) | `?page=1&limit=20&search=john&sort=last_name&order=asc&tag=friends` |
| `GET` | `/api/contacts/:id` | Get contact with tags | — |
| `POST` | `/api/contacts` | Create contact | Body includes `tagIds: [1, 2]` |
| `PUT` | `/api/contacts/:id` | Update contact + tags | — |
| `DELETE` | `/api/contacts/:id` | Delete contact | — |
| `POST` | `/api/contacts/bulk-delete` | Delete multiple | Body: `{ ids: [1, 2, 3] }` |
| `POST` | `/api/contacts/import` | Import from CSV | multipart/form-data |
| `GET` | `/api/contacts/export` | Export all as CSV | — |
| `GET` | `/api/tags` | List all tags | — |
| `POST` | `/api/tags` | Create tag | — |
| `PUT` | `/api/tags/:id` | Update tag | — |
| `DELETE` | `/api/tags/:id` | Delete tag | — |

## Frontend Pages & Components

### Pages
- **`ContactsPage`** — Table view with search, filters, pagination
- **`ContactDetailPage`** — Full contact info with edit mode

### Components
```
components/
├── ui/
│   ├── Button.jsx
│   ├── Input.jsx
│   ├── Modal.jsx
│   ├── Table.jsx             # Reusable table with sortable headers
│   ├── Pagination.jsx        # Page numbers + prev/next
│   ├── Checkbox.jsx
│   ├── SearchInput.jsx       # Input with search icon + debounce built in
│   ├── Tag.jsx               # Colored pill component
│   └── EmptyState.jsx
features/
└── contacts/
    ├── components/
    │   ├── ContactTable.jsx      # Table with columns, checkboxes, sort
    │   ├── ContactRow.jsx        # Single row in table
    │   ├── ContactForm.jsx       # Create/edit form with tag multi-select
    │   ├── ContactDetail.jsx     # Full detail card
    │   ├── ContactFilters.jsx    # Search + tag filter
    │   ├── TagManager.jsx        # CRUD tags in a modal
    │   ├── BulkActions.jsx       # "Delete selected" bar
    │   ├── ImportModal.jsx       # CSV file upload + preview
    │   └── ExportButton.jsx
    ├── hooks/
    │   ├── useContacts.js        # Fetch with pagination, search, sort
    │   ├── useTags.js
    │   └── useDebounce.js        # Generic debounce hook
    └── utils/
        └── csvParser.js          # Parse CSV to contact objects
```

## Seed Data
- 50 contacts with varied data (some with all fields, some sparse)
- 8 tags: "Family", "Friends", "Work", "VIP", "Lead", "Vendor", "Newsletter", "Archived"
- Each contact has 1–3 random tags

---
---

# PROJECT 3: Personal Expense Tracker

**Folder**: `03-expense-tracker/`

## Learning Objectives
- SQL aggregation functions: `SUM`, `AVG`, `COUNT`, `GROUP BY`
- SQL date functions: `DATE_TRUNC`, date ranges, `EXTRACT`
- Data visualization with Recharts (bar, pie, line charts)
- Date picker component
- CSV generation on the backend (json2csv)
- Responsive dashboard layout

## Features

1. **Expense CRUD** — Amount, description, category, date, payment method
2. **Categories** — Predefined + custom categories with icons/colors
3. **Budget limits** — Set monthly budget per category, show warnings when approaching/exceeding
4. **Monthly summary** — Total spent, by category breakdown (pie chart), daily spending (bar chart)
5. **Weekly view** — Spending trend line chart for the current/selected week
6. **Date range filtering** — Pick start and end dates to filter expenses
7. **CSV export** — Export filtered expenses as CSV
8. **Recurring expenses** — Mark an expense as recurring (weekly/monthly), auto-suggest on those dates
9. **Dashboard** — Top-level view with this month's summary, budget status, recent expenses

## Database Schema

### `categories`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `name` | `varchar(50)` | NOT NULL, UNIQUE |
| `icon` | `varchar(50)` | NOT NULL (emoji or icon name) |
| `color` | `varchar(7)` | NOT NULL (hex color) |
| `is_default` | `boolean` | NOT NULL, DEFAULT false |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `expenses`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `amount` | `decimal(10,2)` | NOT NULL, CHECK > 0 |
| `description` | `varchar(255)` | NOT NULL |
| `category_id` | `integer` | NOT NULL, FK → categories(id) |
| `expense_date` | `date` | NOT NULL |
| `payment_method` | `varchar(30)` | NOT NULL, DEFAULT 'cash', CHECK IN ('cash', 'credit_card', 'debit_card', 'bank_transfer', 'other') |
| `is_recurring` | `boolean` | NOT NULL, DEFAULT false |
| `recurring_interval` | `varchar(20)` | nullable, CHECK IN ('weekly', 'monthly') |
| `notes` | `text` | nullable |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `budgets`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `category_id` | `integer` | NOT NULL, FK → categories(id), UNIQUE per month |
| `month` | `date` | NOT NULL (first day of month) |
| `amount` | `decimal(10,2)` | NOT NULL, CHECK > 0 |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| | | UNIQUE (category_id, month) |

## API Endpoints

| Method | Path | Description | Query Params |
|---|---|---|---|
| `GET` | `/api/expenses` | List expenses | `?start_date=2025-01-01&end_date=2025-01-31&category_id=3&sort=expense_date&order=desc` |
| `GET` | `/api/expenses/:id` | Get single expense | — |
| `POST` | `/api/expenses` | Create expense | — |
| `PUT` | `/api/expenses/:id` | Update expense | — |
| `DELETE` | `/api/expenses/:id` | Delete expense | — |
| `GET` | `/api/expenses/export` | Export CSV | Same filters as list |
| `GET` | `/api/stats/monthly` | Monthly summary | `?month=2025-01` |
| `GET` | `/api/stats/weekly` | Weekly breakdown | `?week_start=2025-01-06` |
| `GET` | `/api/stats/by-category` | Category breakdown | `?start_date=...&end_date=...` |
| `GET` | `/api/stats/daily-trend` | Daily spending trend | `?month=2025-01` |
| `GET` | `/api/categories` | List categories | — |
| `POST` | `/api/categories` | Create custom category | — |
| `PUT` | `/api/categories/:id` | Update category | — |
| `DELETE` | `/api/categories/:id` | Delete (only custom) | — |
| `GET` | `/api/budgets` | Get budgets for month | `?month=2025-01` |
| `POST` | `/api/budgets` | Set/update budget | — |
| `DELETE` | `/api/budgets/:id` | Remove budget limit | — |

## Frontend Pages & Components

### Pages
- **`DashboardPage`** — Summary cards, charts, recent expenses
- **`ExpensesPage`** — Full expense list with filters + create
- **`BudgetsPage`** — Set and view budget limits per category
- **`CategoriesPage`** — Manage categories

### Components
```
components/
├── ui/
│   ├── Button.jsx
│   ├── Input.jsx
│   ├── Select.jsx
│   ├── Modal.jsx
│   ├── Card.jsx              # Dashboard stat card
│   ├── DatePicker.jsx         # Date input with calendar
│   ├── DateRangePicker.jsx    # Start + end date
│   ├── ProgressBar.jsx        # Budget usage bar
│   ├── EmptyState.jsx
│   └── Badge.jsx
features/
├── expenses/
│   ├── components/
│   │   ├── ExpenseList.jsx       # Filterable list
│   │   ├── ExpenseRow.jsx        # Single expense entry
│   │   ├── ExpenseForm.jsx       # Create/edit with category dropdown
│   │   ├── ExpenseFilters.jsx    # Date range + category + payment method
│   │   └── RecentExpenses.jsx    # Dashboard widget: last 5 expenses
│   ├── hooks/
│   │   └── useExpenses.js
│   └── utils/
│       └── formatCurrency.js
├── stats/
│   ├── components/
│   │   ├── MonthlySummary.jsx    # Total + avg per day cards
│   │   ├── CategoryPieChart.jsx  # Recharts pie chart
│   │   ├── DailyBarChart.jsx     # Recharts bar chart
│   │   ├── WeeklyLineChart.jsx   # Recharts line chart
│   │   └── BudgetStatusList.jsx  # Category budgets with progress bars
│   └── hooks/
│       └── useStats.js
└── budgets/
    ├── components/
    │   ├── BudgetForm.jsx
    │   └── BudgetCard.jsx        # Category + limit + spent + bar
    └── hooks/
        └── useBudgets.js
```

## Key Implementation Notes
- `GET /api/stats/monthly` should use a single SQL query with `GROUP BY` and `SUM`, not fetching all rows and computing in JS
- Budget warnings: green (<75%), yellow (75–90%), red (>90%), over-budget shows negative remaining
- Dashboard auto-selects current month, but user can navigate to previous months

## Seed Data
- 10 default categories: Food, Transport, Housing, Entertainment, Shopping, Health, Education, Utilities, Travel, Other
- 150 expenses spread across 3 months
- Budget limits set for 5 categories in the current month

---
---

# PROJECT 4: Notes App (Markdown)

**Folder**: `04-notes-app/`

## Learning Objectives
- Markdown rendering (react-markdown + remark-gfm)
- PostgreSQL full-text search (`tsvector`, `tsquery`, `GIN` index)
- Debounced auto-save (save 1 second after user stops typing)
- Optimistic UI updates
- Sidebar navigation with nested folders
- Split-pane editor layout (edit on left, preview on right)

## Features

1. **Note CRUD** — Create, read, update, delete notes with title and Markdown body
2. **Folders** — Organize notes into folders (one level deep for now)
3. **Tags** — Add multiple tags to notes, filter sidebar by tag
4. **Markdown editor** — Plain textarea with live Markdown preview in split pane
5. **Auto-save** — Debounced save 1000ms after last keystroke, with "Saving..." / "Saved" indicator
6. **Full-text search** — Search across note titles and content using PostgreSQL `tsvector`
7. **Favorites** — Star notes, filter to show only favorites
8. **Trash** — Soft delete to trash, restore from trash, permanently delete
9. **Word count** — Live word and character count in the editor footer
10. **Keyboard shortcuts** — Ctrl+S (force save), Ctrl+N (new note), Ctrl+Shift+F (search)

## Database Schema

### `folders`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `name` | `varchar(100)` | NOT NULL |
| `sort_order` | `integer` | NOT NULL, DEFAULT 0 |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `notes`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `title` | `varchar(255)` | NOT NULL |
| `content` | `text` | NOT NULL, DEFAULT '' |
| `folder_id` | `integer` | nullable, FK → folders(id) ON DELETE SET NULL |
| `is_favorite` | `boolean` | NOT NULL, DEFAULT false |
| `deleted_at` | `timestamp` | nullable (soft delete) |
| `search_vector` | `tsvector` | generated column: `to_tsvector('english', title \|\| ' ' \|\| content)` |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

**Index**: `GIN` index on `search_vector`

### `tags`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `name` | `varchar(50)` | NOT NULL, UNIQUE |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `note_tags`
| Column | Type | Constraints |
|---|---|---|
| `note_id` | `integer` | NOT NULL, FK → notes(id) ON DELETE CASCADE |
| `tag_id` | `integer` | NOT NULL, FK → tags(id) ON DELETE CASCADE |
| | | PRIMARY KEY (note_id, tag_id) |

## API Endpoints

| Method | Path | Description | Query Params |
|---|---|---|---|
| `GET` | `/api/notes` | List notes (not trashed) | `?folder_id=1&tag=work&favorites=true&search=keyword&sort=updated_at&order=desc` |
| `GET` | `/api/notes/trash` | List trashed notes | — |
| `GET` | `/api/notes/:id` | Get single note with tags | — |
| `POST` | `/api/notes` | Create note | — |
| `PUT` | `/api/notes/:id` | Update note (auto-save target) | — |
| `PATCH` | `/api/notes/:id/favorite` | Toggle favorite | — |
| `PATCH` | `/api/notes/:id/trash` | Soft delete (move to trash) | — |
| `PATCH` | `/api/notes/:id/restore` | Restore from trash | — |
| `DELETE` | `/api/notes/:id` | Permanent delete | — |
| `GET` | `/api/notes/search` | Full-text search | `?q=search+terms` |
| `GET` | `/api/folders` | List folders with note counts | — |
| `POST` | `/api/folders` | Create folder | — |
| `PUT` | `/api/folders/:id` | Rename folder | — |
| `DELETE` | `/api/folders/:id` | Delete folder (notes become unfiled) | — |
| `GET` | `/api/tags` | List tags with note counts | — |
| `POST` | `/api/tags` | Create tag | — |
| `DELETE` | `/api/tags/:id` | Delete tag | — |

## Frontend Pages & Components

### Layout
- **3-column layout**: Sidebar (folders/tags) | Note list | Editor/Preview split pane

### Components
```
components/
├── ui/
│   ├── Button.jsx
│   ├── Input.jsx
│   ├── Modal.jsx
│   ├── SplitPane.jsx          # Resizable split view
│   ├── EmptyState.jsx
│   └── KeyboardShortcut.jsx   # Renders shortcut hint (e.g., ⌘S)
features/
├── notes/
│   ├── components/
│   │   ├── NoteList.jsx          # Middle column: list of note previews
│   │   ├── NoteListItem.jsx      # Title + first line preview + date
│   │   ├── NoteEditor.jsx        # Textarea with auto-save
│   │   ├── NotePreview.jsx       # Markdown rendered output
│   │   ├── NoteEditorPane.jsx    # SplitPane with editor + preview
│   │   ├── NoteToolbar.jsx       # Favorite, delete, tags, move to folder
│   │   ├── WordCount.jsx         # "245 words · 1,302 characters"
│   │   └── SaveIndicator.jsx     # "Saving..." → "Saved ✓"
│   ├── hooks/
│   │   ├── useNotes.js
│   │   ├── useAutoSave.js        # Debounced save hook
│   │   └── useKeyboardShortcuts.js
│   └── utils/
│       └── markdownUtils.js      # Strip markdown for previews
├── folders/
│   ├── components/
│   │   ├── FolderSidebar.jsx     # Folder tree in sidebar
│   │   ├── FolderItem.jsx        # Folder with note count + rename inline
│   │   └── FolderCreateModal.jsx
│   └── hooks/
│       └── useFolders.js
├── tags/
│   ├── components/
│   │   ├── TagList.jsx           # Tags section in sidebar
│   │   ├── TagPicker.jsx         # Multi-select tag picker for notes
│   │   └── TagBadge.jsx
│   └── hooks/
│       └── useTags.js
└── search/
    ├── components/
    │   ├── SearchBar.jsx          # Top search input with results dropdown
    │   └── SearchResults.jsx      # Highlighted matches
    └── hooks/
        └── useSearch.js
```

## Key Implementation Notes
- The `search_vector` column should be updated via a Knex `raw` trigger or manually in the update model function
- Full-text search query: `SELECT * FROM notes WHERE search_vector @@ plainto_tsquery('english', ?)`
- Auto-save: `useAutoSave` hook takes content and noteId, debounces PUT call, tracks save status
- Note list shows the first 100 chars of content (stripped of markdown) as preview

## Seed Data
- 5 folders: "Personal", "Work", "Projects", "Ideas", "Archive"
- 30 notes with real Markdown content (headings, lists, code blocks, links)
- 10 tags: "important", "draft", "review", "meeting-notes", "tutorial", "reference", "brainstorm", "todo", "research", "journal"
- 2 notes in trash

---
---

# PROJECT 5: Recipe Manager with User Accounts

**Folder**: `05-recipe-manager/`

## Learning Objectives
- **TypeScript introduced** — First project using TS for both client and server
- JWT authentication (access + refresh tokens)
- Password hashing with bcrypt
- Protected API routes (auth middleware)
- React Context for auth state
- HTTP-only cookies for token storage
- Multi-step forms
- Image URL handling (not file uploads yet)

## Features

1. **User auth** — Register, login, logout, "remember me"
2. **Recipe CRUD** — Title, description, prep/cook time, servings, difficulty, image URL
3. **Ingredients** — Ordered list with quantity, unit, and name
4. **Steps** — Ordered instructions with optional image URL per step
5. **Categories** — Assign one or more categories (Breakfast, Lunch, Dinner, Dessert, Snack, etc.)
6. **Public/Private toggle** — Private recipes only visible to the owner
7. **Favorites** — Logged-in users can favorite any public recipe
8. **My Recipes** — Dashboard showing user's own recipes
9. **Browse public recipes** — Grid view with search and category filter
10. **Recipe detail** — Full view with ingredients, steps, nutrition-like info display

## Database Schema

### `users`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `username` | `varchar(50)` | NOT NULL, UNIQUE |
| `email` | `varchar(255)` | NOT NULL, UNIQUE |
| `password_hash` | `varchar(255)` | NOT NULL |
| `display_name` | `varchar(100)` | nullable |
| `avatar_url` | `varchar(500)` | nullable |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `recipes`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `user_id` | `integer` | NOT NULL, FK → users(id) ON DELETE CASCADE |
| `title` | `varchar(255)` | NOT NULL |
| `description` | `text` | nullable |
| `image_url` | `varchar(500)` | nullable |
| `prep_time_minutes` | `integer` | nullable, CHECK >= 0 |
| `cook_time_minutes` | `integer` | nullable, CHECK >= 0 |
| `servings` | `integer` | nullable, CHECK > 0 |
| `difficulty` | `varchar(20)` | NOT NULL, DEFAULT 'medium', CHECK IN ('easy', 'medium', 'hard') |
| `is_public` | `boolean` | NOT NULL, DEFAULT true |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `ingredients`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `recipe_id` | `integer` | NOT NULL, FK → recipes(id) ON DELETE CASCADE |
| `quantity` | `varchar(50)` | nullable (e.g., "1/2", "3") |
| `unit` | `varchar(30)` | nullable (e.g., "cup", "tbsp", "oz") |
| `name` | `varchar(200)` | NOT NULL |
| `sort_order` | `integer` | NOT NULL |

### `steps`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `recipe_id` | `integer` | NOT NULL, FK → recipes(id) ON DELETE CASCADE |
| `step_number` | `integer` | NOT NULL |
| `instruction` | `text` | NOT NULL |
| `image_url` | `varchar(500)` | nullable |

### `categories`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `name` | `varchar(50)` | NOT NULL, UNIQUE |
| `slug` | `varchar(50)` | NOT NULL, UNIQUE |

### `recipe_categories`
| Column | Type | Constraints |
|---|---|---|
| `recipe_id` | `integer` | FK → recipes(id) ON DELETE CASCADE |
| `category_id` | `integer` | FK → categories(id) ON DELETE CASCADE |
| | | PRIMARY KEY (recipe_id, category_id) |

### `favorites`
| Column | Type | Constraints |
|---|---|---|
| `user_id` | `integer` | FK → users(id) ON DELETE CASCADE |
| `recipe_id` | `integer` | FK → recipes(id) ON DELETE CASCADE |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| | | PRIMARY KEY (user_id, recipe_id) |

### `refresh_tokens`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `user_id` | `integer` | NOT NULL, FK → users(id) ON DELETE CASCADE |
| `token_hash` | `varchar(255)` | NOT NULL |
| `expires_at` | `timestamp` | NOT NULL |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

## API Endpoints

### Auth
| Method | Path | Description |
|---|---|---|
| `POST` | `/api/auth/register` | Register (returns tokens in cookies) |
| `POST` | `/api/auth/login` | Login (returns tokens in cookies) |
| `POST` | `/api/auth/logout` | Logout (clears cookies, invalidates refresh token) |
| `POST` | `/api/auth/refresh` | Refresh access token |
| `GET` | `/api/auth/me` | Get current user profile |

### Recipes
| Method | Path | Description | Auth |
|---|---|---|---|
| `GET` | `/api/recipes` | Browse public recipes | optional (shows favorite status if logged in) |
| `GET` | `/api/recipes/:id` | Get recipe detail | optional (private recipes only if owner) |
| `POST` | `/api/recipes` | Create recipe with ingredients + steps | required |
| `PUT` | `/api/recipes/:id` | Update recipe (owner only) | required |
| `DELETE` | `/api/recipes/:id` | Delete recipe (owner only) | required |
| `GET` | `/api/recipes/mine` | Get current user's recipes | required |
| `POST` | `/api/recipes/:id/favorite` | Toggle favorite | required |
| `GET` | `/api/recipes/favorites` | Get user's favorites | required |
| `GET` | `/api/categories` | List categories | none |

## Frontend Pages & Components

### Pages
- **`HomePage`** — Browse public recipes grid with search + category filter
- **`RecipeDetailPage`** — Full recipe view
- **`CreateRecipePage`** — Multi-step form (details → ingredients → steps → review)
- **`EditRecipePage`** — Same form, pre-filled
- **`MyRecipesPage`** — User's own recipes (protected)
- **`FavoritesPage`** — User's favorited recipes (protected)
- **`LoginPage`** — Login form
- **`RegisterPage`** — Registration form

### Components
```
components/
├── ui/
│   ├── Button.tsx
│   ├── Input.tsx
│   ├── Select.tsx
│   ├── Modal.tsx
│   ├── Card.tsx
│   ├── Badge.tsx
│   ├── Avatar.tsx
│   ├── Stepper.tsx            # Multi-step form progress indicator
│   └── EmptyState.tsx
layouts/
├── MainLayout.tsx             # Navbar + footer wrapper
├── Navbar.tsx                 # Logo, nav links, auth buttons/user menu
└── ProtectedRoute.tsx         # Redirect to login if not authenticated
context/
└── AuthContext.tsx             # User state, login/logout functions, token refresh
features/
├── auth/
│   ├── components/
│   │   ├── LoginForm.tsx
│   │   ├── RegisterForm.tsx
│   │   └── UserMenu.tsx          # Dropdown: My Recipes, Favorites, Logout
│   ├── hooks/
│   │   └── useAuth.ts            # Wraps AuthContext
│   └── services/
│       └── authService.ts        # API calls for auth endpoints
├── recipes/
│   ├── components/
│   │   ├── RecipeGrid.tsx        # Grid of RecipeCards
│   │   ├── RecipeCard.tsx        # Image, title, time, difficulty, favorite button
│   │   ├── RecipeDetail.tsx      # Full recipe display
│   │   ├── RecipeForm/
│   │   │   ├── StepDetails.tsx      # Title, description, times, difficulty, image
│   │   │   ├── StepIngredients.tsx  # Dynamic add/remove/reorder ingredients
│   │   │   ├── StepInstructions.tsx # Dynamic add/remove/reorder steps
│   │   │   └── StepReview.tsx       # Preview before submit
│   │   ├── IngredientList.tsx    # Display ingredients in detail view
│   │   ├── StepList.tsx          # Display numbered steps
│   │   ├── RecipeFilters.tsx     # Search + category + difficulty
│   │   └── FavoriteButton.tsx    # Heart icon toggle
│   ├── hooks/
│   │   ├── useRecipes.ts
│   │   └── useFavorites.ts
│   └── types/
│       └── recipe.types.ts       # Recipe, Ingredient, Step interfaces
```

## Key Implementation Notes
- **Token strategy**: Access token (15 min expiry) in memory (React state). Refresh token (7 days) in HTTP-only cookie. On page reload, call `/api/auth/refresh` to get new access token.
- **Auth middleware**: Verify JWT from `Authorization: Bearer <token>` header. Attach `req.user = { id, username, email }`.
- **Recipe creation** is a single POST that accepts nested ingredients and steps arrays. Use a Knex transaction to insert recipe + ingredients + steps + categories atomically.
- **TypeScript config**: strict mode on, paths aliased (`@/` → `src/`)

## Seed Data
- 3 users (hashed passwords: "password123")
- 20 recipes with real food data, varied categories
- 8 categories: "Breakfast", "Lunch", "Dinner", "Dessert", "Snack", "Appetizer", "Beverage", "Side Dish"
- Some favorites relationships

---
---

# PROJECT 6: Bookmark Manager

**Folder**: `06-bookmark-manager/`

## Learning Objectives
- Zod schema validation (request body validation middleware)
- API versioning (`/api/v1/...`)
- Fetching external URL metadata (title, description, favicon)
- React Query for server state management
- Optimistic updates with React Query
- Drag-and-drop collection reordering (optional intro)
- Bookmarklet concept (JavaScript snippet for saving)

## Features

1. **Bookmark CRUD** — URL (required), title (auto-fetched), description (auto-fetched), manual override, thumbnail
2. **Collections** — Group bookmarks into collections (like folders)
3. **Tags** — Multi-tag bookmarks, filter by tag
4. **Auto-metadata** — When user saves a URL, server fetches the page title, meta description, and favicon URL
5. **Full-text search** — Search across bookmark title, description, and URL
6. **Sort & filter** — By date added, by collection, by tag, alphabetical
7. **Bulk operations** — Select multiple bookmarks → move to collection, add tag, delete
8. **Import/Export** — Import bookmarks from HTML file (browser export format), export as HTML or JSON
9. **Bookmarklet** — Generate a JavaScript bookmarklet that sends current page URL to the API
10. **Duplicate detection** — Warn when saving a URL that already exists

## Database Schema

### `users`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `username` | `varchar(50)` | NOT NULL, UNIQUE |
| `email` | `varchar(255)` | NOT NULL, UNIQUE |
| `password_hash` | `varchar(255)` | NOT NULL |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `collections`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `user_id` | `integer` | NOT NULL, FK → users(id) ON DELETE CASCADE |
| `name` | `varchar(100)` | NOT NULL |
| `description` | `text` | nullable |
| `icon` | `varchar(50)` | nullable (emoji) |
| `sort_order` | `integer` | NOT NULL, DEFAULT 0 |
| `is_default` | `boolean` | NOT NULL, DEFAULT false |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| | | UNIQUE (user_id, name) |

### `bookmarks`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `user_id` | `integer` | NOT NULL, FK → users(id) ON DELETE CASCADE |
| `collection_id` | `integer` | nullable, FK → collections(id) ON DELETE SET NULL |
| `url` | `varchar(2000)` | NOT NULL |
| `title` | `varchar(500)` | nullable |
| `description` | `text` | nullable |
| `favicon_url` | `varchar(500)` | nullable |
| `thumbnail_url` | `varchar(500)` | nullable |
| `is_favorite` | `boolean` | NOT NULL, DEFAULT false |
| `sort_order` | `integer` | NOT NULL, DEFAULT 0 |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| | | UNIQUE (user_id, url) |

### `tags`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `user_id` | `integer` | NOT NULL, FK → users(id) ON DELETE CASCADE |
| `name` | `varchar(50)` | NOT NULL |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| | | UNIQUE (user_id, name) |

### `bookmark_tags`
| Column | Type | Constraints |
|---|---|---|
| `bookmark_id` | `integer` | FK → bookmarks(id) ON DELETE CASCADE |
| `tag_id` | `integer` | FK → tags(id) ON DELETE CASCADE |
| | | PRIMARY KEY (bookmark_id, tag_id) |

## API Endpoints (versioned: `/api/v1/`)

### Auth (same pattern as Project 5)
| Method | Path | Description |
|---|---|---|
| `POST` | `/api/v1/auth/register` | Register |
| `POST` | `/api/v1/auth/login` | Login |
| `POST` | `/api/v1/auth/logout` | Logout |
| `POST` | `/api/v1/auth/refresh` | Refresh token |

### Bookmarks
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/v1/bookmarks` | List bookmarks (paginated, filterable) |
| `GET` | `/api/v1/bookmarks/:id` | Get bookmark with tags |
| `POST` | `/api/v1/bookmarks` | Create bookmark (triggers metadata fetch) |
| `PUT` | `/api/v1/bookmarks/:id` | Update bookmark |
| `DELETE` | `/api/v1/bookmarks/:id` | Delete bookmark |
| `POST` | `/api/v1/bookmarks/bulk` | Bulk operation (move, tag, delete) |
| `GET` | `/api/v1/bookmarks/check` | Check if URL exists (`?url=...`) |
| `POST` | `/api/v1/bookmarks/import` | Import HTML bookmarks file |
| `GET` | `/api/v1/bookmarks/export` | Export as HTML or JSON (`?format=html`) |

### Collections & Tags
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/v1/collections` | List collections with bookmark counts |
| `POST` | `/api/v1/collections` | Create collection |
| `PUT` | `/api/v1/collections/:id` | Update collection |
| `DELETE` | `/api/v1/collections/:id` | Delete collection |
| `PUT` | `/api/v1/collections/reorder` | Reorder collections |
| `GET` | `/api/v1/tags` | List tags with counts |
| `POST` | `/api/v1/tags` | Create tag |
| `DELETE` | `/api/v1/tags/:id` | Delete tag |

### Utility
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/v1/meta/fetch` | Fetch URL metadata (`?url=...`) |
| `GET` | `/api/v1/bookmarklet` | Get bookmarklet JS code |

## Zod Validation (New Concept)

Create validation schemas in `server/src/validators/`:

```typescript
// bookmarkValidators.ts
import { z } from 'zod';

export const createBookmarkSchema = z.object({
  url: z.string().url('Must be a valid URL'),
  title: z.string().max(500).optional(),
  description: z.string().optional(),
  collectionId: z.number().int().positive().optional(),
  tagIds: z.array(z.number().int().positive()).optional(),
});

export const bulkOperationSchema = z.object({
  bookmarkIds: z.array(z.number().int().positive()).min(1),
  operation: z.enum(['move', 'tag', 'delete']),
  collectionId: z.number().int().positive().optional(),
  tagId: z.number().int().positive().optional(),
});
```

Create a validation middleware:
```typescript
// middleware/validate.ts
export const validate = (schema: ZodSchema) => (req, res, next) => {
  const result = schema.safeParse(req.body);
  if (!result.success) {
    return res.status(400).json({
      success: false,
      error: { message: 'Validation failed', details: result.error.flatten() }
    });
  }
  req.body = result.data; // Use parsed/sanitized data
  next();
};
```

## Frontend Pages & Components

### Pages
- **`DashboardPage`** — All bookmarks with sidebar (collections + tags)
- **`CollectionPage`** — Bookmarks filtered by collection
- **`AddBookmarkPage`** — URL input → auto-fetch preview → confirm + edit
- **`ImportExportPage`** — Import/export tools
- **`SettingsPage`** — Bookmarklet code, account settings

### Components
```
features/
├── bookmarks/
│   ├── components/
│   │   ├── BookmarkGrid.tsx       # Grid/List toggle view
│   │   ├── BookmarkCard.tsx       # Card with favicon, title, URL, tags
│   │   ├── BookmarkListItem.tsx   # Compact list row
│   │   ├── BookmarkForm.tsx       # Add/edit form
│   │   ├── BookmarkFilters.tsx    # Search + collection + tag filter
│   │   ├── UrlMetaPreview.tsx     # Shows fetched metadata before saving
│   │   ├── BulkActionBar.tsx      # Appears when items selected
│   │   └── DuplicateWarning.tsx   # Warning when URL exists
│   ├── hooks/
│   │   ├── useBookmarks.ts        # React Query hooks
│   │   ├── useUrlMeta.ts          # Fetch metadata for a URL
│   │   └── useBulkSelect.ts       # Selection state management
├── collections/
│   ├── components/
│   │   ├── CollectionSidebar.tsx
│   │   ├── CollectionItem.tsx
│   │   └── CollectionForm.tsx
│   └── hooks/
│       └── useCollections.ts
├── tags/
│   └── components/
│       ├── TagCloud.tsx            # Tags in sidebar with counts
│       └── TagPicker.tsx           # Multi-select for bookmark form
```

## Seed Data
- 2 users
- 6 collections per user: "Dev Tools", "Design", "News", "Tutorials", "Work", "Personal"
- 60 bookmarks with real URLs (GitHub repos, MDN pages, blog posts, etc.)
- 15 tags per user

---
---

# PROJECT 7: Blog Platform with Comments

**Folder**: `07-blog-platform/`

## Learning Objectives
- Self-referencing tables (nested/threaded comments)
- Recursive queries with CTEs for comment trees
- HTML sanitization (DOMPurify) to prevent XSS
- Rich text editor (TipTap)
- Slug generation for SEO-friendly URLs
- RSS feed generation (XML)
- Pagination with cursor-based option for comments

## Features

1. **Post CRUD** — Title, slug (auto-generated), content (rich text), excerpt, cover image URL, status (draft/published), published date
2. **Rich text editor** — TipTap with toolbar: bold, italic, headings, lists, code blocks, links, images, blockquotes
3. **Threaded comments** — Comments can reply to other comments (nested up to 3 levels deep)
4. **Likes** — Like posts (one per user per post), like count displayed
5. **Author profiles** — Bio, avatar, social links, "posts by this author" page
6. **Tags** — Add tags to posts, tag pages showing all posts with that tag
7. **RSS feed** — Auto-generated RSS XML feed of published posts
8. **Reading time estimate** — Calculate based on word count (avg 200 wpm)
9. **Related posts** — Show 3 related posts based on shared tags
10. **Draft preview** — Authors can preview unpublished drafts via a secret link

## Database Schema

### `users`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `username` | `varchar(50)` | NOT NULL, UNIQUE |
| `email` | `varchar(255)` | NOT NULL, UNIQUE |
| `password_hash` | `varchar(255)` | NOT NULL |
| `display_name` | `varchar(100)` | NOT NULL |
| `bio` | `text` | nullable |
| `avatar_url` | `varchar(500)` | nullable |
| `website_url` | `varchar(500)` | nullable |
| `twitter_handle` | `varchar(50)` | nullable |
| `github_handle` | `varchar(50)` | nullable |
| `role` | `varchar(20)` | NOT NULL, DEFAULT 'author', CHECK IN ('author', 'admin') |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `posts`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `user_id` | `integer` | NOT NULL, FK → users(id) ON DELETE CASCADE |
| `title` | `varchar(300)` | NOT NULL |
| `slug` | `varchar(350)` | NOT NULL, UNIQUE |
| `content` | `text` | NOT NULL (HTML from TipTap) |
| `excerpt` | `varchar(500)` | nullable (auto-generated if blank) |
| `cover_image_url` | `varchar(500)` | nullable |
| `status` | `varchar(20)` | NOT NULL, DEFAULT 'draft', CHECK IN ('draft', 'published') |
| `published_at` | `timestamp` | nullable (set when status → published) |
| `preview_token` | `varchar(64)` | nullable, UNIQUE (for draft preview) |
| `reading_time_minutes` | `integer` | NOT NULL, DEFAULT 1 |
| `like_count` | `integer` | NOT NULL, DEFAULT 0 (denormalized counter) |
| `comment_count` | `integer` | NOT NULL, DEFAULT 0 (denormalized counter) |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `tags`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `name` | `varchar(50)` | NOT NULL, UNIQUE |
| `slug` | `varchar(60)` | NOT NULL, UNIQUE |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `post_tags`
| Column | Type | Constraints |
|---|---|---|
| `post_id` | `integer` | FK → posts(id) ON DELETE CASCADE |
| `tag_id` | `integer` | FK → tags(id) ON DELETE CASCADE |
| | | PRIMARY KEY (post_id, tag_id) |

### `comments`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `post_id` | `integer` | NOT NULL, FK → posts(id) ON DELETE CASCADE |
| `user_id` | `integer` | NOT NULL, FK → users(id) ON DELETE CASCADE |
| `parent_id` | `integer` | nullable, FK → comments(id) ON DELETE CASCADE (self-reference) |
| `content` | `text` | NOT NULL |
| `depth` | `integer` | NOT NULL, DEFAULT 0 (0=top-level, max 3) |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `likes`
| Column | Type | Constraints |
|---|---|---|
| `user_id` | `integer` | FK → users(id) ON DELETE CASCADE |
| `post_id` | `integer` | FK → posts(id) ON DELETE CASCADE |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| | | PRIMARY KEY (user_id, post_id) |

## API Endpoints

### Public
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/posts` | List published posts (paginated) |
| `GET` | `/api/posts/:slug` | Get post by slug |
| `GET` | `/api/posts/preview/:token` | Preview draft via token |
| `GET` | `/api/posts/:slug/comments` | Get comment tree |
| `GET` | `/api/posts/:id/related` | Get related posts |
| `GET` | `/api/tags` | List tags with post counts |
| `GET` | `/api/tags/:slug/posts` | Posts by tag |
| `GET` | `/api/authors/:username` | Author profile |
| `GET` | `/api/authors/:username/posts` | Posts by author |
| `GET` | `/rss.xml` | RSS feed |

### Authenticated
| Method | Path | Description |
|---|---|---|
| `POST` | `/api/posts` | Create post (draft) |
| `PUT` | `/api/posts/:id` | Update post (owner or admin) |
| `DELETE` | `/api/posts/:id` | Delete post (owner or admin) |
| `PATCH` | `/api/posts/:id/publish` | Publish draft |
| `PATCH` | `/api/posts/:id/unpublish` | Revert to draft |
| `POST` | `/api/posts/:id/like` | Toggle like |
| `POST` | `/api/posts/:id/comments` | Add comment (body: `{ content, parentId? }`) |
| `PUT` | `/api/comments/:id` | Edit own comment |
| `DELETE` | `/api/comments/:id` | Delete own comment (or admin) |
| `GET` | `/api/my/posts` | Get own posts (drafts + published) |

## Comment Tree Query (Key SQL Pattern)

```sql
-- Fetch all comments for a post as a flat list, ordered for tree rendering
WITH RECURSIVE comment_tree AS (
  -- Base: top-level comments
  SELECT id, post_id, user_id, parent_id, content, depth, created_at,
         ARRAY[id] AS path
  FROM comments
  WHERE post_id = ? AND parent_id IS NULL
  
  UNION ALL
  
  -- Recursive: replies
  SELECT c.id, c.post_id, c.user_id, c.parent_id, c.content, c.depth, c.created_at,
         ct.path || c.id
  FROM comments c
  JOIN comment_tree ct ON c.parent_id = ct.id
)
SELECT * FROM comment_tree ORDER BY path;
```

## Frontend Pages & Components

### Pages
- **`HomePage`** — Latest posts grid + sidebar (tags, popular posts)
- **`PostPage`** — Full post with comments
- **`AuthorPage`** — Author profile + their posts
- **`TagPage`** — Posts filtered by tag
- **`EditorPage`** — TipTap editor for create/edit
- **`MyPostsPage`** — Author's dashboard (drafts + published)
- **`LoginPage`** / **`RegisterPage`**

### Components
```
features/
├── posts/
│   ├── components/
│   │   ├── PostGrid.tsx           # Grid of PostCards
│   │   ├── PostCard.tsx           # Cover image, title, excerpt, author, date, reading time
│   │   ├── PostContent.tsx        # Rendered HTML content (sanitized)
│   │   ├── PostHeader.tsx         # Title, author, date, reading time, tags
│   │   ├── PostEditor.tsx         # TipTap editor with toolbar
│   │   ├── PostMetaForm.tsx       # Slug, excerpt, cover image, tags, publish toggle
│   │   ├── PostSidebar.tsx        # Tags, related posts, popular posts
│   │   ├── LikeButton.tsx         # Heart icon with count
│   │   └── RelatedPosts.tsx       # 3 related post cards
│   ├── hooks/
│   │   ├── usePosts.ts
│   │   └── usePost.ts
├── comments/
│   ├── components/
│   │   ├── CommentSection.tsx     # Full comment section container
│   │   ├── CommentThread.tsx      # Recursive rendering of comment + replies
│   │   ├── CommentItem.tsx        # Single comment with reply/edit/delete
│   │   ├── CommentForm.tsx        # Textarea for new comment or reply
│   │   └── CommentCount.tsx       # "12 comments" link
│   ├── hooks/
│   │   └── useComments.ts
├── authors/
│   ├── components/
│   │   ├── AuthorCard.tsx         # Avatar, name, bio, links
│   │   └── AuthorBadge.tsx        # Small inline author reference
│   └── hooks/
│       └── useAuthor.ts
```

## Key Implementation Notes
- **Slug generation**: Use `slugify` library. On title change, auto-generate slug. Allow manual override. Check uniqueness, append `-2`, `-3` if needed.
- **Reading time**: `Math.ceil(wordCount / 200)` — compute on save
- **DOMPurify**: Sanitize TipTap HTML output on the server before storing. Also sanitize on render in `PostContent.tsx`.
- **Like count denormalization**: Update `posts.like_count` via Knex transaction when inserting/deleting from `likes` table.
- **RSS**: Use `rss` npm package. Serve at `/rss.xml` with `Content-Type: application/rss+xml`.

## Seed Data
- 5 users (2 admin, 3 authors)
- 25 posts (20 published, 5 drafts) with real-ish content (lorem ipsum with markdown structure)
- 40 comments with threading (replies to replies)
- 12 tags
- Various likes

---
---

# PROJECT 8: Kanban Board (Trello-lite)

**Folder**: `08-kanban-board/`

## Learning Objectives
- Drag-and-drop (dnd-kit library)
- Fractional indexing / position ordering in the database
- Complex nested state management (boards → lists → cards)
- Optimistic reordering (UI updates before server confirms)
- Modals for detail views
- Checklist sub-items pattern

## Features

1. **Boards** — Create boards with name and background color, list user's boards
2. **Lists** — Add lists to a board, rename, reorder (drag), delete
3. **Cards** — Add cards to lists, drag between lists, drag to reorder within a list
4. **Card details modal** — Title, description (markdown), checklist, due date, labels, move card
5. **Labels** — Board-level labels with name + color, assign multiple labels to cards
6. **Checklists** — Add checklist items to cards, toggle complete, progress percentage
7. **Due dates** — Set due date on cards, highlight overdue
8. **Board sharing** — Generate a shareable link (read-only for non-owners)
9. **Activity log** — Track actions on cards (created, moved, renamed, etc.)
10. **Board background** — Choose from preset colors or gradients

## Database Schema

### `users`
Standard user table (same as Project 5)

### `boards`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `user_id` | `integer` | NOT NULL, FK → users(id) ON DELETE CASCADE |
| `name` | `varchar(100)` | NOT NULL |
| `background` | `varchar(50)` | NOT NULL, DEFAULT '#1e40af' |
| `share_token` | `varchar(64)` | nullable, UNIQUE |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `lists`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `board_id` | `integer` | NOT NULL, FK → boards(id) ON DELETE CASCADE |
| `name` | `varchar(100)` | NOT NULL |
| `position` | `float` | NOT NULL (fractional indexing) |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `cards`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `list_id` | `integer` | NOT NULL, FK → lists(id) ON DELETE CASCADE |
| `title` | `varchar(255)` | NOT NULL |
| `description` | `text` | nullable |
| `position` | `float` | NOT NULL (fractional indexing) |
| `due_date` | `date` | nullable |
| `is_complete` | `boolean` | NOT NULL, DEFAULT false |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `labels`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `board_id` | `integer` | NOT NULL, FK → boards(id) ON DELETE CASCADE |
| `name` | `varchar(50)` | nullable |
| `color` | `varchar(7)` | NOT NULL |

### `card_labels`
| Column | Type | Constraints |
|---|---|---|
| `card_id` | `integer` | FK → cards(id) ON DELETE CASCADE |
| `label_id` | `integer` | FK → labels(id) ON DELETE CASCADE |
| | | PRIMARY KEY (card_id, label_id) |

### `checklists`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `card_id` | `integer` | NOT NULL, FK → cards(id) ON DELETE CASCADE |
| `title` | `varchar(100)` | NOT NULL, DEFAULT 'Checklist' |
| `position` | `integer` | NOT NULL |

### `checklist_items`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `checklist_id` | `integer` | NOT NULL, FK → checklists(id) ON DELETE CASCADE |
| `content` | `varchar(500)` | NOT NULL |
| `is_checked` | `boolean` | NOT NULL, DEFAULT false |
| `position` | `integer` | NOT NULL |

### `activity_log`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `board_id` | `integer` | NOT NULL, FK → boards(id) ON DELETE CASCADE |
| `card_id` | `integer` | nullable, FK → cards(id) ON DELETE SET NULL |
| `user_id` | `integer` | NOT NULL, FK → users(id) |
| `action` | `varchar(50)` | NOT NULL (e.g., 'card_created', 'card_moved', 'checklist_completed') |
| `details` | `jsonb` | nullable (e.g., `{ "from_list": "Todo", "to_list": "Done" }`) |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

## API Endpoints

### Boards
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/boards` | List user's boards |
| `GET` | `/api/boards/:id` | Get full board (lists + cards + labels) |
| `GET` | `/api/boards/shared/:token` | Get board via share link (read-only) |
| `POST` | `/api/boards` | Create board |
| `PUT` | `/api/boards/:id` | Update board |
| `DELETE` | `/api/boards/:id` | Delete board |
| `POST` | `/api/boards/:id/share` | Generate share token |

### Lists
| Method | Path | Description |
|---|---|---|
| `POST` | `/api/boards/:boardId/lists` | Create list |
| `PUT` | `/api/lists/:id` | Update list (rename) |
| `PUT` | `/api/lists/:id/move` | Reorder list (body: `{ position }`) |
| `DELETE` | `/api/lists/:id` | Delete list + all cards |

### Cards
| Method | Path | Description |
|---|---|---|
| `POST` | `/api/lists/:listId/cards` | Create card |
| `GET` | `/api/cards/:id` | Get card detail (labels, checklists, activity) |
| `PUT` | `/api/cards/:id` | Update card |
| `PUT` | `/api/cards/:id/move` | Move card (body: `{ listId, position }`) |
| `DELETE` | `/api/cards/:id` | Delete card |

### Labels, Checklists
| Method | Path | Description |
|---|---|---|
| `POST` | `/api/boards/:boardId/labels` | Create label |
| `PUT` | `/api/labels/:id` | Update label |
| `DELETE` | `/api/labels/:id` | Delete label |
| `POST` | `/api/cards/:cardId/labels/:labelId` | Assign label to card |
| `DELETE` | `/api/cards/:cardId/labels/:labelId` | Remove label from card |
| `POST` | `/api/cards/:cardId/checklists` | Create checklist |
| `PUT` | `/api/checklists/:id` | Update checklist title |
| `DELETE` | `/api/checklists/:id` | Delete checklist |
| `POST` | `/api/checklists/:checklistId/items` | Add item |
| `PUT` | `/api/checklist-items/:id` | Update item (toggle, rename) |
| `DELETE` | `/api/checklist-items/:id` | Delete item |
| `GET` | `/api/boards/:boardId/activity` | Get activity log |

## Fractional Indexing (Key Pattern)

When moving a card between two others:
```typescript
// Card at position 1.0 and card at position 2.0
// Insert between: new position = (1.0 + 2.0) / 2 = 1.5
// This avoids reindexing all cards

// Edge cases:
// Insert at beginning: new position = firstCard.position / 2
// Insert at end: new position = lastCard.position + 1024
// Positions too close (< 0.001): reindex all cards in that list (1024, 2048, 3072...)
```

## Frontend Components

### Pages
- **`BoardsPage`** — Grid of board cards
- **`BoardPage`** — Full board with lists and cards (main view)

### Components
```
features/
├── boards/
│   ├── components/
│   │   ├── BoardGrid.tsx         # Grid of board thumbnails
│   │   ├── BoardCard.tsx         # Board preview card
│   │   ├── BoardView.tsx         # Full board layout (horizontal scroll)
│   │   ├── BoardHeader.tsx       # Board name, background picker, share button
│   │   ├── BackgroundPicker.tsx  # Color/gradient presets
│   │   └── ShareModal.tsx        # Copy share link
│   └── hooks/
│       └── useBoard.ts
├── lists/
│   ├── components/
│   │   ├── List.tsx              # Single list column
│   │   ├── ListHeader.tsx        # Title (inline editable) + menu
│   │   ├── AddListForm.tsx       # "+ Add list" inline form
│   │   └── ListMenu.tsx          # Delete, copy list
│   └── hooks/
│       └── useLists.ts
├── cards/
│   ├── components/
│   │   ├── CardItem.tsx          # Card in list (compact: title, labels, due, checklist progress)
│   │   ├── CardDetailModal.tsx   # Full card detail overlay
│   │   ├── CardDescription.tsx   # Markdown description with edit toggle
│   │   ├── CardLabels.tsx        # Label pills + add/remove
│   │   ├── CardDueDate.tsx       # Due date picker + overdue badge
│   │   ├── CardChecklist.tsx     # Checklist with progress bar
│   │   ├── CardActivity.tsx      # Activity feed on card
│   │   └── AddCardForm.tsx       # "+ Add card" inline form
│   ├── hooks/
│   │   ├── useCard.ts
│   │   └── useDragAndDrop.ts     # dnd-kit integration
│   └── utils/
│       └── positionUtils.ts      # calculatePosition(), shouldReindex()
```

## Seed Data
- 2 users
- 3 boards: "Personal", "Work Project", "Reading List"
- 4–5 lists per board with varied card counts
- Cards with labels, checklists, due dates
- Activity log entries

---
---

# PROJECT 9: Job Application Tracker

**Folder**: `09-job-tracker/`

## Learning Objectives
- State machine pattern (application lifecycle)
- File uploads with Multer (local storage)
- Knex transactions (moving between stages)
- Dashboard with KPI stats
- Nodemailer email integration
- Timeline / history visualization
- Data export

## Features

1. **Application CRUD** — Company, position, URL, salary range, location (remote/hybrid/onsite), notes
2. **Pipeline stages** — Applied → Phone Screen → Technical Interview → Onsite → Offer → Accepted / Rejected (configurable)
3. **Stage transitions** — Move application between stages with timestamp and optional note
4. **Stage history** — Full timeline of all stage changes per application
5. **Document attachments** — Upload resume, cover letter, PDFs per application (stored locally)
6. **Notes** — Add timestamped notes per application
7. **Dashboard** — Active applications count, by stage, response rate, avg time to offer, weekly activity chart
8. **Email reminders** — Set follow-up reminders (date + email notification via Nodemailer)
9. **Contacts** — Link contacts (recruiters, hiring managers) to applications
10. **Export** — Export all applications as CSV
11. **Tags/Labels** — Tag applications (e.g., "Dream Job", "Backup", "FAANG")

## Database Schema

### `users`
Standard user table

### `pipeline_stages`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `user_id` | `integer` | NOT NULL, FK → users(id) ON DELETE CASCADE |
| `name` | `varchar(50)` | NOT NULL |
| `color` | `varchar(7)` | NOT NULL |
| `sort_order` | `integer` | NOT NULL |
| `is_terminal` | `boolean` | NOT NULL, DEFAULT false (accepted/rejected are terminal) |
| | | UNIQUE (user_id, name) |

### `applications`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `user_id` | `integer` | NOT NULL, FK → users(id) ON DELETE CASCADE |
| `company_name` | `varchar(200)` | NOT NULL |
| `position_title` | `varchar(200)` | NOT NULL |
| `job_url` | `varchar(2000)` | nullable |
| `current_stage_id` | `integer` | NOT NULL, FK → pipeline_stages(id) |
| `salary_min` | `integer` | nullable |
| `salary_max` | `integer` | nullable |
| `salary_currency` | `varchar(3)` | DEFAULT 'USD' |
| `location` | `varchar(200)` | nullable |
| `work_type` | `varchar(20)` | NOT NULL, DEFAULT 'remote', CHECK IN ('remote', 'hybrid', 'onsite') |
| `applied_date` | `date` | NOT NULL |
| `is_archived` | `boolean` | NOT NULL, DEFAULT false |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `stage_history`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `application_id` | `integer` | NOT NULL, FK → applications(id) ON DELETE CASCADE |
| `from_stage_id` | `integer` | nullable, FK → pipeline_stages(id) |
| `to_stage_id` | `integer` | NOT NULL, FK → pipeline_stages(id) |
| `note` | `text` | nullable |
| `transitioned_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `application_notes`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `application_id` | `integer` | NOT NULL, FK → applications(id) ON DELETE CASCADE |
| `content` | `text` | NOT NULL |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `documents`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `application_id` | `integer` | NOT NULL, FK → applications(id) ON DELETE CASCADE |
| `filename` | `varchar(255)` | NOT NULL |
| `original_name` | `varchar(255)` | NOT NULL |
| `mime_type` | `varchar(100)` | NOT NULL |
| `file_size` | `integer` | NOT NULL |
| `file_path` | `varchar(500)` | NOT NULL |
| `document_type` | `varchar(30)` | NOT NULL, CHECK IN ('resume', 'cover_letter', 'portfolio', 'other') |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `contacts`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `user_id` | `integer` | NOT NULL, FK → users(id) ON DELETE CASCADE |
| `name` | `varchar(100)` | NOT NULL |
| `email` | `varchar(255)` | nullable |
| `phone` | `varchar(30)` | nullable |
| `company` | `varchar(200)` | nullable |
| `role` | `varchar(100)` | nullable (e.g., "Technical Recruiter") |
| `notes` | `text` | nullable |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `application_contacts`
| Column | Type | Constraints |
|---|---|---|
| `application_id` | `integer` | FK → applications(id) ON DELETE CASCADE |
| `contact_id` | `integer` | FK → contacts(id) ON DELETE CASCADE |
| | | PRIMARY KEY (application_id, contact_id) |

### `reminders`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `application_id` | `integer` | NOT NULL, FK → applications(id) ON DELETE CASCADE |
| `user_id` | `integer` | NOT NULL, FK → users(id) ON DELETE CASCADE |
| `remind_at` | `timestamp` | NOT NULL |
| `message` | `varchar(500)` | NOT NULL |
| `is_sent` | `boolean` | NOT NULL, DEFAULT false |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `tags`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `user_id` | `integer` | NOT NULL, FK → users(id) ON DELETE CASCADE |
| `name` | `varchar(50)` | NOT NULL |
| `color` | `varchar(7)` | NOT NULL |
| | | UNIQUE (user_id, name) |

### `application_tags`
| Column | Type | Constraints |
|---|---|---|
| `application_id` | `integer` | FK → applications(id) ON DELETE CASCADE |
| `tag_id` | `integer` | FK → tags(id) ON DELETE CASCADE |
| | | PRIMARY KEY (application_id, tag_id) |

## API Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/applications` | List applications (filter by stage, tag, archived, search) |
| `GET` | `/api/applications/:id` | Get application with history, notes, documents, contacts |
| `POST` | `/api/applications` | Create application |
| `PUT` | `/api/applications/:id` | Update application fields |
| `DELETE` | `/api/applications/:id` | Delete application |
| `POST` | `/api/applications/:id/transition` | Move to new stage (body: `{ stageId, note? }`) |
| `PATCH` | `/api/applications/:id/archive` | Toggle archive |
| `GET` | `/api/applications/:id/history` | Get stage history timeline |
| `POST` | `/api/applications/:id/notes` | Add note |
| `PUT` | `/api/notes/:id` | Edit note |
| `DELETE` | `/api/notes/:id` | Delete note |
| `POST` | `/api/applications/:id/documents` | Upload document |
| `GET` | `/api/documents/:id/download` | Download document |
| `DELETE` | `/api/documents/:id` | Delete document |
| `GET` | `/api/contacts` | List user's contacts |
| `POST` | `/api/contacts` | Create contact |
| `PUT` | `/api/contacts/:id` | Update contact |
| `DELETE` | `/api/contacts/:id` | Delete contact |
| `POST` | `/api/applications/:id/contacts/:contactId` | Link contact |
| `DELETE` | `/api/applications/:id/contacts/:contactId` | Unlink contact |
| `GET` | `/api/reminders` | Get upcoming reminders |
| `POST` | `/api/reminders` | Create reminder |
| `DELETE` | `/api/reminders/:id` | Delete reminder |
| `GET` | `/api/pipeline-stages` | Get user's stages |
| `PUT` | `/api/pipeline-stages` | Update stage order/names |
| `GET` | `/api/dashboard/stats` | Get KPI stats |
| `GET` | `/api/dashboard/by-stage` | Applications count by stage |
| `GET` | `/api/dashboard/weekly-activity` | Weekly application activity |
| `GET` | `/api/applications/export` | Export CSV |
| `GET` | `/api/tags` | List tags |
| `POST` | `/api/tags` | Create tag |
| `DELETE` | `/api/tags/:id` | Delete tag |

## Frontend Pages & Components

### Pages
- **`DashboardPage`** — Stats cards, pipeline visualization, charts
- **`ApplicationsPage`** — Table/Kanban toggle view
- **`ApplicationDetailPage`** — Full detail with timeline, notes, docs, contacts
- **`ContactsPage`** — Contact directory
- **`SettingsPage`** — Pipeline stages editor, reminder settings

### Components
```
features/
├── dashboard/
│   ├── components/
│   │   ├── StatsGrid.tsx          # KPI cards (total, active, response rate, avg days)
│   │   ├── PipelineChart.tsx      # Horizontal funnel/bar chart by stage
│   │   ├── WeeklyChart.tsx        # Bar chart of weekly activity
│   │   └── UpcomingReminders.tsx   # Next 5 reminders
├── applications/
│   ├── components/
│   │   ├── ApplicationTable.tsx   # Table view with sortable columns
│   │   ├── ApplicationRow.tsx     # Table row
│   │   ├── ApplicationKanban.tsx  # Kanban view grouped by stage
│   │   ├── ApplicationCard.tsx    # Kanban card (compact)
│   │   ├── ApplicationForm.tsx    # Create/edit form
│   │   ├── ApplicationDetail.tsx  # Full detail layout
│   │   ├── StageTimeline.tsx      # Visual timeline of stage transitions
│   │   ├── StageTransitionModal.tsx # Move to stage + add note
│   │   ├── ViewToggle.tsx         # Table ↔ Kanban toggle
│   │   └── ApplicationFilters.tsx # Stage, tag, work type, search
│   ├── hooks/
│   │   └── useApplications.ts
├── documents/
│   ├── components/
│   │   ├── DocumentList.tsx       # List of attached documents
│   │   ├── DocumentUpload.tsx     # File upload dropzone
│   │   └── DocumentItem.tsx       # File name, type, size, download/delete
│   └── hooks/
│       └── useDocuments.ts
├── notes/
│   ├── components/
│   │   ├── NoteList.tsx           # Chronological notes
│   │   ├── NoteItem.tsx           # Note with edit/delete
│   │   └── NoteForm.tsx           # Add note textarea
├── contacts/
│   ├── components/
│   │   ├── ContactList.tsx
│   │   ├── ContactForm.tsx
│   │   └── ContactPicker.tsx      # Link existing contact to application
├── reminders/
│   ├── components/
│   │   ├── ReminderForm.tsx       # Date picker + message
│   │   └── ReminderList.tsx
├── pipeline/
│   ├── components/
│   │   └── PipelineEditor.tsx     # Drag to reorder stages, rename, set colors
```

## Key Implementation Notes
- **State machine**: `POST /api/applications/:id/transition` should validate that the transition is valid (e.g., can't go from "Applied" to "Accepted" directly — or make it configurable). Use the `stage_history` table to record every transition.
- **File upload**: Use Multer with `diskStorage`, files saved to `server/uploads/`. Limit to 5MB, accept only PDF/DOC/DOCX/PNG/JPG.
- **Transactions**: Stage transitions should be atomic: UPDATE application + INSERT stage_history in a single Knex transaction.
- **Dashboard stats SQL**: Use CTEs for computing response rate (apps that moved past "Applied" / total apps) and average days to offer.

## Seed Data
- 2 users
- Default stages for each user: "Applied", "Phone Screen", "Technical Interview", "Onsite", "Offer", "Accepted", "Rejected"
- 30 applications across all stages
- Stage history for each application (realistic timelines)
- Notes, documents (placeholder files), contacts, reminders
- 5 tags per user

---
---

# PROJECT 10: Inventory Management System

**Folder**: `10-inventory-management/`

## Learning Objectives
- **TypeScript mandatory from here** — strict mode, interfaces for everything
- Database transactions with Knex (multi-table atomic operations)
- Audit trail pattern (every stock change logged)
- Business logic in service layer (not controllers)
- Report generation with SQL window functions (`ROW_NUMBER`, `LAG`, `LEAD`)
- Complex form validation
- Role-based access (admin vs staff)

## Features

1. **Products** — SKU, name, description, category, unit price, cost price, unit of measure, minimum stock level, image URL
2. **Categories** — Product categories with hierarchy (parent/child one level)
3. **Suppliers** — Supplier directory with contact info
4. **Purchase Orders** — Create POs to suppliers, line items with quantities, receive stock
5. **Sales Orders** — Create sales orders, line items, fulfill from stock
6. **Stock Management** — Current stock levels, stock adjustments (manual + from orders), audit trail
7. **Low Stock Alerts** — Products below minimum stock level shown in dashboard alert panel
8. **Reports** — Stock valuation report, stock movement history, top selling products, purchase history by supplier
9. **Dashboard** — Total products, low stock count, pending POs, recent movements, stock value

## Database Schema

### `users`
Standard user table with `role` column: `'admin' | 'staff'`

### `categories`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `name` | `varchar(100)` | NOT NULL |
| `parent_id` | `integer` | nullable, FK → categories(id) ON DELETE SET NULL |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `suppliers`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `name` | `varchar(200)` | NOT NULL |
| `contact_name` | `varchar(100)` | nullable |
| `email` | `varchar(255)` | nullable |
| `phone` | `varchar(30)` | nullable |
| `address` | `text` | nullable |
| `notes` | `text` | nullable |
| `is_active` | `boolean` | NOT NULL, DEFAULT true |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `products`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `sku` | `varchar(50)` | NOT NULL, UNIQUE |
| `name` | `varchar(200)` | NOT NULL |
| `description` | `text` | nullable |
| `category_id` | `integer` | nullable, FK → categories(id) ON DELETE SET NULL |
| `supplier_id` | `integer` | nullable, FK → suppliers(id) ON DELETE SET NULL |
| `unit_price` | `decimal(10,2)` | NOT NULL, CHECK >= 0 |
| `cost_price` | `decimal(10,2)` | NOT NULL, CHECK >= 0 |
| `unit_of_measure` | `varchar(20)` | NOT NULL, DEFAULT 'unit' (unit, kg, liter, box, etc.) |
| `current_stock` | `integer` | NOT NULL, DEFAULT 0 |
| `min_stock_level` | `integer` | NOT NULL, DEFAULT 0 |
| `image_url` | `varchar(500)` | nullable |
| `is_active` | `boolean` | NOT NULL, DEFAULT true |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `purchase_orders`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `order_number` | `varchar(20)` | NOT NULL, UNIQUE (auto: PO-0001) |
| `supplier_id` | `integer` | NOT NULL, FK → suppliers(id) |
| `user_id` | `integer` | NOT NULL, FK → users(id) |
| `status` | `varchar(20)` | NOT NULL, DEFAULT 'draft', CHECK IN ('draft', 'submitted', 'partial', 'received', 'cancelled') |
| `total_amount` | `decimal(12,2)` | NOT NULL, DEFAULT 0 |
| `notes` | `text` | nullable |
| `order_date` | `date` | NOT NULL |
| `expected_date` | `date` | nullable |
| `received_date` | `date` | nullable |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `purchase_order_items`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `purchase_order_id` | `integer` | NOT NULL, FK → purchase_orders(id) ON DELETE CASCADE |
| `product_id` | `integer` | NOT NULL, FK → products(id) |
| `quantity_ordered` | `integer` | NOT NULL, CHECK > 0 |
| `quantity_received` | `integer` | NOT NULL, DEFAULT 0 |
| `unit_cost` | `decimal(10,2)` | NOT NULL |
| `line_total` | `decimal(12,2)` | NOT NULL |

### `sales_orders`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `order_number` | `varchar(20)` | NOT NULL, UNIQUE (auto: SO-0001) |
| `customer_name` | `varchar(200)` | NOT NULL |
| `customer_email` | `varchar(255)` | nullable |
| `user_id` | `integer` | NOT NULL, FK → users(id) |
| `status` | `varchar(20)` | NOT NULL, DEFAULT 'pending', CHECK IN ('pending', 'confirmed', 'shipped', 'delivered', 'cancelled') |
| `total_amount` | `decimal(12,2)` | NOT NULL, DEFAULT 0 |
| `notes` | `text` | nullable |
| `order_date` | `date` | NOT NULL |
| `shipped_date` | `date` | nullable |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `sales_order_items`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `sales_order_id` | `integer` | NOT NULL, FK → sales_orders(id) ON DELETE CASCADE |
| `product_id` | `integer` | NOT NULL, FK → products(id) |
| `quantity` | `integer` | NOT NULL, CHECK > 0 |
| `unit_price` | `decimal(10,2)` | NOT NULL |
| `line_total` | `decimal(12,2)` | NOT NULL |

### `stock_movements`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `product_id` | `integer` | NOT NULL, FK → products(id) |
| `user_id` | `integer` | NOT NULL, FK → users(id) |
| `movement_type` | `varchar(20)` | NOT NULL, CHECK IN ('purchase_in', 'sale_out', 'adjustment', 'return_in', 'return_out') |
| `quantity` | `integer` | NOT NULL (positive = in, negative = out) |
| `stock_before` | `integer` | NOT NULL |
| `stock_after` | `integer` | NOT NULL |
| `reference_type` | `varchar(20)` | nullable ('purchase_order', 'sales_order', 'manual') |
| `reference_id` | `integer` | nullable |
| `reason` | `text` | nullable |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

## API Endpoints

### Products
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/products` | List products (paginated, filter by category, low stock, search) |
| `GET` | `/api/products/:id` | Get product with stock movements |
| `POST` | `/api/products` | Create product (admin) |
| `PUT` | `/api/products/:id` | Update product (admin) |
| `DELETE` | `/api/products/:id` | Soft deactivate product (admin) |
| `POST` | `/api/products/:id/adjust-stock` | Manual stock adjustment |
| `GET` | `/api/products/low-stock` | Products below minimum stock |

### Purchase Orders
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/purchase-orders` | List POs (filter by status, supplier) |
| `GET` | `/api/purchase-orders/:id` | Get PO with line items |
| `POST` | `/api/purchase-orders` | Create PO with line items (admin) |
| `PUT` | `/api/purchase-orders/:id` | Update draft PO (admin) |
| `POST` | `/api/purchase-orders/:id/submit` | Submit PO (draft → submitted) |
| `POST` | `/api/purchase-orders/:id/receive` | Receive stock (body: items with quantities received) |
| `POST` | `/api/purchase-orders/:id/cancel` | Cancel PO |

### Sales Orders
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/sales-orders` | List SOs |
| `GET` | `/api/sales-orders/:id` | Get SO with line items |
| `POST` | `/api/sales-orders` | Create SO (validates stock available) |
| `PUT` | `/api/sales-orders/:id` | Update pending SO |
| `POST` | `/api/sales-orders/:id/confirm` | Confirm (deducts stock) |
| `POST` | `/api/sales-orders/:id/ship` | Mark shipped |
| `POST` | `/api/sales-orders/:id/cancel` | Cancel (restores stock) |

### Others
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/categories` | List categories |
| `POST` | `/api/categories` | Create category (admin) |
| `GET` | `/api/suppliers` | List suppliers |
| `POST` | `/api/suppliers` | Create supplier (admin) |
| `PUT` | `/api/suppliers/:id` | Update supplier |
| `GET` | `/api/stock-movements` | List movements (filter by product, type, date range) |
| `GET` | `/api/reports/stock-valuation` | Stock value report |
| `GET` | `/api/reports/movement-summary` | Movement summary by product |
| `GET` | `/api/reports/top-selling` | Top selling products |
| `GET` | `/api/reports/purchase-by-supplier` | Purchase totals by supplier |
| `GET` | `/api/dashboard` | Dashboard summary data |

## Frontend Pages & Components

### Pages
- **`DashboardPage`** — KPIs, low stock alerts, recent activity, charts
- **`ProductsPage`** — Product catalog with filters
- **`ProductDetailPage`** — Product info + stock history
- **`PurchaseOrdersPage`** — PO list
- **`PurchaseOrderDetailPage`** — PO detail with receive workflow
- **`SalesOrdersPage`** — SO list
- **`SalesOrderDetailPage`** — SO detail
- **`SuppliersPage`** — Supplier directory
- **`ReportsPage`** — Report selection and display
- **`CategoriesPage`** — Category management

### Components
```
features/
├── products/
│   ├── components/
│   │   ├── ProductTable.tsx
│   │   ├── ProductForm.tsx
│   │   ├── ProductDetail.tsx
│   │   ├── StockAdjustmentModal.tsx
│   │   ├── LowStockAlert.tsx
│   │   └── StockLevelBadge.tsx      # Green/yellow/red based on min level
├── orders/
│   ├── components/
│   │   ├── PurchaseOrderForm.tsx     # Dynamic line items (add/remove products)
│   │   ├── PurchaseOrderDetail.tsx
│   │   ├── ReceiveStockForm.tsx      # Enter received quantities per item
│   │   ├── SalesOrderForm.tsx        # With stock validation
│   │   ├── SalesOrderDetail.tsx
│   │   ├── OrderStatusBadge.tsx
│   │   └── OrderTimeline.tsx         # Status transitions
│   ├── hooks/
│   │   ├── usePurchaseOrders.ts
│   │   └── useSalesOrders.ts
├── stock/
│   ├── components/
│   │   ├── StockMovementTable.tsx
│   │   └── StockMovementRow.tsx
├── reports/
│   ├── components/
│   │   ├── StockValuationReport.tsx  # Table: product, qty, cost, total value
│   │   ├── MovementSummaryChart.tsx  # In/out by month
│   │   ├── TopSellingChart.tsx       # Bar chart
│   │   └── SupplierPurchaseReport.tsx
├── suppliers/
│   ├── components/
│   │   ├── SupplierTable.tsx
│   │   └── SupplierForm.tsx
├── dashboard/
│   ├── components/
│   │   ├── DashboardStats.tsx        # Total products, stock value, pending POs, low stock count
│   │   ├── LowStockPanel.tsx         # List of products below min
│   │   ├── RecentMovements.tsx       # Last 10 stock movements
│   │   └── OrdersChart.tsx           # POs and SOs by month
```

## Key Implementation Notes
- **Receiving stock** must be a Knex transaction: update `purchase_order_items.quantity_received`, update `purchase_orders.status`, update `products.current_stock`, insert `stock_movements`
- **Sales order confirmation** must check stock availability and deduct atomically
- **Order numbers** are auto-generated: `PO-${String(count + 1).padStart(4, '0')}`
- **Window functions for reports**: Use `LAG()` to show stock level change over time

## Seed Data
- 2 users (1 admin, 1 staff)
- 8 categories
- 5 suppliers
- 40 products with varied stock levels (some below minimum)
- 10 purchase orders in various statuses
- 8 sales orders in various statuses
- 100+ stock movement records

---
---

# PROJECT 11: Poll / Survey Builder

**Folder**: `11-survey-builder/`

## Learning Objectives
- Dynamic form generation from a schema/config
- Complex nested CRUD (survey → questions → options)
- JSON column usage in PostgreSQL (`jsonb` for question config)
- Complex INSERT operations (batch inserts)
- Aggregated results visualization
- Public vs authenticated routes

## Features

1. **Survey CRUD** — Title, description, status (draft/active/closed), start/end dates
2. **Question types** — Text (short/long), multiple choice (single/multi select), rating (1–5 or 1–10), yes/no, number, date, matrix (rows × columns)
3. **Question builder** — Drag to reorder questions, add/remove options for MC, configure required/optional
4. **Survey distribution** — Generate public link, optional access code
5. **Response collection** — Anonymous respondents fill out the survey via public link
6. **Results dashboard** — Per-question charts and statistics (bar chart for MC, average for rating, word cloud concept for text)
7. **Export responses** — CSV export of all responses
8. **Survey templates** — Save/load surveys as templates
9. **Response limits** — Max responses allowed, close after limit
10. **Question logic** — Simple skip logic (if answer to Q1 = X, skip to Q5) — stretch goal

## Database Schema

### `users`
Standard user table

### `surveys`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `user_id` | `integer` | NOT NULL, FK → users(id) ON DELETE CASCADE |
| `title` | `varchar(255)` | NOT NULL |
| `description` | `text` | nullable |
| `status` | `varchar(20)` | NOT NULL, DEFAULT 'draft', CHECK IN ('draft', 'active', 'closed') |
| `public_token` | `varchar(64)` | UNIQUE |
| `access_code` | `varchar(20)` | nullable |
| `start_date` | `timestamp` | nullable |
| `end_date` | `timestamp` | nullable |
| `max_responses` | `integer` | nullable |
| `response_count` | `integer` | NOT NULL, DEFAULT 0 |
| `is_template` | `boolean` | NOT NULL, DEFAULT false |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `questions`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `survey_id` | `integer` | NOT NULL, FK → surveys(id) ON DELETE CASCADE |
| `question_type` | `varchar(20)` | NOT NULL, CHECK IN ('short_text', 'long_text', 'single_choice', 'multi_choice', 'rating', 'yes_no', 'number', 'date', 'matrix') |
| `title` | `varchar(500)` | NOT NULL |
| `description` | `text` | nullable |
| `is_required` | `boolean` | NOT NULL, DEFAULT false |
| `sort_order` | `integer` | NOT NULL |
| `config` | `jsonb` | nullable (type-specific config, see below) |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

**Config JSONB examples:**
```json
// rating
{ "min": 1, "max": 5, "labels": { "1": "Poor", "5": "Excellent" } }

// matrix
{ "rows": ["Price", "Quality", "Service"], "columns": ["Poor", "Fair", "Good", "Excellent"] }

// number
{ "min": 0, "max": 100, "step": 1 }
```

### `question_options`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `question_id` | `integer` | NOT NULL, FK → questions(id) ON DELETE CASCADE |
| `label` | `varchar(255)` | NOT NULL |
| `sort_order` | `integer` | NOT NULL |

### `responses`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `survey_id` | `integer` | NOT NULL, FK → surveys(id) ON DELETE CASCADE |
| `respondent_ip` | `varchar(45)` | nullable |
| `started_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `completed_at` | `timestamp` | nullable |

### `response_answers`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `response_id` | `integer` | NOT NULL, FK → responses(id) ON DELETE CASCADE |
| `question_id` | `integer` | NOT NULL, FK → questions(id) ON DELETE CASCADE |
| `answer_text` | `text` | nullable (for text, number, date) |
| `selected_option_id` | `integer` | nullable, FK → question_options(id) (for single choice) |
| `selected_option_ids` | `integer[]` | nullable (for multi choice — PostgreSQL array) |
| `rating_value` | `integer` | nullable (for rating) |
| `matrix_answers` | `jsonb` | nullable (for matrix: `{ "Price": "Good", "Quality": "Excellent" }`) |

## API Endpoints

### Surveys (authenticated)
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/surveys` | List user's surveys |
| `GET` | `/api/surveys/:id` | Get survey with questions + options |
| `POST` | `/api/surveys` | Create survey |
| `PUT` | `/api/surveys/:id` | Update survey metadata |
| `DELETE` | `/api/surveys/:id` | Delete survey |
| `PATCH` | `/api/surveys/:id/activate` | Activate survey (generates public token) |
| `PATCH` | `/api/surveys/:id/close` | Close survey |
| `GET` | `/api/surveys/:id/results` | Get aggregated results |
| `GET` | `/api/surveys/:id/responses` | Get raw responses (paginated) |
| `GET` | `/api/surveys/:id/export` | Export responses as CSV |
| `POST` | `/api/surveys/:id/duplicate` | Duplicate as new survey |

### Questions (authenticated)
| Method | Path | Description |
|---|---|---|
| `POST` | `/api/surveys/:surveyId/questions` | Add question |
| `PUT` | `/api/questions/:id` | Update question + options |
| `DELETE` | `/api/questions/:id` | Delete question |
| `PUT` | `/api/surveys/:surveyId/questions/reorder` | Reorder questions (body: `{ questionIds: [3,1,2] }`) |

### Public survey (no auth)
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/public/surveys/:token` | Get survey for respondent |
| `POST` | `/api/public/surveys/:token/responses` | Submit response |
| `POST` | `/api/public/surveys/:token/verify` | Verify access code (if required) |

## Frontend Pages & Components

### Pages
- **`SurveysPage`** — List of user's surveys with stats
- **`SurveyBuilderPage`** — Full question builder UI
- **`SurveyResultsPage`** — Aggregated results with charts
- **`SurveyResponsesPage`** — Raw responses table
- **`PublicSurveyPage`** — The public-facing survey form (no nav, clean UI)
- **`SurveyThankYouPage`** — Post-submission thank you

### Components
```
features/
├── surveys/
│   ├── components/
│   │   ├── SurveyList.tsx
│   │   ├── SurveyCard.tsx          # Name, status, response count, dates
│   │   ├── SurveyForm.tsx          # Title, description, settings
│   │   ├── SurveyShareModal.tsx    # Public link + access code
│   │   └── SurveyStatusBadge.tsx
├── builder/
│   ├── components/
│   │   ├── QuestionBuilder.tsx     # Full builder interface
│   │   ├── QuestionCard.tsx        # Single question in builder (drag handle, type icon)
│   │   ├── QuestionEditor.tsx      # Edit question title, type, options, required
│   │   ├── OptionEditor.tsx        # Add/remove/reorder MC options
│   │   ├── QuestionTypeSelector.tsx # Dropdown/grid to pick question type
│   │   ├── MatrixEditor.tsx        # Row/column editors for matrix type
│   │   ├── QuestionPreview.tsx     # Live preview of what respondent sees
│   │   └── AddQuestionButton.tsx
│   └── hooks/
│       └── useSurveyBuilder.ts     # Manages question array state
├── respondent/
│   ├── components/
│   │   ├── SurveyRenderer.tsx      # Renders full survey from question data
│   │   ├── QuestionRenderer.tsx    # Switch on question type → appropriate input
│   │   ├── TextQuestion.tsx
│   │   ├── ChoiceQuestion.tsx      # Radio (single) or Checkbox (multi)
│   │   ├── RatingQuestion.tsx      # Star or number rating
│   │   ├── MatrixQuestion.tsx      # Grid of radio buttons
│   │   ├── DateQuestion.tsx
│   │   ├── NumberQuestion.tsx
│   │   └── AccessCodeModal.tsx     # Enter code to access survey
│   └── hooks/
│       └── useSurveyResponse.ts    # Manages answer state + submission
├── results/
│   ├── components/
│   │   ├── ResultsSummary.tsx      # Total responses, completion rate, avg time
│   │   ├── QuestionResult.tsx      # Per-question result (delegates to type-specific)
│   │   ├── ChoiceResultChart.tsx   # Horizontal bar chart
│   │   ├── RatingResultChart.tsx   # Distribution + average
│   │   ├── TextResponseList.tsx    # Paginated list of text answers
│   │   ├── MatrixResultTable.tsx   # Heat-map style table
│   │   └── ResponsesTable.tsx      # Raw data table, sortable
│   └── hooks/
│       └── useResults.ts
```

## Seed Data
- 2 users
- 5 surveys (1 draft, 2 active, 2 closed)
- Each survey has 5–10 questions of varied types
- 20–50 responses per active/closed survey

---
---

# PROJECT 12: Multi-User Chat App (HTTP Polling)

**Folder**: `12-chat-app/`

## Learning Objectives
- Long-polling pattern (simulated real-time without WebSockets)
- Conversation/channel data modeling
- Cursor-based pagination (for message history)
- Presence tracking (online/offline via heartbeat)
- React Query for polling intervals
- Complex real-time-like UI updates

## Features

1. **Direct messages** — 1:1 conversations between users
2. **Group chats** — Create groups, add/remove members, group name and avatar
3. **Message history** — Infinite scroll (cursor-based pagination, oldest first)
4. **Typing indicators** — Polling-based: user sends "typing" heartbeat, others see "X is typing..."
5. **Read receipts** — Track last read message per user per conversation
6. **User presence** — Online/offline/away status via heartbeat polling (ping every 30s)
7. **Emoji reactions** — React to messages with emoji
8. **Message editing/deletion** — Edit own messages (show "edited" label), delete own messages
9. **Unread counts** — Badge showing unread message count per conversation
10. **Search messages** — Search within a conversation or across all conversations

## Database Schema

### `users`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `username` | `varchar(50)` | NOT NULL, UNIQUE |
| `email` | `varchar(255)` | NOT NULL, UNIQUE |
| `password_hash` | `varchar(255)` | NOT NULL |
| `display_name` | `varchar(100)` | NOT NULL |
| `avatar_url` | `varchar(500)` | nullable |
| `status` | `varchar(20)` | NOT NULL, DEFAULT 'offline', CHECK IN ('online', 'offline', 'away') |
| `last_seen_at` | `timestamp` | nullable |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `conversations`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `type` | `varchar(10)` | NOT NULL, CHECK IN ('direct', 'group') |
| `name` | `varchar(100)` | nullable (only for groups) |
| `avatar_url` | `varchar(500)` | nullable (only for groups) |
| `created_by` | `integer` | nullable, FK → users(id) |
| `last_message_at` | `timestamp` | nullable (for sorting conversations) |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `conversation_members`
| Column | Type | Constraints |
|---|---|---|
| `conversation_id` | `integer` | FK → conversations(id) ON DELETE CASCADE |
| `user_id` | `integer` | FK → users(id) ON DELETE CASCADE |
| `role` | `varchar(20)` | NOT NULL, DEFAULT 'member', CHECK IN ('admin', 'member') |
| `last_read_message_id` | `integer` | nullable, FK → messages(id) |
| `joined_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| | | PRIMARY KEY (conversation_id, user_id) |

### `messages`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `conversation_id` | `integer` | NOT NULL, FK → conversations(id) ON DELETE CASCADE |
| `user_id` | `integer` | NOT NULL, FK → users(id) |
| `content` | `text` | NOT NULL |
| `is_edited` | `boolean` | NOT NULL, DEFAULT false |
| `is_deleted` | `boolean` | NOT NULL, DEFAULT false |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

**Index**: `(conversation_id, created_at)` for message pagination

### `reactions`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `message_id` | `integer` | NOT NULL, FK → messages(id) ON DELETE CASCADE |
| `user_id` | `integer` | NOT NULL, FK → users(id) ON DELETE CASCADE |
| `emoji` | `varchar(10)` | NOT NULL |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| | | UNIQUE (message_id, user_id, emoji) |

### `typing_indicators`
| Column | Type | Constraints |
|---|---|---|
| `user_id` | `integer` | FK → users(id) ON DELETE CASCADE |
| `conversation_id` | `integer` | FK → conversations(id) ON DELETE CASCADE |
| `started_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| | | PRIMARY KEY (user_id, conversation_id) |

## API Endpoints

### Conversations
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/conversations` | List user's conversations (with last message + unread count) |
| `POST` | `/api/conversations/direct` | Start/get DM with user (body: `{ userId }`) |
| `POST` | `/api/conversations/group` | Create group (body: `{ name, memberIds }`) |
| `PUT` | `/api/conversations/:id` | Update group name/avatar |
| `POST` | `/api/conversations/:id/members` | Add member to group |
| `DELETE` | `/api/conversations/:id/members/:userId` | Remove member |
| `DELETE` | `/api/conversations/:id/leave` | Leave group |

### Messages
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/conversations/:id/messages` | Get messages (cursor pagination: `?before=messageId&limit=30`) |
| `POST` | `/api/conversations/:id/messages` | Send message |
| `PUT` | `/api/messages/:id` | Edit message (own only) |
| `DELETE` | `/api/messages/:id` | Delete message (own only, soft delete) |
| `GET` | `/api/conversations/:id/messages/new` | Poll: get messages after cursor (`?after=messageId`) |
| `GET` | `/api/messages/search` | Search messages (`?q=keyword&conversationId=optional`) |

### Reactions
| Method | Path | Description |
|---|---|---|
| `POST` | `/api/messages/:id/reactions` | Add reaction (body: `{ emoji }`) |
| `DELETE` | `/api/messages/:id/reactions/:emoji` | Remove reaction |

### Presence & Typing
| Method | Path | Description |
|---|---|---|
| `POST` | `/api/presence/heartbeat` | Update user online status (call every 30s) |
| `GET` | `/api/presence/status` | Get online status of user's contacts |
| `POST` | `/api/conversations/:id/typing` | Signal typing (upsert typing indicator) |
| `GET` | `/api/conversations/:id/typing` | Get who's typing |
| `POST` | `/api/conversations/:id/read` | Mark conversation read (body: `{ messageId }`) |

## Polling Strategy

```typescript
// Frontend polling setup with React Query
const { data: newMessages } = useQuery({
  queryKey: ['messages', conversationId, 'poll'],
  queryFn: () => api.getNewMessages(conversationId, lastMessageId),
  refetchInterval: 2000, // Poll every 2 seconds for active conversation
  enabled: !!conversationId,
});

const { data: conversations } = useQuery({
  queryKey: ['conversations'],
  queryFn: () => api.getConversations(),
  refetchInterval: 5000, // Poll every 5 seconds for conversation list
});

// Heartbeat for presence
useEffect(() => {
  const interval = setInterval(() => api.sendHeartbeat(), 30000);
  return () => clearInterval(interval);
}, []);
```

## Frontend Pages & Components

### Layout
- **2-panel layout**: Conversation sidebar | Chat area

### Components
```
features/
├── conversations/
│   ├── components/
│   │   ├── ConversationList.tsx       # Sidebar list sorted by last message
│   │   ├── ConversationItem.tsx       # Avatar, name, last message preview, unread badge, time
│   │   ├── ConversationHeader.tsx     # Name, members, group settings
│   │   ├── CreateConversationModal.tsx # Start DM or create group
│   │   ├── GroupSettingsModal.tsx      # Add/remove members, rename
│   │   └── UnreadBadge.tsx
│   └── hooks/
│       └── useConversations.ts
├── messages/
│   ├── components/
│   │   ├── MessageArea.tsx            # Scrollable message container + infinite scroll
│   │   ├── MessageBubble.tsx          # Single message (avatar, name, content, time, reactions)
│   │   ├── MessageInput.tsx           # Text input + send button + emoji picker trigger
│   │   ├── MessageActions.tsx         # Edit, delete, react (hover menu)
│   │   ├── EditMessageForm.tsx        # Inline edit mode
│   │   ├── DateDivider.tsx            # "January 15, 2025" between message groups
│   │   ├── TypingIndicator.tsx        # "Alice is typing..."
│   │   ├── EmojiPicker.tsx            # Grid of common emojis
│   │   ├── ReactionBar.tsx            # Reactions shown below message
│   │   └── SearchMessages.tsx         # Search within conversation
│   └── hooks/
│       ├── useMessages.ts             # Fetch + poll for new messages
│       ├── useTypingIndicator.ts      # Send typing signals on input change
│       └── useInfiniteScroll.ts       # Load older messages on scroll up
├── presence/
│   ├── components/
│   │   ├── OnlineStatus.tsx           # Green/gray dot
│   │   └── LastSeen.tsx               # "Last seen 5 minutes ago"
│   └── hooks/
│       └── usePresence.ts             # Heartbeat + status polling
├── users/
│   ├── components/
│   │   ├── UserAvatar.tsx             # Avatar with online indicator
│   │   ├── UserList.tsx               # For starting new conversations
│   │   └── UserSearch.tsx
```

## Key Implementation Notes
- **Cursor-based pagination**: Messages loaded with `?before=messageId&limit=30`. No offset-based pagination (it breaks with new messages being added).
- **Unread count**: Computed as `COUNT messages WHERE id > last_read_message_id` per conversation per user.
- **Typing cleanup**: Server-side job or query filter: typing indicators older than 5s are considered stale.
- **DM deduplication**: When creating a DM, first check if a conversation already exists between the two users.

## Seed Data
- 5 users
- 3 DM conversations with 20–50 messages each
- 2 group chats with 3–4 members each, 30–80 messages
- Some reactions, varied timestamps

---
---

# PROJECT 13: E-Commerce Storefront

**Folder**: `13-ecommerce-storefront/`

## Learning Objectives
- Shopping cart patterns (guest cart in localStorage, merge on login)
- Product catalog with faceted filtering (SQL)
- Checkout flow as a multi-step state machine
- Admin panel with separate routes/layout
- Image gallery component
- Price formatting and calculation
- Role-based views (admin sees different UI)

## Features

1. **Product catalog** — Grid view with image, name, price, category, rating
2. **Category navigation** — Sidebar or top nav with categories, breadcrumbs
3. **Product detail** — Image gallery, description, specs, related products, reviews
4. **Faceted filtering** — By category, price range, rating, in-stock only, sort options
5. **Shopping cart** — Add/remove items, adjust quantity, persists in localStorage for guests, syncs to DB for logged-in users
6. **Checkout flow** — Shipping address → Shipping method → Payment (mock) → Review → Place order
7. **Order history** — Logged-in users see past orders with status
8. **Reviews & ratings** — Leave a rating (1–5) and review text on purchased products
9. **Admin panel** — Product CRUD, order management (update status), basic dashboard
10. **Wishlist** — Save products for later

## Database Schema

### `users`
Standard user table with `role: 'customer' | 'admin'`

### `categories`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `name` | `varchar(100)` | NOT NULL |
| `slug` | `varchar(100)` | NOT NULL, UNIQUE |
| `parent_id` | `integer` | nullable, FK → categories(id) |
| `image_url` | `varchar(500)` | nullable |
| `sort_order` | `integer` | NOT NULL, DEFAULT 0 |

### `products`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `name` | `varchar(255)` | NOT NULL |
| `slug` | `varchar(300)` | NOT NULL, UNIQUE |
| `description` | `text` | nullable |
| `short_description` | `varchar(500)` | nullable |
| `price` | `decimal(10,2)` | NOT NULL |
| `compare_at_price` | `decimal(10,2)` | nullable (original price for "sale" display) |
| `cost_price` | `decimal(10,2)` | nullable |
| `sku` | `varchar(50)` | NOT NULL, UNIQUE |
| `category_id` | `integer` | nullable, FK → categories(id) |
| `stock_quantity` | `integer` | NOT NULL, DEFAULT 0 |
| `is_active` | `boolean` | NOT NULL, DEFAULT true |
| `avg_rating` | `decimal(2,1)` | NOT NULL, DEFAULT 0 |
| `review_count` | `integer` | NOT NULL, DEFAULT 0 |
| `weight` | `decimal(8,2)` | nullable (for shipping calc) |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `product_images`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `product_id` | `integer` | NOT NULL, FK → products(id) ON DELETE CASCADE |
| `url` | `varchar(500)` | NOT NULL |
| `alt_text` | `varchar(200)` | nullable |
| `sort_order` | `integer` | NOT NULL, DEFAULT 0 |
| `is_primary` | `boolean` | NOT NULL, DEFAULT false |

### `carts`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `user_id` | `integer` | nullable, FK → users(id) ON DELETE CASCADE, UNIQUE |
| `session_id` | `varchar(100)` | nullable, UNIQUE (for guest carts) |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `cart_items`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `cart_id` | `integer` | NOT NULL, FK → carts(id) ON DELETE CASCADE |
| `product_id` | `integer` | NOT NULL, FK → products(id) |
| `quantity` | `integer` | NOT NULL, CHECK > 0 |
| `unit_price` | `decimal(10,2)` | NOT NULL (price at time of adding) |
| | | UNIQUE (cart_id, product_id) |

### `addresses`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `user_id` | `integer` | NOT NULL, FK → users(id) ON DELETE CASCADE |
| `label` | `varchar(50)` | nullable ('Home', 'Work') |
| `full_name` | `varchar(200)` | NOT NULL |
| `street_line_1` | `varchar(255)` | NOT NULL |
| `street_line_2` | `varchar(255)` | nullable |
| `city` | `varchar(100)` | NOT NULL |
| `state` | `varchar(100)` | NOT NULL |
| `zip_code` | `varchar(20)` | NOT NULL |
| `country` | `varchar(100)` | NOT NULL, DEFAULT 'US' |
| `phone` | `varchar(30)` | nullable |
| `is_default` | `boolean` | NOT NULL, DEFAULT false |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `orders`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `order_number` | `varchar(20)` | NOT NULL, UNIQUE |
| `user_id` | `integer` | NOT NULL, FK → users(id) |
| `status` | `varchar(20)` | NOT NULL, DEFAULT 'pending', CHECK IN ('pending', 'confirmed', 'processing', 'shipped', 'delivered', 'cancelled') |
| `subtotal` | `decimal(10,2)` | NOT NULL |
| `shipping_cost` | `decimal(10,2)` | NOT NULL, DEFAULT 0 |
| `tax_amount` | `decimal(10,2)` | NOT NULL, DEFAULT 0 |
| `total` | `decimal(10,2)` | NOT NULL |
| `shipping_address` | `jsonb` | NOT NULL (snapshot of address at time of order) |
| `shipping_method` | `varchar(50)` | NOT NULL |
| `payment_method` | `varchar(20)` | NOT NULL, DEFAULT 'mock_card' |
| `payment_status` | `varchar(20)` | NOT NULL, DEFAULT 'paid' |
| `notes` | `text` | nullable |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `order_items`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `order_id` | `integer` | NOT NULL, FK → orders(id) ON DELETE CASCADE |
| `product_id` | `integer` | NOT NULL, FK → products(id) |
| `product_name` | `varchar(255)` | NOT NULL (snapshot) |
| `quantity` | `integer` | NOT NULL |
| `unit_price` | `decimal(10,2)` | NOT NULL |
| `line_total` | `decimal(10,2)` | NOT NULL |

### `reviews`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `product_id` | `integer` | NOT NULL, FK → products(id) ON DELETE CASCADE |
| `user_id` | `integer` | NOT NULL, FK → users(id) ON DELETE CASCADE |
| `rating` | `integer` | NOT NULL, CHECK BETWEEN 1 AND 5 |
| `title` | `varchar(200)` | nullable |
| `content` | `text` | nullable |
| `is_verified_purchase` | `boolean` | NOT NULL, DEFAULT false |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| | | UNIQUE (product_id, user_id) |

### `wishlists`
| Column | Type | Constraints |
|---|---|---|
| `user_id` | `integer` | FK → users(id) ON DELETE CASCADE |
| `product_id` | `integer` | FK → products(id) ON DELETE CASCADE |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| | | PRIMARY KEY (user_id, product_id) |

## API Endpoints

### Public (Storefront)
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/products` | List products (paginated, filter, sort) |
| `GET` | `/api/products/:slug` | Get product detail |
| `GET` | `/api/products/:id/reviews` | Get product reviews |
| `GET` | `/api/categories` | List categories tree |
| `GET` | `/api/categories/:slug/products` | Products by category |

### Cart
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/cart` | Get current cart |
| `POST` | `/api/cart/items` | Add item to cart |
| `PUT` | `/api/cart/items/:productId` | Update quantity |
| `DELETE` | `/api/cart/items/:productId` | Remove item |
| `POST` | `/api/cart/merge` | Merge guest cart into user cart (on login) |

### Checkout & Orders (authenticated)
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/addresses` | Get user addresses |
| `POST` | `/api/addresses` | Create address |
| `PUT` | `/api/addresses/:id` | Update address |
| `DELETE` | `/api/addresses/:id` | Delete address |
| `POST` | `/api/checkout` | Place order (body: `{ addressId, shippingMethod, paymentMethod }`) |
| `GET` | `/api/orders` | Get user's order history |
| `GET` | `/api/orders/:id` | Get order detail |
| `POST` | `/api/products/:id/reviews` | Leave review (must have purchased) |
| `GET` | `/api/wishlist` | Get wishlist |
| `POST` | `/api/wishlist/:productId` | Add to wishlist |
| `DELETE` | `/api/wishlist/:productId` | Remove from wishlist |

### Admin
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/admin/products` | List all products |
| `POST` | `/api/admin/products` | Create product |
| `PUT` | `/api/admin/products/:id` | Update product |
| `DELETE` | `/api/admin/products/:id` | Deactivate product |
| `GET` | `/api/admin/orders` | List all orders |
| `PUT` | `/api/admin/orders/:id/status` | Update order status |
| `GET` | `/api/admin/dashboard` | Dashboard stats |

## Frontend Pages & Components

### Storefront Pages
- **`HomePage`** — Featured products, categories, hero banner
- **`ProductListPage`** — Grid + sidebar filters
- **`ProductDetailPage`** — Full product display
- **`CartPage`** — Cart contents + summary
- **`CheckoutPage`** — Multi-step checkout
- **`OrderHistoryPage`** — Past orders
- **`OrderDetailPage`** — Single order detail
- **`WishlistPage`** — Saved products

### Admin Pages
- **`AdminDashboardPage`** — Stats, recent orders
- **`AdminProductsPage`** — Product CRUD table
- **`AdminOrdersPage`** — Order management

### Component Tree (abbreviated)
```
features/
├── catalog/
│   ├── ProductGrid, ProductCard, ProductDetail, ImageGallery
│   ├── CategoryNav, PriceRangeSlider, FilterSidebar, SortSelect
│   └── StarRating, ReviewList, ReviewForm, RelatedProducts
├── cart/
│   ├── CartDrawer, CartItem, CartSummary, QuantitySelector
│   └── hooks: useCart (localStorage + API sync)
├── checkout/
│   ├── CheckoutStepper, AddressForm, AddressSelector
│   ├── ShippingMethodSelector, PaymentForm (mock), OrderReview
│   └── hooks: useCheckout
├── orders/
│   ├── OrderList, OrderCard, OrderDetail, OrderStatusBadge, OrderTimeline
├── admin/
│   ├── AdminLayout, AdminNav, AdminProductForm, AdminOrderTable
│   ├── AdminDashboardStats, AdminOrderDetail
```

## Key Implementation Notes
- **Guest cart**: Stored in `localStorage`. On login, POST to `/api/cart/merge` which combines guest items with DB cart (larger quantity wins for duplicates).
- **Checkout transaction**: Creating an order should be atomic: create order + order items + deduct stock + clear cart, all in a Knex transaction. Validate stock availability before committing.
- **Product filtering SQL**: Build dynamic WHERE clauses based on query params: `category_id`, `min_price`, `max_price`, `min_rating`, `in_stock`.
- **Shipping**: Mock shipping methods: "Standard (5–7 days, $5.99)", "Express (2–3 days, $12.99)", "Free (7–10 days, $0 for orders over $50)"

## Seed Data
- 3 users (1 admin, 2 customers)
- 8 categories with hierarchy
- 50 products with images (use placeholder URLs), varied prices and stock
- 15 orders in various statuses
- 30 reviews
- Addresses for each customer

---
---

# PROJECT 14: Appointment Booking System

**Folder**: `14-appointment-booking/`

## Learning Objectives
- Date/time/timezone handling (date-fns + date-fns-tz)
- Conflict detection with SQL range queries
- Calendar UI component (month/week/day views)
- Recurring availability patterns
- Notification templates
- Two-sided marketplace dynamics (provider + customer)

## Features

1. **Service providers** — Register as provider, set profile (name, bio, specialty, avatar)
2. **Services** — Providers list services with name, description, duration, price
3. **Availability** — Set weekly recurring availability (e.g., Mon 9–12, 14–17) with timezone support
4. **Availability overrides** — Block off specific dates (vacation, holidays)
5. **Booking flow** — Customer picks provider → service → date → available time slot → book
6. **Conflict detection** — Cannot double-book a time slot
7. **Calendar views** — Month, week, day views for providers showing their appointments
8. **Booking management** — Confirm, cancel, reschedule. Cancellation policy (24h+ notice)
9. **Email notifications** — Booking confirmation, reminder (24h before), cancellation
10. **Customer dashboard** — Upcoming and past appointments
11. **Provider dashboard** — Today's schedule, upcoming, calendar overview

## Database Schema

### `users`
Standard user table with `role: 'customer' | 'provider' | 'admin'`

### `provider_profiles`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `user_id` | `integer` | NOT NULL, FK → users(id) ON DELETE CASCADE, UNIQUE |
| `specialty` | `varchar(100)` | nullable |
| `bio` | `text` | nullable |
| `timezone` | `varchar(50)` | NOT NULL, DEFAULT 'America/New_York' |
| `booking_buffer_minutes` | `integer` | NOT NULL, DEFAULT 15 (gap between appointments) |
| `advance_booking_days` | `integer` | NOT NULL, DEFAULT 30 (how far in advance can book) |
| `cancellation_hours` | `integer` | NOT NULL, DEFAULT 24 (minimum notice for cancel) |
| `is_accepting_bookings` | `boolean` | NOT NULL, DEFAULT true |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `services`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `provider_id` | `integer` | NOT NULL, FK → provider_profiles(id) ON DELETE CASCADE |
| `name` | `varchar(200)` | NOT NULL |
| `description` | `text` | nullable |
| `duration_minutes` | `integer` | NOT NULL, CHECK > 0 |
| `price` | `decimal(10,2)` | NOT NULL, CHECK >= 0 |
| `is_active` | `boolean` | NOT NULL, DEFAULT true |
| `sort_order` | `integer` | NOT NULL, DEFAULT 0 |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `availability`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `provider_id` | `integer` | NOT NULL, FK → provider_profiles(id) ON DELETE CASCADE |
| `day_of_week` | `integer` | NOT NULL, CHECK BETWEEN 0 AND 6 (0=Sunday) |
| `start_time` | `time` | NOT NULL |
| `end_time` | `time` | NOT NULL, CHECK > start_time |
| | | UNIQUE (provider_id, day_of_week, start_time) |

### `availability_overrides`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `provider_id` | `integer` | NOT NULL, FK → provider_profiles(id) ON DELETE CASCADE |
| `override_date` | `date` | NOT NULL |
| `is_unavailable` | `boolean` | NOT NULL, DEFAULT true (if false, means custom hours) |
| `start_time` | `time` | nullable (if custom hours) |
| `end_time` | `time` | nullable |
| `reason` | `varchar(200)` | nullable |
| | | UNIQUE (provider_id, override_date) |

### `appointments`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `provider_id` | `integer` | NOT NULL, FK → provider_profiles(id) |
| `customer_id` | `integer` | NOT NULL, FK → users(id) |
| `service_id` | `integer` | NOT NULL, FK → services(id) |
| `start_time` | `timestamp with time zone` | NOT NULL |
| `end_time` | `timestamp with time zone` | NOT NULL |
| `status` | `varchar(20)` | NOT NULL, DEFAULT 'confirmed', CHECK IN ('confirmed', 'cancelled_by_customer', 'cancelled_by_provider', 'completed', 'no_show') |
| `notes` | `text` | nullable (customer notes) |
| `cancellation_reason` | `text` | nullable |
| `price` | `decimal(10,2)` | NOT NULL |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `notifications`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `user_id` | `integer` | NOT NULL, FK → users(id) ON DELETE CASCADE |
| `appointment_id` | `integer` | nullable, FK → appointments(id) ON DELETE SET NULL |
| `type` | `varchar(30)` | NOT NULL (e.g., 'booking_confirmed', 'reminder_24h', 'cancellation') |
| `subject` | `varchar(200)` | NOT NULL |
| `body` | `text` | NOT NULL |
| `is_read` | `boolean` | NOT NULL, DEFAULT false |
| `sent_at` | `timestamp` | nullable |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

## API Endpoints

### Public / Customer
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/providers` | List providers (search, filter by specialty) |
| `GET` | `/api/providers/:id` | Provider profile with services |
| `GET` | `/api/providers/:id/available-slots` | Get available slots (`?date=2025-01-15&serviceId=3`) |
| `POST` | `/api/appointments` | Book appointment |
| `GET` | `/api/my/appointments` | Customer's appointments |
| `PATCH` | `/api/appointments/:id/cancel` | Cancel (customer, with policy check) |
| `PUT` | `/api/appointments/:id/reschedule` | Reschedule (body: `{ startTime }`) |

### Provider
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/provider/profile` | Get own provider profile |
| `PUT` | `/api/provider/profile` | Update profile |
| `GET` | `/api/provider/services` | List own services |
| `POST` | `/api/provider/services` | Create service |
| `PUT` | `/api/provider/services/:id` | Update service |
| `DELETE` | `/api/provider/services/:id` | Deactivate service |
| `GET` | `/api/provider/availability` | Get weekly availability |
| `PUT` | `/api/provider/availability` | Set weekly availability (body: array of slots) |
| `GET` | `/api/provider/overrides` | Get overrides for date range |
| `POST` | `/api/provider/overrides` | Create override |
| `DELETE` | `/api/provider/overrides/:id` | Remove override |
| `GET` | `/api/provider/appointments` | Provider's appointments (filter: date, status) |
| `PATCH` | `/api/provider/appointments/:id/complete` | Mark completed |
| `PATCH` | `/api/provider/appointments/:id/no-show` | Mark no-show |
| `PATCH` | `/api/provider/appointments/:id/cancel` | Cancel (provider) |
| `GET` | `/api/provider/dashboard` | Today's schedule + stats |

### Available Slot Calculation (Key Algorithm)

```typescript
// GET /api/providers/:id/available-slots?date=2025-01-15&serviceId=3
// 1. Get day-of-week availability for that date
// 2. Check for override on that date
// 3. Get service duration
// 4. Get existing appointments for that date
// 5. Generate slots at interval = service duration + buffer
// 6. Remove slots that overlap with existing appointments
// 7. Remove slots in the past (if date is today)
// 8. Return available slots
```

## Frontend Pages & Components

### Pages
- **`BrowseProvidersPage`** — Provider listing with search
- **`ProviderPage`** — Provider profile + services + booking
- **`BookingPage`** — Select date → slot → confirm
- **`CustomerDashboardPage`** — Upcoming & past appointments
- **`ProviderDashboardPage`** — Today's schedule + calendar
- **`ProviderSettingsPage`** — Availability, services, profile

### Components
```
features/
├── providers/
│   ├── ProviderCard, ProviderProfile, ProviderSearch
│   └── ServiceList, ServiceCard
├── booking/
│   ├── DatePicker (month calendar highlighting available days)
│   ├── TimeSlotGrid (grid of available time buttons)
│   ├── BookingConfirmation (summary before confirming)
│   ├── BookingSummaryCard
│   └── hooks: useAvailableSlots, useBooking
├── calendar/
│   ├── CalendarMonthView, CalendarWeekView, CalendarDayView
│   ├── CalendarEvent (appointment block)
│   ├── CalendarNavigation (prev/next, view toggle)
│   └── hooks: useCalendar
├── availability/
│   ├── WeeklyScheduleEditor (7-day grid with time slot inputs)
│   ├── OverrideManager (list + add override)
│   └── TimeRangeInput
├── appointments/
│   ├── AppointmentList, AppointmentCard
│   ├── CancelModal, RescheduleModal
│   ├── AppointmentStatusBadge
│   └── hooks: useAppointments
```

## Key Implementation Notes
- **Conflict detection SQL**: `SELECT * FROM appointments WHERE provider_id = ? AND status = 'confirmed' AND start_time < ?newEndTime AND end_time > ?newStartTime` — if any rows return, the slot is taken.
- **Timezone**: All times stored in UTC (`timestamp with time zone`). Provider's timezone used for availability display. Convert when calculating slots.
- **Cancellation policy**: Check `appointment.start_time - NOW() > provider.cancellation_hours` before allowing customer cancellation.

## Seed Data
- 5 users (3 providers, 2 customers)
- Providers with different specialties, services, and availability patterns
- 30 appointments across various statuses and dates
- Some availability overrides

---
---

# PROJECT 15: REST API Testing Tool (Postman-lite)

**Folder**: `15-api-tester/`

## Learning Objectives
- Complex frontend state management (requests, collections, environments)
- Code/JSON editor integration (CodeMirror)
- Proxying HTTP requests through backend (to avoid CORS)
- Environment variable interpolation
- Tabbed interface with dynamic tabs
- Drag-and-drop tree (collection folders)
- Response visualization (syntax highlighting, headers, timing)
- Complex nested sidebar navigation

## Features

1. **Request builder** — Method selector (GET/POST/PUT/PATCH/DELETE/HEAD/OPTIONS), URL input with env variable support (`{{baseUrl}}/users`)
2. **Request configuration** — Tabs: Params (query), Headers (key-value), Body (JSON/form-data/raw), Auth (Bearer token, Basic)
3. **Send request** — Proxy through backend to avoid CORS. Show response: status, time, size, headers, body (syntax highlighted)
4. **Collections** — Organize requests into collections with folders (nested one level)
5. **Environments** — Create environments (dev, staging, prod) with key-value variables. Switch between environments. Variables interpolated in URLs, headers, and body.
6. **Request history** — Auto-log every sent request with timestamp, method, URL, status, time
7. **Response viewer** — Tabs: Body (pretty/raw/preview), Headers, Timing
8. **Save & load** — Save requests to collections, load and modify
9. **Duplicate request** — Clone a saved request
10. **Import/Export** — Export collection as JSON, import from JSON

## Database Schema

### `users`
Standard user table

### `environments`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `user_id` | `integer` | NOT NULL, FK → users(id) ON DELETE CASCADE |
| `name` | `varchar(100)` | NOT NULL |
| `is_active` | `boolean` | NOT NULL, DEFAULT false (only one active per user) |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| | | UNIQUE (user_id, name) |

### `env_variables`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `environment_id` | `integer` | NOT NULL, FK → environments(id) ON DELETE CASCADE |
| `key` | `varchar(100)` | NOT NULL |
| `value` | `text` | NOT NULL |
| `is_secret` | `boolean` | NOT NULL, DEFAULT false |
| `sort_order` | `integer` | NOT NULL, DEFAULT 0 |
| | | UNIQUE (environment_id, key) |

### `collections`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `user_id` | `integer` | NOT NULL, FK → users(id) ON DELETE CASCADE |
| `name` | `varchar(100)` | NOT NULL |
| `description` | `text` | nullable |
| `sort_order` | `integer` | NOT NULL, DEFAULT 0 |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `folders`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `collection_id` | `integer` | NOT NULL, FK → collections(id) ON DELETE CASCADE |
| `name` | `varchar(100)` | NOT NULL |
| `sort_order` | `integer` | NOT NULL, DEFAULT 0 |

### `saved_requests`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `user_id` | `integer` | NOT NULL, FK → users(id) ON DELETE CASCADE |
| `collection_id` | `integer` | nullable, FK → collections(id) ON DELETE SET NULL |
| `folder_id` | `integer` | nullable, FK → folders(id) ON DELETE SET NULL |
| `name` | `varchar(200)` | NOT NULL |
| `method` | `varchar(10)` | NOT NULL, DEFAULT 'GET' |
| `url` | `text` | NOT NULL |
| `headers` | `jsonb` | NOT NULL, DEFAULT '[]' (array of `{ key, value, enabled }`) |
| `params` | `jsonb` | NOT NULL, DEFAULT '[]' (array of `{ key, value, enabled }`) |
| `body_type` | `varchar(20)` | nullable, CHECK IN ('json', 'form-data', 'raw', 'none') |
| `body_content` | `text` | nullable |
| `auth_type` | `varchar(20)` | nullable, CHECK IN ('none', 'bearer', 'basic') |
| `auth_config` | `jsonb` | nullable (`{ token }` or `{ username, password }`) |
| `sort_order` | `integer` | NOT NULL, DEFAULT 0 |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `request_history`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `user_id` | `integer` | NOT NULL, FK → users(id) ON DELETE CASCADE |
| `method` | `varchar(10)` | NOT NULL |
| `url` | `text` | NOT NULL (interpolated URL) |
| `request_headers` | `jsonb` | nullable |
| `request_body` | `text` | nullable |
| `response_status` | `integer` | nullable |
| `response_headers` | `jsonb` | nullable |
| `response_body` | `text` | nullable |
| `response_size_bytes` | `integer` | nullable |
| `response_time_ms` | `integer` | nullable |
| `error_message` | `text` | nullable (if request failed) |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

## API Endpoints

### Proxy (the core feature)
| Method | Path | Description |
|---|---|---|
| `POST` | `/api/proxy` | Send HTTP request (body: `{ method, url, headers, body }`) — server makes the actual request and returns response |

### Collections & Requests
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/collections` | List collections with folders and requests (tree) |
| `POST` | `/api/collections` | Create collection |
| `PUT` | `/api/collections/:id` | Update collection |
| `DELETE` | `/api/collections/:id` | Delete collection + contents |
| `POST` | `/api/collections/:id/import` | Import requests from JSON |
| `GET` | `/api/collections/:id/export` | Export collection as JSON |
| `POST` | `/api/collections/:collectionId/folders` | Create folder |
| `PUT` | `/api/folders/:id` | Update folder |
| `DELETE` | `/api/folders/:id` | Delete folder + requests |
| `GET` | `/api/requests/:id` | Get saved request |
| `POST` | `/api/requests` | Save request |
| `PUT` | `/api/requests/:id` | Update request |
| `DELETE` | `/api/requests/:id` | Delete request |
| `POST` | `/api/requests/:id/duplicate` | Duplicate request |

### Environments
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/environments` | List environments |
| `POST` | `/api/environments` | Create environment |
| `PUT` | `/api/environments/:id` | Update environment |
| `DELETE` | `/api/environments/:id` | Delete environment |
| `POST` | `/api/environments/:id/activate` | Set as active |
| `GET` | `/api/environments/:id/variables` | Get variables |
| `PUT` | `/api/environments/:id/variables` | Bulk update variables |

### History
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/history` | Get request history (paginated, most recent first) |
| `DELETE` | `/api/history` | Clear history |
| `DELETE` | `/api/history/:id` | Delete single history entry |

## Environment Variable Interpolation (Key Pattern)

```typescript
// utils/interpolate.ts
export function interpolate(template: string, variables: Record<string, string>): string {
  return template.replace(/\{\{(\w+)\}\}/g, (match, key) => {
    return variables[key] ?? match; // Leave unresolved vars as-is
  });
}

// Usage:
// template: "{{baseUrl}}/api/users/{{userId}}"
// variables: { baseUrl: "http://localhost:3000", userId: "42" }
// result: "http://localhost:3000/api/users/42"

// Applied to: URL, header values, body content, query param values
```

## Frontend Pages & Components

### Layout
- **3-panel layout**: Sidebar (collections tree) | Request builder | Response viewer
- **Tabbed interface**: Multiple requests open as tabs (like VS Code)

### Components
```
features/
├── request-builder/
│   ├── components/
│   │   ├── RequestTabs.tsx           # Open request tabs (like browser tabs)
│   │   ├── RequestTab.tsx            # Single tab (method color + name)
│   │   ├── UrlBar.tsx                # Method selector + URL input + Send button
│   │   ├── RequestConfigTabs.tsx     # Params | Headers | Body | Auth tabs
│   │   ├── ParamsEditor.tsx          # Key-value table with enable/disable toggles
│   │   ├── HeadersEditor.tsx         # Key-value table
│   │   ├── BodyEditor.tsx            # Type selector + CodeMirror JSON editor
│   │   ├── AuthEditor.tsx            # Auth type selector + config fields
│   │   ├── KeyValueRow.tsx           # Reusable key-value input row
│   │   └── VariableHighlight.tsx     # Highlights {{variables}} in inputs
│   ├── hooks/
│   │   ├── useRequestBuilder.ts      # Manages request state
│   │   ├── useSendRequest.ts         # Sends via proxy, tracks timing
│   │   └── useOpenTabs.ts            # Tab management state
├── response-viewer/
│   ├── components/
│   │   ├── ResponsePanel.tsx         # Container with status bar
│   │   ├── ResponseStatusBar.tsx     # Status code (colored), time, size
│   │   ├── ResponseTabs.tsx          # Body | Headers | Timing tabs
│   │   ├── ResponseBody.tsx          # CodeMirror (read-only) with pretty/raw toggle
│   │   ├── ResponseHeaders.tsx       # Table of response headers
│   │   ├── ResponseTiming.tsx        # Breakdown: DNS, connect, TLS, TTFB, download
│   │   └── EmptyResponse.tsx         # "Send a request to see the response"
├── collections/
│   ├── components/
│   │   ├── CollectionTree.tsx        # Full sidebar tree
│   │   ├── CollectionItem.tsx        # Expandable collection with folders
│   │   ├── FolderItem.tsx            # Expandable folder with requests
│   │   ├── RequestItem.tsx           # Saved request (method badge + name)
│   │   ├── CollectionForm.tsx        # Create/edit collection modal
│   │   ├── ImportExportModal.tsx
│   │   └── TreeContextMenu.tsx       # Right-click: rename, delete, duplicate
│   └── hooks/
│       └── useCollections.ts
├── environments/
│   ├── components/
│   │   ├── EnvironmentSelector.tsx   # Dropdown in header to switch environments
│   │   ├── EnvironmentManager.tsx    # Modal to manage environments
│   │   ├── VariableEditor.tsx        # Table of key-value variables with secret toggle
│   │   └── ActiveEnvironmentBadge.tsx
│   └── hooks/
│       └── useEnvironments.ts
├── history/
│   ├── components/
│   │   ├── HistoryPanel.tsx          # Sidebar tab showing history
│   │   ├── HistoryItem.tsx           # Method + URL + status + time
│   │   └── HistoryFilters.tsx        # Filter by method, status code
│   └── hooks/
│       └── useHistory.ts
```

## Key Implementation Notes
- **Proxy endpoint**: The backend receives the request spec, makes the HTTP call using `axios`, measures timing, and returns `{ status, statusText, headers, body, timing: { totalMs } }`. This bypasses CORS restrictions.
- **CodeMirror**: Use `@codemirror/lang-json` for JSON body editing and response viewing. Pretty-print JSON responses.
- **Tab state**: Manage open tabs in React state. Each tab holds a request's full state (URL, method, headers, body, response). Modified tabs show a dot indicator.
- **Secret variables**: When `is_secret` is true, display value as `•••••` in the UI, don't include in exports.
- **Color coding methods**: GET=green, POST=yellow, PUT=blue, PATCH=purple, DELETE=red — apply to method badges everywhere.

## Seed Data
- 2 users
- 3 collections: "JSONPlaceholder API", "Auth Endpoints", "E-Commerce API"
- Folders within collections
- 20 saved requests with varied methods, headers, bodies
- 3 environments: "Development", "Staging", "Production" with variables (baseUrl, apiKey, etc.)
- 30 history entries

---
---

# Appendix: NPM Dependencies Summary

| Project | Key Additional Packages |
|---|---|
| All | `express`, `knex`, `pg`, `cors`, `dotenv`, `helmet`, `morgan` |
| All (client) | `react`, `react-dom`, `react-router-dom`, `axios`, `vite` |
| 3+ | `recharts` (charts) |
| 4+ | `react-markdown`, `remark-gfm` |
| 5+ | `typescript`, `bcryptjs`, `jsonwebtoken`, `cookie-parser` |
| 6+ | `zod`, `@tanstack/react-query` |
| 7 | `@tiptap/react`, `@tiptap/starter-kit`, `dompurify`, `slugify`, `rss` |
| 8 | `@dnd-kit/core`, `@dnd-kit/sortable` |
| 9 | `multer`, `nodemailer`, `date-fns` |
| 10 | (no new) |
| 11 | (no new) |
| 12 | (no new — polling pattern uses React Query) |
| 13 | (no new) |
| 14 | `date-fns-tz` |
| 15 | `@codemirror/view`, `@codemirror/lang-json`, `@codemirror/theme-one-dark` |
