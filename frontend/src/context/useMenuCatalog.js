import { useContext } from 'react'
import { MenuCatalogContext } from './menuCatalogContext.js'

export function useMenuCatalog() {
  const context = useContext(MenuCatalogContext)
  if (!context) {
    throw new Error('useMenuCatalog must be used inside MenuCatalogProvider.')
  }
  return context
}
