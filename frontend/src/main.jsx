import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import './index.css'
import App from './App.jsx'
import { AuthProvider } from './context/AuthContext.jsx'
import { CartProvider } from './context/CartContext.jsx'
import { MenuCatalogProvider } from './context/MenuCatalogContext.jsx'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <BrowserRouter>
      <AuthProvider>
        <MenuCatalogProvider>
          <CartProvider>
            <App />
          </CartProvider>
        </MenuCatalogProvider>
      </AuthProvider>
    </BrowserRouter>
  </StrictMode>,
)
