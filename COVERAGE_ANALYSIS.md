# Test Coverage Analysis

> Generated: 2026-03-03
> Tool: `pytest-cov 7.13.4` / Python 3.11
> Command: `pytest --cov=src --cov-report=term-missing`

---

## Summary

| Module | Statements | Covered | **Coverage** |
|---|---|---|---|
| `src/utils.py` | 32 | 31 | **97 %** |
| `src/user_service.py` | 94 | 72 | **77 %** |
| `src/payment_processor.py` | 85 | 56 | **66 %** |
| `src/notification.py` | 82 | 0 | **0 %** |
| **Total** | **293** | **159** | **54 %** |

Overall coverage sits at **54 %**, which is well below the 80 % threshold commonly used as a minimum quality gate. The headline number masks an even more serious problem: the most business-critical paths (refunds, password changes, notifications) are completely untested.

---

## Module-by-Module Findings

### 1. `src/utils.py` — 97 % ✅ (minor gap)

**What is covered well:** `slugify`, `paginate` (all branches including empty list and out-of-range page), `mask_email`, and `clamp` are all fully exercised.

**Gap:**

| Function | Missing lines | Risk |
|---|---|---|
| `utcnow` | line 40 | Low |

`utcnow()` is a one-liner wrapper around `datetime.now(tz=timezone.utc)` and is currently never called in any test. Because it wraps a stdlib function the direct business risk is negligible, but callers that depend on it for timestamping records are not exercised end-to-end.

**Recommended fix:** Add a test that calls `utcnow()`, asserts the return is timezone-aware (`result.tzinfo is not None`), and is approximately equal to `datetime.now(tz=timezone.utc)`.

---

### 2. `src/user_service.py` — 77 % ⚠️ (significant gaps)

**What is covered well:** `create_user` (happy path + duplicate email + invalid email + short password), `get_user` (found + not found), `authenticate` (correct credentials + wrong password), `list_users` (all users).

**Gaps:**

| Function / Area | Missing lines | What is not tested | Risk |
|---|---|---|---|
| `_validate_password` | 64, 66 | Missing-uppercase and missing-digit branches | **High** — password policy silently unenforced |
| `User.to_dict` | 40 | Serialisation method never called | Medium |
| `UserService.update_user` | 108–115 | Entire method | **High** — field-update logic, invalid-field guard |
| `UserService.change_password` | 120–124 | Entire method | **High** — wrong-current-password rejection, new password validation |
| `UserService.delete_user` | 127–129 | Entire method | Medium |
| `UserService.get_by_email` | 144 | Branch where email is found (returns user) | Medium |
| `UserService.list_users` | 150 | `active_only=True` filter | Medium |
| `UserService.authenticate` | 156 | Inactive-user early return | **High** — suspended accounts could authenticate |

**Priority recommendations:**

1. **`_validate_password` missing branches** — The two uncovered lines are the raises for "no uppercase" and "no digit". Without these tests a regression could silently weaken the password policy. Add:
   ```python
   def test_password_missing_uppercase_raises(self, service):
       with pytest.raises(WeakPasswordError, match="uppercase"):
           service.create_user("x@example.com", "nouppercase1")

   def test_password_missing_digit_raises(self, service):
       with pytest.raises(WeakPasswordError, match="digit"):
           service.create_user("x@example.com", "NoDigitsHere")
   ```

2. **`authenticate` inactive-user path** — A deactivated account must not be able to log in. This is a security property. Add:
   ```python
   def test_inactive_user_cannot_authenticate(self, populated_service):
       populated_service.update_user(1, is_active=False)
       assert populated_service.authenticate(VALID_EMAIL, VALID_PASSWORD) is None
   ```

3. **`update_user`** — Test both the happy path (field updated, returned) and the guard against unknown fields (`ValueError` raised).

4. **`change_password`** — Test: wrong current password raises, new password validated, password actually changed (old no longer works).

5. **`delete_user`** — Test: user removed from both `_users` and `_email_index`; subsequent `get_user` raises `UserNotFoundError`.

6. **`list_users(active_only=True)`** — Confirm deactivated users are filtered out.

---

### 3. `src/payment_processor.py` — 66 % ⚠️ (critical business-logic gaps)

**What is covered well:** Module-level constants and enum definitions, `__init__`, `charge` happy path, `_calculate_fee`.

**Gaps:**

| Function / Area | Missing lines | What is not tested | Risk |
|---|---|---|---|
| `PaymentRecord.to_dict` | 52 | Serialisation | Low |
| `PaymentProcessor.refund` | 107–129 | **Entire refund flow** | **Critical** |
| `PaymentProcessor.get_payment` | 136 | Record retrieval | Medium |
| `PaymentProcessor.list_payments` | 143–148 | Filtering by user_id and status | Medium |
| `PaymentProcessor.total_charged` | 151 | Aggregate calculation | Medium |
| `_validate_amount` | 165, 167 | Zero/negative and over-limit raises | **High** |
| `_get_record` | 177–180 | Not-found path (`PaymentError`) | Medium |

**Priority recommendations:**

