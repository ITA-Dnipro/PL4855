import { useSearchParams } from 'react-router';

export default function SearchPlaceholder() {
  const [params] = useSearchParams();

  return (
    <main className="container">
      <h1>Пошук</h1>
      <p>{params.get('q') ?? ''}</p>
    </main>
  );
}
