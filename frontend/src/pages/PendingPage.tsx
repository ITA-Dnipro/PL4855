import { Link } from 'react-router';

export default function PendingPage({ title }: { title: string }) {
  return (
    <main className="container">
      <h1>{title}</h1>
      <Link to="/login">Повернутися до входу</Link>
    </main>
  );
}
