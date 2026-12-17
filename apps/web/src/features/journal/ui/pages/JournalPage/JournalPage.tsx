// SPDX-License-Identifier: AGPL-3.0-or-later
// Audit journal of the company with filters and a CSV export.
import React, { useState } from 'react';
import { Download } from 'lucide-react';
import { getErrorMessage, getFieldError } from '../../../../../shared/domain/errors';
import { formatDateTime } from '../../../../../shared/lib/format';
import { Button } from '../../../../../shared/ui/Button/Button';
import { Card } from '../../../../../shared/ui/Card/Card';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { PageHeader } from '../../../../../shared/ui/PageHeader/PageHeader';
import { QueryState } from '../../../../../shared/ui/QueryState/QueryState';
import { Table } from '../../../../../shared/ui/Table/Table';
import { TextField } from '../../../../../shared/ui/TextField/TextField';
import { EmployeeSelect } from '../../../../users';
import { describeAction, JournalFilter } from '../../../domain/journalTypes';
import { useJournal, useJournalExport } from '../../hooks/useJournal';
import s from './JournalPage.module.css';

const formatDetails = (details: Record<string, unknown>) =>
  Object.keys(details).length ? JSON.stringify(details) : '';

export const JournalPage: React.FC = () => {
  const [filter, setFilter] = useState<JournalFilter>({});
  const [page, setPage] = useState(1);
  const journal = useJournal(filter, page);
  const exportCsv = useJournalExport();

  const changeFilter = (changes: JournalFilter) => {
    setPage(1);
    setFilter((current) => ({ ...current, ...changes }));
  };
  const dateError = getFieldError(journal.error, 'date_from', 'invalid_journal_filter');

  return (
    <>
      <PageHeader
        title="Journal"
        description="Every action in the company, newest first"
        actions={
          <Button
            variant="secondary"
            loading={exportCsv.isPending}
            onClick={() => exportCsv.mutate(filter)}
          >
            {!exportCsv.isPending && <Download size={16} />}
            Export CSV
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
      {exportCsv.error && <Notice tone="error">{getErrorMessage(exportCsv.error)}</Notice>}

      {!dateError && (
        <QueryState query={journal} errorTitle="The journal is not loaded">
          {({ items, total, pageSize }) => {
            const pageCount = Math.max(1, Math.ceil(total / pageSize));
            return (
              <>
                <Card flush>
                  {items.length === 0 ? (
                    <p className={s.empty}>No records for these filters.</p>
                  ) : (
                    <Table>
                      <thead>
                        <tr>
                          <th>Time</th>
                          <th>Action</th>
                          <th>Details</th>
                        </tr>
                      </thead>
                      <tbody>
                        {items.map((entry) => (
                          <tr key={entry.id}>
                            <td className={s.muted}>{formatDateTime(entry.createdAt)}</td>
                            <td className={s.action}>{describeAction(entry.action)}</td>
                            <td className={s.details}>{formatDetails(entry.details)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </Table>
                  )}
                </Card>
                <div className={s.pager}>
                  <span>
                    Page {page} of {pageCount} • {total} records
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
              </>
            );
          }}
        </QueryState>
      )}
    </>
  );
};
