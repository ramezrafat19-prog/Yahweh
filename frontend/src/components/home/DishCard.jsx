import PropTypes from 'prop-types'

function DishCard({ dish }) {
  return (
    <article className="dish-card">
      <div className="dish-card-image">
        <img
          src={dish.image}
          alt={dish.name}
          loading="lazy"
          onError={(event) => {
            event.currentTarget.onerror = null
            event.currentTarget.src = '/restaurant-fallback.svg'
          }}
        />
      </div>
      <div className="dish-card-content">
        <div className="dish-card-heading">
          <h3>{dish.name}</h3>
          <p className="dish-price" aria-label={`Mock price ${dish.price}`}>
            {dish.price}
          </p>
        </div>
        <p>{dish.description}</p>
      </div>
    </article>
  )
}

DishCard.propTypes = {
  dish: PropTypes.shape({
    id: PropTypes.string.isRequired,
    name: PropTypes.string.isRequired,
    description: PropTypes.string.isRequired,
    price: PropTypes.string.isRequired,
    image: PropTypes.string.isRequired,
  }).isRequired,
}

export default DishCard
