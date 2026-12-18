import DishCard from './DishCard.jsx'
import { featuredDishes } from '../../data/featuredDishes.js'

function FeaturedDishes() {
  return (
    <section className="home-section featured-section" aria-labelledby="featured-title">
      <div className="home-section-heading">
        <p className="eyebrow">Featured dishes</p>
        <h2 id="featured-title">A taste of what awaits</h2>
        <p>Seasonal favorites prepared with fresh ingredients and thoughtful flavors.</p>
      </div>

      <div className="dish-grid">
        {featuredDishes.slice(0, 4).map((dish) => (
          <DishCard key={dish.id} dish={dish} />
        ))}
      </div>
    </section>
  )
}

export default FeaturedDishes
