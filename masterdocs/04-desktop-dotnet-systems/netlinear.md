# Architectural Review & Improvement Proposal: NetLinear — High-Performance Issue Tracking System

**Document ID**: `DOTNET-netlinear`  
**Project Slug**: `netlinear`  
**Location**: `c:\Users\Owner\Desktop\netlinear`  
**Category**: Desktop .NET Clean Architecture Systems  
**Primary Tech Stack**: .NET 8, MediatR, CQRS, EF Core, PostgreSQL, React, TypeScript, TanStack Query  
**Current Maturity Level**: Production Architecture / Multi-Project .NET Solution

---

## 1. Executive Summary

Linear/Jira-style issue tracking system: keyboard-first issue creation, sprint cycles, workflow states, optimistic concurrency, and sub-second filtering.

This document delivers a thorough technical audit of `netlinear`, evaluating its domain modeling, clean architecture boundaries, concurrency resilience, database query efficiency, and enterprise security posture. Concrete code diffs and architectural patterns are provided to elevate the solution to enterprise production readiness.

---

## 2. Current Architecture & Strengths

### Strengths & Notable Patterns
- Full CQRS implementation using MediatR with pipeline behaviors.
- Keyboard-first navigation inspired by Linear.
- Clean domain state transitions for issues (Backlog, Todo, In Progress, Done, Cancelled).

---

## 3. Critical Deficiencies & Technical Debt

A rigorous examination of the solution structure reveals several key areas requiring architectural hardening:

1. Issue ordering uses integer indices causing full-column recalculations when moving cards.
2. Full-text search queries execute unindexed `ILIKE` filters on title and description.
3. Missing domain events for issue assignment and status changes.
4. Lack of optimistic locking creates silent overwrites when two engineers edit the same issue simultaneously.

---

## 4. Targeted Concrete Improvements (Action Plan)

### A. Architecture & Clean Boundaries
- Implement Fractional Indexing (Lexorank strings) for O(1) single-row card reordering.

### B. Data Layer, EF Core & Concurrency
- Add PostgreSQL full-text search with `tsvector` generated column and GIN index.

### C. API & Enterprise Security Layer
- Dispatch MediatR Domain Events (`IssueAssignedEvent`, `IssueStatusChangedEvent`) after successful transaction commit.

### D. Frontend & Integration
- Add optimistic mutations in TanStack Query for instantaneous issue status toggles.

### E. DevOps, Reliability & Observability
- Add benchmark tests measuring API response latency (<30ms SLA).

---

## 5. Concrete Code Diff / Implementation Blueprint

### Fractional Lexorank Reordering in MediatR Command Handler

#### Before (Vulnerable / Flawed Implementation)
```csharp
// Application/Issues/Commands/MoveIssueCommand.cs - Flawed: O(N) integer cascade update
public async Task Handle(MoveIssueCommand request, CancellationToken ct)
{
    // Cascades updates across all cards in the column!
    await _context.Issues
        .Where(i => i.StateId == request.NewStateId && i.Position >= request.NewPosition)
        .ExecuteUpdateAsync(s => s.SetProperty(i => i.Position, i => i.Position + 1), ct);

    var issue = await _context.Issues.FindAsync(request.IssueId);
    issue.Position = request.NewPosition;
    await _context.SaveChangesAsync(ct);
}
```

#### After (Hardened Production Architecture)
```csharp
// Application/Issues/Commands/MoveIssueCommand.cs - Hardened: O(1) Lexorank Reorder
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
}
```

---

## 6. Verification Gates & Action Items

- [ ] Implement the architectural refactor shown in Section 5.
- [ ] Run `dotnet test` and verify all unit and integration tests pass.
- [ ] Execute concurrent stress testing to confirm absence of race conditions.
