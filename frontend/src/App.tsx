import { BrowserRouter, Route, Routes, useSearchParams } from 'react-router';
import Header from './components/Header/Header';
import Hero from './components/Hero/Hero';
import { heroContent } from './components/Hero/hero.mock';
import './App.css';

function PagePlaceholder({ title }: { title: string }) {
  return (
    <main className="container">
      <h1>{title}</h1>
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
        <Route path="/" element={<Hero content={heroContent} />} />
        <Route path="/about" element={<PagePlaceholder title="Про нас" />} />
        <Route
          path="/startups"
          element={<PagePlaceholder title="Підприємства та сектори" />}
        />
        <Route path="/search" element={<SearchPlaceholder />} />
        <Route path="/login" element={<PagePlaceholder title="Увійти" />} />
        <Route
          path="/register"
          element={<PagePlaceholder title="Зареєструватися" />}
        />
        <Route
          path="/startups/:id"
          element={<PagePlaceholder title="Підприємство" />}
        />
        <Route path="/dashboard" element={<PagePlaceholder title="Мій профіль" />} />
        <Route path="/messages" element={<PagePlaceholder title="Повідомлення" />} />
        <Route path="*" element={<PagePlaceholder title="Сторінку не знайдено" />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
