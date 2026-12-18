import { useEffect, useState } from 'react'
import { NavLink, useLocation } from 'react-router-dom'
import { useAuth } from '../../context/useAuth.js'
import { useCart } from '../../context/useCart.js'

function Navbar() {
  const [menuOpen, setMenuOpen] = useState(false)
  const location = useLocation()
  const { accessToken, logout, role, roleStatus } = useAuth()
  const { totalQuantity } = useCart()

  useEffect(() => {
    setMenuOpen(false)
  }, [location.pathname, location.hash])

  return (
    <header className="site-header">
      <nav className="navbar container" aria-label="Primary navigation">
        <NavLink className="brand" to="/" aria-label="Yahweh home">
          <span className="brand-mark" aria-hidden="true">Y</span>
          <span>Yahweh</span>
        </NavLink>

        <button
          className="menu-toggle"
          type="button"
          aria-expanded={menuOpen}
          aria-controls="primary-menu"
          aria-label={menuOpen ? 'Close navigation menu' : 'Open navigation menu'}
          onClick={() => setMenuOpen((isOpen) => !isOpen)}
        >
          <span aria-hidden="true" />
          <span aria-hidden="true" />
          <span aria-hidden="true" />
        </button>

        <div id="primary-menu" className={`nav-links ${menuOpen ? 'nav-links-open' : ''}`}>
          <NavLink to="/" end>Home</NavLink>
          <NavLink to="/menu">Menu</NavLink>
          <NavLink to="/#about">About</NavLink>
          <NavLink to="/#contact">Contact</NavLink>
          {accessToken ? (
            <>
              <NavLink to="/account">My account</NavLink>
              <NavLink to="/orders">My Orders</NavLink>
              {roleStatus === 'loaded' && role === 'admin' && (
                <NavLink to="/admin">Admin Dashboard</NavLink>
              )}
              <button
                className="nav-action"
                type="button"
                onClick={() => {
                  logout()
                  setMenuOpen(false)
                }}
              >
                Log out
              </button>
            </>
          ) : (
            <>
              <NavLink to="/login">Log in</NavLink>
              <NavLink to="/register">Register</NavLink>
            </>
          )}
          <NavLink
            className="cart-link"
            to="/cart"
            aria-label={`Cart, ${totalQuantity} ${totalQuantity === 1 ? 'item' : 'items'}`}
          >
            <span aria-hidden="true">Cart</span>
            <span className="cart-count" aria-hidden="true">{totalQuantity}</span>
          </NavLink>
        </div>
      </nav>
    </header>
  )
}

export default Navbar
