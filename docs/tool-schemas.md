# Enterprise Tool Schemas & Error Contracts

## Tools (`src/tools.py`)

| Tool | Input Model | Output Model | Side Effects |
| :--- | :--- | :--- | :--- |
| `fetch_ledger_entry` | `LedgerLookupInput` | `LedgerEntryOutput` | Read-only ledger lookup |
| `draft_adjustment` | `AdjustmentDraftInput` | `AdjustmentDraftOutput` | Appends draft to `ledger_store` (idempotent) |

## Field Validation Rules (`src/schemas.py`)
- `tenant_id`: Must match `^ten_[a-z0-9_]{3,32}$`.
- `invoice_id`: Must match `^INV-\d{4}-\d{4}$`.
- `adjustment_amount`: `Decimal` strictly greater than `0.00` and at most `50000.00` (2 decimal places).
- `currency`: Allowlisted `CurrencyCode` (`USD`, `EUR`, `GBP`).
- `extra="forbid"`: Any unknown property raises `ValidationError`.

## Exception Hierarchy
- `LedgerNotFoundError`: Target `(tenant_id, invoice_id)` does not exist in `LedgerStoreProtocol`.
- `IdempotencyConflictError`: `idempotency_key` already exists with a different SHA-256 payload fingerprint.
- `SchemaRetryExhaustedError`: `execute_with_schema_retry` exceeded `max_retries` (default `3`).