1. **`refund` — entirely untested**: The refund method contains multiple guard clauses that protect against double-refunds, refunds of non-completed payments, and over-refunds. All three must be tested independently:
   ```python
   def test_full_refund(self, processor):
       record = processor.charge(1, Decimal("50.00"))
       refunded = processor.refund(record.id)
       assert refunded.status == PaymentStatus.REFUNDED

   def test_partial_refund_keeps_completed_status(self, processor):
       record = processor.charge(1, Decimal("100.00"))
       refunded = processor.refund(record.id, Decimal("10.00"))
       assert refunded.status == PaymentStatus.COMPLETED
       assert refunded.refund_amount == Decimal("10.00")

   def test_double_refund_raises(self, processor):
       record = processor.charge(1, Decimal("50.00"))
       processor.refund(record.id)
       with pytest.raises(RefundError):
           processor.refund(record.id)

   def test_refund_exceeds_amount_raises(self, processor):
       record = processor.charge(1, Decimal("50.00"))
       with pytest.raises(RefundError):
           processor.refund(record.id, record.amount + Decimal("1.00"))
   ```

2. **`_validate_amount` error paths**: Both guard branches (`<= 0` and `> MAX_TRANSACTION_AMOUNT`) must be triggered to confirm `InvalidAmountError` is raised.

3. **`charge` — currency and fee verification**: Current smoke test only uses the default USD currency. Add tests for EUR and GBP to confirm different fee rates are applied (`PROCESSING_FEES` is exercised but the different-currency branches are not meaningfully asserted).

4. **`list_payments` filters**: The two filter parameters (`user_id`, `status`) should each be tested both alone and in combination.

5. **`total_charged`**: At minimum test the happy path (sum of completed charges) and ensure refunded records do *not* contribute to the total.

---

### 4. `src/notification.py` — 0 % 🔴 (no tests at all)

This module has **zero test coverage**. It is not imported by any test file. The `NotificationService` class has 11 methods across two responsibility areas (dispatch and read/management), none of which are exercised.

**Recommended test file:** `tests/test_notification.py`

**Dispatch tests:**

| Test | What to verify |
|---|---|
| `test_send_stores_notification` | Calling `send()` returns a `Notification` and it is retrievable via `get()` |
| `test_send_empty_subject_raises` | `ValueError` raised when subject is blank |
| `test_send_empty_body_raises` | `ValueError` raised when body is blank |
| `test_send_triggers_sender_and_sets_sent_at` | When a sender callable is provided and returns `True`, `sent_at` is populated |
| `test_send_sender_failure_sent_at_remains_none` | When sender returns `False`, `sent_at` stays `None` |
| `test_send_without_sender_still_stores` | No sender configured → notification stored, `sent_at` is `None` |
| `test_send_bulk_creates_one_per_user` | `send_bulk([1, 2, 3], ...)` returns 3 notifications |

**Read / management tests:**

| Test | What to verify |
|---|---|
| `test_get_unknown_id_raises` | `KeyError` for an unknown notification ID |
| `test_mark_read` | `read` flips to `True`; idempotent on second call |
| `test_mark_all_read_returns_count` | Returns correct count; only target user's notifications affected |
| `test_list_for_user_unread_filter` | `unread_only=True` excludes already-read items |
| `test_list_for_user_channel_filter` | `channel=EMAIL` excludes IN_APP notifications |
| `test_list_for_user_sorted_newest_first` | Returned list is in descending `created_at` order |
| `test_delete_removes_notification` | Subsequent `get()` raises `KeyError` |
| `test_delete_unknown_raises` | `KeyError` raised for an unknown ID |
| `test_unread_count` | Correct count returned; decrements after `mark_read` |

---

## Cross-Cutting Gaps

Beyond the per-module gaps above, the following concerns apply across the whole suite:

### No branch coverage enforcement
The current `pytest.ini` uses statement coverage only. Several conditional branches are partially executed (a branch taken but not the alternative). Consider enabling branch coverage:

```ini
# pytest.ini
addopts = --tb=short --cov=src --cov-branch
```

This will surface additional gaps, particularly in `user_service.py` and `payment_processor.py`.

### No integration tests
All existing tests exercise single functions/methods in isolation. There are no tests that chain operations across modules (e.g., create a user → charge them → issue a refund → send a notification). These end-to-end paths can hide bugs at module boundaries.

### No parameterised edge-case tests
Only one currency is tested for payment processing; only one email shape is tested for masking. Using `@pytest.mark.parametrize` for boundary values (e.g., amount = `0`, `0.01`, `9999.99`, `10000.00`, `10000.01`) would increase confidence without proportionally increasing the number of test functions.

### Datetime-dependent code is not frozen
`utcnow()`, `Notification.created_at`, and `PaymentRecord` do not accept injectable clocks. Tests involving time should use `unittest.mock.patch` or the `freezegun` library to make assertions deterministic.

---

## Recommended Priority Order

| Priority | Area | Rationale |
|---|---|---|
| 🔴 P0 | `notification.py` test file (create from scratch) | 0 % coverage on a deployed feature |
| 🔴 P0 | `payment_processor.refund` tests | Financial logic with zero test coverage |
| 🔴 P0 | `UserService.authenticate` inactive-user path | Security property not verified |
| 🟠 P1 | `_validate_password` missing branches | Password policy silently bypassable |
| 🟠 P1 | `UserService.update_user` + `change_password` + `delete_user` | Write operations have no tests |
| 🟠 P1 | `_validate_amount` error paths | Input validation unverified |
| 🟡 P2 | Branch coverage mode in CI | Surfaces hidden conditional gaps |
| 🟡 P2 | `utcnow` + datetime freezing strategy | Flaky time-dependent assertions |
| 🟡 P2 | Integration tests across modules | Module-boundary bugs |
| 🟢 P3 | Parameterised boundary-value tests | Confidence at limits |
