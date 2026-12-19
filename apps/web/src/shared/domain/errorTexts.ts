// SPDX-License-Identifier: AGPL-3.0-or-later
// Plain texts of every API error code, written for people far from IT.
import { Resolution } from './problem';

export const SERVER_TROUBLE =
  'Something went wrong on the server. Tell the person who installed Zeld.';

export const ERROR_TEXTS: Record<string, string> = {
  // Connection and the server
  network_error: 'No connection to Zeld. Check your internet connection and try again.',
  server_unavailable:
    'Zeld is not responding right now. Try again in a minute. If it keeps happening, tell the person who installed Zeld.',
  internal_error: SERVER_TROUBLE,
  service_unavailable: 'Zeld is busy right now. Try again in a minute.',
  validation_error: 'Some fields are not filled in correctly. Check them and try again.',
  not_found: 'This was not found. Reload the page.',
  conflict: 'This was changed in the meantime. Reload the page and try again.',

  // Signing in and access
  unauthorized: 'Please sign in again.',
  session_expired: 'You were signed out for safety. Please sign in again.',
  invalid_credentials: 'Wrong login or password.',
  wrong_password: 'Wrong password. Try again.',
  too_many_attempts: 'Too many wrong attempts. Wait a little and try again.',
  password_confirmation_required: 'Enter your password again to continue.',
  forbidden: 'You do not have access to this.',
  accountant_only: 'Only the accountant can do this.',
  employee_only: 'This is available only to employees.',
  login_taken: 'This login is already taken. Choose another one.',
  invalid_invite: 'This invitation link no longer works. Ask the accountant for a new one.',

  // Setup
  setup_completed: 'Zeld is already set up. Sign in instead.',
  wrong_setup_step: 'This setup step is not available now. Reload the page.',
  wrong_setup_code: 'Wrong setup code. Use the latest code shown where Zeld was installed.',
  account_not_ready: 'Finish the setup first.',
  public_url_missing: 'Finish the setup first: the web address of Zeld is not set.',
  insecure_url: 'The web address must start with https://.',
  same_password: 'The wallet password must be different from your sign-in password.',
  seed_not_confirmed: 'Confirm the recovery words first.',
  wrong_seed_words: 'The words do not match your recovery phrase. Check them and try again.',
  invalid_seed: 'These recovery words are not valid. Check every word and their order.',

  // The company wallet
  wallet_already_exists: 'The company wallet has already been created.',
  wallet_not_initialized: 'The company wallet is not created yet. Finish the setup.',
  wallet_locked: 'The company wallet is locked. Unlock it with the wallet password.',
  wrong_wallet_password: 'Wrong wallet password.',
  wallet_syncing:
    'The company wallet is catching up with the Zcash network. Try again in a few minutes.',
  wallet_timeout: 'The company wallet is slow to answer. Try again in a minute.',
  wallet_unavailable: `The company wallet is not responding. ${SERVER_TROUBLE}`,
  wallet_error: SERVER_TROUBLE,
  wallet_protocol_error: SERVER_TROUBLE,
  wallet_account_not_found: SERVER_TROUBLE,
  wallet_record_missing: SERVER_TROUBLE,
  idempotency_conflict: SERVER_TROUBLE,
  insufficient_funds: 'There is not enough money in the company wallet. Top it up and try again.',
  funds_pending:
    'The money is there, but part of it is still arriving. Try again in a few minutes.',
  exchange_rate_unavailable:
    'The current ZEC exchange rate is not available right now. Try again in a minute.',
  amount_out_of_range: 'This amount is too small or too large for one payment. Check the salary.',

  // Employees and addresses
  employee_not_found: 'This employee was not found. Reload the page.',
  employee_not_active: 'Only an active employee can be paused.',
  employee_not_paused: 'Only a paused employee can be resumed.',
  employee_dismissed: 'This employee is dismissed. Restore them first.',
  employee_not_dismissed: 'Only a dismissed employee can be restored.',
  employee_not_payable:
    'This employee cannot be paid yet: they are paused or have not confirmed their payout address.',
  invalid_address: 'This is not a Zcash address. Copy it from your Zcash wallet again.',
  wrong_network: 'This address is for another Zcash network. Use a test network address (utest1…).',
  address_not_shielded:
    'This address cannot receive private payouts. Use the private address from your Zcash wallet, it starts with utest1.',
  invalid_recipient:
    'The wallet cannot send money to this address. Add a new address from your Zcash wallet.',
  address_not_found: 'No payout address is added yet.',
  address_already_verified: 'This address is already confirmed.',
  address_check_pending: 'The payout address is being checked. Wait for the test transfer.',
  wrong_code: 'Wrong code. Check the code in the test transfer and try again.',
  no_pending_code: 'This code is no longer active. Send a new test transfer.',
  too_many_transfers: 'Too many test transfers. Wait a little and try again.',
  test_transfer_delayed:
    'The company wallet is busy with other payments. Try again in a few minutes.',
  test_transfer_failed: 'The test transfer cannot be sent right now. Ask the accountant.',

  // Zcash names
  invalid_zns_name: 'This is not a valid Zcash name. Check the spelling.',
  zns_name_not_found: 'This Zcash name is not registered or has no address. Check the spelling.',
  zns_unavailable: 'Zcash names cannot be checked right now. Try again later.',
  zns_binding_not_found: 'No Zcash name is linked yet.',
  zns_address_changed:
    'The Zcash name now points to a new address. Payouts wait until the new address is confirmed.',

  // Payroll
  salary_setting_not_found: 'The salary is not set yet.',
  payroll_period_not_found: 'This payroll period was not found. Reload the page.',
  payroll_period_already_exists: 'A payroll period with these dates already exists.',
  payroll_period_invalid_state: 'This period has already moved on. Reload the page.',
  payroll_period_no_payees:
    'Nobody can be paid in this period yet. Set salaries and make sure employees confirmed their addresses.',

  // Payouts and bonuses
  payout_not_found: 'This payout was not found. Reload the page.',
  payout_already_sent: 'This payout has already been sent.',
  payout_not_cancellable: 'Only a payout that has not been sent can be cancelled.',
  payout_in_flight:
    'The wallet still has a transfer for this payout, so it cannot be cancelled now. Try again later.',
  payout_outcome_unknown:
    'It is not clear yet whether the money has left. Zeld is checking, try again later.',
  payout_frozen: 'This payout may already be on its way, so it cannot be changed.',
  payout_paused: 'The payout waits until the employee confirms their payout address.',
  payout_address_changed:
    'The employee changed the payout address after this payout started. Check the employee, then try again.',
  payout_not_confirmed:
    'A certificate is available only after the payout is confirmed by the network. Try again a bit later.',
  transaction_expired:
    'The transfer did not go through in time. No money left, Zeld will send it again.',
  salaries_first: 'Salaries are paid first, the bonus follows them.',
  bonus_not_found: 'This bonus was not found. Reload the page.',
  bonus_state: 'This bonus has already been paid or cancelled. Reload the page.',
  bonus_not_payable:
    'This employee cannot get a bonus yet: they must be active and have a confirmed address.',

  // Documents and reports
  payslip_not_found: 'This payslip was not found.',
  certificate_not_found: 'This certificate was not found.',
  signing_key_missing: 'The company has not signed any document yet.',
  invalid_journal_filter: 'The start date must not be later than the end date.',
  invalid_report_parameter: 'These report settings are out of range. Choose a shorter period.',
};

// Used when a code has no text of its own: who has to act says what to do
export const RESOLUTION_TEXTS: Record<Resolution, string> = {
  wait: 'Zeld is busy with this right now. Try again in a minute.',
  top_up: ERROR_TEXTS.insufficient_funds,
  unlock_wallet: ERROR_TEXTS.wallet_locked,
  check_server: SERVER_TROUBLE,
  employee: 'The employee needs to act first.',
  accountant: 'Check the data and try again. If it does not help, ask the accountant.',
};

export function getStatusText(status: number | undefined): string {
  if (status === 401) return ERROR_TEXTS.unauthorized;
  if (status === 403) return ERROR_TEXTS.forbidden;
  if (status === 404) return ERROR_TEXTS.not_found;
  if (status === 409) return ERROR_TEXTS.conflict;
  if (status === 422) return ERROR_TEXTS.validation_error;
  if (status === 429) return ERROR_TEXTS.too_many_attempts;
  if (status !== undefined && status >= 500) return SERVER_TROUBLE;
  return 'Something went wrong. Reload the page and try again.';
}
