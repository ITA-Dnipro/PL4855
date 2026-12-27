import { BrowserRouter } from 'react-router';
import Header from './components/Header/Header';
import Footer from './components/Footer/Footer';
import AuthProvider from './features/auth/AuthProvider';
import AppRoutes from './routes/AppRoutes';
import './App.css';

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Header />
        <AppRoutes />
        <Footer />
      </AuthProvider>
    </BrowserRouter>
  );
}
