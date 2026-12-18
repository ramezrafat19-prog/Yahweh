import { useState } from 'react'
import FoodCard from '../components/menu/FoodCard.jsx'
import { useMenuCatalog } from '../context/useMenuCatalog.js'
import '../styles/menu.css'

function Menu() {
  const [selectedCategoryId, setSelectedCategoryId] = useState(null)
  const { categories, items, status, error, retry } = useMenuCatalog()

  const visibleItems = selectedCategoryId === null
    ? items
    : items.filter((item) => item.category_id === selectedCategoryId)

  return (
    <main className="menu-page">
      <header className="menu-header" aria-labelledby="menu-title">
        <p className="eyebrow">Yahweh Menu</p>
        <h1 id="menu-title">Explore our dishes</h1>
        <p>
          A selection of comforting favorites, fresh seasonal plates,
          and sweet finishes prepared to suit every appetite.
        </p>
      </header>

      {status === 'success' && categories.length > 0 && (
        <div className="menu-toolbar" aria-label="Menu categories">
          <button
            className={`category-filter ${selectedCategoryId === null ? 'active' : ''}`}
            type="button"
            aria-pressed={selectedCategoryId === null}
            onClick={() => setSelectedCategoryId(null)}
          >
            All
          </button>
          {categories.map((category) => (
            <button
              className={`category-filter ${selectedCategoryId === category.id ? 'active' : ''}`}
              type="button"
              key={category.id}
              aria-pressed={selectedCategoryId === category.id}
              onClick={() => setSelectedCategoryId(category.id)}
            >
              {category.name}
            </button>
          ))}
        </div>
      )}

      {status === 'loading' && (
        <section className="menu-empty" role="status">
          <h2>Loading menu</h2>
          <p>Please wait while we load the latest dishes.</p>
        </section>
      )}

      {status === 'error' && (
        <section className="menu-empty" role="alert">
          <h2>Menu unavailable</h2>
          <p>{error}</p>
          <button className="button button-primary" type="button" onClick={retry}>
            Try Again
          </button>
        </section>
      )}

      {status === 'success' && items.length === 0 && (
        <section className="menu-empty" aria-live="polite">
          <h2>No dishes available</h2>
          <p>There are no dishes on the menu right now.</p>
        </section>
      )}

      {status === 'success' && items.length > 0 && visibleItems.length === 0 && (
        <section className="menu-empty" aria-live="polite">
          <h2>No dishes found</h2>
          <p>There are no dishes in this category yet.</p>
        </section>
      )}

      {status === 'success' && visibleItems.length > 0 && (
        <div className="menu-grid" aria-live="polite">
          {visibleItems.map((item) => (
            <FoodCard key={item.id} dish={item} />
          ))}
        </div>
      )}
    </main>
  )
}

export default Menu
