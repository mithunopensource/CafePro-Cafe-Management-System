
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
import hashlib
from datetime import datetime, date
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
DB_PATH = APP_DIR / "cafepro.db"

def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con

def password_hash(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def initialize_database():
    with db() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'staff'
        );
        CREATE TABLE IF NOT EXISTS menu (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            category TEXT NOT NULL,
            price REAL NOT NULL CHECK(price >= 0),
            stock INTEGER NOT NULL DEFAULT 0 CHECK(stock >= 0)
        );
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            total REAL NOT NULL,
            staff_username TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            menu_id INTEGER,
            item_name TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            unit_price REAL NOT NULL,
            line_total REAL NOT NULL,
            FOREIGN KEY(order_id) REFERENCES orders(id),
            FOREIGN KEY(menu_id) REFERENCES menu(id) ON DELETE SET NULL
        );
        """)
        existing = con.execute("SELECT id FROM users WHERE username='admin'").fetchone()
        if not existing:
            con.execute(
                "INSERT INTO users(username,password_hash,role) VALUES(?,?,?)",
                ("admin", password_hash("admin123"), "admin")
            )
        count = con.execute("SELECT COUNT(*) AS n FROM menu").fetchone()["n"]
        if count == 0:
            con.executemany(
                "INSERT INTO menu(name,category,price,stock) VALUES(?,?,?,?)",
                [
                    ("Masala Tea", "Beverages", 20, 50),
                    ("Cold Coffee", "Beverages", 80, 30),
                    ("Veg Sandwich", "Snacks", 60, 25),
                    ("Paneer Burger", "Snacks", 100, 20),
                    ("Chocolate Cake", "Dessert", 90, 15),
                ]
            )

class CafePro(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("CafePro | Cafe Management System")
        self.geometry("1100x700")
        self.minsize(950, 600)
        self.configure(bg="#f3f5f9")
        self.current_user = None
        self.cart = {}
        self.setup_style()
        self.show_login()

    def setup_style(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Treeview", rowheight=29, font=("Segoe UI", 10))
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))
        style.configure("TButton", font=("Segoe UI", 10), padding=7)
        style.configure("TEntry", padding=6)
        style.configure("TCombobox", padding=5)

    def clear(self):
        for child in self.winfo_children():
            child.destroy()

    def heading(self, parent, title, subtitle=None):
        tk.Label(parent, text=title, bg="#f3f5f9", fg="#17243a",
                 font=("Segoe UI", 22, "bold")).pack(anchor="w", pady=(0, 3))
        if subtitle:
            tk.Label(parent, text=subtitle, bg="#f3f5f9", fg="#68758a",
                     font=("Segoe UI", 10)).pack(anchor="w", pady=(0, 16))

    def show_login(self):
        self.clear()
        outer = tk.Frame(self, bg="#17243a")
        outer.pack(fill="both", expand=True)
        card = tk.Frame(outer, bg="white", padx=42, pady=35)
        card.place(relx=.5, rely=.5, anchor="center")
        tk.Label(card, text="CafePro", bg="white", fg="#17243a",
                 font=("Segoe UI", 27, "bold")).pack()
        tk.Label(card, text="Cafe Management System", bg="white", fg="#718096",
                 font=("Segoe UI", 10)).pack(pady=(2, 25))
        tk.Label(card, text="Username", bg="white", fg="#26364d").pack(anchor="w")
        self.username_entry = ttk.Entry(card, width=34)
        self.username_entry.pack(pady=(5, 14))
        tk.Label(card, text="Password", bg="white", fg="#26364d").pack(anchor="w")
        self.password_entry = ttk.Entry(card, width=34, show="*")
        self.password_entry.pack(pady=(5, 20))
        ttk.Button(card, text="Login", command=self.login).pack(fill="x")
        tk.Label(card, text="Demo login: admin / admin123",
                 bg="white", fg="#7b8798", font=("Segoe UI", 9)).pack(pady=(17, 0))
        self.password_entry.bind("<Return>", lambda e: self.login())
        self.username_entry.focus_set()

    def login(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get()
        with db() as con:
            user = con.execute(
                "SELECT * FROM users WHERE username=? AND password_hash=?",
                (username, password_hash(password))
            ).fetchone()
        if not user:
            messagebox.showerror("Login failed", "Incorrect username or password.")
            return
        self.current_user = dict(user)
        self.show_dashboard()

    def shell(self, active="Dashboard"):
        self.clear()
        side = tk.Frame(self, bg="#17243a", width=210)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        tk.Label(side, text="CafePro", bg="#17243a", fg="white",
                 font=("Segoe UI", 22, "bold")).pack(anchor="w", padx=22, pady=(25, 3))
        tk.Label(side, text="MANAGEMENT", bg="#17243a", fg="#9eacc1",
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=23, pady=(0, 25))
        nav_items = [
            ("Dashboard", self.show_dashboard),
            ("Menu Management", self.show_menu),
            ("New Order / Billing", self.show_orders),
            ("Sales Reports", self.show_reports),
        ]
        for label, command in nav_items:
            btn = tk.Button(side, text=label, command=command, anchor="w",
                            bg="#263751" if label == active else "#17243a",
                            fg="white", activebackground="#314866",
                            activeforeground="white", relief="flat",
                            padx=20, pady=12, font=("Segoe UI", 10))
            btn.pack(fill="x", padx=10, pady=3)
        tk.Frame(side, bg="#34445c", height=1).pack(fill="x", padx=15, pady=20)
        tk.Label(side, text=f"Signed in: {self.current_user['username']}",
                 bg="#17243a", fg="#c8d2e0", font=("Segoe UI", 9)).pack(anchor="w", padx=20)
        tk.Button(side, text="Logout", command=self.logout, bg="#9b3d48",
                  fg="white", activebackground="#b54a56", relief="flat",
                  padx=12, pady=9).pack(side="bottom", fill="x", padx=15, pady=18)
        self.content = tk.Frame(self, bg="#f3f5f9", padx=28, pady=25)
        self.content.pack(side="left", fill="both", expand=True)

    def logout(self):
        self.current_user = None
        self.cart = {}
        self.show_login()

    def stat_card(self, parent, title, value, col):
        card = tk.Frame(parent, bg="white", padx=18, pady=16,
                        highlightbackground="#e5eaf1", highlightthickness=1)
        card.grid(row=0, column=col, sticky="nsew", padx=(0, 12))
        tk.Label(card, text=title, bg="white", fg="#718096",
                 font=("Segoe UI", 10)).pack(anchor="w")
        tk.Label(card, text=value, bg="white", fg="#17243a",
                 font=("Segoe UI", 21, "bold")).pack(anchor="w", pady=(8, 0))

    def show_dashboard(self):
        self.shell("Dashboard")
        self.heading(self.content, "Dashboard", "Overview of your cafe operations")
        with db() as con:
            items = con.execute("SELECT COUNT(*) n FROM menu").fetchone()["n"]
            orders = con.execute("SELECT COUNT(*) n FROM orders WHERE date(created_at)=date('now','localtime')").fetchone()["n"]
            sales = con.execute("SELECT COALESCE(SUM(total),0) n FROM orders WHERE date(created_at)=date('now','localtime')").fetchone()["n"]
            low = con.execute("SELECT COUNT(*) n FROM menu WHERE stock <= 5").fetchone()["n"]
        cards = tk.Frame(self.content, bg="#f3f5f9")
        cards.pack(fill="x", pady=(5, 22))
        for i in range(4):
            cards.grid_columnconfigure(i, weight=1)
        self.stat_card(cards, "Menu Items", str(items), 0)
        self.stat_card(cards, "Today's Orders", str(orders), 1)
        self.stat_card(cards, "Today's Sales", f"₹{sales:,.2f}", 2)
        self.stat_card(cards, "Low Stock Items", str(low), 3)
        tk.Label(self.content, text="Quick actions", bg="#f3f5f9", fg="#17243a",
                 font=("Segoe UI", 15, "bold")).pack(anchor="w", pady=(5, 12))
        actions = tk.Frame(self.content, bg="#f3f5f9")
        actions.pack(anchor="w")
        ttk.Button(actions, text="Manage Menu", command=self.show_menu).pack(side="left", padx=(0, 10))
        ttk.Button(actions, text="Create New Order", command=self.show_orders).pack(side="left", padx=10)
        ttk.Button(actions, text="View Sales Reports", command=self.show_reports).pack(side="left", padx=10)
        tk.Label(self.content, text="Tip: Add your cafe's items and stock in Menu Management before taking orders.",
                 bg="#f3f5f9", fg="#68758a", font=("Segoe UI", 10)).pack(anchor="w", pady=30)

    def show_menu(self):
        self.shell("Menu Management")
        self.heading(self.content, "Menu Management", "Add, update or remove cafe products")
        form = tk.Frame(self.content, bg="white", padx=15, pady=14)
        form.pack(fill="x", pady=(0, 16))
        fields = {}
        for i, (label, width) in enumerate([("Item name", 22), ("Category", 16), ("Price (₹)", 12), ("Stock", 10)]):
            tk.Label(form, text=label, bg="white", fg="#4a586d").grid(row=0, column=i, sticky="w", padx=6)
            entry = ttk.Entry(form, width=width)
            entry.grid(row=1, column=i, padx=6, pady=(5, 0))
            fields[label] = entry
        self.menu_fields = fields
        ttk.Button(form, text="Add Item", command=self.add_menu_item).grid(row=1, column=4, padx=8)
        ttk.Button(form, text="Update Selected", command=self.update_menu_item).grid(row=1, column=5, padx=8)
        ttk.Button(form, text="Delete Selected", command=self.delete_menu_item).grid(row=1, column=6, padx=8)
        cols = ("id", "name", "category", "price", "stock")
        self.menu_tree = ttk.Treeview(self.content, columns=cols, show="headings")
        for c, title, width in [("id","ID",55),("name","Item Name",250),("category","Category",180),("price","Price (₹)",130),("stock","Stock",100)]:
            self.menu_tree.heading(c, text=title)
            self.menu_tree.column(c, width=width, anchor="center" if c in ("id","price","stock") else "w")
        self.menu_tree.pack(fill="both", expand=True)
        self.menu_tree.bind("<<TreeviewSelect>>", self.select_menu_item)
        self.refresh_menu()

    def refresh_menu(self):
        for row in self.menu_tree.get_children():
            self.menu_tree.delete(row)
        with db() as con:
            rows = con.execute("SELECT * FROM menu ORDER BY name").fetchall()
        for r in rows:
            self.menu_tree.insert("", "end", values=(r["id"], r["name"], r["category"], f'{r["price"]:.2f}', r["stock"]))

    def read_menu_form(self):
        f = self.menu_fields
        name = f["Item name"].get().strip()
        category = f["Category"].get().strip()
        try:
            price = float(f["Price (₹)"].get())
            stock = int(f["Stock"].get())
            if price < 0 or stock < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid input", "Enter a valid non-negative price and whole-number stock.")
            return None
        if not name or not category:
            messagebox.showerror("Missing details", "Item name and category are required.")
            return None
        return name, category, price, stock

    def add_menu_item(self):
        values = self.read_menu_form()
        if not values: return
        try:
            with db() as con:
                con.execute("INSERT INTO menu(name,category,price,stock) VALUES(?,?,?,?)", values)
            self.refresh_menu()
            messagebox.showinfo("Saved", "Menu item added.")
        except sqlite3.IntegrityError:
            messagebox.showerror("Duplicate item", "An item with this name already exists.")

    def selected_menu_id(self):
        selection = self.menu_tree.selection()
        if not selection:
            messagebox.showwarning("Select item", "Please select a menu item first.")
            return None
        return int(self.menu_tree.item(selection[0], "values")[0])

    def select_menu_item(self, event=None):
        selected = self.menu_tree.selection()
        if not selected: return
        values = self.menu_tree.item(selected[0], "values")
        for key, value in zip(("Item name","Category","Price (₹)","Stock"), values[1:]):
            self.menu_fields[key].delete(0, "end")
            self.menu_fields[key].insert(0, str(value))

    def update_menu_item(self):
        item_id = self.selected_menu_id()
        values = self.read_menu_form()
        if item_id is None or not values: return
        try:
            with db() as con:
                con.execute("UPDATE menu SET name=?,category=?,price=?,stock=? WHERE id=?", (*values, item_id))
            self.refresh_menu()
            messagebox.showinfo("Updated", "Menu item updated.")
        except sqlite3.IntegrityError:
            messagebox.showerror("Duplicate item", "Another item already uses this name.")

    def delete_menu_item(self):
        item_id = self.selected_menu_id()
        if item_id is None: return
        if not messagebox.askyesno("Confirm delete", "Delete this menu item? Past bills will remain saved."):
            return
        with db() as con:
            con.execute("DELETE FROM menu WHERE id=?", (item_id,))
        self.refresh_menu()

    def show_orders(self):
        self.shell("New Order / Billing")
        self.heading(self.content, "New Order / Billing", "Select items, set quantities and complete checkout")
        area = tk.Frame(self.content, bg="#f3f5f9")
        area.pack(fill="both", expand=True)
        left = tk.Frame(area, bg="white", padx=14, pady=14)
        left.pack(side="left", fill="both", expand=True, padx=(0, 12))
        right = tk.Frame(area, bg="white", padx=14, pady=14, width=350)
        right.pack(side="right", fill="y")
        right.pack_propagate(False)
        tk.Label(left, text="Available menu", bg="white", fg="#17243a",
                 font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(0, 10))
        self.order_tree = ttk.Treeview(left, columns=("id","name","price","stock"), show="headings", height=14)
        for c, title, width in [("id","ID",45),("name","Item",190),("price","Price ₹",90),("stock","Stock",70)]:
            self.order_tree.heading(c, text=title); self.order_tree.column(c, width=width, anchor="center")
        self.order_tree.pack(fill="both", expand=True)
        with db() as con:
            rows = con.execute("SELECT * FROM menu ORDER BY name").fetchall()
        for r in rows:
            self.order_tree.insert("", "end", values=(r["id"], r["name"], f'{r["price"]:.2f}', r["stock"]))
        controls = tk.Frame(left, bg="white")
        controls.pack(fill="x", pady=(10, 0))
        tk.Label(controls, text="Quantity", bg="white").pack(side="left")
        self.qty_entry = ttk.Entry(controls, width=7); self.qty_entry.insert(0, "1")
        self.qty_entry.pack(side="left", padx=8)
        ttk.Button(controls, text="Add to Cart", command=self.add_to_cart).pack(side="left", padx=5)
        tk.Label(right, text="Current cart", bg="white", fg="#17243a",
                 font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(0, 10))
        self.cart_tree = ttk.Treeview(right, columns=("item","qty","total"), show="headings", height=12)
        for c, title, width in [("item","Item",145),("qty","Qty",45),("total","₹",90)]:
            self.cart_tree.heading(c, text=title); self.cart_tree.column(c, width=width, anchor="center")
        self.cart_tree.pack(fill="both", expand=True)
        self.cart_total_label = tk.Label(right, text="Total: ₹0.00", bg="white", fg="#17243a",
                                         font=("Segoe UI", 16, "bold"))
        self.cart_total_label.pack(anchor="e", pady=12)
        ttk.Button(right, text="Remove Selected", command=self.remove_cart_item).pack(fill="x", pady=3)
        ttk.Button(right, text="Complete Checkout", command=self.checkout).pack(fill="x", pady=3)
        ttk.Button(right, text="Clear Cart", command=self.clear_cart).pack(fill="x", pady=3)
        self.refresh_cart()

    def add_to_cart(self):
        selected = self.order_tree.selection()
        if not selected:
            messagebox.showwarning("Select item", "Select a menu item first."); return
        values = self.order_tree.item(selected[0], "values")
        item_id, name, price, stock = int(values[0]), values[1], float(values[2]), int(values[3])
        try:
            qty = int(self.qty_entry.get())
            if qty <= 0: raise ValueError
        except ValueError:
            messagebox.showerror("Invalid quantity", "Quantity must be a positive whole number."); return
        current = self.cart.get(item_id, {}).get("qty", 0)
        if current + qty > stock:
            messagebox.showerror("Insufficient stock", f"Only {stock} unit(s) are available."); return
        self.cart[item_id] = {"name": name, "price": price, "qty": current + qty}
        self.refresh_cart()

    def refresh_cart(self):
        if not hasattr(self, "cart_tree") or not self.cart_tree.winfo_exists(): return
        for row in self.cart_tree.get_children(): self.cart_tree.delete(row)
        total = 0
        for item_id, item in self.cart.items():
            line = item["price"] * item["qty"]; total += line
            self.cart_tree.insert("", "end", iid=str(item_id), values=(item["name"], item["qty"], f"{line:.2f}"))
        self.cart_total_label.config(text=f"Total: ₹{total:,.2f}")

    def remove_cart_item(self):
        selected = self.cart_tree.selection()
        if not selected: return
        self.cart.pop(int(selected[0]), None)
        self.refresh_cart()

    def clear_cart(self):
        self.cart = {}
        self.refresh_cart()

    def checkout(self):
        if not self.cart:
            messagebox.showwarning("Empty cart", "Add at least one item before checkout."); return
        total = sum(x["price"] * x["qty"] for x in self.cart.values())
        try:
            with db() as con:
                for item_id, item in self.cart.items():
                    row = con.execute("SELECT stock FROM menu WHERE id=?", (item_id,)).fetchone()
                    if row is None or row["stock"] < item["qty"]:
                        raise ValueError(f"Insufficient stock for {item['name']}. Refresh and try again.")
                cur = con.execute(
                    "INSERT INTO orders(created_at,total,staff_username) VALUES(?,?,?)",
                    (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), total, self.current_user["username"])
                )
                order_id = cur.lastrowid
                for item_id, item in self.cart.items():
                    line = item["price"] * item["qty"]
                    con.execute(
                        """INSERT INTO order_items(order_id,menu_id,item_name,quantity,unit_price,line_total)
                           VALUES(?,?,?,?,?,?)""",
                        (order_id, item_id, item["name"], item["qty"], item["price"], line)
                    )
                    con.execute("UPDATE menu SET stock=stock-? WHERE id=?", (item["qty"], item_id))
        except ValueError as exc:
            messagebox.showerror("Checkout failed", str(exc)); return
        self.cart = {}
        # Refresh the order screen first, then open the receipt on top.
        self.show_orders()
        self.show_receipt(order_id)

    def show_receipt(self, order_id):
        with db() as con:
            order = con.execute("SELECT * FROM orders WHERE id=?", (order_id,)).fetchone()
            items = con.execute("SELECT * FROM order_items WHERE order_id=?", (order_id,)).fetchall()
        win = tk.Toplevel(self)
        win.title(f"CafePro - Receipt #{order_id}")
        win.geometry("420x550")
        win.transient(self)
        win.lift()
        win.focus_force()
        box = tk.Text(win, font=("Courier New", 10), padx=15, pady=15)
        box.pack(fill="both", expand=True)
        box.insert("end", "              CAFEPRO\n")
        box.insert("end", "          SALES RECEIPT\n")
        box.insert("end", "-" * 40 + "\n")
        box.insert("end", f"Receipt: #{order_id}\nDate: {order['created_at']}\nStaff: {order['staff_username']}\n")
        box.insert("end", "-" * 40 + "\n")
        for item in items:
            box.insert("end", f"{item['item_name'][:18]:18} {item['quantity']:>3} x {item['unit_price']:>7.2f}\n")
            box.insert("end", f"{'':18}       = {item['line_total']:>7.2f}\n")
        box.insert("end", "-" * 40 + "\n")
        box.insert("end", f"TOTAL: Rs. {order['total']:.2f}\n")
        box.insert("end", "\n       Thank you! Visit again.\n")
        box.config(state="disabled")
        ttk.Button(win, text="Close", command=win.destroy).pack(pady=8)

    def show_reports(self):
        self.shell("Sales Reports")
        self.heading(self.content, "Sales Reports", "Completed orders and revenue summary")
        top = tk.Frame(self.content, bg="white", padx=15, pady=15)
        top.pack(fill="x", pady=(0, 15))
        tk.Label(top, text="Report date (YYYY-MM-DD)", bg="white").pack(side="left")
        self.report_date = ttk.Entry(top, width=15)
        self.report_date.insert(0, date.today().isoformat())
        self.report_date.pack(side="left", padx=10)
        ttk.Button(top, text="Load Report", command=self.load_report).pack(side="left")
        self.report_summary = tk.Label(self.content, text="", bg="#f3f5f9",
                                       fg="#17243a", font=("Segoe UI", 14, "bold"))
        self.report_summary.pack(anchor="w", pady=(0, 12))
        self.report_tree = ttk.Treeview(self.content, columns=("id","time","staff","total"), show="headings")
        for c, title, width in [("id","Order ID",90),("time","Date & Time",240),("staff","Staff",180),("total","Total ₹",140)]:
            self.report_tree.heading(c, text=title); self.report_tree.column(c, width=width, anchor="center")
        self.report_tree.pack(fill="both", expand=True)
        self.load_report()

    def load_report(self):
        try:
            selected_date = datetime.strptime(self.report_date.get().strip(), "%Y-%m-%d").date().isoformat()
        except ValueError:
            messagebox.showerror("Invalid date", "Use YYYY-MM-DD format."); return
        with db() as con:
            rows = con.execute(
                "SELECT * FROM orders WHERE date(created_at)=? ORDER BY id DESC", (selected_date,)
            ).fetchall()
        for row in self.report_tree.get_children(): self.report_tree.delete(row)
        total = 0
        for r in rows:
            total += r["total"]
            self.report_tree.insert("", "end", values=(r["id"], r["created_at"], r["staff_username"], f'{r["total"]:.2f}'))
        self.report_summary.config(text=f"Orders: {len(rows)}     Total Revenue: ₹{total:,.2f}")

if __name__ == "__main__":
    initialize_database()
    app = CafePro()
    app.mainloop()
