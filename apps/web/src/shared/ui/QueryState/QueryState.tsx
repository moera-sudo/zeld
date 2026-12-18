// SPDX-License-Identifier: AGPL-3.0-or-later
// Shows server data when it is loaded, a placeholder while it loads and the error with a retry.
import React from 'react';
import { getErrorMessage } from '../../domain/errors';
import { Button } from '../Button/Button';
import { Notice } from '../Notice/Notice';
import { Skeleton } from '../Skeleton/Skeleton';
import s from './QueryState.module.css';

export interface QueryLike<T> {
  data: T | undefined;
  error: unknown;
  isFetching: boolean;
  refetch: () => unknown;
}

export function QueryState<T>({
  query,
  errorTitle,
  placeholder = <Skeleton />,
  children,
}: {
  query: QueryLike<T>;
  errorTitle: string;
  placeholder?: React.ReactNode;
  children: (data: T) => React.ReactNode;
}): React.ReactElement {
  if (query.data !== undefined) return <>{children(query.data)}</>;
  if (!query.error) return <>{placeholder}</>;
  return (
    <div className={s.failed}>
      <Notice tone="error" title={errorTitle}>
        {getErrorMessage(query.error)}
      </Notice>
      <Button variant="secondary" loading={query.isFetching} onClick={() => void query.refetch()}>
        Try again
      </Button>
    </div>
  );
}
