import { BrowserRouter, Link, Route, Routes } from 'react-router';
import Home from './pages/Home';
import LoginPage from './pages/Login';
import Footer from './components/Footer/Footer';
import './App.css';

function PendingPage({ title }: { title: string }) {
  return (
    <main>
      <h1>{title}</h1>
      <Link to="/login">Повернутися до входу</Link>
    </main>
  );
}

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/login" element={<LoginPage />} />
        <Route
          path="/forgot-password"
          element={<PendingPage title="Відновлення пароля" />}
        />
        <Route
          path="/register"
          element={<PendingPage title="Реєстрація" />}
        />
        <Route
          path="*"
          element={<PendingPage title="Сторінку не знайдено" />}
        />
      </Routes>
      <Footer />
    </BrowserRouter>
  );
}

export default App;
