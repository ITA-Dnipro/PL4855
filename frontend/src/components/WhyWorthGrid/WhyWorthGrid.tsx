import { useEffect, useState } from 'react'
import { WHY_WORTH_MOCK } from './mockData'
import type { WhyWorthItem } from './types'
import './WhyWorthGrid.css'

const LANDING_API_URL = '/api/content/landing/'
const SKELETON_COUNT = 6

function WhyWorthGrid() {
  const [items, setItems] = useState<WhyWorthItem[]>([])
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    const controller = new AbortController()

    async function loadItems() {
      try {
        const response = await fetch(LANDING_API_URL, {
          signal: controller.signal,
        })
        if (!response.ok) {
          throw new Error(`Request failed with status ${response.status}`)
        }
        const data = await response.json()
        const apiItems: WhyWorthItem[] = data.why_worth ?? []
        setItems(apiItems.length > 0 ? apiItems : WHY_WORTH_MOCK)
      } catch {
        if (controller.signal.aborted) {
          return
        }
        setItems(WHY_WORTH_MOCK)
      }
      setIsLoading(false)
    }

    loadItems()

    return () => controller.abort()
  }, [])

  return (
    <section
      className="why-worth"
      aria-labelledby="why-worth-title"
      aria-busy={isLoading}
    >
      <h2 id="why-worth-title" className="why-worth__title">
        Чому варто
      </h2>
      <div className="why-worth__grid">
        {isLoading
          ? Array.from({ length: SKELETON_COUNT }, (_, index) => (
              <div
                key={index}
                className="why-worth__card why-worth__card--skeleton"
                data-testid="why-worth-skeleton"
                aria-hidden="true"
              >
                <div className="why-worth__skeleton-line why-worth__skeleton-line--title" />
                <div className="why-worth__skeleton-line" />
              </div>
            ))
          : items.map((item, index) => (
              <article
                key={item.title}
                className="why-worth__card"
                tabIndex={0}
                aria-labelledby={`why-worth-item-${index}`}
              >
                <h3
                  id={`why-worth-item-${index}`}
                  className="why-worth__card-title"
                >
                  {item.title}
                </h3>
                <p className="why-worth__card-desc">{item.desc}</p>
              </article>
            ))}
      </div>
    </section>
  )
}

export default WhyWorthGrid
