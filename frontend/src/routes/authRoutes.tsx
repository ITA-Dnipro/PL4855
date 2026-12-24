import type { RouteObject } from 'react-router';
import AuthLoginPage from '../features/auth/AuthLoginPage';
import PendingPage from '../pages/PendingPage';
import Register from '../pages/Register';

export const authRoutes: RouteObject[] = [
  { path: '/login', element: <AuthLoginPage /> },
  { path: '/register', element: <Register /> },
  { path: '/forgot-password', element: <PendingPage title="Відновлення пароля" /> },
];
