# Architectural Review & Improvement Proposal: NetHRIS — Enterprise Human Resources Information System

**Document ID**: `DOTNET-nethris`  
**Project Slug**: `nethris`  
**Location**: `c:\Users\Owner\Desktop\.nethris`  
**Category**: Desktop .NET Clean Architecture Systems  
**Primary Tech Stack**: .NET 8, ASP.NET Core, EF Core, SQLite / PostgreSQL, React  
**Current Maturity Level**: Production Architecture / Multi-Project .NET Solution

---

## 1. Executive Summary

Core HR platform: employee directory, organizational hierarchy reporting trees, paid time off (PTO) accrual calculations, and leave approval workflows.

This document delivers a thorough technical audit of `nethris`, evaluating its domain modeling, clean architecture boundaries, concurrency resilience, database query efficiency, and enterprise security posture. Concrete code diffs and architectural patterns are provided to elevate the solution to enterprise production readiness.

---

## 2. Current Architecture & Strengths

### Strengths & Notable Patterns
- Comprehensive HR domain modeling (Employee, Department, JobTitle, LeaveRequest, PTOAccrual).
- Manager approval hierarchy workflows.
- Clear PTO accrual formulas.

---

## 3. Critical Deficiencies & Technical Debt

A rigorous examination of the solution structure reveals several key areas requiring architectural hardening:

1. PTO balance race condition: concurrent leave requests can both pass balance checks, driving employee PTO balances negative.
2. Employee PII (date of birth, home address, emergency contacts) returned unredacted to non-HR users.
3. Organizational chart queries execute N+1 database calls traversing employee manager relationships.
4. Missing unit test coverage for PTO accrual policy edge cases.

---

## 4. Targeted Concrete Improvements (Action Plan)

### A. Architecture & Clean Boundaries
- Implement strict field-level authorization / DTO projections to shield employee PII from non-HR personnel.

### B. Data Layer, EF Core & Concurrency
- Add database constraint `CHECK (PtoBalanceHours >= 0)` to guarantee zero balance overdrafts.

### C. API & Enterprise Security Layer
- Query organizational reporting charts using PostgreSQL Recursive Common Table Expressions (CTE).

### D. Frontend & Integration
- Build an interactive organizational chart tree using React Flow.

### E. DevOps, Reliability & Observability
- Add automated seed data verifying 5 levels of organizational hierarchy.

---

## 5. Concrete Code Diff / Implementation Blueprint

### Atomic PTO Balance Check with Pessimistic Lock & DTO PII Shielding

#### Before (Vulnerable / Flawed Implementation)
```csharp
// Controllers/LeaveController.cs - Flawed: Unlocked PTO balance check & exposes PII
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
}
```

#### After (Hardened Production Architecture)
```csharp
// Controllers/LeaveController.cs - Hardened: Locked Transaction & Sanitized DTO
[HttpPost("request-pto")]
public async Task<ActionResult<LeaveRequestResultDto>> RequestPto([FromBody] PtoRequestDto dto, CancellationToken ct)
{
    using var transaction = await _context.Database.BeginTransactionAsync(ct);

    // Row lock on Employee prevents concurrent PTO balance deduction
    var employee = await _context.Employees
        .FromSqlRaw("SELECT * FROM "Employees" WHERE "Id" = {0} FOR UPDATE", dto.EmployeeId)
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
}
```

---

## 6. Verification Gates & Action Items

- [ ] Implement the architectural refactor shown in Section 5.
- [ ] Run `dotnet test` and verify all unit and integration tests pass.
- [ ] Execute concurrent stress testing to confirm absence of race conditions.
