import type { RouteObject } from 'react-router';
import PendingPage from '../pages/PendingPage';

export const startupRoutes: RouteObject[] = [
  { path: '/startups', element: <PendingPage title="Підприємства та сектори" /> },
  { path: '/startups/:id', element: <PendingPage title="Підприємство" /> },
];
