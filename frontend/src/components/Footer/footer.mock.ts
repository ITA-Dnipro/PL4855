export type FooterLink = {
  label: string
  url: string
}

export type FooterLinks = {
  left: FooterLink[]
  right: FooterLink[]
}

// Link groups follow the Figma draft; filtering/page routes are placeholders.
export const footerLinksMock: FooterLinks = {
  left: [
    { label: 'Компанії', url: '/startups?type=company' },
    { label: 'Стартапи', url: '/startups?type=startup' },
  ],
  right: [
    { label: 'Виробники', url: '/startups?sector=manufacturers' },
    { label: 'Імпортери', url: '/startups?sector=importers' },
    { label: 'Роздрібні мережі', url: '/startups?sector=retail' },
    { label: 'HORECA', url: '/startups?sector=horeca' },
    { label: 'Інші послуги', url: '/startups?sector=other' },
  ],
}

export const footerLegalLinks: FooterLink[] = [
  { label: 'Політика конфіденційності', url: '/privacy' },
  { label: 'Умови користування', url: '/terms' },
  { label: 'Зворотний зв’язок', url: '/feedback' },
]

// Draft content until the project has its own identity and public accounts.
export const footerContacts = {
  email: 'contact@example.com',
  phone: '+000000',
  social: [
    { label: 'LinkedIn', url: 'https://www.linkedin.com/' },
    { label: 'Instagram', url: 'https://www.instagram.com/' },
    { label: 'Facebook', url: 'https://www.facebook.com/' },
  ],
}
