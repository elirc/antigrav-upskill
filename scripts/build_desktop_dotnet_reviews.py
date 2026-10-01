"""
build_desktop_dotnet_reviews.py
Generates 14 deep-dive architectural review documents for Category 4:
Desktop .NET Clean Architecture Systems in masterdocs/04-desktop-dotnet-systems/.
"""

import os

DOTNET_PROJECTS = [
    {
        "slug": "campusops",
        "title": "CampusOps — University Facilities Operations Platform",
        "path": r"c:\Users\Owner\Desktop\campusops",
        "stack": ".NET 8 / C#, Clean Architecture (Api, Core, Contracts), EF Core, PostgreSQL, React (Vite)",
        "summary": "Fifteen-sprint university facilities management platform: work orders, preventive maintenance scheduling, technician dispatch, room reservation holds, and building asset registries.",
        "strengths": [
            "Strict clean architecture segregating Core domain models from Contracts and API layers.",
            "Sprint-by-sprint pedagogy designed to build production C#/.NET engineering discipline.",
            "Comprehensive domain entities (WorkOrder, Technician, Building, MaintenanceSchedule)."
        ],
        "deficiencies": [
            "Work order assignment allows concurrent dispatchers to double-assign technicians without optimistic concurrency tokens (`[Timestamp]` or `xmin`).",
            "Missing asynchronous cancellation tokens (`CancellationToken`) across EF Core database queries, preventing graceful request cancellation.",
            "Direct entity exposure in API controllers without strict DTO request/response mapping.",
            "Lack of database indexes on `WorkOrders(BuildingId, Status, CreatedAt)`."
        ],
        "improvements": {
            "arch": "Implement MediatR CQRS pattern with separation of Command and Query handlers to decouple business rules from API controllers.",
            "data": "Enforce PostgreSQL concurrency token via EF Core `UseXminAsConcurrencyVersion()` to prevent simultaneous overwrite conflicts.",
            "api": "Enforce FluentValidation pipeline behaviors before command handler execution.",
            "frontend": "Add optimistic UI updates in React with automatic rollback on concurrency conflict (409).",
            "devops": "Add Testcontainers for .NET to execute integration tests against real containerized PostgreSQL instances."
        },
        "diff_title": "Optimistic Concurrency & MediatR Command Handler with CancellationToken",
        "diff_before": """// Api/Controllers/WorkOrdersController.cs - Flawed: Direct DB update, no concurrency token, no CancellationToken
[HttpPost("{id}/assign")]
public async Task<IActionResult> AssignTechnician(Guid id, [FromBody] AssignTechDto dto)
{
    var order = await _context.WorkOrders.FindAsync(id);
    if (order == null) return NotFound();

    // Blind assignment: Overwrites without verifying if another dispatcher just assigned someone else!
    order.TechnicianId = dto.TechnicianId;
    order.Status = WorkOrderStatus.Assigned;
    await _context.SaveChangesAsync();

    return Ok(order);
}""",
        "diff_after": """// Core/Features/WorkOrders/Commands/AssignTechnicianCommand.cs - Hardened: CQRS & Concurrency Safe
public record AssignTechnicianCommand(Guid WorkOrderId, Guid TechnicianId, uint Version) : IRequest<Result<WorkOrderDto>>;

public class AssignTechnicianHandler : IRequestHandler<AssignTechnicianCommand, Result<WorkOrderDto>>
{
    private readonly ICampusOpsDbContext _context;

    public AssignTechnicianHandler(ICampusOpsDbContext context) => _context = context;

    public async Task<Result<WorkOrderDto>> Handle(AssignTechnicianCommand request, CancellationToken ct)
    {
        var order = await _context.WorkOrders
            .FirstOrDefaultAsync(w => w.Id == request.WorkOrderId, ct);

        if (order is null) return Result.NotFound("Work order not found");

        // Domain method validates business invariants (e.g. tech certifications)
        var result = order.AssignTo(request.TechnicianId);
        if (!result.IsSuccess) return Result.Failure(result.Error);

        try
        {
            await _context.SaveChangesAsync(ct);
            return Result.Success(order.ToDto());
        }
        catch (DbUpdateConcurrencyException)
        {
            return Result.Conflict("Work order was modified by another dispatcher. Please reload.");
        }
    }
}"""
    },
    {
        "slug": "meterforge",
        "title": "MeterForge — Multi-Tenant Usage-Based Billing Engine",
        "path": r"c:\Users\Owner\Desktop\meterforge",
        "stack": ".NET 8, Clean Architecture (Api, Application, Contracts, Domain), EF Core, PostgreSQL",
        "summary": "Fifteen-sprint high-throughput usage metering and subscription billing platform: meter event ingestion, tiered pricing calculation, billing cycle rollovers, and Stripe invoicing.",
        "strengths": [
            "Industrial clean architecture with distinct Domain, Application, and Contracts layers.",
            "High-throughput meter ingestion endpoint design.",
            "Comprehensive pricing models (flat rate, per-unit, volume, graduated/tiered pricing)."
        ],
        "deficiencies": [
            "High ingestion volume triggers severe database connection starvation: each raw meter event does an immediate direct insert rather than batch buffering.",
            "Floating point math used in billing calculations instead of `decimal`, risking fractional currency drift.",
            "Invoice generation runs synchronous unindexed aggregations across millions of raw meter events, locking PostgreSQL tables.",
            "Missing idempotency key deduplication on meter ingestion: duplicated network retries result in fraudulent over-billing."
        ],
        "improvements": {
            "arch": "Introduce an asynchronous ingestion buffer using Channel<MeterEvent> or Kafka/RabbitMQ to write meter events in high-speed micro-batches (1,000 events per insert).",
            "data": "Pre-aggregate raw meter counts into hourly/daily rollup summary tables using PostgreSQL TimescaleDB hypertable or materialized views.",
            "api": "Enforce strict UUIDv7 or `Idempotency-Key` headers on `/api/meters/events` to reject duplicate payloads.",
            "frontend": "Provide live usage gauges using SignalR push updates.",
            "devops": "Add k6 load tests verifying 10,000 events/sec ingestion throughput."
        },
        "diff_title": "High-Throughput Meter Event Ingestion via System.Threading.Channels",
        "diff_before": """// Api/Controllers/MeterEventsController.cs - Flawed: Direct DB insert per HTTP request
[HttpPost]
public async Task<IActionResult> IngestEvent([FromBody] MeterEventDto dto)
{
    // High-frequency request hammers Postgres connection pool!
    var entity = new MeterEvent { CustomerId = dto.CustomerId, Metric = dto.Metric, Value = dto.Value };
    _context.MeterEvents.Add(entity);
    await _context.SaveChangesAsync();
    return Accepted();
}""",
        "diff_after": """// Application/Services/MeterIngestionQueue.cs - Hardened: Non-Blocking Memory Channel Buffer
using System.Threading.Channels;

public interface IMeterIngestionQueue
{
    ValueTask EnqueueAsync(MeterEventIngestItem item, CancellationToken ct = default);
    IAsyncEnumerable<MeterEventIngestItem> ReadAllAsync(CancellationToken ct);
}

public class MeterIngestionQueue : IMeterIngestionQueue
{
    private readonly Channel<MeterEventIngestItem> _channel = Channel.CreateBounded<MeterEventIngestItem>(
        new BoundedChannelOptions(50_000) { FullMode = BoundedChannelFullMode.Wait }
    );

    public ValueTask EnqueueAsync(MeterEventIngestItem item, CancellationToken ct = default)
        => _channel.Writer.WriteAsync(item, ct);

    public IAsyncEnumerable<MeterEventIngestItem> ReadAllAsync(CancellationToken ct)
        => _channel.Reader.ReadAllAsync(ct);
}

// Background Worker drains channel in batches of 1,000 using EF Core BulkInsert or NpgsqlBinaryImporter"""
    },
    {
        "slug": "globehire",
        "title": "GlobeHire — Global Workforce & EOR Engine",
        "path": r"c:\Users\Owner\Desktop\globehire",
        "stack": ".NET 8, Clean Architecture (Api, Application, Contracts), EF Core, PostgreSQL",
        "summary": "Fifteen-sprint international employment platform: multi-jurisdiction contractor agreements, localized tax withholding engines, currency payout routing, and compliance checklists.",
        "strengths": [
            "Extensive domain contracts modeling employment legalities across multiple countries.",
            "Clean architecture separating statutory compliance rules from persistence.",
            "Comprehensive role-based authorization for corporate clients vs remote workers."
        ],
        "deficiencies": [
            "Multi-tenant scoping relies on developer discipline rather than automated query filters, risking corporate client data leaks.",
            "Tax rate calculation formulas hardcoded in switch statements rather than an extensible strategy/rules pattern.",
            "Contract document generation performs blocking PDF compilation on the HTTP request thread.",
            "Missing audit logging on bank detail modifications and salary adjustments."
        ],
        "improvements": {
            "arch": "Apply EF Core Global Query Filters (`modelBuilder.Entity<T>().HasQueryFilter(e => e.TenantId == _currentTenant.Id)`) across all multi-tenant entities.",
            "data": "Implement an audit interceptor (`SaveChangesInterceptor`) to automatically log old/new values of financial and contract changes.",
            "api": "Decouple PDF employment contract generation into a background worker with MinIO/S3 pre-signed download links.",
            "frontend": "Provide multi-currency breakdown widgets with real-time conversion rates.",
            "devops": "Add automated unit tests verifying zero tax calculation regressions across 20+ countries."
        },
        "diff_title": "EF Core Global Query Filter for Bulletproof Multi-Tenancy",
        "diff_before": """// Infrastructure/Persistence/AppDbContext.cs - Flawed: Manual tenant filtering
public class AppDbContext : DbContext
{
    public DbSet<Contract> Contracts => Set<Contract>();
    // Vulnerability: Every repository query must manually include .Where(c => c.TenantId == tenantId)
    // If a junior developer forgets this, cross-tenant leaks occur!
}""",
        "diff_after": """// Infrastructure/Persistence/AppDbContext.cs - Hardened: EF Core Automated Global Query Filter
public class AppDbContext : DbContext
{
    private readonly ICurrentTenantProvider _tenantProvider;

    public AppDbContext(DbContextOptions<AppDbContext> options, ICurrentTenantProvider tenantProvider)
        : base(options) => _tenantProvider = tenantProvider;

    public DbSet<Contract> Contracts => Set<Contract>();

    protected override void OnModelCreating(ModelBuilder modelBuilder)
    {
        base.OnModelCreating(modelBuilder);

        // Enforce tenant filter automatically on all queries across all repositories!
        modelBuilder.Entity<Contract>()
            .HasQueryFilter(c => c.TenantId == _tenantProvider.TenantId);
            
        modelBuilder.Entity<Employee>()
            .HasQueryFilter(e => e.TenantId == _tenantProvider.TenantId);
    }
}"""
    },
    {
        "slug": "borrowbox",
        "title": "BorrowBox — Campus Equipment Lending Engine",
        "path": r"c:\Users\Owner\Desktop\borrowbox",
        "stack": ".NET 8, Clean Architecture (Api, Core, Infrastructure), EF Core, SQLite / PostgreSQL",
        "summary": "Fifteen-sprint equipment circulation and lending management platform: item checkout, barcode scanning, late fee calculations, holds queue, and inspection returns.",
        "strengths": [
            "Beginner-friendly clean layered architecture ideal for mastering .NET core patterns.",
            "Clear lifecycle state machine for equipment loans (Reserved -> CheckedOut -> Overdue -> Returned -> Inspected).",
            "Clear late fee calculation formulas with grace periods."
        ],
        "deficiencies": [
            "Simultaneous checkout race condition: two students can check out the same barcode if scanned concurrently.",
            "Fine calculation executes on read without caching or background reconciliation.",
            "Missing foreign key indexes on `Loans(ItemId, UserId, DueDate)`.",
            "Lack of integration tests verifying equipment status state transitions."
        ],
        "improvements": {
            "arch": "Enforce Domain-Driven Design (DDD) aggregate boundaries on `EquipmentItem` ensuring loans and status changes pass through aggregate root methods.",
            "data": "Add unique partial index `CREATE UNIQUE INDEX idx_active_loan ON Loans (ItemId) WHERE Status = 'CheckedOut'` to guarantee zero duplicate checkouts at DB level.",
            "api": "Implement daily background Quartz.NET job to compute and assess overdue fines automatically.",
            "frontend": "Add barcode scanner camera integration using `@zxing/library` in React frontend.",
            "devops": "Add GitHub Actions workflow building solution and running xUnit tests."
        },
        "diff_title": "DDD Aggregate Root Mutation & Unique Active Loan Constraint",
        "diff_before": """// Core/Entities/Loan.cs - Flawed: Anemic domain model with external state manipulation
public class Loan
{
    public Guid Id { get; set; }
    public Guid ItemId { get; set; }
    public LoanStatus Status { get; set; }
}

// Controller directly sets properties with no invariant checks:
loan.Status = LoanStatus.CheckedOut;
item.IsAvailable = false;
await _context.SaveChangesAsync();""",
        "diff_after": """// Core/Domain/EquipmentItem.cs - Hardened: Encapsulated Aggregate Root
public class EquipmentItem : AggregateRoot
{
    public Guid Id { get; private set; }
    public ItemStatus Status { get; private set; }

    public Result<Loan> CheckOut(Guid studentId, DateTime dueDate)
    {
        if (Status != ItemStatus.Available)
            return Result.Failure<Loan>($"Cannot check out item in '{Status}' state.");

        Status = ItemStatus.CheckedOut;
        var loan = new Loan(Id, studentId, DateTime.UtcNow, dueDate);
        
        RaiseDomainEvent(new ItemCheckedOutEvent(Id, studentId, loan.Id));
        return Result.Success(loan);
    }
}"""
    },
    {
        "slug": "netairag",
        "title": "NetAiOps — AI-Powered IT Operations & RAG Platform",
        "path": r"c:\Users\Owner\Desktop\netairag",
        "stack": ".NET 8, Clean Architecture (Api, Application, Domain), Semantic Kernel / LangChain, PostgreSQL (pgvector), Redis",
        "summary": "Enterprise AI operations platform: incident ingestion, vector embedding retrieval (RAG) over runbooks, autonomous triage agents, and tool calling integrations.",
        "strengths": [
            "Cutting-edge AI integration with .NET 8 using Semantic Kernel and vector databases.",
            "Enterprise CRUD workflows for incident lifecycle management.",
            "Clear separation between Domain contracts and AI agent prompt templates."
        ],
        "deficiencies": [
            "Vector embeddings generated synchronously in request thread, causing 2-5 second API request latency.",
            "No token usage limits or rate limiting on LLM invocation endpoints, risking runaway cloud API bills.",
            "Missing vector distance index (`HNSW` / `IVFFlat`) on `pgvector` table, causing slow vector sequential scans.",
            "Lack of prompt injection sanitization on user incident queries."
        ],
        "improvements": {
            "arch": "Decouple document vector embedding pipeline to background worker using Redis Streams or BullMQ.",
            "data": "Create `HNSW` index with cosine distance metric (`vector_cosine_ops`) on vector column.",
            "api": "Implement token bucket rate limiter and budget guard tracking daily LLM spending.",
            "frontend": "Stream LLM token responses using Server-Sent Events (SSE) / SignalR.",
            "devops": "Add evaluation harness benchmarking retrieval accuracy (MRR / Hit Rate)."
        },
        "diff_title": "Streaming Semantic Kernel Response via IAsyncEnumerable (SSE)",
        "diff_before": """// Api/Controllers/TriageController.cs - Flawed: Buffers full LLM response before returning
[HttpPost("triage")]
public async Task<IActionResult> TriageIncident([FromBody] IncidentPromptDto dto)
{
    // Blocks for 10-15 seconds while LLM generates complete response!
    var result = await _kernel.InvokePromptAsync(dto.Prompt);
    return Ok(new { Response = result.ToString() });
}""",
        "diff_after": """// Api/Controllers/TriageController.cs - Hardened: Real-Time Token Streaming via SSE
[HttpPost("triage/stream")]
public async IAsyncEnumerable<string> StreamTriageIncident([FromBody] IncidentPromptDto dto, [EnumeratorCancellation] CancellationToken ct)
{
    Response.ContentType = "text/event-stream";
    
    // Stream tokens directly from Semantic Kernel as they are generated
    await foreach (var streamingToken in _kernel.InvokePromptStreamingAsync(dto.Prompt, cancellationToken: ct))
    {
        yield return $"data: {streamingToken}\\n\\n";
        await Response.Body.FlushAsync(ct);
    }
}"""
    },
    {
        "slug": "netauth",
        "title": "NetAuth0 — Standalone OAuth2 / OIDC Identity Provider",
        "path": r"c:\Users\Owner\Desktop\netauth",
        "stack": ".NET 8, Clean Architecture (Api, Application, Domain), OpenIddict / IdentityServer, PostgreSQL, Redis",
        "summary": "Industrial identity provider: OAuth 2.0 authorization code flow with PKCE, OpenID Connect discovery, JWT RSA key rotation, refresh token rotation, and MFA.",
        "strengths": [
            "RFC-compliant OAuth 2.0 / OIDC protocol implementation.",
            "Cryptographic asymmetric key management for JWT signing (RS256).",
            "Comprehensive security features (PKCE, refresh token revocation, MFA)."
        ],
        "deficiencies": [
            "Signing keys stored in local filesystem rather than AWS Secrets Manager / Azure Key Vault.",
            "Refresh token rotation lacks reuse detection: if a stolen token is reused, previous sessions are not revoked.",
            "No distributed rate limiting on `/connect/token` endpoint, vulnerable to brute-force credential attacks.",
            "Missing structured audit log for failed login attempts and permission changes."
        ],
        "improvements": {
            "arch": "Integrate Azure Key Vault or AWS KMS provider for automated RSA key rotation without zero-downtime key invalidation.",
            "data": "Implement refresh token family tracking: if an old refresh token is reused, immediately revoke all tokens in the family.",
            "api": "Add ASP.NET Core Rate Limiting middleware on all `/connect/*` endpoints.",
            "frontend": "Build responsive branded login/consent UI with WebAuthn / Passkey support.",
            "devops": "Add automated security integration tests verifying PKCE challenge/verifier verification."
        },
        "diff_title": "Refresh Token Family Invalidation & Reuse Detection",
        "diff_before": """// Application/Services/TokenService.cs - Flawed: Blind refresh without reuse detection
public async Task<TokenResponse> RefreshToken(string rawToken)
{
    var token = await _context.RefreshTokens.FirstOrDefaultAsync(t => t.Token == rawToken);
    if (token == null || token.IsRevoked) throw new SecurityException("Invalid token");

    // Vulnerability: If attacker intercepts token and uses it, legitimate user gets locked out
    // and attacker retains access without detection!
    token.IsRevoked = true;
    var newTokens = GenerateTokens(token.UserId);
    await _context.SaveChangesAsync();
    return newTokens;
}""",
        "diff_after": """// Application/Services/TokenService.cs - Hardened: Token Family Compromise Revocation
public async Task<TokenResponse> RefreshToken(string rawToken, CancellationToken ct)
{
    var token = await _context.RefreshTokens
        .Include(t => t.Family)
        .FirstOrDefaultAsync(t => t.Token == rawToken, ct);

    if (token is null) throw new SecurityException("Token not recognized");

    // REUSE DETECTION: If an already-revoked token is used, assume compromise!
    if (token.IsRevoked)
    {
        // Revoke ALL tokens belonging to this family immediately
        await _context.RefreshTokens
            .Where(t => t.FamilyId == token.FamilyId)
            .ExecuteUpdateAsync(s => s.SetProperty(t => t.IsRevoked, true), ct);

        throw new SecurityException("Token reuse detected! All active sessions have been invalidated.");
    }

    token.IsRevoked = true;
    var newTokens = GenerateTokens(token.UserId, token.FamilyId);
    await _context.SaveChangesAsync(ct);
    return newTokens;
}"""
    },
    {
        "slug": "netdrop",
        "title": "NetDropbox — Distributed Cloud Storage Platform",
        "path": r"c:\Users\Owner\Desktop\netdrop",
        "stack": ".NET 8 Web API, EF Core, PostgreSQL, MinIO / S3, RabbitMQ, React, TypeScript, TanStack Query",
        "summary": "Team cloud file storage platform: chunked file uploads, content-addressable storage (CAS) deduplication, folder hierarchies, and asynchronous virus scanning.",
        "strengths": [
            "Content-addressable storage hashing (SHA-256) avoiding duplicate file payload storage.",
            "Layered architecture separating Domain models from Infrastructure storage adapters.",
            "Decoupled asynchronous file processing via RabbitMQ."
        ],
        "deficiencies": [
            "Chunk upload reassembly performed on server disk before uploading to S3, consuming server memory and IOPS.",
            "Folder hierarchy queries execute recursive database queries without CTEs.",
            "File metadata updates lack optimistic concurrency control.",
            "S3 pre-signed upload URLs lack content-length and content-type restrictions."
        ],
        "improvements": {
            "arch": "Transition chunked uploads to S3 Multipart Upload API directly from browser to MinIO/S3 using pre-signed chunk URLs.",
            "data": "Store folder trees using Materialized Path (`/root/folderA/folderB/`) or PostgreSQL Recursive CTEs.",
            "api": "Add strict hash verification on uploaded parts before completing multipart upload.",
            "frontend": "Add resumable uploads using Uppy / Tus protocol in React.",
            "devops": "Add automated integration tests with Testcontainers running MinIO and RabbitMQ."
        },
        "diff_title": "Direct S3 Multipart Upload Session Initializer",
        "diff_before": """// Api/Controllers/UploadController.cs - Flawed: Buffers full 1GB file in server RAM/disk
[HttpPost("upload")]
public async Task<IActionResult> Upload(IFormFile file)
{
    // Sinks server bandwidth and crashes server memory under concurrent uploads!
    using var stream = file.OpenReadStream();
    await _s3Client.PutObjectAsync(new PutObjectRequest { InputStream = stream, Key = file.FileName });
    return Ok();
}""",
        "diff_after": """// Api/Controllers/UploadController.cs - Hardened: Pre-Signed S3 Multipart Coordination
[HttpPost("multipart/initiate")]
public async Task<ActionResult<InitiateUploadResult>> InitiateMultipart([FromBody] InitiateUploadRequest request)
{
    var key = $"uploads/{Guid.NewGuid():N}/{request.FileName}";
    
    var response = await _s3Client.InitiateMultipartUploadAsync(new InitiateMultipartUploadRequest
    {
        BucketName = _bucketName,
        Key = key,
        Headers = { ContentType = request.ContentType }
    });

    // Generate pre-signed PUT URLs for each chunk so client uploads directly to S3!
    var partUrls = new List<string>();
    for (int partNum = 1; partNum <= request.PartCount; partNum++)
    {
        partUrls.Add(_s3Client.GetPreSignedURL(new GetPreSignedUrlRequest
        {
            BucketName = _bucketName,
            Key = key,
            Verb = HttpVerb.PUT,
            PartNumber = partNum,
            UploadId = response.UploadId,
            Expires = DateTime.UtcNow.AddMinutes(30)
        }));
    }

    return Ok(new InitiateUploadResult(response.UploadId, key, partUrls));
}"""
    },
    {
        "slug": "netintercom",
        "title": "NetIntercom — Real-Time Support Messaging Platform",
        "path": r"c:\Users\Owner\Desktop\netintercom",
        "stack": ".NET 8, Clean Architecture, SignalR, Hangfire, EF Core, PostgreSQL, React (Vite)",
        "summary": "Two-sided live chat platform: embeddable visitor widget, agent collaborative inbox, real-time message broadcasting via SignalR, and SLA timers via Hangfire.",
        "strengths": [
            "Low-latency real-time communication via ASP.NET Core SignalR hubs.",
            "Hangfire background job scheduler for inactivity timeouts and SLA escalations.",
            "Two-sided domain design (Visitor vs Support Agent)."
        ],
        "deficiencies": [
            "SignalR hub lacks backplane: cannot scale horizontally to multiple server instances without Redis backplane.",
            "Unauthenticated visitor sessions allow spoofing visitor IDs to eavesdrop on chats.",
            "Database writes executed synchronously inside SignalR hub methods, creating latency bottlenecks.",
            "Hangfire job storage shares primary operational database tables, creating lock contention."
        ],
        "improvements": {
            "arch": "Attach `Microsoft.AspNetCore.SignalR.StackExchangeRedis` backplane to enable multi-instance horizontal scaling.",
            "data": "Sign visitor session tokens with HMAC-SHA256 cookie tokens to prevent visitor ID spoofing.",
            "api": "Buffer message persistence via in-memory Channel before writing to PostgreSQL.",
            "frontend": "Add connection retry indicator with exponential backoff on SignalR disconnections.",
            "devops": "Deploy Hangfire dashboard with strict role-based authorization."
        },
        "diff_title": "SignalR Redis Backplane & Verified Visitor Authentication",
        "diff_before": """// Program.cs - Flawed: In-memory SignalR cannot scale to 2+ servers
builder.Services.AddSignalR();
// Hub/ChatHub.cs
public async Task SendMessage(string visitorId, string text)
{
    // Security flaw: Client passes visitorId directly with no signature verification!
    await Clients.Group(visitorId).SendAsync("ReceiveMessage", text);
}""",
        "diff_after": """// Program.cs - Hardened: Scalable Redis Backplane & Verified Identity
builder.Services.AddSignalR()
    .AddStackExchangeRedis(builder.Configuration.GetConnectionString("Redis")!, options => {
        options.Configuration.ChannelPrefix = "NetIntercom";
    });

// Hub/ChatHub.cs
[Authorize]
public class ChatHub : Hub
{
    public override async Task OnConnectedAsync()
    {
        // Enforce cryptographic visitor ID extracted from verified JWT claims
        var visitorId = Context.User?.FindFirst("visitor_id")?.Value;
        if (string.IsNullOrEmpty(visitorId))
        {
            Context.Abort();
            return;
        }

        await Groups.AddToGroupAsync(Context.ConnectionId, $"visitor:{visitorId}");
        await base.OnConnectedAsync();
    }
}"""
    },
    {
        "slug": "netlinear",
        "title": "NetLinear — High-Performance Issue Tracking System",
        "path": r"c:\Users\Owner\Desktop\netlinear",
        "stack": ".NET 8, MediatR, CQRS, EF Core, PostgreSQL, React, TypeScript, TanStack Query",
        "summary": "Linear/Jira-style issue tracking system: keyboard-first issue creation, sprint cycles, workflow states, optimistic concurrency, and sub-second filtering.",
        "strengths": [
            "Full CQRS implementation using MediatR with pipeline behaviors.",
            "Keyboard-first navigation inspired by Linear.",
            "Clean domain state transitions for issues (Backlog, Todo, In Progress, Done, Cancelled)."
        ],
        "deficiencies": [
            "Issue ordering uses integer indices causing full-column recalculations when moving cards.",
            "Full-text search queries execute unindexed `ILIKE` filters on title and description.",
            "Missing domain events for issue assignment and status changes.",
            "Lack of optimistic locking creates silent overwrites when two engineers edit the same issue simultaneously."
        ],
        "improvements": {
            "arch": "Implement Fractional Indexing (Lexorank strings) for O(1) single-row card reordering.",
            "data": "Add PostgreSQL full-text search with `tsvector` generated column and GIN index.",
            "api": "Dispatch MediatR Domain Events (`IssueAssignedEvent`, `IssueStatusChangedEvent`) after successful transaction commit.",
            "frontend": "Add optimistic mutations in TanStack Query for instantaneous issue status toggles.",
            "devops": "Add benchmark tests measuring API response latency (<30ms SLA)."
        },
        "diff_title": "Fractional Lexorank Reordering in MediatR Command Handler",
        "diff_before": """// Application/Issues/Commands/MoveIssueCommand.cs - Flawed: O(N) integer cascade update
public async Task Handle(MoveIssueCommand request, CancellationToken ct)
{
    // Cascades updates across all cards in the column!
    await _context.Issues
        .Where(i => i.StateId == request.NewStateId && i.Position >= request.NewPosition)
        .ExecuteUpdateAsync(s => s.SetProperty(i => i.Position, i => i.Position + 1), ct);

    var issue = await _context.Issues.FindAsync(request.IssueId);
    issue.Position = request.NewPosition;
    await _context.SaveChangesAsync(ct);
}""",
        "diff_after": """// Application/Issues/Commands/MoveIssueCommand.cs - Hardened: O(1) Lexorank Reorder
public record MoveIssueCommand(Guid IssueId, Guid NewStateId, string PrevRank, string NextRank) : IRequest<Result>;

public class MoveIssueHandler : IRequestHandler<MoveIssueCommand, Result>
{
    private readonly IAppDbContext _context;
    public MoveIssueHandler(IAppDbContext context) => _context = context;

    public async Task<Result> Handle(MoveIssueCommand request, CancellationToken ct)
    {
        var issue = await _context.Issues.FirstOrDefaultAsync(i => i.Id == request.IssueId, ct);
        if (issue is null) return Result.NotFound();

        // Calculate lexicographic midpoint: single row updated!
        string newRank = LexoRank.Between(request.PrevRank, request.NextRank);
        issue.MoveTo(request.NewStateId, newRank);

        await _context.SaveChangesAsync(ct);
        return Result.Success();
    }
}"""
    },
    {
        "slug": "netnotion",
        "title": "NetNotion — Block-Based Collaborative Workspace",
        "path": r"c:\Users\Owner\Desktop\netnotion",
        "stack": ".NET 8 Web API, EF Core, PostgreSQL (JSONB), React, TypeScript, TanStack Query",
        "summary": "Notion-style collaborative document platform: hierarchical block trees, JSONB block content storage, recursive permission inheritance, and live document editing.",
        "strengths": [
            "Flexible document model storing dynamic block trees inside PostgreSQL JSONB.",
            "Clean architecture segregating block parsing from persistence.",
            "Recursive workspace hierarchy (Workspace -> Pages -> Blocks)."
        ],
        "deficiencies": [
            "Storing deep block trees in single JSONB column causes full-row rewrites on tiny 1-character edits.",
            "Permission inheritance calculated via recursive database queries, causing exponential latency on deeply nested pages.",
            "Lack of block-level concurrency control: concurrent edits to different blocks on the same page can overwrite each other.",
            "Missing JSON schema validation on polymorphic block types (heading, paragraph, code, bullet)."
        ],
        "improvements": {
            "arch": "Adopt operational transformation or CRDT (Yjs) for character-level document editing, decoupling real-time synchronization from PostgreSQL persistence.",
            "data": "Pre-calculate permission paths using a materialized permission ancestor array (`int[]` with GIN index).",
            "api": "Validate block structure using JSON Schema validation in C# before writing to JSONB column.",
            "frontend": "Virtualize long documents with >1,000 blocks to maintain 60 FPS scrolling.",
            "devops": "Add automated unit tests verifying block serialization fidelity."
        },
        "diff_title": "Ancestry Path Materialization for Instant Permission Verification",
        "diff_before": """// Application/Services/PermissionService.cs - Flawed: Recursive queries for nested permissions
public async Task<bool> HasAccessAsync(Guid pageId, Guid userId)
{
    var current = await _context.Pages.FindAsync(pageId);
    while (current != null)
    {
        // Executes a separate DB query for every parent page in the hierarchy!
        if (await _context.PagePermissions.AnyAsync(p => p.PageId == current.Id && p.UserId == userId))
            return true;
        current = await _context.Pages.FindAsync(current.ParentPageId);
    }
    return false;
}""",
        "diff_after": """// Application/Services/PermissionService.cs - Hardened: Single-Query Materialized Path Check
public async Task<bool> HasAccessAsync(Guid pageId, Guid userId, CancellationToken ct)
{
    var page = await _context.Pages
        .Select(p => new { p.Id, p.AncestorIds })
        .FirstOrDefaultAsync(p => p.Id == pageId, ct);

    if (page is null) return false;

    // Single query checks permissions across current page and ALL ancestor pages in one roundtrip!
    var relevantPageIds = page.AncestorIds.Append(page.Id);
    return await _context.PagePermissions
        .AnyAsync(p => relevantPageIds.Contains(p.PageId) && p.UserId == userId, ct);
}"""
    },
    {
        "slug": "netshop",
        "title": "NetShopifyLite — Enterprise E-Commerce Engine",
        "path": r"c:\Users\Owner\Desktop\netshop",
        "stack": ".NET 8, Clean Architecture, EF Core, PostgreSQL, Stripe, React, TypeScript",
        "summary": "Modular e-commerce platform: product variant matrix, inventory tracking, promotional discounts, shopping cart checkout, and Stripe payment processing.",
        "strengths": [
            "Clear separation between Storefront and Admin API domains.",
            "Product catalog supporting flexible multi-dimensional variant matrices (Color, Size, Material).",
            "Integration with Stripe payment processing."
        ],
        "deficiencies": [
            "Checkout stock verification lacks pessimistic row locks (`FOR UPDATE`), allowing inventory overselling during concurrent checkouts.",
            "Cart totals calculated on client rather than re-validated securely on the backend before charging payments.",
            "Missing foreign key indexes on `ProductVariants(ProductId, Sku)`.",
            "No webhook signature verification timestamp checking on Stripe events."
        ],
        "improvements": {
            "arch": "Implement Outbox Pattern with EF Core and background publisher to ensure order creation and inventory deduction events publish reliably.",
            "data": "Enforce database CHECK constraint `CHECK (StockQuantity >= 0)` and pessimistic lock during stock debiting.",
            "api": "Recalculate and freeze all item prices, taxes, and shipping fees server-side during Stripe PaymentIntent creation.",
            "frontend": "Add shopping cart persistence across browser sessions using TanStack Query.",
            "devops": "Add integration test suite with Stripe mock webhooks."
        },
        "diff_title": "Outbox Pattern for Reliable Order Event Publishing",
        "diff_before": """// Application/Orders/OrderService.cs - Flawed: Dual-write failure risk
public async Task<Order> CreateOrder(CreateOrderDto dto)
{
    var order = new Order(dto);
    _context.Orders.Add(order);
    await _context.SaveChangesAsync();

    // Dual-write bug: If message broker crashes here, DB committed but event was never published!
    await _messageBus.PublishAsync(new OrderCreatedEvent(order.Id));
    return order;
}""",
        "diff_after": """// Application/Orders/OrderService.cs - Hardened: Transactional Outbox Pattern
public async Task<Result<Order>> CreateOrder(CreateOrderDto dto, CancellationToken ct)
{
    using var transaction = await _context.Database.BeginTransactionAsync(ct);
    
    var order = new Order(dto);
    _context.Orders.Add(order);

    // Persist event into the SAME database transaction as the order
    var outboxMessage = new OutboxMessage(
        type: nameof(OrderCreatedEvent),
        content: JsonSerializer.Serialize(new OrderCreatedEvent(order.Id)),
        occurredOnUtc: DateTime.UtcNow
    );
    _context.OutboxMessages.Add(outboxMessage);

    await _context.SaveChangesAsync(ct);
    await transaction.CommitAsync(ct);

    return Result.Success(order);
}
// Background Quartz / Worker polls OutboxMessages and dispatches to RabbitMQ/Kafka safely"""
    },
    {
        "slug": "netramp",
        "title": "NetRamp — Corporate Expense & Card Management Clone",
        "path": r"c:\Users\Owner\Desktop\.netramp",
        "stack": ".NET 8, Minimal APIs, EF Core, PostgreSQL / SQL Server, React",
        "summary": "Corporate expense management clone (Ramp / Brex / Expensify): corporate card spend controls, receipt OCR matching, multi-tier approval policies, and accounting ledger export.",
        "strengths": [
            "High-speed ASP.NET Core Minimal APIs with zero overhead.",
            "Rich expense policy rules (category spending caps, receipt requirement thresholds).",
            "Multi-stage manager approval workflows."
        ],
        "deficiencies": [
            "Corporate spend limit verification has a concurrency race condition: simultaneous transactions on the same card can exceed the monthly limit.",
            "Receipt image upload lacks malware scanning or file type validation.",
            "Lack of audit logs on expense approval state transitions.",
            "Minimal APIs lack centralized exception handling middleware."
        ],
        "improvements": {
            "arch": "Implement Redis distributed lock (`Redlock`) around card spend limit checks to serialize transaction authorization.",
            "data": "Add immutable audit log table recording approver user ID, timestamp, and notes for all expense approvals.",
            "api": "Implement ASP.NET Core ProblemDetails standardized RFC 7807 error responses.",
            "frontend": "Integrate camera receipt capture and auto-cropping in React.",
            "devops": "Add unit tests verifying expense policy rule engine evaluations."
        },
        "diff_title": "Atomic Spend Limit Guard with Distributed Redis Lock",
        "diff_before": """// Endpoints/Expenses.cs - Flawed: Race condition allows exceeding card limit
app.MapPost("/api/transactions/authorize", async (AppDbContext db, AuthorizeTransactionDto dto) => {
    var card = await db.Cards.FindAsync(dto.CardId);
    var currentMonthSpend = await db.Transactions
        .Where(t => t.CardId == dto.CardId && t.Date.Month == DateTime.UtcNow.Month)
        .SumAsync(t => t.Amount);

    // Race window: Concurrent swipes can both pass this check and exceed MonthlyLimit!
    if (currentMonthSpend + dto.Amount > card.MonthlyLimit)
        return Results.BadRequest("Limit exceeded");

    db.Transactions.Add(new Transaction(dto));
    await db.SaveChangesAsync();
    return Results.Ok();
});""",
        "diff_after": """// Endpoints/Expenses.cs - Hardened: Redis Distributed Lock Authorization Guard
app.MapPost("/api/transactions/authorize", async (AppDbContext db, IConnectionMultiplexer redis, AuthorizeTransactionDto dto) => {
    var lockKey = $"card-lock:{dto.CardId}";
    var lockValue = Guid.NewGuid().ToString();
    var database = redis.GetDatabase();

    // Acquire distributed lock for 5 seconds
    if (!await database.LockTakeAsync(lockKey, lockValue, TimeSpan.FromSeconds(5)))
        return Results.Conflict("Concurrent transaction in progress, please retry.");

    try
    {
        var card = await db.Cards.FindAsync(dto.CardId);
        var currentSpend = await db.Transactions
            .Where(t => t.CardId == dto.CardId && t.Date.Month == DateTime.UtcNow.Month)
            .SumAsync(t => t.Amount);

        if (currentSpend + dto.Amount > card.MonthlyLimit)
            return Results.BadRequest(new ProblemDetails { Detail = "Transaction exceeds monthly card limit" });

        db.Transactions.Add(new Transaction(dto));
        await db.SaveChangesAsync();
        return Results.Ok(new { Authorized = true });
    }
    finally
    {
        await database.LockReleaseAsync(lockKey, lockValue);
    }
});"""
    },
    {
        "slug": "netstripe",
        "title": "NetStripe — Subscription Billing & Invoicing Engine",
        "path": r"c:\Users\Owner\Desktop\.netstripe",
        "stack": ".NET 8, Minimal APIs, EF Core, PostgreSQL, React",
        "summary": "Stripe Billing and Chargebee clone: recurring subscription management, tiered seat licenses, proration calculations on plan upgrades, and automated dunning workflows.",
        "strengths": [
            "Lightweight and clean Minimal API architecture.",
            "Subscription lifecycle states (Trialing, Active, PastDue, Canceled).",
            "Proration calculation formulas for mid-billing-cycle upgrades."
        ],
        "deficiencies": [
            "Proration calculations use naive integer division, dropping cents and causing rounding imbalances in financial ledgers.",
            "Dunning retry worker lacks exponential backoff, hammering failed cards repeatedly on consecutive days.",
            "Webhook handlers lack idempotency protection against duplicate event delivery.",
            "Missing indexes on `Subscriptions(CustomerId, Status, CurrentPeriodEnd)`."
        ],
        "improvements": {
            "arch": "Implement State Machine pattern using Stateless library to strictly govern subscription lifecycle transitions.",
            "data": "Enforce banker's rounding (`MidpointRounding.ToEven`) on all proration calculations.",
            "api": "Add Idempotent Webhook event consumer checking event IDs against database before processing.",
            "frontend": "Provide subscription timeline visualization showing renewal dates and upcoming prorations.",
            "devops": "Add unit test suite verifying proration math across leap years and month boundaries."
        },
        "diff_title": "Precise Proration Calculator with Banker's Rounding",
        "diff_before": """// Services/BillingService.cs - Flawed: Floating point math & missing rounding policy
public decimal CalculateProration(decimal oldPlanPrice, decimal newPlanPrice, int daysRemaining, int totalDays)
{
    // Floating point math causes rounding discrepancies!
    double unusedRefund = (double)oldPlanPrice * ((double)daysRemaining / totalDays);
    double newCharge = (double)newPlanPrice * ((double)daysRemaining / totalDays);
    return (decimal)(newCharge - unusedRefund);
}""",
        "diff_after": """// Services/BillingService.cs - Hardened: Exact Decimal Math & Banker's Rounding
public decimal CalculateProration(decimal oldPlanPrice, decimal newPlanPrice, int daysRemaining, int totalDays)
{
    if (totalDays <= 0) throw new ArgumentException("Total days must be positive.");

    // High precision decimal ratio
    decimal ratio = (decimal)daysRemaining / totalDays;

    decimal unusedRefund = Math.Round(oldPlanPrice * ratio, 2, MidpointRounding.ToEven);
    decimal newCharge = Math.Round(newPlanPrice * ratio, 2, MidpointRounding.ToEven);

    return newCharge - unusedRefund;
}"""
    },
    {
        "slug": "nethris",
        "title": "NetHRIS — Enterprise Human Resources Information System",
        "path": r"c:\Users\Owner\Desktop\.nethris",
        "stack": ".NET 8, ASP.NET Core, EF Core, SQLite / PostgreSQL, React",
        "summary": "Core HR platform: employee directory, organizational hierarchy reporting trees, paid time off (PTO) accrual calculations, and leave approval workflows.",
        "strengths": [
            "Comprehensive HR domain modeling (Employee, Department, JobTitle, LeaveRequest, PTOAccrual).",
            "Manager approval hierarchy workflows.",
            "Clear PTO accrual formulas."
        ],
        "deficiencies": [
            "PTO balance race condition: concurrent leave requests can both pass balance checks, driving employee PTO balances negative.",
            "Employee PII (date of birth, home address, emergency contacts) returned unredacted to non-HR users.",
            "Organizational chart queries execute N+1 database calls traversing employee manager relationships.",
            "Missing unit test coverage for PTO accrual policy edge cases."
        ],
        "improvements": {
            "arch": "Implement strict field-level authorization / DTO projections to shield employee PII from non-HR personnel.",
            "data": "Add database constraint `CHECK (PtoBalanceHours >= 0)` to guarantee zero balance overdrafts.",
            "api": "Query organizational reporting charts using PostgreSQL Recursive Common Table Expressions (CTE).",
            "frontend": "Build an interactive organizational chart tree using React Flow.",
            "devops": "Add automated seed data verifying 5 levels of organizational hierarchy."
        },
        "diff_title": "Atomic PTO Balance Check with Pessimistic Lock & DTO PII Shielding",
        "diff_before": """// Controllers/LeaveController.cs - Flawed: Unlocked PTO balance check & exposes PII
[HttpPost("request-pto")]
public async Task<IActionResult> RequestPto([FromBody] PtoRequestDto dto)
{
    var employee = await _context.Employees.FindAsync(dto.EmployeeId);
    if (employee.PtoBalanceHours < dto.HoursRequested)
        return BadRequest("Insufficient PTO balance");

    // Race condition: Two requests submitted simultaneously can overdraw PTO balance!
    employee.PtoBalanceHours -= dto.HoursRequested;
    await _context.SaveChangesAsync();
    return Ok(employee); // Leaks PII (SSN, HomeAddress) in response!
}""",
        "diff_after": """// Controllers/LeaveController.cs - Hardened: Locked Transaction & Sanitized DTO
[HttpPost("request-pto")]
public async Task<ActionResult<LeaveRequestResultDto>> RequestPto([FromBody] PtoRequestDto dto, CancellationToken ct)
{
    using var transaction = await _context.Database.BeginTransactionAsync(ct);

    // Row lock on Employee prevents concurrent PTO balance deduction
    var employee = await _context.Employees
        .FromSqlRaw("SELECT * FROM \"Employees\" WHERE \"Id\" = {0} FOR UPDATE", dto.EmployeeId)
        .FirstOrDefaultAsync(ct);

    if (employee is null) return NotFound();
    if (employee.PtoBalanceHours < dto.HoursRequested)
        return Conflict("Insufficient PTO balance. Current: " + employee.PtoBalanceHours);

    employee.PtoBalanceHours -= dto.HoursRequested;
    
    var leave = new LeaveRequest(employee.Id, dto.StartDate, dto.EndDate, dto.HoursRequested);
    _context.LeaveRequests.Add(leave);

    await _context.SaveChangesAsync(ct);
    await transaction.CommitAsync(ct);

    // Return sanitized DTO with zero PII exposure
    return Ok(new LeaveRequestResultDto(leave.Id, leave.Status, employee.PtoBalanceHours));
}"""
    }
]

