import ProductAdmin from './ProductAdmin';
import { getCategories, getProducts, getRooms } from '@/lib/api';

export default async function AdminProductsPage() {
  const [products, categories, rooms] = await Promise.all([getProducts({ limit: 10 }), getCategories(), getRooms()]);
  return <ProductAdmin initial={products} categories={categories} rooms={rooms} />;
}
