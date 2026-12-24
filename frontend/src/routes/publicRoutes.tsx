import type { RouteObject } from 'react-router';
import Home from '../pages/Home';
import PendingPage from '../pages/PendingPage';
import SearchPlaceholder from '../pages/SearchPlaceholder';

export const publicRoutes: RouteObject[] = [
  { path: '/', element: <Home /> },
  { path: '/search', element: <SearchPlaceholder /> },
  { path: '/about', element: <PendingPage title="Про нас" /> },
];
