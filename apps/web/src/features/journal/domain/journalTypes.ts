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

export const describeAction = (action: string): string => {
  const text = action.replaceAll('.', ' ').replaceAll('_', ' ');
  return text.charAt(0).toUpperCase() + text.slice(1);
};
