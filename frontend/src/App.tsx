import {
  BrowserRouter,
  Link,
  Route,
  Routes,
  useSearchParams,
} from 'react-router';
import Header from './components/Header/Header';
import Footer from './components/Footer/Footer';
import Home from './pages/Home';
import LoginPage from './pages/Login';
import './App.css';

function PendingPage({ title }: { title: string }) {
  return (
    <main className="container">
      <h1>{title}</h1>
      <Link to="/login">Повернутися до входу</Link>
    </main>
  );
}

function SearchPlaceholder() {
  const [params] = useSearchParams();

  return (
    <main className="container">
      <h1>Пошук</h1>
      <p>{params.get('q') ?? ''}</p>
    </main>
  );
}

function App() {
  return (
    <BrowserRouter>
      <Header />
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/search" element={<SearchPlaceholder />} />
        <Route
          path="/about"
          element={<PendingPage title="Про нас" />}
        />
        <Route
          path="/startups"
          element={<PendingPage title="Підприємства та сектори" />}
        />
        <Route
          path="/startups/:id"
          element={<PendingPage title="Підприємство" />}
        />
        <Route
          path="/forgot-password"
          element={<PendingPage title="Відновлення пароля" />}
        />
        <Route
          path="/register"
          element={<PendingPage title="Реєстрація" />}
        />
        <Route
          path="/dashboard"
          element={<PendingPage title="Мій профіль" />}
        />
        <Route
          path="/messages"
          element={<PendingPage title="Повідомлення" />}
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
