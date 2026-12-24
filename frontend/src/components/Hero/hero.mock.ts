import hero1 from '../../assets/hero-section/hero-1.webp';
import hero2 from '../../assets/hero-section/hero-2.webp';
import hero3 from '../../assets/hero-section/hero-3.webp';
import hero4 from '../../assets/hero-section/hero-4.webp';

export interface HeroImage {
  src: string;
  alt: string;
  label: string;
}

export interface HeroContent {
  title: string;
  subtitle: string;
  cta_text: string;
  hero_images: HeroImage[];
}

export const heroContent: HeroContent = {
  title: 'FORUM',
  subtitle: 'Обʼєднуємо крафтових виробників та інноваторів',
  cta_text: 'Детальніше про нас',
  hero_images: [
    { src: hero1, alt: 'Виробництво вина', label: 'Виноробство' },
    { src: hero2, alt: 'Процес доставки продукції', label: 'Доставка' },
    { src: hero3, alt: 'Виробництво сиру', label: 'Сироварня' },
    { src: hero4, alt: 'Пакування продукції', label: 'Упаковка' },
  ],
};
