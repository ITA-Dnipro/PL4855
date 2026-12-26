import { useEffect, useId, useState } from 'react'
import type { FormEvent } from 'react'
import { loadFooterLinks, subscribeEmail } from './footer.api'
import { footerContacts, footerLegalLinks, footerLinksMock } from './footer.mock'
import type { FooterLink, FooterLinks } from './footer.mock'
import './Footer.css'

const apiBase = import.meta.env.VITE_API_URL ?? ''
const mockSubscription = import.meta.env.VITE_SUBSCRIBE_MODE !== 'api'

function LinkList({ links, className }: { links: FooterLink[]; className: string }) {
  return (
    <ul className={className}>
      {links.map(({ label, url }, index) => (
        <li key={`${url}-${label}-${index}`}>
          <a href={url}>{label}</a>
        </li>
      ))}
    </ul>
  )
}

function LinkGroup({ title, links }: { title: string; links: FooterLink[] }) {
  const headingId = useId()

  return (
    <nav aria-labelledby={headingId}>
      <h2 className="site-footer__heading" id={headingId}>{title}</h2>
      <LinkList links={links} className="site-footer__links" />
    </nav>
  )
}

function Footer() {
  const [links, setLinks] = useState<FooterLinks>(footerLinksMock)
  const [email, setEmail] = useState('')
  const [pending, setPending] = useState(false)
  const [status, setStatus] = useState<'idle' | 'success' | 'error'>('idle')
  const emailId = useId()

  useEffect(() => {
    const controller = new AbortController()

    loadFooterLinks(apiBase, controller.signal)
      .then((data) => {
        if (!controller.signal.aborted) {
          setLinks({
            left: data.left.length ? data.left : footerLinksMock.left,
            right: data.right.length ? data.right : footerLinksMock.right,
          })
        }
      })
      .catch(() => {
        // Retain the Figma draft links when the backend is unavailable.
      })

    return () => controller.abort()
  }, [])

  async function handleSubscribe(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (pending) return

    setPending(true)
    setStatus('idle')

    try {
      await subscribeEmail(email, apiBase, mockSubscription ? undefined : fetch)
      setEmail('')
      setStatus('success')
    } catch {
      setStatus('error')
    } finally {
      setPending(false)
    }
  }

  return (
    <footer className="site-footer">
      <div className="container">
        <div className="site-footer__grid">
          <a className="site-footer__brand" href="/" aria-label="LOGO — головна">
            LOGO
          </a>

          <address className="site-footer__contacts" aria-label="Контакти">
            <a href={`mailto:${footerContacts.email}`}>
              <span className="site-footer__contact-icon" aria-hidden="true">✉︎</span>
              {footerContacts.email}
            </a>
            <span className="site-footer__contact-item">
              <span className="site-footer__contact-icon" aria-hidden="true">☎︎</span>
              {footerContacts.phone}
            </span>
          </address>

          <div className="site-footer__groups">
            <LinkGroup title="Підприємства" links={links.left} />
            <LinkGroup title="Сектори" links={links.right} />
          </div>

          <div className="site-footer__legal">
            <nav aria-label="Правова інформація">
              <LinkList links={footerLegalLinks} className="site-footer__legal-links" />
            </nav>
            <small className="site-footer__copyright">
              Copyright {new Date().getFullYear()} LOGO. All rights reserved.
            </small>
          </div>
        </div>

        <div className="site-footer__bottom">
          <nav aria-label="Соціальні мережі" className="site-footer__social">
            <LinkList links={footerContacts.social} className="site-footer__social-links" />
          </nav>

          <section className="site-footer__subscribe" aria-labelledby={`${emailId}-heading`}>
            <h2 className="site-footer__heading" id={`${emailId}-heading`}>
              Підпишіться на новини
            </h2>
            <form onSubmit={handleSubscribe}>
              <div className="site-footer__form-row">
                <input
                  id={emailId}
                  name="email"
                  type="email"
                  aria-label="Електронна пошта"
                  aria-describedby={mockSubscription ? `${emailId}-mock-note` : undefined}
                  placeholder="Електронна пошта"
                  autoComplete="email"
                  maxLength={254}
                  required
                  value={email}
                  readOnly={pending}
                  onChange={(event) => { setEmail(event.target.value); setStatus('idle') }}
                />
                <button className="btn site-footer__subscribe-button" type="submit" disabled={pending}>
                  {pending ? 'Зачекайте…' : 'Підписатися'}
                </button>
              </div>
              {mockSubscription && (
                <p className="site-footer__mock-note" id={`${emailId}-mock-note`}>
                  Тестовий режим: адреса не зберігається.
                </p>
              )}
            </form>
            <div className="site-footer__feedback">
              <div role="status" aria-live="polite" aria-atomic="true">
                {status === 'success' && (
                  <p className="site-footer__toast site-footer__toast--success">
                    {mockSubscription ? 'Тестова підписка успішна!' : 'Ви успішно підписалися!'}
                  </p>
                )}
              </div>
              <div role="alert" aria-atomic="true">
                {status === 'error' && (
                  <p className="site-footer__toast site-footer__toast--error">
                    Не вдалося підписатися. Спробуйте ще раз.
                  </p>
                )}
              </div>
            </div>
          </section>
        </div>
      </div>
    </footer>
  )
}

export default Footer
