import { loadProducts } from '../actions';
import TrashAdmin from './TrashAdmin';

export default async function TrashPage() {
  const products = await loadProducts({ limit: 20, status: 'trash' });
  if (!products.ok) throw new Error(products.error);
  return <TrashAdmin initial={products.data} />;
}
