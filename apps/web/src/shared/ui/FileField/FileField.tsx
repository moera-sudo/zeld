// SPDX-License-Identifier: AGPL-3.0-or-later
import React, { useId } from 'react';
import { Upload } from 'lucide-react';
import s from './FileField.module.css';

export const FileField: React.FC<{
  label: string;
  accept?: string;
  file: File | null;
  onChange: (file: File | null) => void;
}> = ({ label, accept, file, onChange }) => {
  const inputId = useId();

  return (
    <div className={s.field}>
      <span className={s.label}>{label}</span>
      <label htmlFor={inputId} className={s.picker}>
        <span className={s.button}>
          <Upload size={14} /> Choose file
        </span>
        <span className={file ? s.name : s.placeholder}>{file ? file.name : 'No file chosen'}</span>
        <input
          id={inputId}
          type="file"
          accept={accept}
          className={s.input}
          onChange={(e) => onChange(e.target.files?.[0] ?? null)}
        />
      </label>
    </div>
  );
};
