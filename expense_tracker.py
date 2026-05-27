# -*- coding: utf-8 -*-
import sqlite3
from tkinter import *
from tkinter import ttk, messagebox
from datetime import datetime
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

class ExpenseTracker:
    def __init__(self, root):
        self.root = root
        self.root.title("Трекер расходов")
        self.root.geometry("900x600")
        self.root.resizable(True, True)

        self.conn = sqlite3.connect('expenses.db')
        self.c = self.conn.cursor()
        self.create_tables()

        self.create_widgets()
        self.refresh_tree()

    def create_tables(self):
        self.c.execute('''CREATE TABLE IF NOT EXISTS categories
                          (id INTEGER PRIMARY KEY, name TEXT UNIQUE)''')
        self.c.execute('''CREATE TABLE IF NOT EXISTS expenses
                          (id INTEGER PRIMARY KEY,
                           amount REAL,
                           category_id INTEGER,
                           date TEXT,
                           description TEXT,
                           FOREIGN KEY(category_id) REFERENCES categories(id))''')
        default_cats = ['Еда', 'Транспорт', 'Развлечения', 'Здоровье', 'Квартплата', 'Другое', 'Кофе']
        for cat in default_cats:
            self.c.execute('INSERT OR IGNORE INTO categories (name) VALUES (?)', (cat,))
        self.conn.commit()

    def create_widgets(self):
        # Левая панель
        left_frame = LabelFrame(self.root, text="Добавить расход", padx=10, pady=10)
        left_frame.pack(side=LEFT, fill=Y, padx=10, pady=10)

        Label(left_frame, text="Сумма:").grid(row=0, column=0, sticky=W)
        self.amount_entry = Entry(left_frame)
        self.amount_entry.grid(row=0, column=1)

        Label(left_frame, text="Категория:").grid(row=1, column=0, sticky=W)
        self.category_combo = ttk.Combobox(left_frame, state="readonly")
        self.category_combo.grid(row=1, column=1)
        self.update_category_list()

        Label(left_frame, text="Дата (ГГГГ-ММ-ДД):").grid(row=2, column=0, sticky=W)
        self.date_entry = Entry(left_frame)
        self.date_entry.grid(row=2, column=1)
        self.date_entry.insert(0, datetime.today().strftime('%Y-%m-%d'))

        Label(left_frame, text="Описание:").grid(row=3, column=0, sticky=W)
        self.desc_entry = Entry(left_frame, width=20)
        self.desc_entry.grid(row=3, column=1)

        btn_add = self._styled_button(left_frame, text="Добавить", command=self.add_expense, bg="green")
        btn_add.grid(row=4, column=0, columnspan=2, pady=10)

        # Правая панель
        right_frame = Frame(self.root)
        right_frame.pack(side=RIGHT, fill=BOTH, expand=True, padx=10, pady=10)

        self.tree = ttk.Treeview(right_frame, columns=("ID", "Сумма", "Категория", "Дата", "Описание"), show="headings")
        self.tree.heading("ID", text="ID")
        self.tree.heading("Сумма", text="Сумма")
        self.tree.heading("Категория", text="Категория")
        self.tree.heading("Дата", text="Дата")
        self.tree.heading("Описание", text="Описание")
        self.tree.column("ID", width=40)
        self.tree.column("Сумма", width=80)
        self.tree.column("Категория", width=100)
        self.tree.column("Дата", width=100)
        self.tree.column("Описание", width=150)
        self.tree.pack(fill=BOTH, expand=True)

        scrollbar = ttk.Scrollbar(right_frame, orient=VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=RIGHT, fill=Y)

        btn_frame = Frame(right_frame)
        btn_frame.pack(fill=X, pady=5)

        # Список кнопок с текстом, командами и цветами
        buttons = [
            ("Общая сумма", self.total_sum, "lightblue"),
            ("Сумма по категориям", self.sum_by_category, "lightblue"),
            ("Расходы за месяц", self.expenses_by_month, "lightblue"),
            ("Диаграмма", self.show_pie_chart, "lightgreen"),
            ("Удалить выбранный", self.delete_expense, "salmon"),
            ("Анализ трат", self.smart_warning, "orange")
        ]
        for text, cmd, bg in buttons:
            btn = self._styled_button(btn_frame, text=text, command=cmd, bg=bg)
            btn.pack(side=LEFT, padx=5)

    def _styled_button(self, parent, text, command, bg):
        """Создаёт кнопку с настройками, чтобы текст не исчезал на macOS"""
        btn = Button(parent, text=text, command=command, bg=bg, fg="black",
                     activebackground=bg, activeforeground="black",
                     highlightthickness=0, bd=1, relief="raised")
        return btn

    def update_category_list(self):
        self.c.execute('SELECT name FROM categories')
        cats = [row[0] for row in self.c.fetchall()]
        self.category_combo['values'] = cats
        if cats:
            self.category_combo.current(0)

    def refresh_tree(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        self.c.execute('''SELECT e.id, e.amount, c.name, e.date, e.description
                          FROM expenses e
                          JOIN categories c ON e.category_id = c.id
                          ORDER BY e.date DESC''')
        for row in self.c.fetchall():
            self.tree.insert("", END, values=row)

    def add_expense(self):
        try:
            amount = float(self.amount_entry.get())
        except:
            messagebox.showerror("Ошибка", "Сумма должна быть числом")
            return
        category_name = self.category_combo.get()
        if not category_name:
            messagebox.showerror("Ошибка", "Выберите категорию")
            return
        date = self.date_entry.get().strip()
        desc = self.desc_entry.get().strip()

        self.c.execute('SELECT id FROM categories WHERE name = ?', (category_name,))
        cat_id = self.c.fetchone()[0]

        self.c.execute('INSERT INTO expenses (amount, category_id, date, description) VALUES (?, ?, ?, ?)',
                       (amount, cat_id, date, desc))
        self.conn.commit()
        self.refresh_tree()
        self.amount_entry.delete(0, END)
        self.desc_entry.delete(0, END)
        messagebox.showinfo("Успех", "Расход добавлен")

    def delete_expense(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Выберите запись для удаления")
            return
        exp_id = self.tree.item(selected[0])['values'][0]
        if messagebox.askyesno("Удаление", "Удалить выбранный расход?"):
            self.c.execute('DELETE FROM expenses WHERE id = ?', (exp_id,))
            self.conn.commit()
            self.refresh_tree()

    def total_sum(self):
        self.c.execute('SELECT SUM(amount) FROM expenses')
        total = self.c.fetchone()[0] or 0
        messagebox.showinfo("Общая сумма расходов", f"Всего потрачено: {total:.2f} руб.")

    def sum_by_category(self):
        self.c.execute('''SELECT c.name, SUM(e.amount) 
                          FROM expenses e JOIN categories c ON e.category_id = c.id
                          GROUP BY c.name ORDER BY SUM(e.amount) DESC''')
        rows = self.c.fetchall()
        if not rows:
            messagebox.showinfo("Нет данных", "Нет расходов")
            return
        msg = "Сумма по категориям:\n\n"
        for cat, s in rows:
            msg += f"{cat}: {s:.2f} руб.\n"
        messagebox.showinfo("Отчёт по категориям", msg)

    def expenses_by_month(self):
        self.c.execute('''SELECT strftime('%Y-%m', date) as month, SUM(amount) 
                          FROM expenses GROUP BY month ORDER BY month DESC''')
        rows = self.c.fetchall()
        if not rows:
            messagebox.showinfo("Нет данных", "Нет расходов")
            return
        msg = "Расходы по месяцам:\n\n"
        for month, s in rows:
            msg += f"{month}: {s:.2f} руб.\n"
        messagebox.showinfo("Отчёт по месяцам", msg)

    def show_pie_chart(self):
        self.c.execute('''SELECT c.name, SUM(e.amount) 
                          FROM expenses e JOIN categories c ON e.category_id = c.id
                          GROUP BY c.name''')
        data = self.c.fetchall()
        if not data:
            messagebox.showinfo("Нет данных", "Нет расходов для диаграммы")
            return
        labels = [row[0] for row in data]
        sizes = [row[1] for row in data]
        fig, ax = plt.subplots()
        ax.pie(sizes, labels=labels, autopct='%1.1f%%')
        ax.set_title('Структура расходов')
        win = Toplevel(self.root)
        canvas = FigureCanvasTkAgg(fig, master=win)
        canvas.draw()
        canvas.get_tk_widget().pack()

    def smart_warning(self):
        """Проверяет превышение лимитов по категориям за текущий месяц и выдаёт персонализированные сообщения"""
        current_month = datetime.today().strftime('%Y-%m')
        # Лимиты и персонализированные сообщения для каждой категории
        limits = {
            'Еда': (5000, '🍔 Ты слишком много ешь, пора на диету! Сократи расходы на еду.'),
            'Развлечения': (3000, '🎮 Хватит гулять, пора работать! Умерь развлекательные траты.'),
            'Транспорт': (2000, '🚗 Транспорт съедает бюджет. Может, пересесть на велосипед?'),
            'Кофе': (1000, '☕ Тратишь слишком много на кофе… как всегда! Может, купить термокружку?'),
            'Здоровье': (3000, '💊 Здоровье дорого, но может, стоит меньше болеть?'),
            'Квартплата': (7000, '🏠 Квартплата неизбежна, но ты переплачиваешь.'),
        }
        warnings = []
        for cat_name, (limit, message) in limits.items():
            self.c.execute('''SELECT SUM(e.amount)
                              FROM expenses e
                              JOIN categories c ON e.category_id = c.id
                              WHERE c.name = ? AND strftime('%Y-%m', e.date) = ?''', (cat_name, current_month))
            total = self.c.fetchone()[0] or 0
            if total > limit:
                warnings.append(f"Категория «{cat_name}»: потрачено {total:.2f} руб. (лимит {limit} руб.)\n{message}")
        if warnings:
            messagebox.showwarning("Внимание! Превышение лимитов", "\n\n".join(warnings))
        else:
            messagebox.showinfo("Анализ трат", "Все категории в пределах нормы. Отличная экономия!")

    def __del__(self):
        self.conn.close()

if __name__ == "__main__":
    root = Tk()
    app = ExpenseTracker(root)
    root.mainloop()