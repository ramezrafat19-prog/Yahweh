import HeroSection from '../components/home/HeroSection.jsx'
import FeaturedDishes from '../components/home/FeaturedDishes.jsx'
import WhyChooseUs from '../components/home/WhyChooseUs.jsx'
import AboutSection from '../components/home/AboutSection.jsx'
import HomeCTA from '../components/home/HomeCTA.jsx'
import '../styles/home.css'

function Home() {
  return (
    <>
      <HeroSection />
      <FeaturedDishes />
      <WhyChooseUs />
      <AboutSection />
      <HomeCTA />
    </>
  )
}

export default Home
