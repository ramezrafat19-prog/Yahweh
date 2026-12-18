import { apiRequest } from './api.js'

function isPositiveInteger(value) {
  return Number.isSafeInteger(value) && value > 0
}

function normalizeCategories(categories) {
  if (!Array.isArray(categories)) {
    throw new Error('The API returned an invalid category list.')
  }

  return categories.map((category) => {
    if (
      !isPositiveInteger(category?.id)
      || typeof category.name !== 'string'
      || typeof category.is_active !== 'boolean'
    ) {
      throw new Error('The API returned an invalid category.')
    }

    return category
  })
}

function normalizeMenuItems(items, categories) {
  if (!Array.isArray(items)) {
    throw new Error('The API returned an invalid menu list.')
  }

  const categoryNames = new Map(
    categories.map((category) => [category.id, category.name]),
  )

  return items.map((item) => {
    const price = typeof item?.price === 'number' ? item.price : Number(item?.price)
    const validSlug = item?.slug === null
      || (typeof item?.slug === 'string' && item.slug.length > 0)
    const validDescription = item?.description === null
      || typeof item?.description === 'string'
    const validImage = item?.image_url === null
      || typeof item?.image_url === 'string'
    const validPreparationTime = item?.preparation_time === null
      || (Number.isSafeInteger(item?.preparation_time) && item.preparation_time > 0)

    if (
      !isPositiveInteger(item?.id)
      || !validSlug
      || typeof item.name !== 'string'
      || !validDescription
      || !Number.isFinite(price)
      || price <= 0
      || !isPositiveInteger(item.category_id)
      || !validImage
      || typeof item.is_available !== 'boolean'
      || !validPreparationTime
    ) {
      throw new Error('The API returned an invalid menu item.')
    }

    return {
      ...item,
      price,
      category_name: categoryNames.get(item.category_id) ?? null,
      cart_id: item.slug ?? `backend:${item.id}`,
      route_id: item.slug ?? String(item.id),
    }
  })
}

export async function fetchMenuCatalog({ signal } = {}) {
  const [itemsResponse, categoriesResponse] = await Promise.all([
    apiRequest('/menu-items/', { signal }),
    apiRequest('/categories/', { signal }),
  ])
  const categories = normalizeCategories(categoriesResponse)

  return {
    categories,
    items: normalizeMenuItems(itemsResponse, categories),
  }
}
