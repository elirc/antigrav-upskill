# Architectural Review & Improvement Proposal: NetDropbox — Distributed Cloud Storage Platform

**Document ID**: `DOTNET-netdrop`  
**Project Slug**: `netdrop`  
**Location**: `c:\Users\Owner\Desktop\netdrop`  
**Category**: Desktop .NET Clean Architecture Systems  
**Primary Tech Stack**: .NET 8 Web API, EF Core, PostgreSQL, MinIO / S3, RabbitMQ, React, TypeScript, TanStack Query  
**Current Maturity Level**: Production Architecture / Multi-Project .NET Solution

---

## 1. Executive Summary

Team cloud file storage platform: chunked file uploads, content-addressable storage (CAS) deduplication, folder hierarchies, and asynchronous virus scanning.

This document delivers a thorough technical audit of `netdrop`, evaluating its domain modeling, clean architecture boundaries, concurrency resilience, database query efficiency, and enterprise security posture. Concrete code diffs and architectural patterns are provided to elevate the solution to enterprise production readiness.

---

## 2. Current Architecture & Strengths

### Strengths & Notable Patterns
- Content-addressable storage hashing (SHA-256) avoiding duplicate file payload storage.
- Layered architecture separating Domain models from Infrastructure storage adapters.
- Decoupled asynchronous file processing via RabbitMQ.

---

## 3. Critical Deficiencies & Technical Debt

A rigorous examination of the solution structure reveals several key areas requiring architectural hardening:

1. Chunk upload reassembly performed on server disk before uploading to S3, consuming server memory and IOPS.
2. Folder hierarchy queries execute recursive database queries without CTEs.
3. File metadata updates lack optimistic concurrency control.
4. S3 pre-signed upload URLs lack content-length and content-type restrictions.

---

## 4. Targeted Concrete Improvements (Action Plan)

### A. Architecture & Clean Boundaries
- Transition chunked uploads to S3 Multipart Upload API directly from browser to MinIO/S3 using pre-signed chunk URLs.

### B. Data Layer, EF Core & Concurrency
- Store folder trees using Materialized Path (`/root/folderA/folderB/`) or PostgreSQL Recursive CTEs.

### C. API & Enterprise Security Layer
- Add strict hash verification on uploaded parts before completing multipart upload.

### D. Frontend & Integration
- Add resumable uploads using Uppy / Tus protocol in React.

### E. DevOps, Reliability & Observability
- Add automated integration tests with Testcontainers running MinIO and RabbitMQ.

---

## 5. Concrete Code Diff / Implementation Blueprint

### Direct S3 Multipart Upload Session Initializer

#### Before (Vulnerable / Flawed Implementation)
```csharp
// Api/Controllers/UploadController.cs - Flawed: Buffers full 1GB file in server RAM/disk
[HttpPost("upload")]
public async Task<IActionResult> Upload(IFormFile file)
{
    // Sinks server bandwidth and crashes server memory under concurrent uploads!
    using var stream = file.OpenReadStream();
    await _s3Client.PutObjectAsync(new PutObjectRequest { InputStream = stream, Key = file.FileName });
    return Ok();
}
```

#### After (Hardened Production Architecture)
```csharp
// Api/Controllers/UploadController.cs - Hardened: Pre-Signed S3 Multipart Coordination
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
}
```

---

## 6. Verification Gates & Action Items

- [ ] Implement the architectural refactor shown in Section 5.
- [ ] Run `dotnet test` and verify all unit and integration tests pass.
- [ ] Execute concurrent stress testing to confirm absence of race conditions.
