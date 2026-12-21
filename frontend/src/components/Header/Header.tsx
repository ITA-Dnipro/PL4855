import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useNavigate } from 'react-router'
import './Header.css'

export default function Header() {
  const [query, setQuery] = useState('')
  const navigate = useNavigate()

  function onSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const value = query.trim()

    if (value) {
      navigate(`/search?${new URLSearchParams({ q: value })}`)
    }
  }

  return (
    <header className="site-header">
      <div className="container site-header__inner">
        <Link className="site-header__brand" to="/" aria-label="LOGO — головна">
          LOGO
        </Link>

        <nav className="site-header__nav" aria-label="Основна навігація">
          <Link to="/about">Про нас</Link>
          <Link to="/startups">Підприємства та сектори</Link>
        </nav>

        <form className="site-header__search" role="search" onSubmit={onSearch}>
          <input
            type="search"
            name="q"
            aria-label="Пошук"
            placeholder="Пошук"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
          />
          <button
            className="btn site-header__search-button"
            type="submit"
            aria-label="Знайти"
          >
            <svg
              width="16"
              height="16"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.7"
              strokeLinecap="round"
              aria-hidden="true"
            >
              <circle cx="10.5" cy="10.5" r="6.5" />
              <path d="m16 16 4 4" />
            </svg>
          </button>
        </form>

        {/* Logged-out placeholder until the shared Auth context is available. */}
        <div className="site-header__auth">
          <Link to="/login">Увійти</Link>
          <Link className="btn" to="/register">
            Зареєструватися
          </Link>
        </div>
      </div>
    </header>
  )
}
