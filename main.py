import os
import sys
import sqlite3
import secrets
import hashlib
import hmac
import string
import csv
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime, date, timedelta


class ScrollableFrame(tk.Frame):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)

        self.canvas = tk.Canvas(
            self,
            bg="#eef3f8",
            highlightthickness=0,
            borderwidth=0
        )

        self.vertical_scroll = ttk.Scrollbar(
            self, orient="vertical",
            command=self.canvas.yview
        )

        self.horizontal_scroll = ttk.Scrollbar(
            self, orient="horizontal",
            command=self.canvas.xview
        )

        self.inner = tk.Frame(self.canvas, bg="#eef3f8")

        self.canvas_window = self.canvas.create_window(
            (0, 0),
            window=self.inner,
            anchor="nw"
        )

        self.canvas.configure(
            yscrollcommand=self.vertical_scroll.set,
            xscrollcommand=self.horizontal_scroll.set
        )

        self.inner.bind("<Configure>", self.update_scroll_region)
        self.canvas.bind("<Configure>", self.resize_content)

        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.vertical_scroll.grid(row=0, column=1, sticky="ns")
        self.horizontal_scroll.grid(row=1, column=0, sticky="ew")

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self.canvas.bind_all("<MouseWheel>", self.mouse_scroll)
        self.canvas.bind_all("<Shift-MouseWheel>", self.horizontal_mouse_scroll)

    def update_scroll_region(self, event=None):
        self.canvas.configure(
            scrollregion=self.canvas.bbox("all")
        )

    def resize_content(self, event):
        self.canvas.itemconfig(
            self.canvas_window,
            width=max(event.width, self.inner.winfo_reqwidth())
        )
        self.update_scroll_region()

    def mouse_scroll(self, event):
        self.canvas.yview_scroll(
            int(-event.delta / 120), "units"
        )

    def horizontal_mouse_scroll(self, event):
        self.canvas.xview_scroll(
            int(-event.delta / 120), "units"
        )


