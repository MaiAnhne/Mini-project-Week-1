"use client";

import { useState, FormEvent } from "react";

interface AuthClientPanelProps {
  apiBaseUrl: string;
}

export default function AuthClientPanel({ apiBaseUrl }: AuthClientPanelProps) {
  const baseUrl = apiBaseUrl.replace(/\/$/, "");

  // State biểu mẫu đăng ký
  const [regUsername, setRegUsername] = useState("");
  const [regEmail, setRegEmail] = useState("");
  const [regFullName, setRegFullName] = useState("");
  const [regPassword, setRegPassword] = useState("");

  // State biểu mẫu đăng nhập (mặc định tài khoản admin seed sẵn)
  const [loginUsername, setLoginUsername] = useState("admin");
  const [loginPassword, setLoginPassword] = useState("Admin@123");

  // Lưu cặp JWT token phía client để test các route cần xác thực
  const [accessToken, setAccessToken] = useState<string | null>(null);
  const [refreshToken, setRefreshToken] = useState<string | null>(null);
  const [output, setOutput] = useState<unknown>({
    thong_bao: "Đăng nhập hoặc đăng ký để kiểm tra các API từ phía Client (CSR).",
  });
  const [loading, setLoading] = useState(false);

  // Hàm gọi API dùng chung cho toàn bộ các nút thao tác CSR
  async function requestApi(
    path: string,
    options: RequestInit = {},
    token?: string | null
  ) {
    setLoading(true);
    try {
      const headers = new Headers(options.headers);
      if (!headers.has("Content-Type") && options.body) {
        headers.set("Content-Type", "application/json");
      }
      if (token) {
        headers.set("Authorization", `Bearer ${token}`);
      }
      const res = await fetch(`${baseUrl}${path}`, {
        ...options,
        headers,
      });
      const data = await res.json().catch(() => ({ status: res.status }));
      setOutput({ status: res.status, endpoint: path, data });
      return { ok: res.ok, status: res.status, data };
    } catch (err) {
      const message = err instanceof Error ? err.message : "Lỗi kết nối mạng";
      setOutput({ endpoint: path, error: message });
      return { ok: false, status: 0, data: null };
    } finally {
      setLoading(false);
    }
  }

  async function handleRegister(e: FormEvent) {
    e.preventDefault();
    await requestApi("/register", {
      method: "POST",
      body: JSON.stringify({
        username: regUsername,
        email: regEmail,
        full_name: regFullName || null,
        password: regPassword,
      }),
    });
  }

  async function handleLogin(e: FormEvent) {
    e.preventDefault();
    const res = await requestApi("/login", {
      method: "POST",
      body: JSON.stringify({
        username: loginUsername,
        password: loginPassword,
      }),
    });
    if (res.ok && res.data && typeof res.data === "object") {
      const tokens = res.data as { access_token?: string; refresh_token?: string };
      if (tokens.access_token) setAccessToken(tokens.access_token);
      if (tokens.refresh_token) setRefreshToken(tokens.refresh_token);
    }
  }

  async function handleRefresh() {
    if (!refreshToken) {
      setOutput({ loi: "Chưa có refresh_token để cấp lại access_token" });
      return;
    }
    const res = await requestApi("/token/refresh", {
      method: "POST",
      body: JSON.stringify({ refresh_token: refreshToken }),
    });
    if (res.ok && res.data && typeof res.data === "object") {
      const data = res.data as { access_token?: string };
      if (data.access_token) setAccessToken(data.access_token);
    }
  }

  async function handleLogout() {
    if (!accessToken) {
      setOutput({ loi: "Bạn chưa đăng nhập" });
      return;
    }
    const res = await requestApi(
      "/logout",
      {
        method: "POST",
        body: JSON.stringify({ refresh_token: refreshToken }),
      },
      accessToken
    );
    if (res.ok) {
      setAccessToken(null);
      setRefreshToken(null);
    }
  }

  return (
    <>
      <section className="card">
        <h2 style={{ fontSize: "1.1rem", marginBottom: "0.25rem" }}>
          2. Thao tác CSR phía trình duyệt (<code>NEXT_PUBLIC_API_URL</code> = <code>{baseUrl}</code>)
        </h2>
        <p style={{ color: "var(--muted)", fontSize: "0.875rem", marginTop: 0 }}>
          Trạng thái xác thực:{" "}
          <span className={`badge ${accessToken ? "ok" : "err"}`}>
            {accessToken ? "Đã đăng nhập" : "Chưa đăng nhập"}
          </span>
        </p>

        <div className="grid">
          <form onSubmit={handleLogin}>
            <h3>Đăng nhập (<code>POST /login</code>)</h3>
            <label htmlFor="login-user">Tên đăng nhập hoặc Email</label>
            <input
              id="login-user"
              value={loginUsername}
              onChange={(e) => setLoginUsername(e.target.value)}
              required
            />
            <label htmlFor="login-pass">Mật khẩu</label>
            <input
              id="login-pass"
              type="password"
              value={loginPassword}
              onChange={(e) => setLoginPassword(e.target.value)}
              required
            />
            <button type="submit" disabled={loading}>
              Đăng nhập
            </button>
          </form>

          <form onSubmit={handleRegister}>
            <h3>Đăng ký (<code>POST /register</code>)</h3>
            <label htmlFor="reg-user">Tên đăng nhập</label>
            <input
              id="reg-user"
              value={regUsername}
              onChange={(e) => setRegUsername(e.target.value)}
              required
            />
            <label htmlFor="reg-email">Email</label>
            <input
              id="reg-email"
              type="email"
              value={regEmail}
              onChange={(e) => setRegEmail(e.target.value)}
              required
            />
            <label htmlFor="reg-name">Họ và tên</label>
            <input
              id="reg-name"
              value={regFullName}
              onChange={(e) => setRegFullName(e.target.value)}
            />
            <label htmlFor="reg-pass">Mật khẩu</label>
            <input
              id="reg-pass"
              type="password"
              value={regPassword}
              onChange={(e) => setRegPassword(e.target.value)}
              required
            />
            <button type="submit" disabled={loading}>
              Đăng ký
            </button>
          </form>
        </div>

        <div className="actions" style={{ marginTop: "1rem" }}>
          <button
            type="button"
            className="secondary"
            disabled={loading}
            onClick={() => requestApi("/ping")}
          >
            Kiểm tra /ping
          </button>
          <button
            type="button"
            className="secondary"
            disabled={loading}
            onClick={() => requestApi("/health/services")}
          >
            Kiểm tra DB & Redis
          </button>
          <button
            type="button"
            className="secondary"
            disabled={loading}
            onClick={() => requestApi("/users/me", {}, accessToken)}
          >
            Hồ sơ cá nhân (/users/me)
          </button>
          <button
            type="button"
            className="secondary"
            disabled={loading}
            onClick={() => requestApi("/users/all", {}, accessToken)}
          >
            Danh sách user (/users/all - Admin)
          </button>
          <button
            type="button"
            className="secondary"
            disabled={loading}
            onClick={handleRefresh}
          >
            Làm mới token (/token/refresh)
          </button>
          <button
            type="button"
            className="danger"
            disabled={loading}
            onClick={handleLogout}
          >
            Đăng xuất (/logout)
          </button>
        </div>
      </section>

      <section className="card">
        <h3 style={{ marginBottom: "0.5rem" }}>Kết quả phản hồi từ API</h3>
        <pre>{JSON.stringify(output, null, 2)}</pre>
      </section>
    </>
  );
}
