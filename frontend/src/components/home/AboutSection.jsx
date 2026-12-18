import { Link } from 'react-router-dom'

function AboutSection() {
  return (
    <section className="home-section about-section" id="about" aria-labelledby="about-title">
      <div className="about-image">
        <img
          src="https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?auto=format&fit=crop&w=1100&q=88"
          alt="Warm and inviting Yahweh-style dining room"
          loading="lazy"
          onError={(event) => {
            event.currentTarget.onerror = null
            event.currentTarget.src = '/restaurant-fallback.svg'
          }}
        />
      </div>

      <div className="about-content">
        <p className="eyebrow">About Yahweh</p>
        <h2 id="about-title">Made for good food and good company</h2>
        <p>
          Yahweh brings together comforting flavors, carefully prepared dishes,
          and a warm atmosphere for everyday gatherings and special occasions.
        </p>
        <p>
          Every visit is an invitation to pause, enjoy the moment, and explore
          a menu made to suit different tastes and appetites.
        </p>
        <Link className="button button-secondary" to="/menu">
          Discover the Menu
        </Link>
      </div>
    </section>
  )
}

export default AboutSection
