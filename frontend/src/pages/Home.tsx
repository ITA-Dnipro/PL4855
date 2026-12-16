import WhyWorthGrid from '../components/WhyWorthGrid/WhyWorthGrid'
import { WHY_WORTH_MOCK } from '../components/WhyWorthGrid/mockData'

function Home() {
  return (
    <main>
      <WhyWorthGrid items={WHY_WORTH_MOCK} />
    </main>
  )
}

export default Home
