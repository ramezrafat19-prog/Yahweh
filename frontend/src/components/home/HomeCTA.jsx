import { Link } from 'react-router-dom'

function HomeCTA() {
  return (
    <section className="home-cta" aria-labelledby="home-cta-title">
      <div>
        <p className="eyebrow">Your table is waiting</p>
        <h2 id="home-cta-title">Find your next favorite dish</h2>
      </div>
      <Link className="button button-primary" to="/menu">
        Explore Our Menu
      </Link>
    </section>
  )
}

export default HomeCTA
