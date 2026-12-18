import { Link } from 'react-router-dom'

function HeroSection() {
  return (
    <section className="home-hero" aria-labelledby="home-title">
      <div className="home-hero-content">
        <p className="eyebrow">Welcome to Yahweh</p>
        <h1 id="home-title">Food made with care, served with warmth.</h1>
        <p className="home-hero-description">
          Discover comforting flavors, thoughtfully prepared dishes,
          and a dining experience that feels memorable from the first welcome.
        </p>
        <Link className="button button-primary" to="/menu">
          Explore Our Menu
        </Link>
      </div>

      <div className="home-hero-media">
        <img
          src="https://images.unsplash.com/photo-1414235077428-338989a2e8c0?auto=format&fit=crop&w=1200&q=88"
          alt="A beautifully set restaurant table with freshly prepared dishes"
          onError={(event) => {
            event.currentTarget.onerror = null
            event.currentTarget.src = '/restaurant-fallback.svg'
          }}
        />
      </div>
    </section>
  )
}

export default HeroSection
