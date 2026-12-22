import { useEffect, useState } from 'react';

import Hero from '../components/Hero/Hero';
import { fetchHeroContent } from '../components/Hero/hero.api';
import { heroContent } from '../components/Hero/hero.mock';
import type { HeroContent } from '../components/Hero/hero.mock';

import CTASection from '../components/CTASection/CTASection';
import ForWhomGrid from '../components/ForWhomGrid/ForWhomGrid';
import WhyWorthGrid from '../components/WhyWorthGrid/WhyWorthGrid';
import { StartupsGrid } from '../features/startups/components/StartupsGrid';

export default function Home() {
  const [content, setContent] = useState<HeroContent>(heroContent);

  useEffect(() => {
    const loadHeroContent = async () => {
      try {
        const fetchedContent = await fetchHeroContent();
        setContent(fetchedContent);
      } catch (error) {
        console.error('Error fetching hero content:', error);
      }
    };

    loadHeroContent();
  }, []);

  return (
    <main>
      <Hero content={content} />
      <StartupsGrid />
      <CTASection />
      <ForWhomGrid />
      <WhyWorthGrid />
    </main>
  );
}
