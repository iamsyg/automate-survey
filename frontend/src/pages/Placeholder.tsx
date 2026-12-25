import { useLocation } from "react-router-dom";

export default function Placeholder() {
  const { pathname } = useLocation();
  const name = pathname.replace("/", "") || "page";

  return (
    <div>
      <h2 className="text-xl font-semibold capitalize mb-2">{name}</h2>
      <p className="text-sm text-gray-400">Coming in a future stage.</p>
    </div>
  );
}
