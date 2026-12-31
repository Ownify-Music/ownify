import { useMutation, useQuery } from '@tanstack/react-query';
import { tmaDelete, tmaGet, tmaPatch, tmaPost } from '../../api/client';
import type { Invitation, NewInvitation, Person } from '../../api/types';
import { useInvalidate } from '../../hooks/useInvalidate';
import { useErrorText } from '../../i18n/useErrorText';
import { useToast } from '../../providers/ToastProvider';

const PEOPLE = ['people'];
const INVITATIONS = ['invitations'];

export function usePeople() {
  return useQuery({
    queryKey: PEOPLE,
    queryFn: () => tmaGet<{ items: Person[] }>('/people'),
    retry: false,
  });
}

export function useInvitations() {
  return useQuery({
    queryKey: INVITATIONS,
    queryFn: () => tmaGet<{ items: Invitation[] }>('/invitations'),
    retry: false,
  });
}

/** A change of the people or the invitations; both lists are read again. */
function useChange<T, R>(change: (value: T) => Promise<R>, onDone?: (result: R) => void) {
  const invalidate = useInvalidate();
  const toast = useToast();
  const errorText = useErrorText();
  return useMutation({
    mutationFn: change,
    onSuccess: onDone,
    onError: (error) => toast(errorText(error)),
    onSettled: () => invalidate([PEOPLE, INVITATIONS]),
  });
}

export function useInvite(onDone: (invitation: NewInvitation) => void) {
  return useChange(() => tmaPost<NewInvitation>('/invitations', {}), onDone);
}

export function useRevoke(onDone: () => void) {
  return useChange((id: number) => tmaDelete(`/invitations/${id}`), onDone);
}

export function useSetLimits() {
  return useChange(({ id, limits }: { id: number; limits: Partial<Person['own_limits']> }) =>
    tmaPatch<Person>(`/people/${id}`, limits),
  );
}

export function useRemovePerson(onDone: () => void) {
  return useChange((id: number) => tmaDelete(`/people/${id}`), onDone);
}
