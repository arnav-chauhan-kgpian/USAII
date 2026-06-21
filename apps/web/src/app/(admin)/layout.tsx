import { AppLayout } from "@/components/layout/AppLayout";

const CASE_WORKER = {
  name: "Maria Santos",
  email: "maria.santos@sentinel.gov",
  role: "case_worker",
};

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  return <AppLayout user={CASE_WORKER}>{children}</AppLayout>;
}
