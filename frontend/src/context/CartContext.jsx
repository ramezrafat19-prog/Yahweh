import { useCallback, useEffect, useMemo, useState } from 'react'
import PropTypes from 'prop-types'
import { useMenuCatalog } from './useMenuCatalog.js'
import { CartContext } from './cartContext.js'

const CART_STORAGE_KEY = 'yahweh_cart'

function readSavedCart() {
  try {
    const savedValue = window.localStorage.getItem(CART_STORAGE_KEY)
    if (!savedValue) {
      return []
    }

    const savedItems = JSON.parse(savedValue)
    if (!Array.isArray(savedItems)) {
      return []
    }

    const quantitiesById = new Map()
    savedItems.forEach((savedItem) => {
      if (
        typeof savedItem?.itemId !== 'string'
        || savedItem.itemId.length === 0
        || !Number.isSafeInteger(savedItem.quantity)
        || savedItem.quantity < 1
      ) {
        return
      }

      const currentQuantity = quantitiesById.get(savedItem.itemId) || 0
      const combinedQuantity = currentQuantity + savedItem.quantity
      if (Number.isSafeInteger(combinedQuantity)) {
        quantitiesById.set(savedItem.itemId, combinedQuantity)
      }
    })

    return Array.from(quantitiesById, ([itemId, quantity]) => ({ itemId, quantity }))
  } catch {
    return []
  }
}

export function CartProvider({ children }) {
  const {
    items: menuItems,
    status: catalogStatus,
    error: catalogError,
    retry: retryCatalog,
  } = useMenuCatalog()
  const [cart, setCart] = useState(readSavedCart)
  const [persistenceError, setPersistenceError] = useState(false)

  useEffect(() => {
    try {
      window.localStorage.setItem(CART_STORAGE_KEY, JSON.stringify(cart))
      setPersistenceError(false)
    } catch {
      setPersistenceError(true)
    }
  }, [cart])

  const availableCartIds = useMemo(
    () => new Set(menuItems
      .filter((item) => item.is_available)
      .map((item) => item.cart_id)),
    [menuItems],
  )

  const addToCart = useCallback((itemId) => {
    if (!availableCartIds.has(itemId)) {
      return
    }

    setCart((currentCart) => {
      const existingItem = currentCart.find((item) => item.itemId === itemId)
      if (existingItem) {
        return currentCart.map((item) => (
          item.itemId === itemId
            ? { ...item, quantity: item.quantity + 1 }
            : item
        ))
      }
      return [...currentCart, { itemId, quantity: 1 }]
    })
  }, [availableCartIds])

  const removeFromCart = useCallback((itemId) => {
    setCart((currentCart) => currentCart.filter((item) => item.itemId !== itemId))
  }, [])

  const updateQuantity = useCallback((itemId, quantity) => {
    if (!Number.isFinite(quantity) || !Number.isSafeInteger(Math.floor(quantity))) {
      return
    }

    const safeQuantity = Math.max(1, Math.floor(quantity))
    setCart((currentCart) => currentCart.map((item) => (
      item.itemId === itemId
        ? { ...item, quantity: safeQuantity }
        : item
    )))
  }, [])

  const clearCart = useCallback(() => setCart([]), [])

  const menuItemsByCartId = useMemo(
    () => new Map(menuItems.map((item) => [item.cart_id, item])),
    [menuItems],
  )

  const cartItems = useMemo(() => cart.flatMap(({ itemId, quantity }) => {
    const menuItem = menuItemsByCartId.get(itemId)
    if (!menuItem) {
      return []
    }
    const unitPriceCents = Math.round(menuItem.price * 100)
    return [{
      ...menuItem,
      cart_key: itemId,
      quantity,
      unitPriceCents,
      lineTotalCents: unitPriceCents * quantity,
    }]
  }), [cart, menuItemsByCartId])

  const unresolvedCartItems = useMemo(() => (
    catalogStatus === 'success'
      ? cart.filter(({ itemId }) => !menuItemsByCartId.has(itemId))
      : []
  ), [cart, catalogStatus, menuItemsByCartId])

  const totalQuantity = useMemo(
    () => cart.reduce((total, item) => total + item.quantity, 0),
    [cart],
  )

  const subtotalCents = useMemo(
    () => cartItems.reduce((total, item) => total + item.lineTotalCents, 0),
    [cartItems],
  )

  const value = useMemo(() => ({
    cartItems,
    unresolvedCartItems,
    totalQuantity,
    subtotalCents,
    persistenceError,
    catalogStatus,
    catalogError,
    addToCart,
    removeFromCart,
    updateQuantity,
    clearCart,
    retryCatalog,
  }), [
    cartItems,
    unresolvedCartItems,
    totalQuantity,
    subtotalCents,
    persistenceError,
    catalogStatus,
    catalogError,
    addToCart,
    removeFromCart,
    updateQuantity,
    clearCart,
    retryCatalog,
  ])

  return <CartContext.Provider value={value}>{children}</CartContext.Provider>
}

CartProvider.propTypes = {
  children: PropTypes.node.isRequired,
}
