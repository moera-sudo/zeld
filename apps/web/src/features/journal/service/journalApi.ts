// SPDX-License-Identifier: AGPL-3.0-or-later
// Journal endpoints of the Zeld API.
import { HttpClient } from '../../../shared/http/httpClient';
import { JournalGateway } from '../application/ports';
import { JournalFilter } from '../domain/journalTypes';

interface JournalEntryDto {
  id: string;
  actor_user_id: string | null;
  action: string;
  entity: string;
  entity_id: string | null;
  details: Record<string, unknown>;
  created_at: string;
}

interface JournalPageDto {
  items: JournalEntryDto[];
  total: number;
  page: number;
  page_size: number;
}

const toQuery = (filter: JournalFilter, extra: Record<string, number> = {}): string => {
  const query = new URLSearchParams();
  if (filter.dateFrom) query.set('date_from', filter.dateFrom);
  if (filter.dateTo) query.set('date_to', filter.dateTo);
  if (filter.employeeId) query.set('employee_id', filter.employeeId);
  Object.entries(extra).forEach(([key, value]) => query.set(key, String(value)));
  const search = query.toString();
  return search ? `?${search}` : '';
};

export const journalApi = (http: HttpClient): JournalGateway => ({
  getPage: async (filter, page, pageSize) => {
    const dto = await http.get<JournalPageDto>(
      `/journal${toQuery(filter, { page, page_size: pageSize })}`,
    );
    return {
      items: dto.items.map((item) => ({
        id: item.id,
        actorUserId: item.actor_user_id,
        action: item.action,
        entity: item.entity,
        entityId: item.entity_id,
        details: item.details,
        createdAt: item.created_at,
      })),
      total: dto.total,
      page: dto.page,
      pageSize: dto.page_size,
    };
  },

  exportExcel: (filter) => http.getBlob(`/journal/export.xlsx${toQuery(filter)}`),
});
