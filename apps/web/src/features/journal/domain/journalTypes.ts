// SPDX-License-Identifier: AGPL-3.0-or-later
// Audit journal of everything that happened in the company.
export interface JournalEntry {
  id: string;
  actorUserId: string | null;
  // e.g. "wallet.unlocked" or "invite.created"
  action: string;
  entity: string;
  entityId: string | null;
  details: Record<string, unknown>;
  createdAt: string;
}

export interface JournalFilter {
  dateFrom?: string;
  dateTo?: string;
  employeeId?: string;
}

export interface JournalPage {
  items: JournalEntry[];
  total: number;
  page: number;
  pageSize: number;
}

export const JOURNAL_PAGE_SIZE = 50;

const ACTION_TEXTS: Record<string, string> = {
  'address.check_requested': 'Payout address sent for a check',
  'address.check_failed': 'Payout address check failed',
  'address.verified': 'Payout address confirmed',
  'audit_package.exported': 'Audit package downloaded',
  'auth.password_reset': 'Accountant password reset on the server',
  'bonus.created': 'Bonus created',
  'bonus.approved': 'Bonus sent to payouts',
  'bonus.cancelled': 'Bonus cancelled',
  'certificate.issued': 'Income certificate issued',
  'company.created': 'Company created',
  'employee.created': 'Employee added',
  'employee.registered': 'Employee joined by invite',
  'employee.updated': 'Employee details changed',
  'employee.paused': 'Employee payouts paused',
  'employee.resumed': 'Employee payouts resumed',
  'employee.password_reset': 'Employee password reset',
  'invite.created': 'Invite link created',
  'invite.used': 'Invite link used',
  'payout.prepared': 'Payout prepared',
  'payout.sent': 'Payout sent',
  'payout.confirmed': 'Payout confirmed',
  'payout.retried': 'Payout sent again',
  'payroll_period.created': 'Payroll period created',
  'payroll_period.approved': 'Payroll period approved',
  'payroll_period.processing': 'Payroll period payouts started',
  'payroll_period.completed': 'Payroll period paid',
  'payroll_period.partial': 'Payroll period partially paid',
  'salary.updated': 'Salary changed',
  'settings.updated': 'Settings changed',
  'setup.completed': 'Setup finished',
  'signing_key.created': 'Certificate signing key created',
  'wallet.created': 'Company wallet created',
  'wallet.imported': 'Company wallet imported',
  'wallet.seed_confirmed': 'Recovery phrase confirmed',
  'wallet.unlocked': 'Company wallet unlocked',
  'wallet.locked': 'Company wallet locked',
  'zns.linked': 'Zcash name linked',
  'zns.confirmed': 'Zcash name confirmed',
  'zns.address_changed': 'Zcash name points to a new address',
  'zns.unlinked': 'Zcash name removed',
};

const SETTINGS_FIELDS: Record<string, string> = {
  name: 'company name',
  timezone: 'time zone',
  public_url: 'server address',
  payout_day: 'payout day',
};

export const describeAction = (action: string): string => ACTION_TEXTS[action] ?? 'Other change';

// Who or what the entry is about, in words, e.g. the employee name
export const describeSubject = (
  entry: JournalEntry,
  employeeNames: Map<string, string>,
): string => {
  if (entry.entity === 'employee' && entry.entityId) {
    return employeeNames.get(entry.entityId) ?? '';
  }
  const fields = entry.details.fields;
  if (entry.action === 'settings.updated' && Array.isArray(fields)) {
    return fields.map((field) => SETTINGS_FIELDS[String(field)] ?? String(field)).join(', ');
  }
  return '';
};