class Database:
    def __init__(self):
        self.conn = sqlite3.connect(DB_FILE)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.setup()

    def setup(self):
        c = self.conn.cursor()
        c.executescript("""
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY, value TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS admin (
            id INTEGER PRIMARY KEY CHECK(id=1), salt TEXT NOT NULL, password_hash TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL, phone TEXT NOT NULL, address TEXT DEFAULT '',
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            service TEXT NOT NULL, clothes TEXT DEFAULT '',
            weight REAL DEFAULT 0, quantity INTEGER DEFAULT 1,
            order_date TEXT NOT NULL, due_date TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Received',
            total REAL NOT NULL DEFAULT 0, paid REAL NOT NULL DEFAULT 0,
            notes TEXT DEFAULT '',
            FOREIGN KEY(customer_id) REFERENCES customers(id)
        );
        CREATE TABLE IF NOT EXISTS inventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item TEXT NOT NULL, quantity REAL NOT NULL DEFAULT 0,
            unit TEXT NOT NULL DEFAULT 'pcs', reorder_level REAL NOT NULL DEFAULT 5
        );
        """)
        defaults = {
            "business_name": APP_NAME, "phone": PHONE,
            "tagline": "INNOVATION - TRUST", "address": "A Project of Shaheen Brothers",
            "wash_price": "250", "dry_price": "500", "iron_price": "100",
            "combo_price": "350", "currency": "PKR"
        }
        for k, v in defaults.items():
            c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)", (k, v))
        self.conn.commit()

    def setting(self, key, default=""):
        row = self.conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return row["value"] if row else default

    def set_setting(self, key, value):
        self.conn.execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, str(value)))
        self.conn.commit()

    def close(self):
        self.conn.close()


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.db = Database()
        self.title(APP_NAME)
        self.geometry("1250x790")
        self.minsize(1020, 680)
        self.configure(bg="#eef3f8")
        self.style = ttk.Style(self)
        try:
            self.style.theme_use("clam")
        except tk.TclError:
            pass
        self.style.configure("Treeview", rowheight=29, font=("Segoe UI", 9), background="white", fieldbackground="white")
        self.style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"), background="#e5edf7")
        self.style.configure("TCombobox", padding=5)
        self.style.configure("TEntry", padding=6)
        self.generated_password = None
        self.ensure_admin()
        if not self.login():
            self.destroy()
            return
        self.build_shell()
        self.show_page("Dashboard")
        self.protocol("WM_DELETE_WINDOW", self.on_close)

           
        def ensure_admin(self):
        salt, digest = password_hash("admin")

        self.db.conn.execute(
            "INSERT INTO admin(id,salt,password_hash) VALUES(1,?,?) "
            "ON CONFLICT(id) DO UPDATE SET "
            "salt=excluded.salt, password_hash=excluded.password_hash",
            (salt, digest)
        )

        self.db.conn.commit()
        self.generated_password = None



    def login(self):
        win = tk.Toplevel(self)
        win.title("Secure Admin Login")
        win.geometry("440x440")
        win.resizable(False, False)
        win.configure(bg="#0b1d35")
        win.transient(self)
        win.grab_set()
        logo_path = os.path.join(ASSET_DIR, "shaheen_signboard.png")
        if os.path.exists(logo_path):
            try:
                self.login_logo = tk.PhotoImage(file=logo_path)
                # Shrink the board crop to fit the secure login window.
                factor = max(1, round(max(self.login_logo.width()/300, self.login_logo.height()/150)))
                self.login_logo = self.login_logo.subsample(factor, factor)
                tk.Label(win, image=self.login_logo, bg="#0b1d35").pack(pady=(16, 8))
            except tk.TclError:
                tk.Label(win, text="SHAHEEN LAUNDRY SERVICES", bg="#0b1d35", fg="white",
                         font=("Segoe UI", 17, "bold")).pack(pady=25)
        else:
            tk.Label(win, text="SHAHEEN LAUNDRY SERVICES", bg="#0b1d35", fg="white",
                     font=("Segoe UI", 17, "bold")).pack(pady=25)
        tk.Label(win, text="ADMIN ACCESS PORTAL", bg="#0b1d35", fg="#a8c0d8",
                 font=("Segoe UI", 9)).pack(pady=(4, 14))
        panel = tk.Frame(win, bg="#142b49", padx=28, pady=22)
        panel.pack(fill="x", padx=28)
        tk.Label(panel, text="Username", bg="#142b49", fg="white", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        username = ttk.Entry(panel)
        username.insert(0, "admin")
        username.pack(fill="x", pady=(5, 14))
        tk.Label(panel, text="Password", bg="#142b49", fg="white", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        password = ttk.Entry(panel, show="●")
        password.pack(fill="x", pady=(5, 16))
        result = {"ok": False}

        def attempt(event=None):
            row = self.db.conn.execute("SELECT * FROM admin WHERE id=1").fetchone()
            if username.get().strip().lower() == "admin" and verify_password(password.get(), row["salt"], row["password_hash"]):
                result["ok"] = True
                win.destroy()
            else:
                messagebox.showerror("Login failed", "Incorrect username or password.", parent=win)
                password.delete(0, "end")
                password.focus_set()

        ttk.Button(panel, text="SIGN IN", command=attempt).pack(fill="x", ipady=5)
        password.bind("<Return>", attempt)
        tk.Label(win, text="Authorized staff only  •  Local database security",
                 bg="#0b1d35", fg="#91a7bf", font=("Segoe UI", 8)).pack(pady=18)
        if self.generated_password:
            messagebox.showinfo(
                "Your random admin password",
                "A secure random password has been created.\n\n"
                "Username: admin\n"
                f"Password: {self.generated_password}\n\n"
                "It is also saved in FIRST_LOGIN.txt in the software folder.\n"
                "Keep it private and change it from Settings after login.",
                parent=win
            )
        self.wait_window(win)
        return result["ok"]

    def build_shell(self):
        header = tk.Frame(self, bg="#09213d", height=78)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text="SHAHEEN", bg="#09213d", fg="#55d7ff",
                 font=("Segoe UI", 22, "bold")).pack(side="left", padx=(24, 8))
        tk.Label(header, text="LAUNDRY SERVICES", bg="#09213d", fg="white",
                 font=("Segoe UI", 13, "bold")).pack(side="left", pady=(8, 0))
        tk.Label(header, text="INNOVATION  •  TRUST", bg="#09213d", fg="#b7c9dc",
                 font=("Segoe UI", 9)).pack(side="right", padx=24)
        body = tk.Frame(self, bg="#eef3f8")
        body.pack(fill="both", expand=True)
        self.sidebar = tk.Frame(body, bg="#102b4b", width=205)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        tk.Label(self.sidebar, text="WORKSPACE", bg="#102b4b", fg="#91b2d0",
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=20, pady=(24, 10))
        panel = tk.Frame(
    self.content,
    bg="white",
    padx=22,
    pady=20
)

panel.pack(
    fill="both",
    expand=True,
    padx=5,
    pady=5
)
        nav = [
            ("Dashboard", "▦"), ("Customers", "♙"), ("Laundry Orders", "▤"),
            ("Payments", "＄"), ("Inventory", "▣"), ("Machinery", "⚙"),
            ("Reports", "▥"), ("Settings", "⚑")
        ]
        for name, symbol in nav:
            b = tk.Button(self.sidebar, text=f"  {symbol}   {name}", anchor="w",
                          command=lambda n=name: self.show_page(n),
                          bg="#102b4b", fg="white", activebackground="#1e4c76",
                          activeforeground="white", relief="flat", bd=0,
                          font=("Segoe UI", 10), padx=12, pady=12, cursor="hand2")
            b.pack(fill="x", padx=10, pady=2)
        tk.Label(self.sidebar, text="Shaheen Brothers\n"+self.db.setting("phone", PHONE),
                 bg="#102b4b", fg="#9bb2ca", font=("Segoe UI", 8), justify="left").pack(side="bottom", anchor="w", padx=20, pady=22)
        self.status = tk.Label(self, text="Ready  •  Local database connected", anchor="w",
                               bg="#dce7f2", fg="#456078", padx=14, pady=6, font=("Segoe UI", 8))
        self.status.pack(fill="x", side="bottom")

    def clear(self):
        for w in self.content.winfo_children():
            w.destroy()

    def heading(self, title, subtitle=""):
        top = tk.Frame(self.content, bg="#eef3f8")
        top.pack(fill="x", pady=(0, 16))
        tk.Label(top, text=title, bg="#eef3f8", fg="#102b4b",
                 font=("Segoe UI", 21, "bold")).pack(anchor="w")
        if subtitle:
            tk.Label(top, text=subtitle, bg="#eef3f8", fg="#647b91",
                     font=("Segoe UI", 9)).pack(anchor="w", pady=(3, 0))

    def card(self, parent, title, value, note, color="#0e78a8"):
        frame = tk.Frame(parent, bg="white", highlightbackground="#dbe5ef", highlightthickness=1, padx=18, pady=15)
        tk.Frame(frame, bg=color, height=4).pack(fill="x", side="top")
        tk.Label(frame, text=title.upper(), bg="white", fg="#698096", font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(9, 5))
        tk.Label(frame, text=value, bg="white", fg="#102b4b", font=("Segoe UI", 22, "bold")).pack(anchor="w")
        tk.Label(frame, text=note, bg="white", fg="#8295a8", font=("Segoe UI", 8)).pack(anchor="w", pady=(4, 0))
        return frame

    def show_page(self, page):
        self.clear()
        self.status.config(text=f"{page}  •  SHAHEEN LAUNDRY SERVICES")
        getattr(self, "page_" + page.lower().replace(" ", "_"))()

    def page_dashboard(self):
        self.heading("Business Dashboard", "A quick overview of your laundry operations")
        today = date.today().isoformat()
        customers = self.db.conn.execute("SELECT COUNT(*) n FROM customers").fetchone()["n"]
        orders = self.db.conn.execute("SELECT COUNT(*) n FROM orders").fetchone()["n"]
        pending = self.db.conn.execute("SELECT COUNT(*) n FROM orders WHERE status NOT IN ('Delivered','Cancelled')").fetchone()["n"]
        revenue = self.db.conn.execute("SELECT COALESCE(SUM(paid),0) n FROM orders").fetchone()["n"]
        row = tk.Frame(self.content, bg="#eef3f8")
        row.pack(fill="x")
        cards = [
            ("Total Customers", str(customers), "Registered customers", "#147ca5"),
            ("Total Orders", str(orders), "All-time orders", "#6356a5"),
            ("Active Orders", str(pending), "Not yet delivered", "#d18a28"),
            ("Payments Received", f"PKR {revenue:,.0f}", "Collected payments", "#27866b")
        ]
        for title, value, note, color in cards:
            self.card(row, title, value, note, color).pack(side="left", fill="both", expand=True, padx=(0, 12))
        lower = tk.Frame(self.content, bg="#eef3f8")
        lower.pack(fill="both", expand=True, pady=18)
        left = tk.Frame(lower, bg="white", padx=18, pady=16, highlightbackground="#dbe5ef", highlightthickness=1)
        left.pack(side="left", fill="both", expand=True, padx=(0, 12))
        tk.Label(left, text="RECENT LAUNDRY ORDERS", bg="white", fg="#102b4b", font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 12))
        self.tree(left, ("id","customer","service","due","status","total"), ("Order #","Customer","Service","Due Date","Status","Total (PKR)"), height=9)
        self.fill_orders_tree(self.last_tree)
        right = tk.Frame(lower, bg="#102b4b", padx=20, pady=20, width=250)
        right.pack(side="right", fill="y")
        right.pack_propagate(False)
        tk.Label(right, text="QUICK ACTIONS", bg="#102b4b", fg="#8edfff", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 12))
        for label, command in [
            ("＋  New Laundry Order", lambda: self.order_form()),
            ("＋  Add Customer", lambda: self.customer_form()),
            ("＄  Record Payment", lambda: self.payment_form()),
            ("▥  View Reports", lambda: self.show_page("Reports"))
        ]:
            tk.Button(right, text=label, command=command, bg="#1c456d", fg="white", activebackground="#28618f",
                      activeforeground="white", relief="flat", anchor="w", padx=12, pady=11,
                      font=("Segoe UI", 9, "bold"), cursor="hand2").pack(fill="x", pady=5)

    def tree(self, parent, keys, headings, height=12):
        wrap = tk.Frame(parent, bg="white")
        wrap.pack(fill="both", expand=True)
        tree = ttk.Treeview(wrap, columns=keys, show="headings", height=height)
        for key, title in zip(keys, headings):
            tree.heading(key, text=title)
            tree.column(key, width=115, minwidth=75, anchor="w")
        sy = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sy.set)
        tree.pack(side="left", fill="both", expand=True)
        sy.pack(side="right", fill="y")
        self.last_tree = tree
        return tree

    def fill_orders_tree(self, tree):
        tree.delete(*tree.get_children())
        rows = self.db.conn.execute("""SELECT o.*, c.name customer FROM orders o
            JOIN customers c ON c.id=o.customer_id ORDER BY o.id DESC LIMIT 100""").fetchall()
        for r in rows:
            tree.insert("", "end", values=(r["id"], r["customer"], r["service"], r["due_date"], r["status"], f'{r["total"]:,.0f}'))

    def page_customers(self):
        self.heading("Customer Management", "Create and maintain customer profiles")
        bar = tk.Frame(self.content, bg="#eef3f8")
        bar.pack(fill="x", pady=(0, 12))
        ttk.Button(bar, text="＋ Add Customer", command=self.customer_form).pack(side="left")
        ttk.Button(bar, text="Edit Selected", command=self.edit_customer).pack(side="left", padx=8)
        ttk.Button(bar, text="Delete Selected", command=self.delete_customer).pack(side="left")
        self.customer_search = tk.StringVar()
        e = ttk.Entry(bar, textvariable=self.customer_search, width=28)
        e.pack(side="right")
        e.bind("<KeyRelease>", lambda event: self.load_customers())
        tk.Label(bar, text="Search:", bg="#eef3f8", fg="#526b82").pack(side="right", padx=8)
        panel = tk.Frame(self.content, bg="white", padx=12, pady=12)
        panel.pack(fill="both", expand=True)
        self.customer_tree = self.tree(panel, ("id","name","phone","address","created"), ("ID","Customer Name","Phone","Address","Registered"), 15)
        self.load_customers()

    def load_customers(self):
        if not hasattr(self, "customer_tree") or not self.customer_tree.winfo_exists(): return
        q = self.customer_search.get().strip()
        self.customer_tree.delete(*self.customer_tree.get_children())
        rows = self.db.conn.execute("SELECT * FROM customers WHERE name LIKE ? OR phone LIKE ? ORDER BY id DESC", (f"%{q}%", f"%{q}%")).fetchall()
        for r in rows:
            self.customer_tree.insert("", "end", values=(r["id"],r["name"],r["phone"],r["address"],r["created_at"]))

    def selected_id(self, tree):
        sel = tree.selection()
        if not sel:
            messagebox.showwarning("Select a record", "Please select a row first.")
            return None
        return int(tree.item(sel[0], "values")[0])

    def customer_form(self, customer_id=None):
        old = None
        if customer_id:
            old = self.db.conn.execute("SELECT * FROM customers WHERE id=?", (customer_id,)).fetchone()
        win = tk.Toplevel(self); win.title("Customer Details"); win.geometry("420x360"); win.configure(bg="#eef3f8"); win.transient(self); win.grab_set()
        tk.Label(win, text="Customer Profile", bg="#eef3f8", fg="#102b4b", font=("Segoe UI", 17, "bold")).pack(anchor="w", padx=22, pady=18)
        fields = {}
        for key, label in [("name","Full Name *"),("phone","Phone Number *"),("address","Address")]:
            tk.Label(win, text=label, bg="#eef3f8", fg="#405a72").pack(anchor="w", padx=24)
            ent = ttk.Entry(win); ent.pack(fill="x", padx=22, pady=(4, 12)); fields[key] = ent
            if old: ent.insert(0, old[key] or "")
        def save():
            name, phone = fields["name"].get().strip(), fields["phone"].get().strip()
            if not name or not phone:
                messagebox.showerror("Missing information", "Name and phone number are required.", parent=win); return
            values = (name, phone, fields["address"].get().strip())
            if customer_id:
                self.db.conn.execute("UPDATE customers SET name=?,phone=?,address=? WHERE id=?", (*values, customer_id))
            else:
                self.db.conn.execute("INSERT INTO customers(name,phone,address,created_at) VALUES(?,?,?,?)", (*values, date.today().isoformat()))
            self.db.conn.commit(); win.destroy()
            if hasattr(self, "customer_tree") and self.customer_tree.winfo_exists(): self.load_customers()
            self.refresh_dashboard_if_needed()
        ttk.Button(win, text="Save Customer", command=save).pack(pady=10)

    def edit_customer(self):
        cid = self.selected_id(self.customer_tree)
        if cid: self.customer_form(cid)

    def delete_customer(self):
        cid = self.selected_id(self.customer_tree)
        if cid and messagebox.askyesno("Confirm delete", "Delete this customer? Customers with existing orders cannot be deleted."):
            try:
                self.db.conn.execute("DELETE FROM customers WHERE id=?", (cid,)); self.db.conn.commit(); self.load_customers()
            except sqlite3.IntegrityError:
                messagebox.showerror("Cannot delete", "This customer has laundry orders. Keep the customer record for order history.")

    def page_laundry_orders(self):
        self.heading("Laundry Orders", "Track garments from intake to customer delivery")
        bar = tk.Frame(self.content, bg="#eef3f8"); bar.pack(fill="x", pady=(0, 12))
        ttk.Button(bar, text="＋ Create Order", command=self.order_form).pack(side="left")
        ttk.Button(bar, text="Update Status", command=self.update_order_status).pack(side="left", padx=8)
        ttk.Button(bar, text="Delete Order", command=self.delete_order).pack(side="left")
        ttk.Button(bar, text="Refresh", command=self.load_orders).pack(side="right")
        panel = tk.Frame(self.content, bg="white", padx=12, pady=12); panel.pack(fill="both", expand=True)
        self.orders_tree = self.tree(panel, ("id","customer","phone","service","clothes","weight","date","due","status","total","paid"), ("Order #","Customer","Phone","Service","Items","Kg","Received","Due","Status","Total","Paid"), 15)
        self.load_orders()

    def load_orders(self):
        if not hasattr(self, "orders_tree") or not self.orders_tree.winfo_exists(): return
        self.orders_tree.delete(*self.orders_tree.get_children())
        rows = self.db.conn.execute("""SELECT o.*,c.name customer,c.phone FROM orders o JOIN customers c ON c.id=o.customer_id ORDER BY o.id DESC""").fetchall()
        for r in rows:
            self.orders_tree.insert("", "end", values=(r["id"],r["customer"],r["phone"],r["service"],r["clothes"],r["weight"],r["order_date"],r["due_date"],r["status"],f'{r["total"]:,.0f}',f'{r["paid"]:,.0f}'))

    def order_form(self):
        customers = self.db.conn.execute("SELECT id,name,phone FROM customers ORDER BY name").fetchall()
        if not customers:
            if messagebox.askyesno("No customers", "Add a customer before creating an order?"): self.customer_form()
            return
        win = tk.Toplevel(self); win.title("Create Laundry Order"); win.geometry("520x690"); win.configure(bg="#eef3f8"); win.transient(self); win.grab_set()
        tk.Label(win, text="New Laundry Order", bg="#eef3f8", fg="#102b4b", font=("Segoe UI", 18, "bold")).pack(anchor="w", padx=22, pady=16)
        form = tk.Frame(win, bg="#eef3f8"); form.pack(fill="both", expand=True, padx=22)
        def field(label, widget):
            tk.Label(form, text=label, bg="#eef3f8", fg="#405a72", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(6,2))
            widget.pack(fill="x", pady=(0,5))
        customer_map = {f'{r["name"]}  |  {r["phone"]}': r["id"] for r in customers}
        cust = ttk.Combobox(form, values=list(customer_map), state="readonly"); cust.current(0); field("Customer *", cust)
        service = ttk.Combobox(form, values=["Washing","Dry Cleaning","Ironing","Washing + Ironing"], state="readonly"); service.current(0); field("Service *", service)
        clothes = ttk.Entry(form); field("Clothes / Items (e.g. shirts, suits, bedsheets)", clothes)
        weight = ttk.Entry(form); weight.insert(0,"0"); field("Weight in KG", weight)
        qty = ttk.Entry(form); qty.insert(0,"1"); field("Number of pieces", qty)
        due = ttk.Entry(form); due.insert(0,(date.today()+timedelta(days=2)).isoformat()); field("Delivery Date (YYYY-MM-DD)", due)
        total = ttk.Entry(form); field("Total Amount (PKR)", total)
        paid = ttk.Entry(form); paid.insert(0,"0"); field("Advance / Paid Amount (PKR)", paid)
        notes = ttk.Entry(form); field("Special Instructions", notes)
        prices = {"Washing":"wash_price","Dry Cleaning":"dry_price","Ironing":"iron_price","Washing + Ironing":"combo_price"}
        def suggest(event=None):
            try: total.delete(0,"end"); total.insert(0,self.db.setting(prices[service.get()],"0"))
            except Exception: pass
        service.bind("<<ComboboxSelected>>", suggest); suggest()
        def save():
            try:
                cid = customer_map[cust.get()]
                kg, pieces = float(weight.get() or 0), int(qty.get() or 1)
                amount, advance = float(total.get()), float(paid.get() or 0)
                datetime.strptime(due.get().strip(), "%Y-%m-%d")
                if amount < 0 or advance < 0 or advance > amount or kg < 0 or pieces < 1: raise ValueError
            except Exception:
                messagebox.showerror("Check order details", "Enter valid weight, quantity, date and amounts. Paid amount cannot exceed total.", parent=win); return
            self.db.conn.execute("""INSERT INTO orders(customer_id,service,clothes,weight,quantity,order_date,due_date,status,total,paid,notes)
                VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                (cid,service.get(),clothes.get().strip(),kg,pieces,date.today().isoformat(),due.get().strip(),"Received",amount,advance,notes.get().strip()))
            self.db.conn.commit(); win.destroy(); self.load_orders_if_visible(); self.refresh_dashboard_if_needed()
            messagebox.showinfo("Order created", "Laundry order has been saved successfully.")
        ttk.Button(win, text="SAVE LAUNDRY ORDER", command=save).pack(fill="x", padx=22, pady=16, ipady=7)

    def update_order_status(self):
        oid = self.selected_id(self.orders_tree)
        if not oid: return
        win = tk.Toplevel(self); win.title("Update Order Status"); win.geometry("340x190"); win.transient(self); win.grab_set()
        tk.Label(win, text=f"Update Order #{oid}", font=("Segoe UI",14,"bold")).pack(pady=18)
        status = ttk.Combobox(win, values=["Received","Washing","Drying","Ironing","Ready for Pickup","Delivered","Cancelled"], state="readonly")
        status.pack(fill="x", padx=25); status.current(0)
        old = self.db.conn.execute("SELECT status FROM orders WHERE id=?", (oid,)).fetchone()
        status.set(old["status"])
        def save():
            self.db.conn.execute("UPDATE orders SET status=? WHERE id=?", (status.get(),oid)); self.db.conn.commit(); win.destroy(); self.load_orders(); self.refresh_dashboard_if_needed()
        ttk.Button(win,text="Save Status",command=save).pack(pady=16)

    def delete_order(self):
        oid = self.selected_id(self.orders_tree)
        if oid and messagebox.askyesno("Delete order", f"Delete order #{oid}? This cannot be undone."):
            self.db.conn.execute("DELETE FROM orders WHERE id=?", (oid,)); self.db.conn.commit(); self.load_orders(); self.refresh_dashboard_if_needed()

    def page_payments(self):
        self.heading("Payments & Balances", "Record customer payments and monitor outstanding amounts")
        bar=tk.Frame(self.content,bg="#eef3f8");bar.pack(fill="x",pady=(0,12))
        ttk.Button(bar,text="＋ Record Payment",command=self.payment_form).pack(side="left")
        ttk.Button(bar,text="Export Payments CSV",command=self.export_payments).pack(side="left",padx=8)
        total=self.db.conn.execute("SELECT COALESCE(SUM(total),0) t,COALESCE(SUM(paid),0) p FROM orders").fetchone()
        outstanding=total["t"]-total["p"]
        summary=tk.Frame(self.content,bg="#eef3f8");summary.pack(fill="x",pady=(0,12))
        self.card(summary,"Total Billed",f'PKR {total["t"]:,.0f}',"All laundry orders").pack(side="left",fill="x",expand=True,padx=(0,10))
        self.card(summary,"Received",f'PKR {total["p"]:,.0f}',"Payments collected","#27866b").pack(side="left",fill="x",expand=True,padx=10)
        self.card(summary,"Outstanding",f"PKR {outstanding:,.0f}","Remaining customer balances","#d18a28").pack(side="left",fill="x",expand=True,padx=(10,0))
        panel=tk.Frame(self.content,bg="white",padx=12,pady=12);panel.pack(fill="both",expand=True)
        self.pay_tree=self.tree(panel,("id","customer","service","total","paid","balance","status"),("Order #","Customer","Service","Total PKR","Paid PKR","Balance PKR","Order Status"),13)
        rows=self.db.conn.execute("SELECT o.*,c.name customer FROM orders o JOIN customers c ON c.id=o.customer_id ORDER BY o.id DESC").fetchall()
        for r in rows:self.pay_tree.insert("","end",values=(r["id"],r["customer"],r["service"],f'{r["total"]:,.0f}',f'{r["paid"]:,.0f}',f'{r["total"]-r["paid"]:,.0f}',r["status"]))

    def payment_form(self):
        rows=self.db.conn.execute("SELECT o.id,c.name,o.total,o.paid FROM orders o JOIN customers c ON c.id=o.customer_id WHERE o.paid<o.total ORDER BY o.id DESC").fetchall()
        if not rows: messagebox.showinfo("No balance due","There are no orders with an outstanding balance.");return
        win=tk.Toplevel(self);win.title("Record Payment");win.geometry("430x300");win.configure(bg="#eef3f8");win.transient(self);win.grab_set()
        tk.Label(win,text="Record Customer Payment",bg="#eef3f8",fg="#102b4b",font=("Segoe UI",16,"bold")).pack(pady=18)
        mapping={f'Order #{r["id"]}  •  {r["name"]}  •  Due PKR {r["total"]-r["paid"]:,.0f}':r for r in rows}
        order=ttk.Combobox(win,values=list(mapping),state="readonly");order.pack(fill="x",padx=25,pady=8);order.current(0)
        tk.Label(win,text="Payment Amount (PKR)",bg="#eef3f8").pack(anchor="w",padx=25)
        amount=ttk.Entry(win);amount.pack(fill="x",padx=25,pady=8)
        def save():
            try:
                r=mapping[order.get()]; val=float(amount.get())
                if val<=0 or val>r["total"]-r["paid"]: raise ValueError
            except Exception: messagebox.showerror("Invalid payment","Enter an amount greater than zero and no more than the outstanding balance.",parent=win);return
            self.db.conn.execute("UPDATE orders SET paid=paid+? WHERE id=?",(val,r["id"]));self.db.conn.commit();win.destroy();self.show_page("Payments")
            messagebox.showinfo("Payment saved",f"Payment of PKR {val:,.2f} recorded.")
        ttk.Button(win,text="SAVE PAYMENT",command=save).pack(fill="x",padx=25,pady=15,ipady=5)

    def export_payments(self):
        path=filedialog.asksaveasfilename(defaultextension=".csv",filetypes=[("CSV files","*.csv")],initialfile="shaheen_payments.csv")
        if not path:return
        rows=self.db.conn.execute("SELECT o.id,c.name,c.phone,o.service,o.total,o.paid,(o.total-o.paid) balance,o.status FROM orders o JOIN customers c ON c.id=o.customer_id").fetchall()
        with open(path,"w",newline="",encoding="utf-8-sig") as f:
            w=csv.writer(f);w.writerow(["Order ID","Customer","Phone","Service","Total PKR","Paid PKR","Balance PKR","Status"])
            for r in rows:w.writerow(list(r))
        messagebox.showinfo("Export complete","Payment report exported.")

    def page_inventory(self):
        self.heading("Inventory Management", "Track detergents, chemicals and other laundry supplies")
        bar=tk.Frame(self.content,bg="#eef3f8");bar.pack(fill="x",pady=(0,12))
        ttk.Button(bar,text="＋ Add Inventory Item",command=self.inventory_form).pack(side="left")
        ttk.Button(bar,text="Edit Selected",command=self.edit_inventory).pack(side="left",padx=8)
        ttk.Button(bar,text="Delete Selected",command=self.delete_inventory).pack(side="left")
        panel=tk.Frame(self.content,bg="white",padx=12,pady=12);panel.pack(fill="both",expand=True)
        self.inventory_tree=self.tree(panel,("id","item","quantity","unit","reorder"),("ID","Item / Supply","Quantity","Unit","Reorder Level"),15)
        self.load_inventory()

    def load_inventory(self):
        if not hasattr(self,"inventory_tree") or not self.inventory_tree.winfo_exists():return
        self.inventory_tree.delete(*self.inventory_tree.get_children())
        for r in self.db.conn.execute("SELECT * FROM inventory ORDER BY item"):
            self.inventory_tree.insert("","end",values=(r["id"],r["item"],r["quantity"],r["unit"],r["reorder_level"]))

    def inventory_form(self,item_id=None):
        old=self.db.conn.execute("SELECT * FROM inventory WHERE id=?",(item_id,)).fetchone() if item_id else None
        win=tk.Toplevel(self);win.title("Inventory Item");win.geometry("390x360");win.configure(bg="#eef3f8");win.transient(self);win.grab_set()
        tk.Label(win,text="Inventory Item",bg="#eef3f8",fg="#102b4b",font=("Segoe UI",16,"bold")).pack(pady=16)
        entries={}
        for key,label,default in [("item","Item Name",""),("quantity","Current Quantity","0"),("unit","Unit (pcs, litre, kg)","pcs"),("reorder_level","Low Stock Alert Level","5")]:
            tk.Label(win,text=label,bg="#eef3f8").pack(anchor="w",padx=24)
            e=ttk.Entry(win);e.pack(fill="x",padx=22,pady=(3,10));e.insert(0,str(old[key] if old else default));entries[key]=e
        def save():
            try:
                name=entries["item"].get().strip();q=float(entries["quantity"].get());level=float(entries["reorder_level"].get());unit=entries["unit"].get().strip()
                if not name or q<0 or level<0 or not unit:raise ValueError
            except Exception:messagebox.showerror("Invalid details","Enter a name, valid quantity, unit and reorder level.",parent=win);return
            vals=(name,q,unit,level)
            if item_id:self.db.conn.execute("UPDATE inventory SET item=?,quantity=?,unit=?,reorder_level=? WHERE id=?",(*vals,item_id))
            else:self.db.conn.execute("INSERT INTO inventory(item,quantity,unit,reorder_level) VALUES(?,?,?,?)",vals)
            self.db.conn.commit();win.destroy();self.load_inventory()
        ttk.Button(win,text="Save Item",command=save).pack(pady=8)

    def edit_inventory(self):
        iid=self.selected_id(self.inventory_tree)
        if iid:self.inventory_form(iid)

    def delete_inventory(self):
        iid=self.selected_id(self.inventory_tree)
        if iid and messagebox.askyesno("Delete item","Delete selected inventory item?"):
            self.db.conn.execute("DELETE FROM inventory WHERE id=?",(iid,));self.db.conn.commit();self.load_inventory()

    def page_machinery(self):
        self.heading("Laundry Machinery Gallery", "Equipment reference for your laundry workspace")
        # Original vector-style illustrations are drawn directly in Tkinter; no external image download is required.
        grid=tk.Frame(self.content,bg="#eef3f8");grid.pack(fill="both",expand=True)
        machines=[
            ("Industrial Washing Machine","WASHING","Wash cycles • Rinse • Spin","#1684b5"),
            ("Commercial Tumble Dryer","DRYING","Heat control • Lint filter","#6d67b5"),
            ("Steam Ironing Station","IRONING","Steam press • Finishing","#20866e"),
            ("Dry Cleaning Machine","DRY CLEAN","Professional garment care","#b27a28"),
            ("Water Softener & Filter","WATER","Water treatment • Protection","#287b9b"),
            ("Laundry Folding Table","FINISHING","Sorting • Folding • Packing","#8b648f")
        ]
        for i,(name,tag,desc,color) in enumerate(machines):
            card=tk.Frame(grid,bg="white",highlightbackground="#dbe5ef",highlightthickness=1,padx=12,pady=12)
            card.grid(row=i//3,column=i%3,sticky="nsew",padx=7,pady=7)
            canvas=tk.Canvas(card,width=220,height=145,bg="#edf4fa",highlightthickness=0)
            canvas.pack(fill="x")
            self.draw_machine(canvas,i,color)
            tk.Label(card,text=name,bg="white",fg="#102b4b",font=("Segoe UI",11,"bold")).pack(anchor="w",pady=(10,2))
            tk.Label(card,text=tag,bg="white",fg=color,font=("Segoe UI",8,"bold")).pack(anchor="w")
            tk.Label(card,text=desc,bg="white",fg="#6b8094",font=("Segoe UI",8)).pack(anchor="w",pady=(5,0))
            tk.Label(card,text="Equipment reference illustration",bg="white",fg="#a0afbd",font=("Segoe UI",7)).pack(anchor="w",pady=(8,0))
        for c in range(3):grid.columnconfigure(c,weight=1)
        for r in range(2):grid.rowconfigure(r,weight=1)

    def draw_machine(self,c,i,color):
        c.create_oval(30,115,190,135,fill="#d5e0e9",outline="")
        if i in (0,1,3):
            c.create_rectangle(63,18,158,119,fill="#cbd7e2",outline="#607b91",width=3)
            c.create_rectangle(72,27,149,43,fill="#eff5f9",outline="#7891a5")
            c.create_oval(82,50,140,108,fill="#59758b",outline="#304c64",width=4)
            c.create_oval(91,59,131,99,fill="#a9d9e8",outline="#e7f4fa",width=3)
            c.create_arc(94,63,129,96,start=25,extent=240,style="arc",outline="white",width=3)
            c.create_oval(137,31,143,37,fill=color,outline="")
        elif i==2:
            c.create_rectangle(35,83,187,111,fill="#758b9e",outline="#415b70",width=2)
            c.create_line(50,111,43,130,fill="#415b70",width=5);c.create_line(170,111,178,130,fill="#415b70",width=5)
            c.create_rectangle(76,25,145,82,fill="#d7e2ea",outline="#607b91",width=3)
            c.create_line(110,25,110,8,fill=color,width=5);c.create_line(110,8,135,8,fill=color,width=5)
            c.create_arc(85,37,137,75,start=0,extent=180,outline=color,width=4)
        elif i==4:
            c.create_rectangle(54,24,166,118,fill="#d6e4ec",outline="#607b91",width=3)
            for x in (77,110,143):
                c.create_rectangle(x-10,38,x+10,103,fill="#8eb6c8",outline="#54788b",width=2)
            c.create_line(45,118,176,118,fill=color,width=4)
        else:
            c.create_rectangle(28,61,192,91,fill="#d1dce5",outline="#607b91",width=3)
            c.create_line(42,91,38,129,fill="#415b70",width=5);c.create_line(178,91,183,129,fill="#415b70",width=5)
            for x in (62,105,148):
                c.create_rectangle(x-13,39,x+13,60,fill="#ffffff",outline=color,width=2)
                c.create_line(x-8,48,x+8,48,fill="#9eb3c4",width=2)
        c.create_text(110,12,text=["WASH","DRY","PRESS","CLEAN","FILTER","FOLD"][i],fill=color,font=("Segoe UI",8,"bold"))

    def page_reports(self):
        self.heading("Business Reports", "Sales performance, order activity and exportable records")
        rows=self.db.conn.execute("SELECT COUNT(*) orders,COALESCE(SUM(total),0) billed,COALESCE(SUM(paid),0) received FROM orders").fetchone()
        today=date.today().isoformat()
        todayrow=self.db.conn.execute("SELECT COUNT(*) n,COALESCE(SUM(paid),0) p FROM orders WHERE order_date=?",(today,)).fetchone()
        row=tk.Frame(self.content,bg="#eef3f8");row.pack(fill="x",pady=(0,16))
        self.card(row,"All Orders",str(rows["orders"]),"Total order records").pack(side="left",fill="x",expand=True,padx=(0,10))
        self.card(row,"Total Sales",f'PKR {rows["billed"]:,.0f}',"Total billed amount","#6356a5").pack(side="left",fill="x",expand=True,padx=10)
        self.card(row,"Collected",f'PKR {rows["received"]:,.0f}',"Total payments received","#27866b").pack(side="left",fill="x",expand=True,padx=10)
        self.card(row,"Today's Orders",str(todayrow["n"]),f'Collected today: PKR {todayrow["p"]:,.0f}',"#d18a28").pack(side="left",fill="x",expand=True,padx=(10,0))
        panel=tk.Frame(self.content,bg="white",padx=18,pady=18);panel.pack(fill="both",expand=True)
        tk.Label(panel,text="REPORT CENTER",bg="white",fg="#102b4b",font=("Segoe UI",12,"bold")).pack(anchor="w")
        tk.Label(panel,text="Export your business data for bookkeeping and record keeping.",bg="white",fg="#6b8094").pack(anchor="w",pady=(4,18))
        ttk.Button(panel,text="Export All Orders (CSV)",command=self.export_orders).pack(anchor="w",pady=5)
        ttk.Button(panel,text="Export Customer List (CSV)",command=self.export_customers).pack(anchor="w",pady=5)
        ttk.Button(panel,text="Export Inventory (CSV)",command=self.export_inventory).pack(anchor="w",pady=5)
        tk.Label(panel,text="Tip: Open CSV files with Microsoft Excel or Google Sheets.",bg="white",fg="#8295a8",font=("Segoe UI",8)).pack(anchor="w",pady=18)

    def export_query(self, filename, headers, query):
        path=filedialog.asksaveasfilename(defaultextension=".csv",initialfile=filename,filetypes=[("CSV files","*.csv")])
        if not path:return
        rows=self.db.conn.execute(query).fetchall()
        with open(path,"w",newline="",encoding="utf-8-sig") as f:
            w=csv.writer(f);w.writerow(headers)
            for r in rows:w.writerow(list(r))
        messagebox.showinfo("Export complete",f"File saved:\n{path}")

    def export_orders(self):
        self.export_query("shaheen_orders.csv",["Order ID","Customer","Phone","Service","Items","Weight KG","Pieces","Order Date","Due Date","Status","Total PKR","Paid PKR","Notes"],
            "SELECT o.id,c.name,c.phone,o.service,o.clothes,o.weight,o.quantity,o.order_date,o.due_date,o.status,o.total,o.paid,o.notes FROM orders o JOIN customers c ON c.id=o.customer_id ORDER BY o.id")
    def export_customers(self):
        self.export_query("shaheen_customers.csv",["ID","Name","Phone","Address","Created"],"SELECT id,name,phone,address,created_at FROM customers ORDER BY id")
    def export_inventory(self):
        self.export_query("shaheen_inventory.csv",["ID","Item","Quantity","Unit","Reorder Level"],"SELECT id,item,quantity,unit,reorder_level FROM inventory ORDER BY id")

   

def page_settings(self):
    self.heading(
        "Business Settings",
        "Update business details, service prices and admin security"
    )

    panel = ScrollableFrame(self.content, bg="#eef3f8")
    panel.pack(fill="both", expand=True, padx=5, pady=5)

    frame = panel.inner
    frame.pack(fill="both", expand=True, padx=15, pady=15)

    # BUSINESS PROFILE
    tk.Label(
        frame,
        text="BUSINESS PROFILE",
        bg="white",
        fg="#102b4b",
        font=("Segoe UI", 11, "bold")
    ).pack(anchor="w", pady=(0, 12))

    entries = {}

    for key, label in [
        ("business_name", "Business Name"),
        ("tagline", "Tagline"),
        ("phone", "Contact Number"),
        ("address", "Business / Project Description")
    ]:
        tk.Label(
            frame,
            text=label,
            bg="white",
            fg="#526b82"
        ).pack(anchor="w")

        e = ttk.Entry(frame)
        e.pack(fill="x", pady=(3, 10))
        e.insert(0, self.db.setting(key))
        entries[key] = e

    # SERVICE PRICES
    tk.Label(
        frame,
        text="SERVICE PRICES (PKR)",
        bg="white",
        fg="#102b4b",
        font=("Segoe UI", 11, "bold")
    ).pack(anchor="w", pady=(10, 8))

    prices = {}

    for key, label in [
        ("wash_price", "Washing"),
        ("dry_price", "Dry Cleaning"),
        ("iron_price", "Ironing"),
        ("combo_price", "Washing + Ironing")
    ]:
        line = tk.Frame(frame, bg="white")
        line.pack(fill="x", pady=3)

        tk.Label(
            line,
            text=label,
            bg="white",
            width=24,
            anchor="w"
        ).pack(side="left")

        e = ttk.Entry(line, width=18)
        e.pack(side="left")
        e.insert(0, self.db.setting(key))
        prices[key] = e

    # SAVE FUNCTION
    def save_profile():
        try:
            for k, e in prices.items():
                if float(e.get()) < 0:
                    raise ValueError
        except Exception:
            messagebox.showerror(
                "Invalid price",
                "Please enter valid non-negative service prices."
            )
            return

        for k, e in entries.items():
            self.db.set_setting(k, e.get().strip())

        for k, e in prices.items():
            self.db.set_setting(k, e.get().strip())

        messagebox.showinfo(
            "Saved",
            "Business profile and service prices updated."
        )

    # SAVE BUTTON
    ttk.Button(
        frame,
        text="Save Business Settings",
        command=save_profile
    ).pack(anchor="w", pady=14)

    ttk.Separator(frame).pack(fill="x", pady=8)

    # ADMIN SECURITY
    tk.Label(
        frame,
        text="ADMIN SECURITY",
        bg="white",
        fg="#102b4b",
        font=("Segoe UI", 11, "bold")
    ).pack(anchor="w", pady=(6, 8))

    ttk.Button(
        frame,
        text="Change Admin Password",
        command=self.change_password
    ).pack(anchor="w", pady=8)


    def change_password(self):
        win=tk.Toplevel(self);win.title("Change Admin Password");win.geometry("390x300");win.configure(bg="#eef3f8");win.transient(self);win.grab_set()
        tk.Label(win,text="Update Admin Password",bg="#eef3f8",fg="#102b4b",font=("Segoe UI",15,"bold")).pack(pady=18)
        fields=[]
        for label in ("Current Password","New Password","Confirm New Password"):
            tk.Label(win,text=label,bg="#eef3f8").pack(anchor="w",padx=25)
            e=ttk.Entry(win,show="●");e.pack(fill="x",padx=22,pady=(3,9));fields.append(e)
        def save():
            row=self.db.conn.execute("SELECT * FROM admin WHERE id=1").fetchone()
            if not verify_password(fields[0].get(),row["salt"],row["password_hash"]):
                messagebox.showerror("Incorrect password","Current password is incorrect.",parent=win);return
            if len(fields[1].get())<8 or fields[1].get()!=fields[2].get():
                messagebox.showerror("Password requirements","New password must be at least 8 characters and both entries must match.",parent=win);return
            salt,digest=password_hash(fields[1].get())
            self.db.conn.execute("UPDATE admin SET salt=?,password_hash=? WHERE id=1",(salt,digest));self.db.conn.commit()
            win.destroy();messagebox.showinfo("Password updated","Admin password changed successfully.")
        ttk.Button(win,text="UPDATE PASSWORD",command=save).pack(pady=10)

    def load_orders_if_visible(self):
        if hasattr(self,"orders_tree") and self.orders_tree.winfo_exists():self.load_orders()
    def refresh_dashboard_if_needed(self):
        # Refresh dashboard counters when currently visible.
        if self.content.winfo_children():
            title_widgets=[w for w in self.content.winfo_children() if isinstance(w,tk.Frame)]
            if self.status.cget("text").startswith("Dashboard"):self.show_page("Dashboard")
    def on_close(self):
        self.db.close()
        self.destroy()


if __name__ == "__main__":
    try:
        app = App()
        if app.winfo_exists():
            app.mainloop()
    except Exception as exc:
        try:
            messagebox.showerror("SHAHEEN LAUNDRY SERVICES", f"An unexpected error occurred:\n{exc}")
        except Exception:
            print("Application error:", exc)
