import { BrowserRouter } from 'react-router';
import Hero from './components/Hero/Hero';
import { heroContent } from './components/Hero/hero.mock';
import './App.css';

function App() {
  return (
    <>
      <BrowserRouter>
        <Hero content={heroContent} />
      </BrowserRouter>
    </>
  );
}

export default App;
