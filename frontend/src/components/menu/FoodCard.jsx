import PropTypes from 'prop-types'
import { Link } from 'react-router-dom'
import AddToCartButton from './AddToCartButton.jsx'

const currencyFormatter = new Intl.NumberFormat('en-US', {
  style: 'currency',
  currency: 'USD',
})

function FoodCard({ dish }) {
  return (
    <article className="food-card">
      <div className="food-card-image">
        <img
          src={dish.image_url || '/restaurant-fallback.svg'}
          alt={dish.name}
          loading="lazy"
          onError={(event) => {
            event.currentTarget.onerror = null
            event.currentTarget.src = '/restaurant-fallback.svg'
          }}
        />
      </div>

      <div className="food-card-content">
        <p className="food-card-category">{dish.category_name || 'Category unavailable'}</p>
        <div className="food-card-heading">
          <h2>{dish.name}</h2>
          <p className="food-card-price">
            {currencyFormatter.format(dish.price)}
          </p>
        </div>
        <p className="food-card-description">{dish.description || 'Description unavailable.'}</p>
        {!dish.is_available && (
          <p className="food-card-unavailable" role="status">Currently unavailable</p>
        )}
        <AddToCartButton
          itemId={dish.cart_id}
          className="food-card-add-button"
          disabled={!dish.is_available}
        />
        <Link className="food-card-link" to={`/menu/${dish.route_id}`}>
          View Details <span aria-hidden="true">&rarr;</span>
        </Link>
      </div>
    </article>
  )
}

FoodCard.propTypes = {
  dish: PropTypes.shape({
    id: PropTypes.number.isRequired,
    slug: PropTypes.string,
    cart_id: PropTypes.string.isRequired,
    route_id: PropTypes.string.isRequired,
    name: PropTypes.string.isRequired,
    description: PropTypes.string,
    price: PropTypes.number.isRequired,
    category_id: PropTypes.number.isRequired,
    category_name: PropTypes.string,
    image_url: PropTypes.string,
    is_available: PropTypes.bool.isRequired,
  }).isRequired,
}

export default FoodCard
