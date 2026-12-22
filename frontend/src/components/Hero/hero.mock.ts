import hero1 from '../../assets/hero-section/hero-1.jpg';
import hero2 from '../../assets/hero-section/hero-2.jpg';
import hero3 from '../../assets/hero-section/hero-3.jpg';
import hero4 from '../../assets/hero-section/hero-4.jpg';

export interface HeroContent {
  title: string;
  subtitle: string;
  cta_text: string;
  hero_images: string[];
}

export const heroContent: HeroContent = {
  title: 'FORUM',
  subtitle: 'Обʼєднуємо крафтових виробників та інноваторів',
  cta_text: 'Детальніше про нас',
  hero_images: [hero1, hero2, hero3, hero4],
};
