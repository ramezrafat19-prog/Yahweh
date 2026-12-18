import { Link } from 'react-router-dom'

function Footer() {
  return (
    <footer className="site-footer" id="contact">
      <div className="container footer-grid">
        <section className="footer-brand" aria-labelledby="footer-brand-title">
          <h2 id="footer-brand-title">Yahweh</h2>
          <p>
            A warm dining experience shaped around thoughtful food,
            welcoming hospitality, and memorable moments.
          </p>
        </section>

        <nav aria-label="Footer navigation">
          <h2>Explore</h2>
          <ul className="footer-links">
            <li><Link to="/">Home</Link></li>
            <li><Link to="/menu">Menu</Link></li>
            <li><Link to="/#about">About</Link></li>
            <li><Link to="/#contact">Contact</Link></li>
          </ul>
        </nav>

        <section aria-labelledby="footer-contact-title">
          <h2 id="footer-contact-title">Contact</h2>
          <address className="footer-contact">
            <p>Restaurant address coming soon</p>
            <p>Phone: Available soon</p>
            <p>Email: Coming soon</p>
          </address>
        </section>
      </div>

      <div className="container footer-bottom">
        <p>&copy; {new Date().getFullYear()} Yahweh Restaurant. All rights reserved.</p>
      </div>
    </footer>
  )
}

export default Footer
