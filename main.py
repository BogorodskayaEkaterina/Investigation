import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from database import Database
from auth import AuthWindow
from interactive_board import InteractiveBoard
from ai_assistant import AIAssistant
from datetime import datetime
import os
from tkinter import filedialog


OPENAI_API_KEY = 'OPENROUTER_API_KEY'

class MainApp:
    def __init__(self, root, db, user_id, username, role):
        self.root = root
        self.db = db
        self.user_id = user_id
        self.username = username
        self.role = role
        self.is_admin = (role == 'admin')
        self.current_case_id = None

        self.ai_assistant = None

        if OPENAI_API_KEY:
            try:
                self.ai_assistant = AIAssistant(
                    OPENAI_API_KEY, base_url='https://openrouter.ai/api/v1'
                )
                print('AI подключен')
                print(f'Используется модель {self.ai_assistant.model}')

            except Exception as e:
                print(f'Ошибка подключения: {e}')
                messagebox.showwarning('AI', f'Не удалось подключить AI: \n{str(e)}')

        else:
            print('AI-ключ не указан. Работа без AI')
            messagebox.showwarning('AI', 'AI-ключ не настроен. Приложение будет работать без AI-функции')

        admin_text = ' (Администратор)' if self.is_admin else ''
        self.root.title(f'Система расследований - {username}{admin_text}')
        self.root.geometry('1100x600')

        self.setup_menu()
        self.setup_ui()
        self.load_cases()

    def setup_menu(self):
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label='Файл', menu=file_menu)
        file_menu.add_command(label='О разработчике', command=self.show_about)
        file_menu.add_separator()
        file_menu.add_command(label='Выход', command=self.root.quit)

    def setup_ui(self):
        top_frame = ttk.Frame(self.root)
        top_frame.pack(fill='x', padx=10, pady=10)

        ttk.Label(top_frame, text='Выберите дело: ', font=('Arial', 11)).pack(side='left', padx=10)
        self.case_var = tk.StringVar()
        self.case_cb = ttk.Combobox(top_frame, textvariable=self.case_var, width=40, state='readonly')
        self.case_cb.pack(side='left', padx=5)
        self.case_cb.bind('<<ComboboxSelected>>', self.on_case_selected)

        ttk.Button(top_frame, text='Новое дело', command=self.add_case).pack(side='left', padx=10)
        ttk.Button(top_frame, text='Обновить дело', command=self.load_cases).pack(side='left', padx=10)

        if self.ai_assistant:
            ttk.Button(top_frame, text='Получить подсказки', command=self.get_ai_hints).pack(side='left', padx=10)

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.tab_board = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_board, text='Интерактивная доска')
        self.board = InteractiveBoard(self.tab_board, self.db, self.ai_assistant, user_id=self.user_id, is_admin=self.is_admin)

        self.tab_objects = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_objects, text='Все объекты')
        self.setup_objects_tab()

        if self.ai_assistant:
            self.tab_ai = ttk.Frame(self.notebook)
            self.notebook.add(self.tab_ai, text='AI-помощник')
            self.setup_ai_tab()

    def ask_ai(self):
        if not self.ai_assistant:
            messagebox.showwarning('AI', 'AI-ассистент не подключен:(')
            return

        if not self.current_case_id:
            messagebox.showwarning('Внимание', 'Выберите дело для контекста')
            return

        question = None
        if hasattr(self, 'ai_question_ent'):
            question = self.ai_question_ent.get().strip()

        if not question:
            question = simpledialog.askstring(
                'Вопрос к AI',
                'Введите ваш вопрос:',
                initialvalue=''
            )

        if not question:
            return

        context = self.db.get_investigation_context(self.current_case_id, self.user_id, self.is_admin)
        response = self.ai_assistant.ask_question(question, context)

        if hasattr(self, 'ai_response_text'):
            self.ai_response_text.config(state='normal')
            self.ai_response_text.delete('1.0', tk.END)
            self.ai_response_text.insert('1.0', response)
            self.ai_response_text.config(state='disabled')
        else:
            result_window = tk.Toplevel(self.root)
            result_window.title('Ответ AI')
            result_window.geometry('700x600')
            text = tk.Text(result_window, font=('Arial', 11), wrap='word')
            text.pack(fill='both', expand=True, padx=10, pady=10)
            text.insert('1.0', response)
            text.config(state='disabled')

    def get_ai_hints(self):
        if not self.ai_assistant:
            messagebox.showwarning('AI', 'AI-помощник не подключен')
            return

        if not self.current_case_id:
            messagebox.showwarning('Внимание', 'Выберите дело')
            return

        context = self.db.get_investigation_context(self.current_case_id, self.user_id, self.is_admin)
        hints = self.ai_assistant.get_hints(context)

        hint_window = tk.Toplevel(self.root)
        hint_window.title('Подсказки от AI')
        hint_window.geometry('600x500')

        text = tk.Text(hint_window, font=('Arial', 11), wrap='word')
        text.pack(fill='both', expand=True, padx=10, pady=10)

        if isinstance(hints, list):
            for i, h in enumerate(hints, 1):
                clean_hint = h.replace('**', '').replace('###', '').strip()
                text.insert('end', f'{i}. {clean_hint}\n\n')
        else:
            clean_hints = str(hints).replace('**', '').replace('###', '')
            text.insert('end', clean_hints)

        text.config(state='disabled')

    def add_case(self):
        dialog = tk.Toplevel(self.root)
        dialog.title('Новое дело')
        dialog.geometry('450x350')
        dialog.transient(self.root)

        ttk.Label(dialog, text='Название дела: ').pack(pady=10)
        title_ent = ttk.Entry(dialog, width=40)
        title_ent.pack(pady=10)

        ttk.Label(dialog, text='Описание: ').pack(padx=10)
        descript_ent = tk.Text(dialog, width=40, height=10)
        descript_ent.pack(pady=10)

        def save():
            title = title_ent.get()
            desc = descript_ent.get('1.0', tk.END).strip()
            if not title:
                messagebox.showerror('Ошибка', 'Введите название дела')
                return

            try:
                case_id = self.db.add_case(title, desc, self.user_id)
                self.load_cases()
                self.case_cb.set(f'{case_id} - {title}')
                self.on_case_selected(None)
                dialog.destroy()

            except Exception as e:
                messagebox.showerror('Ошибка БД', f'Не удалось создать дело:\n{str(e)}')

        ttk.Button(dialog, text='Создать', command=save).pack(pady=20)

    def load_cases(self):
        cases = self.db.get_all_cases(self.user_id, self.is_admin)
        self.case_cb['values'] = [f'{c[0]} - {c[1]}' for c in cases]
        if cases:
            self.case_cb.current(0)
            self.on_case_selected(None)

    def show_about(self):
        about_win = tk.Toplevel(self.root)
        about_win.title('О разработчике')
        about_win.geometry('400x350')
        about_win.resizable(False, False)

        text = '''
            DETECTIVE SYSTEM

            Система управления расследованиями

            Разработала студентка группы 184417
            Богородская Екатерина Александровна

            Год: 2026
            Функции:
            - Интерактивная доска
            - Создание связей между объектами
            - AI-анализ данных
            - Экспорт схем в изображения
            - Разграничение прав доступа
        '''

        ttk.Label(about_win, text=text, justify='left').pack(pady=20, padx=20)

    def on_case_selected(self, event=None):
        selected = self.case_cb.get()

        if selected:
            self.current_case_id = int(selected.split(' - ')[0])
            if hasattr(self, 'board'):
                self.board.case_id = self.current_case_id
                self.board.user_id = self.user_id
                self.board.is_admin = self.is_admin
                self.board.reload_board()
            self.load_object()

    def setup_objects_tab(self):
        columns = ('ID', 'Тип', 'Название', 'Описание', 'Детали')
        self.objects_tree = ttk.Treeview(self.tab_objects, columns=columns, show='headings')

        for col in columns:
            self.objects_tree.heading(col, text=col)
            self.objects_tree.column(col, width=150)

        self.objects_tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        btn_frame = ttk.Frame(self.tab_objects)
        btn_frame.pack(fill=tk.X, padx=10, pady=10)
        ttk.Button(btn_frame, text='Редактировать', command=self.edit_object).pack(side=tk.LEFT, padx=10)
        ttk.Button(btn_frame, text='Обновить', command=self.load_object).pack(side=tk.LEFT, padx=10)
        ttk.Button(btn_frame, text='Удалить', command=self.delete_object).pack(side=tk.LEFT, padx=10)

    def load_object(self):
        for item in self.objects_tree.get_children():
            self.objects_tree.delete(item)

        if self.current_case_id:
            objects = self.db.get_all_objects(self.current_case_id, self.user_id, self.is_admin)
            for obj in objects:
                self.objects_tree.insert('', 'end', values=obj)

    def edit_object(self):
        selected = self.objects_tree.selection()
        if not selected:
            messagebox.showwarning('Внимание', 'Выберите объект для редактирования')
            return

        item = self.objects_tree.item(selected[0])
        obj_id = item['values'][0]

        dialog = tk.Toplevel(self.root)
        dialog.title('Редактировать объект')
        dialog.geometry('400x300')

        ttk.Label(dialog, text='Название: ').pack(pady=10)
        name_ent = ttk.Entry(dialog, width=40)
        name_ent.pack(pady=10, padx=10)
        name_ent.insert(0, item['values'][2])

        ttk.Label(dialog, text='Описание: ').pack(pady=10)
        desc_ent = ttk.Entry(dialog, width=40)
        desc_ent.pack(pady=10, padx=10)
        desc_ent.insert(0, item['values'][3])

        ttk.Label(dialog, text='Детали').pack(pady=10)
        details_ent = tk.Text(dialog, width=40, height=5)
        details_ent.pack(pady=10, padx=10)
        details_ent.insert('1.0', item['values'][4])

        def save():
            self.db.update_object(
                obj_id,
                name=name_ent.get(),
                description=desc_ent.get(),
                details=details_ent.get('1.0', tk.END).strip()
            )
            self.load_object()
            if hasattr(self, 'board'):
                self.board.reload_board()

            dialog.destroy()

        ttk.Button(dialog, text='Сохранить', command=save).pack(pady=15, padx=10)

    def delete_object(self):
        selected = self.objects_tree.selection()
        if not selected:
            messagebox.showwarning('Внимание', 'Вы не выбрали объект для удаления')
            return

        if messagebox.askyesno('Подтверждение', 'Удалить объект?'):
            item = self.objects_tree.item(selected[0])['values'][0]
            self.db.delete_object(item)
            self.load_object()
            if hasattr(self, 'board'):
                self.board.reload_board()

    def setup_ai_tab(self):
        q_frame = ttk.Frame(self.tab_ai)
        q_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Label(q_frame, text='Ваш вопрос: ').pack(side=tk.LEFT, padx=5)
        self.ai_question_ent = ttk.Entry(q_frame, width=60)
        self.ai_question_ent.pack(side=tk.LEFT, padx=5)
        self.ai_question_ent.bind('<Return>', lambda e: self.ask_ai())

        ttk.Button(q_frame, text='Задать вопрос', command=self.ask_ai).pack(side=tk.LEFT, padx=10)

        ttk.Label(self.tab_ai, text='Ответ AI: ').pack(anchor='w', padx=10, pady=(20, 5))
        self.ai_response_text = tk.Text(self.tab_ai, height=20, font=('Consolas', 10), bg='white', wrap='word')
        self.ai_response_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)


def start_main_app(user_id, username, role):
    root = tk.Tk()
    db = Database()
    app = MainApp(root, db, user_id, username, role)
    root.mainloop()


if __name__ == '__main__':
    root = tk.Tk()
    db = Database()

    def launch_main_app(user_id, username, role):
        start_main_app(user_id, username, role)

    auth = AuthWindow(root, db, on_login_success=launch_main_app)
    root.mainloop()