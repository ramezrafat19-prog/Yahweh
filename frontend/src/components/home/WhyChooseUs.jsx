const benefits = [
  {
    title: 'Fresh Ingredients',
    description: 'We build every plate around fresh, seasonal ingredients.',
  },
  {
    title: 'Quality Food',
    description: 'Balanced flavors and careful preparation guide every dish.',
  },
  {
    title: 'Warm Experience',
    description: 'A relaxed, welcoming setting made for sharing good moments.',
  },
  {
    title: 'Friendly Service',
    description: 'Attentive hospitality helps each guest feel right at home.',
  },
]

function WhyChooseUs() {
  return (
    <section className="home-section benefits-section" aria-labelledby="benefits-title">
      <div className="home-section-heading">
        <p className="eyebrow">Why Yahweh</p>
        <h2 id="benefits-title">A thoughtful dining experience</h2>
      </div>

      <div className="benefits-grid">
        {benefits.map((benefit, index) => (
          <article className="benefit-card" key={benefit.title}>
            <span className="benefit-number" aria-hidden="true">
              {String(index + 1).padStart(2, '0')}
            </span>
            <h3>{benefit.title}</h3>
            <p>{benefit.description}</p>
          </article>
        ))}
      </div>
    </section>
  )
}

export default WhyChooseUs
