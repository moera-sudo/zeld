// SPDX-License-Identifier: AGPL-3.0-or-later
// Team Zcash name endpoints of the Zeld API.
import { Problem } from '../../../shared/domain/problem';
import { HttpClient } from '../../../shared/http/httpClient';
import { ZnsGateway } from '../application/ports';
import { ZnsRefreshResult, ZnsStatus } from '../domain/znsTypes';

interface BindingDto {
  employee_id: string;
  name: string;
  status: ZnsStatus;
  checked_at: string;
  problem: Problem | null;
}

export const znsApi = (http: HttpClient): ZnsGateway => ({
  listBindings: async () =>
    (await http.get<BindingDto[]>('/zns/bindings')).map((dto) => ({
      employeeId: dto.employee_id,
      name: dto.name,
      status: dto.status,
      checkedAt: dto.checked_at,
      problem: dto.problem,
    })),

  refresh: () => http.post<ZnsRefreshResult>('/zns/refresh'),
});
