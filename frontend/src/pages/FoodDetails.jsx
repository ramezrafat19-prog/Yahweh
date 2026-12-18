import { Link, useParams } from 'react-router-dom'
import { useMenuCatalog } from '../context/useMenuCatalog.js'
import AddToCartButton from '../components/menu/AddToCartButton.jsx'
import '../styles/menu.css'

const currencyFormatter = new Intl.NumberFormat('en-US', {
  style: 'currency',
  currency: 'USD',
})

function FoodDetails() {
  const { id } = useParams()
  const { items, status, error, retry } = useMenuCatalog()

  if (status === 'loading') {
    return (
      <section className="dish-details-page">
        <div className="menu-empty" role="status">
          <h2>Loading dish</h2>
          <p>Please wait while we load this menu item.</p>
        </div>
      </section>
    )
  }

  if (status === 'error') {
    return (
      <section className="dish-details-page">
        <div className="menu-empty" role="alert">
          <h2>Menu unavailable</h2>
          <p>{error}</p>
          <button className="button button-primary" type="button" onClick={retry}>
            Try Again
          </button>
        </div>
      </section>
    )
  }

  const dish = items.find((item) => (
    item.slug === id || (item.slug === null && String(item.id) === id)
  ))

  if (!dish) {
    return (
      <section className="dish-details-page" aria-labelledby="dish-not-found-title">
        <div className="dish-not-found">
          <p className="eyebrow">Dish not found</p>
          <h1 id="dish-not-found-title">This dish is unavailable</h1>
          <p>The menu item you requested could not be found.</p>
          <Link className="button button-primary" to="/menu">
            Back to Menu
          </Link>
        </div>
      </section>
    )
  }

  return (
    <section className="dish-details-page" aria-labelledby="dish-title">
      <Link className="details-back-link" to="/menu">
        <span aria-hidden="true">&larr;</span> Back to Menu
      </Link>

      <article className="dish-details-card">
        <div className="dish-details-image">
          <img
            src={dish.image_url || '/restaurant-fallback.svg'}
            alt={dish.name}
            onError={(event) => {
              event.currentTarget.onerror = null
              event.currentTarget.src = '/restaurant-fallback.svg'
            }}
          />
        </div>

        <div className="dish-details-content">
          <p className="eyebrow">{dish.category_name || 'Category unavailable'}</p>
          <h1 id="dish-title">{dish.name}</h1>
          <p className="dish-details-price">
            {currencyFormatter.format(dish.price)}
          </p>
          {dish.description && (
            <p className="dish-details-description">{dish.description}</p>
          )}
          {!dish.is_available && (
            <p className="food-card-unavailable" role="status">Currently unavailable</p>
          )}

          <AddToCartButton itemId={dish.cart_id} disabled={!dish.is_available} />
          <Link className="button button-primary" to="/menu">
            Back to Menu
          </Link>
        </div>
      </article>
    </section>
  )
}

export default FoodDetails
