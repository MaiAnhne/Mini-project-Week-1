"use client";

import { useState, useEffect, useCallback, FormEvent } from "react";

class ApiError extends Error {
  constructor(public status: number, login = false) {
    const messages: Record<number, string> = {
      401: login ? "Tên đăng nhập hoặc mật khẩu chưa đúng." : "Phiên đã hết hạn. Vui lòng đăng nhập lại.",
      403: "Bạn không có quyền thực hiện thao tác này.",
      409: "Tên đăng nhập hoặc email đã được sử dụng.",
      422: "Dữ liệu chưa hợp lệ. Kiểm tra tên đăng nhập, email và mật khẩu (tối đa 72 byte).",
    };
    super(messages[status] || "Máy chủ gặp lỗi. Vui lòng thử lại.");
  }
}

async function callApi(url: string, options: RequestInit, token?: string) {
  const headers = new Headers(options.headers);
  if (options.body) headers.set("Content-Type", "application/json");
  if (token) headers.set("Authorization", "Bearer " + token);
  const response = await fetch(url, {...options, headers, cache: "no-store"});
  if (!response.ok) throw new ApiError(response.status, headers.get("X-Session-Action") === "login");
  return response.status === 204 ? null : response.json();
}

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

  const [loginUsername, setLoginUsername] = useState("");
  const [loginPassword, setLoginPassword] = useState("");
  const [session, setSession] = useState<{token: string; username: string; role: string} | null>(null);
  const [output, setOutput] = useState<unknown>("Đang kiểm tra phiên đăng nhập…");
  const [loading, setLoading] = useState(true);

  async function run(task: () => Promise<unknown>) {
    setLoading(true);
    try {
      setOutput(await task());
    } catch (error) {
      setOutput({ loi: error instanceof ApiError ? error.message : "Không thể kết nối máy chủ. Vui lòng thử lại." });
    } finally {
      setLoading(false);
    }
  }

  const restore = useCallback(async (credentials?: {username: string; password: string}, signal?: AbortSignal) => {
    try {
      const result = await callApi("/session", {
        method: "POST",
        headers: { "X-Session-Action": credentials ? "login" : "refresh" },
        body: credentials ? JSON.stringify(credentials) : undefined,
        signal,
      });
      if (!result) {
        setSession(null);
        return null;
      }
      const token = result.access_token;
      const user = await callApi(baseUrl + "/users/me", { signal }, token);
      if (!signal?.aborted) setSession({token, username: user.username, role: user.role});
      return token;
    } catch (error) {
      if (!signal?.aborted) setSession(null);
      throw error;
    }
  }, [baseUrl]);

  useEffect(() => {
    const controller = new AbortController();
    restore(undefined, controller.signal)
      .then(token => {
        if (!controller.signal.aborted) setOutput(token ? "Đã khôi phục phiên." : "Đăng nhập để xem hồ sơ cá nhân.");
      })
      .catch(error => {
        if (!controller.signal.aborted) setOutput(error instanceof ApiError ? error.message : "Không thể khôi phục phiên. Hãy tải lại trang.");
      })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [restore]);

  function requestApi(path: string, options: RequestInit = {}) {
    return run(async () => {
      const logout = path === "/logout";
      const protectedRoute = logout || path.startsWith("/users/");
      const send = (token?: string) => logout
        ? callApi("/session", {method: "POST", headers: {"X-Session-Action": "logout"}}, token)
        : callApi(baseUrl + path, options, token);
      let data;
      try {
        data = await send(protectedRoute ? session?.token : undefined);
      } catch (error) {
        if (!protectedRoute || !(error instanceof ApiError) || error.status !== 401) throw error;
        const token = await restore();
        if (!token) throw new ApiError(401);
        data = await send(token);
      }
      if (logout) {
        setSession(null);
        return "Đã đăng xuất.";
      }
      return {endpoint: path, data};
    });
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
    await run(async () => {
      await restore({ username: loginUsername, password: loginPassword });
      setLoginPassword("");
      return "Đăng nhập thành công.";
    });
  }

  function handleRefresh() {
    return run(async () => (await restore()) ? "Đã làm mới phiên." : "Vui lòng đăng nhập lại.");
  }

  function handleLogout() {
    return requestApi("/logout");
  }

  return (
    <>
      <section className="card">
        <h2 style={{ fontSize: "1.1rem", marginBottom: "0.25rem" }}>
          2. Thao tác CSR phía trình duyệt (<code>NEXT_PUBLIC_API_URL</code> = <code>{baseUrl}</code>)
        </h2>
        <p style={{ color: "var(--muted)", fontSize: "0.875rem", marginTop: 0 }}>
          Trạng thái xác thực:{" "}
          <span className={`badge ${session ? "ok" : "err"}`}>
            {session ? `Đã đăng nhập · ${session.username} (${session.role})` : "Chưa đăng nhập"}
          </span>
        </p>

        {!session && <div className="grid">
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
        </div>}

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
            Kiểm tra MySQL, Redis và MongoDB
          </button>
          <button
            type="button"
            className="secondary"
            disabled={loading || !session}
            onClick={() => requestApi("/users/me")}
          >
            Hồ sơ cá nhân (/users/me)
          </button>
          {session?.role === "admin" && <button
            type="button"
            className="secondary"
            disabled={loading || !session}
            onClick={() => requestApi("/users/all")}
          >
            Danh sách user (/users/all - Admin)
          </button>}
          <button
            type="button"
            className="secondary"
            disabled={loading || !session}
            onClick={handleRefresh}
          >
            Làm mới token (/token/refresh)
          </button>
          <button
            type="button"
            className="danger"
            disabled={loading || !session}
            onClick={handleLogout}
          >
            Đăng xuất (/logout)
          </button>
        </div>
      </section>

      <section className="card">
        <h3 style={{ marginBottom: "0.5rem" }}>Kết quả phản hồi từ API</h3>
        <pre aria-live="polite">{typeof output === "string" ? output : JSON.stringify(output, null, 2)}</pre>
      </section>
    </>
  );
}
