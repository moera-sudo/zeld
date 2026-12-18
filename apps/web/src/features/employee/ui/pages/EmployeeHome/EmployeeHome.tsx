// SPDX-License-Identifier: AGPL-3.0-or-later
// Start of the cabinet: opens the page that needs attention.
import React from 'react';
import { Navigate } from 'react-router-dom';
import { Loader } from '../../../../../shared/ui/Loader/Loader';
import { EMPLOYEE_PATHS, getEmployeeHome } from '../../../domain/employeePaths';
import { useEmployeeProfile } from '../../hooks/useEmployee';

export const EmployeeHome: React.FC = () => {
  const { data: profile, isError } = useEmployeeProfile();

  if (isError) return <Navigate to={EMPLOYEE_PATHS.profile} replace />;
  if (!profile) return <Loader />;
  return <Navigate to={getEmployeeHome(profile.status)} replace />;
};
