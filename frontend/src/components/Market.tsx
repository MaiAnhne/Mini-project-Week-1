"use client";

import { useEffect, useState, FormEvent, useRef } from "react";

type Product = {
  id: number;
  sku: string;
  name: string;
  slug: string;
  price: string;
  cost_price: string | null;
  description: string | null;
  category_id: number | null;
  stock: number;
  image_url: string | null;
  attributes: Record<string, unknown> | null;
  status: "active" | "inactive" | "archived";
};
type Category = { id: number; name: string };
type User = { username: string; role: string };
const labels = {
  active: "Đang bán",
  inactive: "Ngừng bán",
  archived: "Lưu trữ",
};
const api = (
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"
).replace(/\/$/, "");
const money = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 2 });
const slug = (s: string) =>
  s
    .normalize("NFD")
    .toLowerCase()
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/đ/g, "d")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");

export default function Market() {
  const token = useRef("");
  const [user, setUser] = useState<User | null>(null);
  const [items, setItems] = useState<Product[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("");
  const [stock, setStock] = useState("");
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [editor, setEditor] = useState<Product | "new" | "category" | null>(
    null,
  );
  const dialog = useRef<HTMLDialogElement>(null);
  const row = typeof editor === "object" ? editor : null;
  const canEdit = user?.role === "staff" || user?.role === "admin";
  const visible = items.filter(
    (p) =>
      (!category || String(p.category_id) === category) &&
      (!stock || (stock === "out" ? !p.stock : p.stock > 0)) &&
      (p.name + " " + p.sku).toLowerCase().includes(query.trim().toLowerCase()),
  );

  async function run(task: () => Promise<void>) {
    setBusy(true);
    setError("");
    setMessage("");
    try {
      await task();
    } catch (e) {
      setError(
        e instanceof TypeError
          ? "Không thể kết nối đến máy chủ."
          : (e as Error).message,
      );
    } finally {
      setBusy(false);
    }
  }

  function reset() {
    token.current = "";
    setUser(null);
    setItems([]);
    setCategories([]);
    setEditor(null);
    setCategory("");
    setQuery("");
    setStock("");
  }

  async function session(action: string, data?: object) {
    const result = await fetch("/session", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Session-Action": action,
        Authorization: "Bearer " + token.current,
      },
      body: JSON.stringify(data),
    });
    if (result.status === 204) return false;
    if (!result.ok) {
      if (action === "refresh") reset();
      throw Error(
        action === "login"
          ? "Kiểm tra lại tài khoản và mật khẩu."
          : "Phiên đã hết hạn. Vui lòng đăng nhập lại.",
      );
    }
    if (action === "logout") reset();
    else token.current = (await result.json()).access_token;
    return true;
  }

  async function request(
    path: string,
    method = "GET",
    data?: object,
    retry = true,
  ): Promise<any> {
    const res = await fetch(api + path, {
      method,
      cache: "no-store",
      headers: {
        Authorization: "Bearer " + token.current,
        "Content-Type": "application/json",
      },
      body: JSON.stringify(data),
    });
    if (res.status === 401 && retry && (await session("refresh")))
      return request(path, method, data, false);
    if (res.status === 401) {
      reset();
      throw Error("Vui lòng đăng nhập lại.");
    }
    if (res.status === 403)
      throw Error("Bạn chưa có quyền thực hiện thao tác này.");
    if (res.status === 409)
      throw Error("Mã SKU hoặc đường dẫn đã tồn tại. Hãy chọn giá trị khác.");
    if (!res.ok)
      throw Error(
        res.status === 422
          ? "Kiểm tra lại giá, số lượng và thông tin đã nhập."
          : "Không thể xử lý yêu cầu. Hãy tải lại dữ liệu.",
      );
    return res.status === 204 ? null : res.json();
  }

  async function load() {
    setUser(await request("/users/me"));
    setCategories(await request("/categories"));
    setItems(await request("/products"));
  }

  useEffect(() => {
    const timer = setTimeout(
      () =>
        run(async () => {
          if (await session("refresh")) await load();
        }),
      0,
    );
    return () => clearTimeout(timer);
  }, []);

  useEffect(() => {
    if (editor) dialog.current?.showModal();
  }, [editor]);

  function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const read = (key: string) => String(form.get(key) || "").trim();
    const name = read("name");
    const common = {
      name,
      slug: read("slug") || slug(name),
      description: read("description") || null,
    };
    run(async () => {
      if (!common.slug) throw Error("Vui lòng nhập đường dẫn.");
      if (editor === "category") {
        await request("/categories", "POST", {
          ...common,
          parent_id: Number(read("category")) || null,
        });
      } else {
        await request(
          row ? "/products/" + row.id : "/products",
          row ? "PUT" : "POST",
          {
            ...common,
            sku: read("sku"),
            price: read("price"),
            cost_price: read("cost") || null,
            stock: Number(read("stock")),
            category_id: Number(read("category")) || null,
            status: read("status"),
            image_url: read("image") || null,
            attributes: row?.attributes ?? null,
          },
        );
      }
      setEditor(null);
      setQuery("");
      setCategory("");
      setStock("");
      await load();
      setMessage("Đã lưu " + name + ".");
    });
  }

  const options = categories.map((c) => (
    <option key={c.id} value={c.id}>
      {c.name}
    </option>
  ));
  const brand = (
    <strong className="brand">
      <svg
        width="36"
        height="36"
        viewBox="0 0 36 36"
        fill="none"
        aria-hidden="true"
      >
        <rect width="36" height="36" rx="11" fill="#12644d" />
        <path d="M8 15h20l-3 12H11z" fill="#e4fca7" />
        <path
          d="M13 15q5-16 10 0M16 19v4m5-4v4"
          stroke="white"
          strokeWidth="2"
          strokeLinecap="round"
        />
      </svg>
      Chợ Xanh
    </strong>
  );

  if (!user)
    return (
      <main className="market entry">
        <section>
          <aside>
            {brand}
            <div>
              <small>QUẢN LÝ SIÊU THỊ</small>
              <h1>
                Quầy hàng
                <br />
                của bạn.
              </h1>
            </div>
            <svg viewBox="0 0 420 260" aria-hidden="true">
              <circle cx="213" cy="154" r="144" fill="#c5e994" />
              <ellipse cx="212" cy="240" rx="174" ry="13" fill="#98c579" />
              <g transform="rotate(-27 115 130)">
                <rect
                  x="84"
                  y="8"
                  width="64"
                  height="200"
                  rx="32"
                  fill="#e8a344"
                />
                <path
                  d="M90 53l32-11M86 89l36-12M85 125l36-12"
                  stroke="#ffe4ab"
                  strokeWidth="13"
                  strokeLinecap="round"
                />
              </g>
              <path
                d="M249 173Q186 60 256 21Q286 38 272 100Q303 8 351 37Q362 72 319 102Q398 62 389 120Q350 162 249 173"
                fill="#208456"
              />
              <path
                d="M275 146L330 60M285 130l62-15M262 133l-9-83"
                stroke="#85c961"
                strokeWidth="6"
                fill="none"
              />
              <circle cx="202" cy="111" r="59" fill="#f96845" />
              <path
                d="M200 60l-38-14 17 21-23 14 41-6 26 14-9-21 23-15-31 4-4-26z"
                fill="#125741"
              />
              <circle cx="300" cy="148" r="43" fill="#ffcf48" />
              <path
                d="M57 138h307l-27 92q-2 10-13 10H94q-10 0-12-10z"
                fill="#11654f"
              />
              <rect
                x="46"
                y="128"
                width="328"
                height="24"
                rx="12"
                fill="#084936"
              />
              {[111, 151, 191, 231, 271, 311].map((x) => (
                <rect
                  key={x}
                  x={x}
                  y="168"
                  width="11"
                  height="52"
                  rx="6"
                  fill="#78b58c"
                />
              ))}
            </svg>
          </aside>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              const data = Object.fromEntries(new FormData(e.currentTarget));
              run(async () => {
                await session("login", data);
                await load();
              });
            }}
          >
            <h2>Đăng nhập</h2>
            <p>Truy cập danh sách sản phẩm và tồn kho.</p>
            <label>
              Tên đăng nhập hoặc email
              <input name="username" autoComplete="username" required />
            </label>
            <label>
              Mật khẩu
              <input
                name="password"
                type="password"
                autoComplete="current-password"
                required
              />
            </label>
            {error && <p role="alert">{error}</p>}
            <button disabled={busy}>
              {busy ? "Đang kết nối…" : "Đăng nhập →"}
            </button>
            <a href="/demo">Đăng ký tài khoản</a>
          </form>
        </section>
      </main>
    );

  return (
    <main className="market">
      <header>
        <nav>
          {brand}
          <span>
            {user.username} · {user.role}
          </span>
          <button
            className="plain"
            disabled={busy}
            onClick={() =>
              run(async () => {
                if (await session("refresh")) await session("logout");
                else reset();
              })
            }
          >
            Đăng xuất
          </button>
        </nav>
      </header>
      <article>
        <div className="tools">
          <h1>Sản phẩm</h1>
          {canEdit && (
            <>
              <button
                className="plain"
                onClick={() => {
                  setError("");
                  setEditor("category");
                }}
              >
                + Danh mục
              </button>
              <button
                onClick={() => {
                  setError("");
                  setEditor("new");
                }}
              >
                ＋ Thêm sản phẩm
              </button>
            </>
          )}
        </div>
        <div className="stats">
          {[
            ["Mặt hàng", items.length],
            ["Tổng tồn kho", items.reduce((n, p) => n + p.stock, 0)],
            ["Hết hàng", items.filter((p) => !p.stock).length],
          ].map(([title, n]) => (
            <section key={title}>
              {title}
              <b>{n.toLocaleString("vi-VN")}</b>
            </section>
          ))}
        </div>
        <section className="catalog">
          <div className="tools">
            <input
              type="search"
              placeholder="Tìm tên hoặc mã SKU"
              aria-label="Tìm sản phẩm"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
            <select
              aria-label="Danh mục"
              value={category}
              onChange={(e) => setCategory(e.target.value)}
            >
              <option value="">Tất cả danh mục</option>
              {options}
            </select>
            <select
              aria-label="Tồn kho"
              value={stock}
              onChange={(e) => setStock(e.target.value)}
            >
              <option value="">Tất cả tồn kho</option>
              <option value="in">Còn hàng</option>
              <option value="out">Hết hàng</option>
            </select>
            <button className="plain" disabled={busy} onClick={() => run(load)}>
              ↻ Tải lại
            </button>
          </div>
          {error && !editor && <p role="alert">{error}</p>}
          {message && <p role="status">{message}</p>}
          <div className="scroll">
            <table>
              <thead>
                <tr>
                  {[
                    "Sản phẩm",
                    "Danh mục",
                    "Giá bán",
                    "Tồn kho",
                    "Trạng thái",
                    ...(canEdit ? ["Thao tác"] : []),
                  ].map((t) => (
                    <th key={t}>{t}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {visible.map((p) => (
                  <tr key={p.id}>
                    <td>
                      <div className="item">
                        {p.image_url && /^https?:\/\//i.test(p.image_url) ? (
                          <img
                            src={p.image_url}
                            alt=""
                            referrerPolicy="no-referrer"
                          />
                        ) : (
                          <i>{p.name[0]}</i>
                        )}
                        <div>
                          <b>{p.name}</b>
                          <small>{p.sku}</small>
                        </div>
                      </div>
                    </td>
                    <td>
                      {categories.find((c) => c.id === p.category_id)?.name ||
                        "—"}
                    </td>
                    <td>{money.format(Number(p.price))} ₫</td>
                    <td>{p.stock || <em>Hết hàng</em>}</td>
                    <td>
                      <span className={p.status}>{labels[p.status]}</span>
                    </td>
                    {canEdit && (
                      <td>
                        <button
                          className="link"
                          disabled={busy}
                          onClick={() => {
                            setError("");
                            setEditor(p);
                          }}
                        >
                          Sửa
                        </button>
                        {user.role === "admin" && (
                          <button
                            className="link red"
                            disabled={busy}
                            onClick={() => {
                              if (confirm("Xóa sản phẩm " + p.name + "?"))
                                run(async () => {
                                  await request("/products/" + p.id, "DELETE");
                                  await load();
                                  setMessage("Đã xóa " + p.name + ".");
                                });
                            }}
                          >
                            Xóa
                          </button>
                        )}
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {!visible.length && (
            <div className="empty">
              {busy
                ? "Đang tải…"
                : items.length
                  ? "Không tìm thấy sản phẩm phù hợp."
                  : "Chưa có sản phẩm trong kho."}
            </div>
          )}
        </section>
      </article>
      {editor && (
        <dialog ref={dialog} onCancel={() => setEditor(null)}>
          <form onSubmit={save}>
            <h2>
              {editor === "category"
                ? "Thêm danh mục"
                : row
                  ? "Sửa sản phẩm"
                  : "Thêm sản phẩm"}
            </h2>
            <div className="fields">
              <label>
                Tên {editor === "category" ? "danh mục" : "sản phẩm"} *
                <input
                  required
                  name="name"
                  defaultValue={row?.name}
                  maxLength={editor === "category" ? 150 : 255}
                />
              </label>
              <label>
                Đường dẫn
                <input
                  name="slug"
                  placeholder="Tự tạo từ tên"
                  defaultValue={row?.slug}
                />
              </label>
              <label>
                Danh mục {editor === "category" ? "cha" : ""}
                <select name="category" defaultValue={row?.category_id ?? ""}>
                  <option value="">Không có</option>
                  {options}
                </select>
              </label>
              {editor !== "category" && (
                <>
                  <label>
                    Mã SKU *
                    <input
                      name="sku"
                      required
                      maxLength={100}
                      defaultValue={row?.sku}
                    />
                  </label>
                  <label>
                    Giá bán (₫) *
                    <input
                      type="number"
                      min="0"
                      step=".01"
                      required
                      name="price"
                      defaultValue={row?.price}
                    />
                  </label>
                  <label>
                    Giá vốn (₫)
                    <input
                      type="number"
                      min="0"
                      step=".01"
                      name="cost"
                      defaultValue={row?.cost_price ?? ""}
                    />
                  </label>
                  <label>
                    Tồn kho *
                    <input
                      type="number"
                      min="0"
                      name="stock"
                      required
                      defaultValue={row?.stock ?? 0}
                    />
                  </label>
                  <label>
                    Trạng thái
                    <select name="status" defaultValue={row?.status}>
                      {Object.entries(labels).map(([key, v]) => (
                        <option key={key} value={key}>
                          {v}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label>
                    URL hình ảnh
                    <input
                      type="url"
                      name="image"
                      defaultValue={row?.image_url ?? ""}
                    />
                  </label>
                </>
              )}
              <label>
                Mô tả
                <input
                  name="description"
                  defaultValue={row?.description ?? ""}
                />
              </label>
            </div>
            {error && <p role="alert">{error}</p>}
            <div className="tools">
              <button
                type="button"
                className="plain"
                onClick={() => {
                  setEditor(null);
                  setError("");
                }}
              >
                Hủy
              </button>
              <button disabled={busy}>Lưu</button>
            </div>
          </form>
        </dialog>
      )}
    </main>
  );
}
