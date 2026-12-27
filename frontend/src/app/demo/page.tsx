import AuthClientPanel from "@/components/AuthClientPanel";

// Ép render động (SSR) ở mỗi request để kiểm tra kết nối trực tiếp tới Backend
export const dynamic = "force-dynamic";

interface PingResponse {
  status: string;
  message: string;
  service: string;
  timestamp: string;
}

// Gọi endpoint /ping từ phía Server Component qua mạng nội bộ Docker
async function fetchBackendHealth(): Promise<{
  ok: boolean;
  target: string;
  data?: PingResponse;
  error?: string;
}> {
  const internalApiUrl =
    process.env.INTERNAL_API_URL || "http://127.0.0.1:8000";
  const target = `${internalApiUrl.replace(/\/$/, "")}/ping`;

  try {
    const res = await fetch(target, { cache: "no-store" });
    if (!res.ok) {
      return { ok: false, target, error: `Lỗi HTTP ${res.status}` };
    }
    const data = (await res.json()) as PingResponse;
    return { ok: true, target, data };
  } catch (err) {
    return {
      ok: false,
      target,
      error: err instanceof Error ? err.message : "Kết nối thất bại",
    };
  }
}

export default async function HomePage() {
  const ssrHealth = await fetchBackendHealth();
  const publicApiUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

  return (
    <main className="container">
      <a style={{color:"lightgreen"}} href="/">← Quản lý siêu thị</a>
      <header style={{ marginBottom: "1.5rem" }}>
        <h1 style={{ marginBottom: "0.25rem" }}>Auth API Demo — Giao diện Next.js 15</h1>
        <p style={{ color: "var(--muted)", margin: 0 }}>
          SSR (Server Component qua Docker network nội bộ) + CSR (Client Component gọi FastAPI)
        </p>
      </header>

      <section className="card">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "1rem" }}>
          <h2 style={{ margin: 0, fontSize: "1.1rem" }}>
            1. Kiểm tra kết nối SSR (<code>INTERNAL_API_URL</code>)
          </h2>
          <span className={`badge ${ssrHealth.ok ? "ok" : "err"}`}>
            {ssrHealth.ok ? "ĐÃ KẾT NỐI" : "MẤT KẾT NỐI"}
          </span>
        </div>
        <p style={{ color: "var(--muted)", fontSize: "0.9rem" }}>
          Địa chỉ đích: <code>{ssrHealth.target}</code>
        </p>
        <pre>{JSON.stringify(ssrHealth.data ?? { error: ssrHealth.error }, null, 2)}</pre>
      </section>

      <AuthClientPanel apiBaseUrl={publicApiUrl} />
    </main>
  );
}
