# Architectural Review & Improvement Proposal: MeterForge — Multi-Tenant Usage-Based Billing Engine

**Document ID**: `DOTNET-meterforge`  
**Project Slug**: `meterforge`  
**Location**: `c:\Users\Owner\Desktop\meterforge`  
**Category**: Desktop .NET Clean Architecture Systems  
**Primary Tech Stack**: .NET 8, Clean Architecture (Api, Application, Contracts, Domain), EF Core, PostgreSQL  
**Current Maturity Level**: Production Architecture / Multi-Project .NET Solution

---

## 1. Executive Summary

Fifteen-sprint high-throughput usage metering and subscription billing platform: meter event ingestion, tiered pricing calculation, billing cycle rollovers, and Stripe invoicing.

This document delivers a thorough technical audit of `meterforge`, evaluating its domain modeling, clean architecture boundaries, concurrency resilience, database query efficiency, and enterprise security posture. Concrete code diffs and architectural patterns are provided to elevate the solution to enterprise production readiness.

---

## 2. Current Architecture & Strengths

### Strengths & Notable Patterns
- Industrial clean architecture with distinct Domain, Application, and Contracts layers.
- High-throughput meter ingestion endpoint design.
- Comprehensive pricing models (flat rate, per-unit, volume, graduated/tiered pricing).

---

## 3. Critical Deficiencies & Technical Debt

A rigorous examination of the solution structure reveals several key areas requiring architectural hardening:

1. High ingestion volume triggers severe database connection starvation: each raw meter event does an immediate direct insert rather than batch buffering.
2. Floating point math used in billing calculations instead of `decimal`, risking fractional currency drift.
3. Invoice generation runs synchronous unindexed aggregations across millions of raw meter events, locking PostgreSQL tables.
4. Missing idempotency key deduplication on meter ingestion: duplicated network retries result in fraudulent over-billing.

---

## 4. Targeted Concrete Improvements (Action Plan)

### A. Architecture & Clean Boundaries
- Introduce an asynchronous ingestion buffer using Channel<MeterEvent> or Kafka/RabbitMQ to write meter events in high-speed micro-batches (1,000 events per insert).

### B. Data Layer, EF Core & Concurrency
- Pre-aggregate raw meter counts into hourly/daily rollup summary tables using PostgreSQL TimescaleDB hypertable or materialized views.

### C. API & Enterprise Security Layer
- Enforce strict UUIDv7 or `Idempotency-Key` headers on `/api/meters/events` to reject duplicate payloads.

### D. Frontend & Integration
- Provide live usage gauges using SignalR push updates.

### E. DevOps, Reliability & Observability
- Add k6 load tests verifying 10,000 events/sec ingestion throughput.

---

## 5. Concrete Code Diff / Implementation Blueprint

### High-Throughput Meter Event Ingestion via System.Threading.Channels

#### Before (Vulnerable / Flawed Implementation)
```csharp
// Api/Controllers/MeterEventsController.cs - Flawed: Direct DB insert per HTTP request
[HttpPost]
public async Task<IActionResult> IngestEvent([FromBody] MeterEventDto dto)
{
    // High-frequency request hammers Postgres connection pool!
    var entity = new MeterEvent { CustomerId = dto.CustomerId, Metric = dto.Metric, Value = dto.Value };
    _context.MeterEvents.Add(entity);
    await _context.SaveChangesAsync();
    return Accepted();
}
```

#### After (Hardened Production Architecture)
```csharp
// Application/Services/MeterIngestionQueue.cs - Hardened: Non-Blocking Memory Channel Buffer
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

// Background Worker drains channel in batches of 1,000 using EF Core BulkInsert or NpgsqlBinaryImporter
```

---

## 6. Verification Gates & Action Items

- [ ] Implement the architectural refactor shown in Section 5.
- [ ] Run `dotnet test` and verify all unit and integration tests pass.
- [ ] Execute concurrent stress testing to confirm absence of race conditions.
