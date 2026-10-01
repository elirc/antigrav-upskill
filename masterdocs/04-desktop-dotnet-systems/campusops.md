# Architectural Review & Improvement Proposal: CampusOps — University Facilities Operations Platform

**Document ID**: `DOTNET-campusops`  
**Project Slug**: `campusops`  
**Location**: `c:\Users\Owner\Desktop\campusops`  
**Category**: Desktop .NET Clean Architecture Systems  
**Primary Tech Stack**: .NET 8 / C#, Clean Architecture (Api, Core, Contracts), EF Core, PostgreSQL, React (Vite)  
**Current Maturity Level**: Production Architecture / Multi-Project .NET Solution

---

## 1. Executive Summary

Fifteen-sprint university facilities management platform: work orders, preventive maintenance scheduling, technician dispatch, room reservation holds, and building asset registries.

This document delivers a thorough technical audit of `campusops`, evaluating its domain modeling, clean architecture boundaries, concurrency resilience, database query efficiency, and enterprise security posture. Concrete code diffs and architectural patterns are provided to elevate the solution to enterprise production readiness.

---

## 2. Current Architecture & Strengths

### Strengths & Notable Patterns
- Strict clean architecture segregating Core domain models from Contracts and API layers.
- Sprint-by-sprint pedagogy designed to build production C#/.NET engineering discipline.
- Comprehensive domain entities (WorkOrder, Technician, Building, MaintenanceSchedule).

---

## 3. Critical Deficiencies & Technical Debt

A rigorous examination of the solution structure reveals several key areas requiring architectural hardening:

1. Work order assignment allows concurrent dispatchers to double-assign technicians without optimistic concurrency tokens (`[Timestamp]` or `xmin`).
2. Missing asynchronous cancellation tokens (`CancellationToken`) across EF Core database queries, preventing graceful request cancellation.
3. Direct entity exposure in API controllers without strict DTO request/response mapping.
4. Lack of database indexes on `WorkOrders(BuildingId, Status, CreatedAt)`.

---

## 4. Targeted Concrete Improvements (Action Plan)

### A. Architecture & Clean Boundaries
- Implement MediatR CQRS pattern with separation of Command and Query handlers to decouple business rules from API controllers.

### B. Data Layer, EF Core & Concurrency
- Enforce PostgreSQL concurrency token via EF Core `UseXminAsConcurrencyVersion()` to prevent simultaneous overwrite conflicts.

### C. API & Enterprise Security Layer
- Enforce FluentValidation pipeline behaviors before command handler execution.

### D. Frontend & Integration
- Add optimistic UI updates in React with automatic rollback on concurrency conflict (409).

### E. DevOps, Reliability & Observability
- Add Testcontainers for .NET to execute integration tests against real containerized PostgreSQL instances.

---

## 5. Concrete Code Diff / Implementation Blueprint

### Optimistic Concurrency & MediatR Command Handler with CancellationToken

#### Before (Vulnerable / Flawed Implementation)
```csharp
// Api/Controllers/WorkOrdersController.cs - Flawed: Direct DB update, no concurrency token, no CancellationToken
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
}
```

#### After (Hardened Production Architecture)
```csharp
// Core/Features/WorkOrders/Commands/AssignTechnicianCommand.cs - Hardened: CQRS & Concurrency Safe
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
}
```

---

## 6. Verification Gates & Action Items

- [ ] Implement the architectural refactor shown in Section 5.
- [ ] Run `dotnet test` and verify all unit and integration tests pass.
- [ ] Execute concurrent stress testing to confirm absence of race conditions.
