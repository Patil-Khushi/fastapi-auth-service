import { useState, useCallback } from 'react';
import type { FieldError } from '../validation';

export type FormStatus = 'idle' | 'submitting' | 'success' | 'error';

interface UseAuthFormOptions<T extends Record<string, unknown>> {
  initialValues: T;
  validate: (values: T) => FieldError[];
  onSubmit: (values: T) => Promise<void>;
}

interface UseAuthFormReturn<T extends Record<string, unknown>> {
  values: T;
  errors: Partial<Record<keyof T, string>>;
  status: FormStatus;
  formError: string | null;
  isSubmitting: boolean;
  handleChange: (field: keyof T, value: unknown) => void;
  handleBlur: (field: keyof T) => void;
  handleSubmit: (e: React.FormEvent) => Promise<void>;
  setFormError: (msg: string | null) => void;
  setStatus: (s: FormStatus) => void;
}

export function useAuthForm<T extends Record<string, unknown>>(
  options: UseAuthFormOptions<T>,
): UseAuthFormReturn<T> {
  const { initialValues, validate, onSubmit } = options;

  const [values, setValues] = useState<T>(initialValues);
  const [errors, setErrors] = useState<Partial<Record<keyof T, string>>>({});
  const [touched, setTouched] = useState<Partial<Record<keyof T, boolean>>>({});
  const [status, setStatus] = useState<FormStatus>('idle');
  const [formError, setFormError] = useState<string | null>(null);

  const isSubmitting = status === 'submitting';

  const handleChange = useCallback(
    (field: keyof T, value: unknown) => {
      setValues((prev) => ({ ...prev, [field]: value }));
      // Re-validate field on change if it has been touched
      if (touched[field]) {
        const fieldErrors = validate({ ...values, [field]: value });
        const fieldError = fieldErrors.find((e) => e.field === field);
        setErrors((prev) => ({ ...prev, [field]: fieldError?.message ?? undefined }));
      }
    },
    [touched, validate, values],
  );

  const handleBlur = useCallback(
    (field: keyof T) => {
      setTouched((prev) => ({ ...prev, [field]: true }));
      const fieldErrors = validate(values);
      const fieldError = fieldErrors.find((e) => e.field === field);
      setErrors((prev) => ({ ...prev, [field]: fieldError?.message ?? undefined }));
    },
    [validate, values],
  );

  const handleSubmit = useCallback(
    async (e: React.FormEvent) => {
      e.preventDefault();
      const allErrors = validate(values);
      if (allErrors.length > 0) {
        const errorMap: Partial<Record<keyof T, string>> = {};
        allErrors.forEach((err) => {
          errorMap[err.field as keyof T] = err.message;
        });
        setErrors(errorMap);
        // Mark all fields as touched
        const allTouched: Partial<Record<keyof T, boolean>> = {};
        Object.keys(values).forEach((k) => {
          allTouched[k as keyof T] = true;
        });
        setTouched(allTouched);
        return;
      }

      setStatus('submitting');
      setFormError(null);

      try {
        await onSubmit(values);
        setStatus('success');
      } catch (err: unknown) {
        setStatus('error');
        if (err instanceof Error) {
          setFormError(err.message);
        } else {
          setFormError('Something went wrong. Please try again.');
        }
      }
    },
    [validate, values, onSubmit],
  );

  return {
    values,
    errors,
    status,
    formError,
    isSubmitting,
    handleChange,
    handleBlur,
    handleSubmit,
    setFormError,
    setStatus,
  };
}
