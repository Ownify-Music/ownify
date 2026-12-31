import '@fontsource-variable/inter';
import '@fontsource-variable/inter-tight';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { RouterProvider } from 'react-router-dom';
import { ExtensionsProvider } from './providers/ExtensionsProvider';
import { LocaleProvider } from './providers/LocaleProvider';
import { SurroundingsProvider } from './providers/SurroundingsProvider';
import { router } from './router';
import './styles.css';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <SurroundingsProvider>
      <QueryClientProvider client={queryClient}>
        <LocaleProvider>
          <ExtensionsProvider>
            <RouterProvider router={router} />
          </ExtensionsProvider>
        </LocaleProvider>
      </QueryClientProvider>
    </SurroundingsProvider>
  </StrictMode>,
);
