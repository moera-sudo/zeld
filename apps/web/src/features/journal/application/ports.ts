// SPDX-License-Identifier: AGPL-3.0-or-later
// What the journal feature needs from the API.
import { JournalFilter, JournalPage } from '../domain/journalTypes';

export interface JournalGateway {
  getPage(filter: JournalFilter, page: number, pageSize: number): Promise<JournalPage>;
  // The whole filtered journal as an Excel workbook
  exportExcel(filter: JournalFilter): Promise<Blob>;
}
