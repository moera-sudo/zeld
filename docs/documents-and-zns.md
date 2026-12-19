# Payslips, income certificates, audit packages and ZNS

## Payslip and memo

Every salary payout of an approved period has a payslip: canonical JSON (sorted keys, no spaces, UTF-8),
built in `apps/api/src/features/payroll/payslip.py`. The memo of the payout transaction is
`zeld:payslip:v1:<payslip_id>:<sha256 of the payslip>`. The payslip is rebuilt from the frozen payout,
so `memo_consistent: false` shows that the database was changed after approval.

`GET /api/documents/.../chain-check` reads the memo of the transaction through the wallet
(`GET /v1/transactions/{txid}/memo`) and compares the hash: `match`, `mismatch`, `not_a_payslip`,
`transaction_unknown`, `not_sent`, `wallet_unavailable`.

## Income certificate

`POST /api/documents/my/certificates` signs one confirmed salary payout of the employee. The signed
`payload` holds the employee, the period, the fiat and ZEC amount, txid, payslip hash, `issued_at` and
`expires_at` (`CERTIFICATE_VALID_DAYS`, 90 by default). The company Ed25519 key is created on the first
certificate, stored encrypted like other sensitive fields, and signs the canonical JSON of `payload`.

```json
{"payload": {...}, "algorithm": "Ed25519", "key_id": "...", "public_key": "<base64>",
 "sha256": "<sha256 of canonical payload>", "signature": "<base64>"}
```

A bank needs no viewing key and no account:

- `POST /api/verify/certificate`: format, hash, signature, a key of this installation, expiry. For a
  correctly signed certificate the payslip hash is also compared with the memo on the chain.
- Offline: take the key from `GET /api/verify/keys`, build the canonical JSON of `payload`, check the
  SHA-256 and the Ed25519 signature with any standard library.

### Limit of a self-hosted installation

The bank must reach the server of the company to open `/verify`. That works when Zeld runs on a
public domain, it does not work for an installation by IP inside an office network. Offline the bank
can check the hash and the signature, but it cannot tell by itself that the key belongs to the
company, and it cannot compare the memo with the payslip: the memo is encrypted and only the wallets
of the company and the employee read it.

Verification for every bank therefore needs central Zeld servers, see [future.md](future.md):
companies publish their public keys there, and a public verification page checks any certificate
against them. Until then, the company publishes the fingerprint of its key, e.g. on its website, and
installations that must serve banks run on a public domain.

## Audit package

`GET /api/documents/periods/{period_id}/audit-package` (accountant, recent password) is a ZIP with
`payroll.xlsx`, `payslips/*.json` (the exact hashed bytes), issued `certificates/*.json`,
`signing_keys.json`, `period.json` with the frozen rates, `README.txt` and `SHA256SUMS`
(`sha256sum -c SHA256SUMS`). The same period gives the same archive.

## ZNS and the payout pause

An employee links a name with `PUT /api/employee/zns`. Its address gets the usual test transfer with a
code, unless it is already the verified payout address. `POST /api/zns/refresh` resolves every name again,
call it regularly. Mock or indexer: `ZNS_BACKEND`, see `.env.example`.

1. The name points to a new address, or to none: the binding becomes `changed` and every unsent payout
   of the employee waits with `error_code: zns_address_changed`. The queue goes on with other employees
   and the period stays `processing`.
2. The employee confirms the new address: `POST /api/employee/zns/reverify`, then the code at
   `POST /api/employee/address/confirm`. The pause ends.
3. **A new binding is never applied to an approved period.** The verified address is frozen in each
   payout at approval (`payout.address_from_approval`). Payouts approved before the change go to the
   approved address, periods approved later use the new one. The same rule covers a manual address
   change: during its check the payout waits with `address_check_pending`.

A lost answer of the indexer changes nothing, it is counted in `failed`.

## Bonuses, reports, notifications

- `POST /api/bonuses`, then `POST /api/bonuses/{id}/pay`: one payout with the key `bonus:{id}` and memo
  `zeld:bonus:v1:{id}`, the address is frozen as for salaries. Repeating `pay` never pays twice.
- `GET /api/reports/taxes`: confirmed salaries and bonuses of a year with one flat rate, an estimate only.
  `GET /api/reports/forecast`: monthly payroll at today's rate against the balance minus approved payouts.
- Telegram: `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`. Messages never contain amounts, addresses or
  names, a failed delivery never breaks a payout.
