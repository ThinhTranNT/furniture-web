import { notFound } from "next/navigation";

// Unknown addresses inside a language get the translated 404 page with the site menu.
export default function UnknownPage() {
  notFound();
}
