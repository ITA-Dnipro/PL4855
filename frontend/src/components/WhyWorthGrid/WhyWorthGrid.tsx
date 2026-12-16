import type { WhyWorthItem } from './types'
import './WhyWorthGrid.css'

type WhyWorthGridProps = {
  items: WhyWorthItem[]
}

function WhyWorthGrid({ items }: WhyWorthGridProps) {
  return (
    <section className="why-worth" aria-labelledby="why-worth-title">
      <h2 id="why-worth-title" className="why-worth__title">
        Чому варто
      </h2>
      <div className="why-worth__grid">
        {items.map((item) => (
          <article key={item.title} className="why-worth__card" tabIndex={0}>
            <h3 className="why-worth__card-title">{item.title}</h3>
            <p className="why-worth__card-desc">{item.desc}</p>
          </article>
        ))}
      </div>
    </section>
  )
}

export default WhyWorthGrid
