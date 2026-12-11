const CATEGORY_FALLBACK_IMAGES = {
  bakery: '/images/categories/bakery.jpg',
  fruits: '/images/categories/fruits.jpg',
  vegetables: '/images/categories/vegetables.jpg',
  cooked_meals: '/images/categories/cooked_meals.jpg',
  dairy: '/images/categories/dairy.jpg',
  grocery: '/images/categories/grocery.jpg',
  other: '/images/categories/other.jpg',
};

export function getCategoryFallbackImage(category) {
  return CATEGORY_FALLBACK_IMAGES[category] || CATEGORY_FALLBACK_IMAGES.other;
}

export function getFoodImageUrl(imageUrl, category) {
  if (typeof imageUrl === 'string' && imageUrl.trim()) {
    return imageUrl.trim();
  }
  return getCategoryFallbackImage(category);
}

export function handleFoodImageError(event, category) {
  const img = event.currentTarget;
  if (img.dataset.fallbackApplied === 'true') return;
  img.dataset.fallbackApplied = 'true';
  img.src = getCategoryFallbackImage(category);
}
