import tkinter as tk
from tkinter import ttk, messagebox


class AuthWindow:
    def __init__(self, root, db, on_login_success):
        self.root = root
        self.db = db
        self.on_login_success = on_login_success

        self.root.title('Авторизация в Системе Расследований')
        self.root.geometry('450x500')
        self.root.resizable(False, False)

        self.setup_ui()

    def setup_ui(self):
        header = ttk.Label(self.root, text='СИСТЕМА РАССЛЕДОВАНИЙ', font=('Arial', 20, 'bold'))
        header.pack(pady=30)

        form_frame = ttk.Frame(self.root)
        form_frame.pack(pady=10)

        ttk.Label(form_frame, text='Логин: ').grid(row=0, column=0, sticky='e', pady=10, padx=10)
        self.username_ent = ttk.Entry(form_frame, width=30)
        self.username_ent.grid(row=0, column=1, pady=10)

        ttk.Label(form_frame, text='Пароль: ').grid(row=1, column=0, sticky='e', pady=10, padx=10)
        self.password_ent = ttk.Entry(form_frame, width=30, show='*')
        self.password_ent.grid(row=1, column=1, pady=10)

        btn_frame = ttk.Frame(self.root)
        btn_frame.pack(pady=20)

        ttk.Button(btn_frame, text='Войти', command=self.login, width=30).pack(pady=10)
        ttk.Button(btn_frame, text='Регистрация', command=self.register, width=30).pack(pady=10)

        self.status_label = ttk.Label(self.root, text='', foreground='red')
        self.status_label.pack(padx=5, pady=5)

    def login(self):
        username = self.username_ent.get().strip()
        password = self.password_ent.get().strip()

        if not username or not password:
            self.status_label.config(text='Заполните все поля!')
            return 
        
        user = self.db.login_user(username, password)
        if user:
            self.root.destroy()
            # user: (id, username, password_hash, role, created_at)
            self.on_login_success(user[0], user[1], user[3])  # user_id, username, role
        else:
            self.status_label.config(text='Неверный логин или пароль')

    def register(self):
        username = self.username_ent.get().strip()
        password = self.password_ent.get().strip()

        if not username or not password:
            self.status_label.config(text='Заполните все поля!')
            return
        
        if len(password) < 4:
            self.status_label.config(text='Пароль должен быть не менее 4 символов')
            return
        
        if self.db.register_user(username, password, role='user'):
            messagebox.showinfo('Успех!', 'Пользователь зарегистрирован!\nТеперь вы можете войти.')
            self.status_label.config(text='')
        else:
            self.status_label.config(text='Такой пользователь уже существует')