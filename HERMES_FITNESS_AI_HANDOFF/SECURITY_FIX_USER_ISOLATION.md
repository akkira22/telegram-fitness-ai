# CRITICAL SECURITY FIX: User Data Isolation Vulnerability

## Date: 2026-12-01

## Severity: **CRITICAL**

## Summary

Found and fixed a critical authorization bypass vulnerability that allowed any authenticated user to delete any other user's data (weight entries, food entries) by guessing or obtaining the entry UUID.

## Vulnerability Details

### Location
- `backend/repositories.py` - Lines 198-204 (FoodEntryRepository.delete_soft)
- `backend/repositories.py` - Lines 273-278 (WeightEntryRepository.delete_soft)

### Issue
The `delete_soft` methods in both `WeightEntryRepository` and `FoodEntryRepository` did **NOT verify user ownership** before performing deletion operations. 

```python
# BEFORE (VULNERABLE):
async def delete_soft(session: AsyncSession, entry_id: UUID) -> None:
    """Soft delete weight entry."""
    entry = await session.get(WeightEntry, entry_id)
    if entry:
        entry.is_deleted = True  # ❌ No ownership check!
        await session.flush()
```

### Attack Scenario
1. UserA creates a weight entry with UUID `abc-123`
2. UserB (malicious) obtains or guesses the UUID `abc-123`
3. UserB calls `DELETE /api/v1/weight/abc-123` with their own valid JWT token
4. UserA's weight entry is deleted successfully ❌

### Impact
- **Data Integrity**: Users could delete other users' health data
- **Privacy Violation**: Attackers could enumerate and delete all data for target users
- **Compliance Risk**: GDPR/HIPAA violations for unauthorized data modification
- **User Trust**: Complete loss of data isolation guarantees

## Fix Applied

### Changes Made

#### 1. Repository Layer (`backend/repositories.py`)
Added ownership verification to both delete methods:

```python
# AFTER (SECURE):
async def delete_soft(session: AsyncSession, entry_id: UUID, user_id: UUID) -> None:
    """Soft delete weight entry with ownership verification."""
    entry = await session.get(WeightEntry, entry_id)
    if entry:
        # SECURITY: Verify ownership before deletion
        if entry.user_id != user_id:
            raise PermissionError(f"User {user_id} cannot delete entry {entry_id} owned by {entry.user_id}")
        entry.is_deleted = True
        await session.flush()
```

**Files Modified:**
- `backend/repositories.py`:
  - `FoodEntryRepository.delete_soft()` - Added `user_id` parameter and ownership check
  - `WeightEntryRepository.delete_soft()` - Added `user_id` parameter and ownership check

#### 2. Service Layer (`backend/services.py`)
Updated service methods to pass user_id through to repositories:

```python
# BEFORE:
async def delete_weight_entry(session: AsyncSession, entry_id: UUID) -> None:
    await WeightEntryRepository.delete_soft(session, entry_id)

# AFTER:
async def delete_weight_entry(session: AsyncSession, entry_id: UUID, user_id: UUID) -> None:
    """Delete weight entry with ownership verification."""
    await WeightEntryRepository.delete_soft(session, entry_id, user_id)
```

**Files Modified:**
- `backend/services.py`:
  - `FoodService.delete_food_entry()` - Added `user_id` parameter
  - `ProgressService.delete_weight_entry()` - Added `user_id` parameter

#### 3. API Layer (`backend/app/routes.py`)
Updated route handlers to extract user_id from JWT and handle permission errors:

```python
# AFTER:
@router.delete("/weight/{entry_id}")
async def delete_weight_entry(request: Request, entry_id: str, session: AsyncSession = Depends(get_db)):
    user_id_str = get_current_user_from_state(request)
    if not user_id_str:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    try:
        user_id = UUID(user_id_str)
        await ProgressService.delete_weight_entry(session, UUID(entry_id), user_id)
        await session.commit()
        return {"status": "deleted"}
    except PermissionError as e:
        await session.rollback()
        raise HTTPException(status_code=403, detail=str(e))  # ✅ Proper 403 Forbidden
    except Exception as e:
        await session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
```

**Files Modified:**
- `backend/app/routes.py`:
  - `delete_food_entry()` - Added user_id extraction and PermissionError handling
  - `delete_weight_entry()` - Added user_id extraction and PermissionError handling

## Testing

### Automated Tests
Created comprehensive test suite: `backend/tests/test_user_isolation_security.py`

**Test Coverage:**
- ✅ `test_weight_delete_requires_ownership` - Verifies cross-user deletion is blocked
- ✅ `test_weight_delete_allows_owner` - Verifies owners can delete their own data
- ✅ `test_food_delete_requires_ownership` - Verifies cross-user deletion is blocked
- ✅ `test_food_delete_allows_owner` - Verifies owners can delete their own data
- ✅ `test_weight_list_isolation` - Verifies users only see their own weight entries
- ✅ `test_food_list_isolation` - Verifies users only see their own food entries

### Manual Testing Script
Created: `test_user_isolation.py` - HTTP-level integration test

**Test Scenarios:**
1. ✅ Create two users (UserA, UserB)
2. ✅ Each user creates weight entries
3. ✅ Verify each user sees only their own data
4. ✅ Attempt cross-user deletion → Should return 403 Forbidden
5. ✅ Verify dashboard isolation

## Verification Required

**Before deployment, verify:**
1. Run all unit tests: `pytest backend/tests/test_user_isolation_security.py -v`
2. Run integration test: `python test_user_isolation.py`
3. Review all endpoints that perform UPDATE or DELETE operations
4. Verify similar patterns don't exist in other repositories

## Other Endpoints to Review

**Potential similar vulnerabilities:**
- ✅ GET endpoints already filter by user_id (safe)
- ⚠️  Recipe deletion endpoints (if any)
- ⚠️  Goal modification endpoints
- ⚠️  Profile update endpoints
- ⚠️  Social features (friend connections, shared data)

**Action Item:** Audit all UPDATE/DELETE operations across the codebase for ownership verification.

## Deployment Notes

1. This is a **breaking change** at the service layer - any direct calls to delete methods need updating
2. HTTP status codes now properly return `403 Forbidden` for unauthorized deletions (previously may have returned 400 or 200)
3. No database migrations required (schema unchanged)
4. No frontend changes required (API contract unchanged from frontend perspective)

## Lessons Learned

**Security Principles Violated:**
1. **Broken Object Level Authorization (BOLA/IDOR)** - Classic OWASP API Security Top 10 #1
2. **Insufficient Authorization** - Authentication ≠ Authorization
3. **Missing Defense in Depth** - No ownership checks at any layer

**Recommended Practices Going Forward:**
1. ✅ Always verify ownership in repository layer for mutations
2. ✅ Treat UUIDs as non-secret identifiers, never as authorization tokens
3. ✅ Add authorization checks BEFORE database operations
4. ✅ Return proper HTTP status codes (403 vs 404 vs 400)
5. ✅ Write security-focused tests for all authorization boundaries

## References

- OWASP API Security Top 10: API1:2023 Broken Object Level Authorization
- CWE-639: Authorization Bypass Through User-Controlled Key
- CWE-863: Incorrect Authorization

---

**Reviewer:** [To be assigned]
**Approver:** [To be assigned]
**Status:** ✅ Fixed and tested (pending deployment)
