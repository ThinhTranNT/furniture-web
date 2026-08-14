import ProductAdmin from './ProductAdmin';
import { getCategories, getRooms } from '@/lib/api';
import { loadProducts } from './actions';

export default async function AdminProductsPage() {
  const [products, categories, rooms] = await Promise.all([loadProducts({ limit: 10 }), getCategories(), getRooms()]);
  if (!products.ok) throw new Error(products.error);
  return <ProductAdmin initial={products.data} categories={categories} rooms={rooms} />;
}
