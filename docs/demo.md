# Demo scenario

Two ways to show Zeld: in minutes on the mock wallet, or end to end on the Zcash testnet.

## 1. Mock wallet, on a laptop

Needs Docker and `WALLET_BACKEND=mock` in `.env` (the default of `.env.example`). Exchange rates come from CoinGecko, so the laptop needs the internet.

```bash
make up      # web app, API and PostgreSQL
make demo    # company, team, a paid month, a draft month, a draft bonus
```

`make demo` works only on an empty installation, `make demo-reset` deletes the data of `make up` and starts it empty. It refuses to run with a real wallet.

| Who | Login | Password |
|---|---|---|
| Accountant | `accountant` | `demo-accountant-password`, wallet password `demo-wallet-password` |
| Employees | `aigerim`, `daniyar`, `madina`, `timur` | `demo-employee-password` |

What to show, at http://localhost:3000:

1. **Accountant → Wallet.** Balance, the top-up address and its ZIP-321 link, the state of the wallet.
2. **Employees.** Four active employees with verified addresses, salaries in USD and KZT, priorities. Alina is invited but has not registered: the invite link lives 5 minutes.
3. **Payroll.** October is paid. November is a draft: open the calculation (rates, network fees, ZEC per employee), approve it with the password and press **Send payouts**. Without the button the payouts start on the payout day of the company. Open the **Audit package** of October.
4. **Payouts.** Statuses, transaction ids. Lock the wallet on the Wallet page and approve something: the payout waits and says why, unlocking continues it.
5. **Bonuses.** Pay the draft bonus of the designer.
6. **Reports.** Taxes of the year and the forecast of how long the balance lasts.
7. **Employee (`aigerim`).** Only her own payouts, payslips with the check against the chain, an income certificate as a JSON file.
8. **Bank, without signing in: `/verify`.** Upload the certificate: valid, signed by the company, the payment is on the chain. Change one digit in the file and upload it again: forged.

## 2. Zcash testnet, end to end

A server or a laptop with Docker, a testnet wallet for every employee that pays to Unified Addresses (Orchard receiver), and TAZ from https://fauzec.com (1 TAZ a day per address, so ask a day ahead).

1. **Install.** Download `zeld` of the release and run `sudo zeld install` (by IP: HTTPS with the own certificate, `zeld certificate` exports it for the browser). `zeld status` must show every service healthy.
2. **Setup wizard.** `zeld setup-code`, then the wizard: company, accountant, new wallet (write the seed down), the address of the server. The wallet syncs from its birthday, `zeld status` shows the progress.
3. **Top up.** Send TAZ to the address on the Wallet page and wait for confirmations (about 1.5 minutes for 3 blocks).
4. **Employee.** Create the card, send the invite link (5 minutes), the employee registers and adds the Unified Address of their wallet. Zeld sends 1000 zat with a 6-digit code in the memo, the employee enters it.
5. **Payroll.** Set the salary, create a period that ended before today, approve, send. Check the transaction in the wallet of the employee: the memo carries the payslip hash.
6. **Documents.** The employee checks the payslip against the chain and takes an income certificate. Verify it at `/verify` from another browser.
7. **Failure checks.**
   - Stop the wallet during a payout (`docker compose stop wallet` in the installation folder) and start it again: exactly one transaction, the payout ends confirmed.
   - Approve more than the balance: the period waits with "not enough money", a top-up continues it.
   - `zeld backup`, then `zeld restore` on a clean folder: the same company and balance.
