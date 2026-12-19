// SPDX-License-Identifier: AGPL-3.0-or-later
// Audit journal of the company with filters and an Excel export.
import React, { useState } from 'react';
import { Download } from 'lucide-react';
import { getFieldError } from '../../../../../shared/domain/errors';
import { formatDateTime } from '../../../../../shared/lib/format';
import { ErrorNotice } from '../../../../../shared/ui/ErrorNotice/ErrorNotice';
import { Button } from '../../../../../shared/ui/Button/Button';
import { PageHeader } from '../../../../../shared/ui/PageHeader/PageHeader';
import { QueryState } from '../../../../../shared/ui/QueryState/QueryState';
import { TableCard } from '../../../../../shared/ui/TableCard/TableCard';
import { TextField } from '../../../../../shared/ui/TextField/TextField';
import { EmployeeSelect, useEmployeeNames } from '../../../../users';
import { describeAction, describeSubject, JournalFilter } from '../../../domain/journalTypes';
import { useJournal, useJournalExport } from '../../hooks/useJournal';
import s from './JournalPage.module.css';

export const JournalPage: React.FC = () => {
  const [filter, setFilter] = useState<JournalFilter>({});
  const [page, setPage] = useState(1);
  const journal = useJournal(filter, page);
  const exportExcel = useJournalExport();
  const names = useEmployeeNames();

  const changeFilter = (changes: JournalFilter) => {
    setPage(1);
    setFilter((current) => ({ ...current, ...changes }));
  };
  const dateError = getFieldError(journal.error, 'date_from', 'invalid_journal_filter');

  return (
    <>
      <PageHeader
        title="Journal"
        actions={
          <Button
            variant="secondary"
            loading={exportExcel.isPending}
            onClick={() => exportExcel.mutate(filter)}
          >
            {!exportExcel.isPending && <Download size={16} />}
            Export to Excel
          </Button>
        }
      />
      <div className={s.filters}>
        <TextField
          label="From"
          type="date"
          value={filter.dateFrom ?? ''}
          error={dateError}
          onChange={(e) => changeFilter({ dateFrom: e.target.value || undefined })}
        />
        <TextField
          label="To"
          type="date"
          value={filter.dateTo ?? ''}
          onChange={(e) => changeFilter({ dateTo: e.target.value || undefined })}
        />
        <EmployeeSelect
          value={filter.employeeId ?? ''}
          onChange={(employeeId) => changeFilter({ employeeId: employeeId || undefined })}
        />
      </div>
      <ErrorNotice error={exportExcel.error} />

      {!dateError && (
        <QueryState query={journal} errorTitle="The journal is not loaded">
          {({ items, total, pageSize }) => {
            const pageCount = Math.max(1, Math.ceil(total / pageSize));
            return (
              <>
                <TableCard isEmpty={items.length === 0} empty="No records for these filters">
                  <thead>
                    <tr>
                      <th>Time</th>
                      <th>Action</th>
                      <th>About</th>
                    </tr>
                  </thead>
                  <tbody>
                    {items.map((entry) => (
                      <tr key={entry.id}>
                        <td data-muted>{formatDateTime(entry.createdAt)}</td>
                        <td className={s.action}>{describeAction(entry.action)}</td>
                        <td data-muted>{describeSubject(entry, names)}</td>
                      </tr>
                    ))}
                  </tbody>
                </TableCard>
                {pageCount > 1 && (
                  <div className={s.pager}>
                    <span>
                      Page {page} of {pageCount}
                    </span>
                    <Button
                      variant="secondary"
                      size="sm"
                      disabled={page <= 1}
                      onClick={() => setPage((value) => value - 1)}
                    >
                      Previous
                    </Button>
                    <Button
                      variant="secondary"
                      size="sm"
                      disabled={page >= pageCount}
                      onClick={() => setPage((value) => value + 1)}
                    >
                      Next
                    </Button>
                  </div>
                )}
              </>
            );
          }}
        </QueryState>
      )}
    </>
  );
};
