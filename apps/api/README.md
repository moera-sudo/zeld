# zeld-api

FastAPI backend of Zeld. All commands run through the root `Makefile`: `make help`.

How to run it: see [Running the Project](../../README.md#5-running-the-project).

## Where things are

| Path | What is inside |
|---|---|
| `src/config` | Settings, database, logging |
| `src/dependencies.py` | Functions for `Depends` shared by all features |
| `src/exceptions.py` | Base errors and the common error format |
| `src/utils` | Encrypted columns, passwords and tokens, masking of secrets in logs |
| `src/wallet` | Client of the wallet service and its mock |
| `src/features` | Business logic |

## Settings

A value comes from `.env`, otherwise the default in the class is used. Common settings are in
`src/config/settings.py`, a feature keeps its own class in `config.py`:

```python
class AuthSettings(EnvSettings):
    login_max_attempts: int = Field(default=5, gt=0)  # LOGIN_MAX_ATTEMPTS in .env
```

## Protecting an endpoint

```python
@router.post("/approve", dependencies=[Depends(require_recent_password)])
async def approve(
    auth: CurrentAuth = Depends(require_accountant),
    db: AsyncSession = Depends(get_db),
) -> None: ...
```

| Dependency | Who passes |
|---|---|
| `get_auth` | Any signed-in user |
| `require_accountant` | Accountant only |
| `require_employee` | Employee only. The endpoint must still filter rows by `auth.user.id` |
| `require_recent_password` | Password typed a few minutes ago, for payroll approval and address changes |

In the employee cabinet (`/api/employee/*`) use `get_current_employee` from `src/features/employee/dependencies.py`:
it returns the `Employee` who makes the request, so filter every query by `employee.id`.

`auth.company` is the current company. Every query must be limited by `auth.company.id`, several companies per
installation are planned.

## Employee statuses

`invited` → registration by the link → `pending_verification` → code from the test transfer → `active` ⇄ `paused`.
A new address returns an `active` employee to `pending_verification`.

Pay only `active` employees and only to `team_service.get_verified_address(db, employee.id)`.

With the mock wallet `GET /api/dev/wallet/sent` shows the test transfer with the code.

## Paying

Never call `wallet.send` from a feature, use `src/features/payouts/service.py`. One pay period (or bonus) gives one
payout per employee, however many times the functions are called.

```python
await payouts_service.reconcile(
    db, wallet, company_id
)  # first find out what happened to the old ones
payout = await payouts_service.prepare(db, company_id, data)  # PayoutData, the caller commits
await db.commit()
payout = await payouts_service.execute(db, wallet, company_id, payout.id)
```

| Status | What the queue does |
|---|---|
| `sent`, `confirmed` | Goes to the next employee |
| `pending` with `insufficient_funds`, `funds_pending` | Stops, lower priorities wait |
| `pending` with `wallet_locked`, `wallet_syncing`, `wallet_unavailable` | Stops until the next run |
| `pending` with `transaction_expired` | Calls `execute` again |
| `unknown`, `sending` | Skips the employee, the amount is in `get_reserved_amount` |
| `failed` | Skips the employee, the accountant has to look |

`execute` raises `EmployeeNotPayableError` for an employee who is paused or has no confirmed address, and
`PayoutAddressChangedError` when the first attempt was made with another address: skip the employee in both cases.
`prepare` raises `PayoutFrozenError` when the data has changed after a possible sending: keep the old data.

## Rules for features

- Services commit explicitly, `journal_service.add_entry` adds an entry to the same transaction.
- `team_service.add_employee_entry` does the same for actions with an employee.
- Domain errors subclass `AppError` and are listed in the endpoint with `error_responses(...)`.
- Migrations: pull `main` first, then `make migration m="add payroll"` creates the next number, e.g. `0002_add_payroll.py`.
- Tests: the `accountant` fixture is a client of a configured company, `tests/factories.py` creates employees.
- A new endpoint gets a request in `apps/zeld-bruno`, check the collection with `make bruno`.
