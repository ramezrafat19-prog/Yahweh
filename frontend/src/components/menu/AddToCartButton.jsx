import { useState } from 'react'
import PropTypes from 'prop-types'
import { useCart } from '../../context/useCart.js'

function AddToCartButton({ itemId, className = '', disabled = false }) {
  const { addToCart } = useCart()
  const [added, setAdded] = useState(false)

  function handleAdd() {
    addToCart(itemId)
    setAdded(true)
  }

  return (
    <div className="add-to-cart-control">
      <button
        className={`button button-primary add-to-cart-button ${className}`.trim()}
        type="button"
        onClick={handleAdd}
        disabled={disabled}
      >
        Add to Cart
      </button>
      <span className="add-to-cart-feedback" role="status" aria-live="polite">
        {added ? 'Added to cart' : ''}
      </span>
    </div>
  )
}

AddToCartButton.propTypes = {
  itemId: PropTypes.string.isRequired,
  className: PropTypes.string,
  disabled: PropTypes.bool,
}

export default AddToCartButton
