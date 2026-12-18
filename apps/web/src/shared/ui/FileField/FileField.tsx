// SPDX-License-Identifier: AGPL-3.0-or-later
// File picker styled like the other fields: click to choose or drop a file on it.
import React, { useId, useState } from 'react';
import { FileText, Upload } from 'lucide-react';
import s from './FileField.module.css';

export interface FileFieldProps {
  label: string;
  file: File | null;
  onChange: (file: File | null) => void;
  accept?: string;
  placeholder?: string;
  error?: string;
  hint?: string;
  name?: string;
}

export const FileField: React.FC<FileFieldProps> = ({
  label,
  file,
  onChange,
  accept,
  placeholder = 'Choose or drop a file',
  error,
  hint,
  name,
}) => {
  const inputId = useId();
  const [isDragging, setDragging] = useState(false);
  const boxCls = [s.box, file ? s.chosen : '', isDragging ? s.dragging : '', error ? s.invalid : '']
    .filter(Boolean)
    .join(' ');

  return (
    <div className={s.field}>
      <label htmlFor={inputId} className={s.label}>
        {label}
      </label>
      <div className={boxCls}>
        <span className={s.icon} aria-hidden="true">
          {file ? <FileText size={18} /> : <Upload size={18} />}
        </span>
        <span className={file ? s.fileName : s.placeholder}>{file ? file.name : placeholder}</span>
        <span className={s.browse} aria-hidden="true">
          {file ? 'Change' : 'Choose file'}
        </span>
        <input
          id={inputId}
          name={name}
          type="file"
          accept={accept}
          className={s.input}
          aria-invalid={Boolean(error)}
          onChange={(e) => onChange(e.target.files?.[0] ?? null)}
          onDragEnter={() => setDragging(true)}
          onDragLeave={() => setDragging(false)}
          onDrop={() => setDragging(false)}
        />
      </div>
      {error ? (
        <span className={s.error}>{error}</span>
      ) : (
        hint && <span className={s.hint}>{hint}</span>
      )}
    </div>
  );
};
