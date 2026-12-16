# zeld-api

FastAPI backend of Zeld. All commands run through the root `Makefile`: `make help`.

## Protecting an endpoint

```python
from src.dependencies import AccountantDep, AuthDep, EmployeeDep, RecentPasswordDep


async def approve(auth: AccountantDep, _: RecentPasswordDep): ...
```

| Dependency | Who passes |
|---|---|
| `AuthDep` | Any signed-in user |
| `AccountantDep` | Accountant only |
| `EmployeeDep` | Employee only. The endpoint must still filter rows by `auth.user.id` |
| `RecentPasswordDep` | Password typed in the last 5 minutes, use it for payroll approval and address changes |

`auth.company` is the current company. Every query must be limited by `auth.company.id`, several companies per
installation are planned.

Rules for other features:

- Services commit explicitly, `journal.record` adds an entry to the same transaction.
- Domain errors subclass `AppError` and are listed in the endpoint with `error_responses(...)`.
- Tests: the `accountant` fixture is a client of a configured company, `tests/factories.py` creates employees.
