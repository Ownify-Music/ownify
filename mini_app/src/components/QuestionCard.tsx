import type { ReactNode } from 'react';
import Button from './Button';
import Card from './Card';
import Notice from './Notice';

interface QuestionCardProps {
  title: string;
  body: ReactNode;
  yes: string;
  no: string;
  pending: boolean;
  error?: string | null;
  onAnswer: (yes: boolean) => void;
}

/** A decision only the user can make. */
export default function QuestionCard({
  title,
  body,
  yes,
  no,
  pending,
  error,
  onAnswer,
}: QuestionCardProps) {
  return (
    <Card warn className="flex flex-col gap-2.5">
      <h2 className="text-card-title break-words text-ink">{title}</h2>
      <p className="text-small text-ink">{body}</p>
      <div className="flex flex-wrap gap-2">
        <Button variant="primary" disabled={pending} onClick={() => onAnswer(true)}>
          {yes}
        </Button>
        <Button disabled={pending} onClick={() => onAnswer(false)}>
          {no}
        </Button>
      </div>
      {error ? <Notice tone="bad">{error}</Notice> : null}
    </Card>
  );
}
