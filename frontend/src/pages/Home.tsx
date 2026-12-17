import { useEffect, useState } from 'react';
import Hero from '../components/Hero/Hero';
import { fetchHeroContent } from '../components/Hero/hero.api';
import { heroContent } from '../components/Hero/hero.mock';
import type { HeroContent } from '../components/Hero/hero.mock';

export default function Home() {
  const [content, setContent] = useState<HeroContent>(heroContent);

  useEffect(() => {
    const loadHeroContent = async () => {
      try {
        const heroContent = await fetchHeroContent();
        setContent(heroContent);
      } catch (error) {
        console.error('Error fetching hero content:', error);
      }
    };

    loadHeroContent();
  }, []);

  return <Hero content={content} />;
}
