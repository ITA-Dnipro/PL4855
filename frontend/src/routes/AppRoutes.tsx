import { useRoutes, type RouteObject } from 'react-router';
import PendingPage from '../pages/PendingPage';
import { publicRoutes } from './publicRoutes';
import { authRoutes } from './authRoutes';
import { startupRoutes } from './startupRoutes';
import { accountRoutes } from './accountRoutes';

const routes: RouteObject[] = [
  ...publicRoutes,
  ...authRoutes,
  ...startupRoutes,
  ...accountRoutes,
  { path: '*', element: <PendingPage title="Сторінку не знайдено" /> },
];

export default function AppRoutes() {
  return useRoutes(routes);
}
