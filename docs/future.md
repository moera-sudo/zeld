# Beyond one self-hosted installation

Zeld today is one installation per company, on its own server, without any service of ours. The
features below need more than that. They are described here and not built.

## Central Zeld servers

A public service run by the Zeld project. It never receives salaries, addresses, names, memos or
keys that can spend or view funds, only what is public by nature.

| Function | What the central server keeps | Why a single installation cannot do it |
|---|---|---|
| Certificate verification for any bank | Public Ed25519 keys of companies, their key ids and the company name, revoked keys | A bank cannot reach an installation inside an office network and cannot tell by itself whose key signed a certificate |
| Key registry | When a key was published and revoked, signed by the previous key of the company | A new installation after a disaster must prove it is the same company |
| Update and security notices | Versions and advisories | Installations must learn about a fix without exposing themselves |

The flow for a bank: the employee hands over the certificate file, the bank opens the public
verification page, the page checks the hash and the signature in the browser and asks the central
server only whether `key_id` belongs to the named company and is not revoked. The certificate itself
does not leave the browser of the bank.

The comparison of the payslip hash with the memo of the payment stays with the installation of the
company or the wallet of the employee: the memo is encrypted and the central server never gets a
viewing key.

## Public employee cabinet

Employees open their payouts and documents from the internet, while the installation stays inside
the office network. Needs a relay through the central servers with end-to-end encryption between the
installation and the employee, so the relay sees only ciphertext.

## Several teams

Several companies or departments on one installation, with switching between them. The data model is
ready for it: every record has `company_id`, membership has a role, the wallet has `account_id`.
Missing are the creation of more teams, the switcher in the interface and per-team backups.

## FROST

Payouts above a limit need the approval of two people: threshold signatures (FROST) split the
spending key between the accountant and a director. Waits until FROST is stable in librustzcash and
supported by wallets.
