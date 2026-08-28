import { useEffect } from 'react';
import { AlertTriangleIcon } from './Icons';

interface ToastProps {
  message: string | null;
  onDismiss: () => void;
}

export default function Toast({ message, onDismiss }: ToastProps) {
  useEffect(() => {
    if (!message) return;
    const id = setTimeout(onDismiss, 5000);
    return () => clearTimeout(id);
  }, [message, onDismiss]);

  if (!message) return null;

  return (
    <div className="toast">
      <AlertTriangleIcon />
      <span>{message}</span>
    </div>
  );
}