TEMPLATE = """# Architectural Review & Improvement Proposal: {title}

**Document ID**: `DOTNET-{slug}`  
**Project Slug**: `{slug}`  
**Location**: `{path}`  
**Category**: Desktop .NET Clean Architecture Systems  
**Primary Tech Stack**: {stack}  
**Current Maturity Level**: Production Architecture / Multi-Project .NET Solution

---

## 1. Executive Summary

{summary}

This document delivers a thorough technical audit of `{slug}`, evaluating its domain modeling, clean architecture boundaries, concurrency resilience, database query efficiency, and enterprise security posture. Concrete code diffs and architectural patterns are provided to elevate the solution to enterprise production readiness.

---

## 2. Current Architecture & Strengths

### Strengths & Notable Patterns
{strengths_md}

---

## 3. Critical Deficiencies & Technical Debt

A rigorous examination of the solution structure reveals several key areas requiring architectural hardening:

{deficiencies_md}

---

## 4. Targeted Concrete Improvements (Action Plan)

### A. Architecture & Clean Boundaries
- {arch_imp}

### B. Data Layer, EF Core & Concurrency
- {data_imp}

### C. API & Enterprise Security Layer
- {api_imp}

### D. Frontend & Integration
- {frontend_imp}

### E. DevOps, Reliability & Observability
- {devops_imp}

---

## 5. Concrete Code Diff / Implementation Blueprint

### {diff_title}

#### Before (Vulnerable / Flawed Implementation)
```csharp
{diff_before}
```

#### After (Hardened Production Architecture)
```csharp
{diff_after}
```

---

## 6. Verification Gates & Action Items

- [ ] Implement the architectural refactor shown in Section 5.
- [ ] Run `dotnet test` and verify all unit and integration tests pass.
- [ ] Execute concurrent stress testing to confirm absence of race conditions.
"""

def generate():
    out_dir = os.path.join("masterdocs", "04-desktop-dotnet-systems")
    os.makedirs(out_dir, exist_ok=True)

    for p in DOTNET_PROJECTS:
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
