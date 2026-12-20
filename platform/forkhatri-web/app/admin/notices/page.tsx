import { Suspense } from "react";
import Notices from "@/components/admin/Notices";

export default function Page() {
  return (
    <Suspense>
      <Notices />
    </Suspense>
  );
}
