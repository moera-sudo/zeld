// SPDX-License-Identifier: AGPL-3.0-or-later
// Plain texts of the reasons why a payout, a period, the wallet or a check waits.
import { Audience, Problem, Resolution } from './problem';
import { ERROR_TEXTS, RESOLUTION_TEXTS, SERVER_TROUBLE } from './errorTexts';

interface ProblemText {
  accountant: string;
  // Without its own text the employee gets a neutral one: company money troubles stay inside
  employee?: string;
}

const TEXTS: Record<string, ProblemText> = {
  // The company wallet and the network
  insufficient_funds: {
    accountant:
      'Not enough money in the company wallet. Top it up, the payouts continue on their own.',
  },
  funds_pending: {
    accountant: 'Part of the money is still arriving. The payouts continue in a few minutes.',
  },
  wallet_locked: {
    accountant:
      'The company wallet is locked, for example after a server restart. Unlock it to send payouts.',
  },
  wallet_syncing: {
    accountant:
      'The company wallet is catching up with the Zcash network. The payouts continue when it is done.',
  },
  wallet_timeout: {
    accountant: 'The company wallet is slow to answer. Zeld asks again, nothing is paid twice.',
  },
  network_unreachable: {
    accountant: `The company wallet cannot reach the Zcash network. ${SERVER_TROUBLE}`,
  },
  transaction_expired: { accountant: ERROR_TEXTS.transaction_expired },
  salaries_first: { accountant: ERROR_TEXTS.salaries_first },
  waiting_for_payout_day: {
    accountant:
      'The payouts start on the payout day of the company. Send them now if they are needed earlier.',
    employee: 'Your salary is approved and goes out on the payout day.',
  },
  wallet_not_initialized: { accountant: ERROR_TEXTS.wallet_not_initialized },

  // The employee has to act
  payout_paused: {
    accountant: 'The employee has not confirmed their payout address yet. The payout waits for it.',
    employee: 'Confirm your payout address to receive this payout.',
  },
  address_check_pending: {
    accountant: 'The employee is changing their payout address. The payout waits for the check.',
    employee: 'Finish confirming your new payout address to receive this payout.',
  },
  zns_address_changed: {
    accountant:
      'The Zcash name of the employee points to a new address. The payout waits until they confirm it.',
    employee: 'Your Zcash name points to a new address. Confirm it to receive this payout.',
  },
  invalid_recipient: {
    accountant:
      'The wallet cannot send money to the address of the employee. Ask them to add a new address.',
    employee: 'Money cannot be sent to your address. Add a new address from your Zcash wallet.',
  },

  // The accountant has to check the employee
  employee_not_payable: {
    accountant:
      'The employee is paused or has no confirmed address. Check the employee, then retry.',
  },
  payout_address_changed: {
    accountant: 'The employee changed the address after the payout started. Check it, then retry.',
  },
  payout_cancelled: {
    accountant:
      'You cancelled this payout, no money left. Pay it as a bonus if it is still needed.',
    employee: 'The accountant cancelled this payout, no money was sent. Ask the accountant.',
  },
  employee_dismissed: {
    accountant: 'Cancelled because the employee was dismissed, no money left.',
  },

  // Checks of a payslip against the Zcash network
  mismatch: {
    accountant: `The payslip in Zeld differs from the one recorded in the payment. It may have been changed. ${SERVER_TROUBLE}`,
    employee: 'The payslip differs from the one recorded in the payment. Tell the accountant.',
  },
  not_a_payslip: {
    accountant: `The payment record points to a wrong transfer. ${SERVER_TROUBLE}`,
    employee: 'The payment record points to a wrong transfer. Tell the accountant.',
  },
  transaction_unknown: {
    accountant: 'The transfer is not visible yet. Check again in a few minutes.',
    employee: 'The transfer is not visible yet. Check again in a few minutes.',
  },
  not_sent: {
    accountant: 'The payout has not been sent yet. Check again after it is sent.',
    employee: 'The payout has not been sent yet. Check again after it is sent.',
  },
  wallet_unavailable: {
    accountant: `The company wallet is not responding. ${SERVER_TROUBLE}`,
    employee: 'The check is not available right now. Try again in a minute.',
  },

  // Zcash names: the API uses the state of the name as the code
  pending: {
    accountant:
      'The employee has not confirmed the address of their Zcash name yet. Their payouts wait.',
    employee:
      'A test transfer with a code was sent to the address of your name. Enter the code to receive payouts.',
  },
  changed: {
    accountant:
      'The Zcash name of the employee points to a new address. Their payouts are paused until they confirm it.',
    employee:
      'Your Zcash name now points to another address, so payouts are paused. Confirm the new address.',
  },
};

const EMPLOYEE_FALLBACK: Record<Resolution, string> = {
  wait: 'The payout is on its way, it can take a little longer.',
  top_up: 'The payout is on its way, it can take a little longer.',
  unlock_wallet: 'The payout is on its way, it can take a little longer.',
  check_server: 'Something held up this payout. The accountant has been told.',
  employee: 'Check your payout address.',
  accountant: 'Something held up this payout. Ask the accountant.',
};

export function getProblemText(problem: Problem, audience: Audience): string {
  const text = TEXTS[problem.code];
  if (audience === 'employee') return text?.employee ?? EMPLOYEE_FALLBACK[problem.resolution];
  return text?.accountant ?? ERROR_TEXTS[problem.code] ?? RESOLUTION_TEXTS[problem.resolution];
}
