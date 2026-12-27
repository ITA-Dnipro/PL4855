import type { RouteObject } from 'react-router';
import ProtectedRoute from '../features/auth/ProtectedRoute';

export const accountRoutes: RouteObject[] = [
  {
    element: <ProtectedRoute />,
    children: [
      {
        path: '/dashboard',
        element: (
          <main className="container">
            <h1>Мій профіль</h1>
          </main>
        ),
      },
      {
        path: '/messages',
        element: (
          <main className="container">
            <h1>Повідомлення</h1>
          </main>
        ),
      },
    ],
  },
];
