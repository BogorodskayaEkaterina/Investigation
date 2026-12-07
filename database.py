import sqlite3
import hashlib
from datetime import datetime


class Database:
    def __init__(self, db_name='investigation.db'):
        self.conn = sqlite3.connect(db_name)
        self.cursor = self.conn.cursor()
        self.create_tables()

    def create_tables(self):
        # 1. Пользователи
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT DEFAULT 'user',
                created_at TEXT
            )
        ''')
        
        # 2. Дела
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS cases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                status TEXT DEFAULT 'Open',
                description TEXT,
                user_id INTEGER,
                created_at TEXT,
                updated_at TEXT,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        ''')
        
        # 3. Объекты
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS investigation_objects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                obj_type TEXT NOT NULL,
                name TEXT NOT NULL,
                description TEXT,
                details TEXT,
                case_id INTEGER,
                user_id INTEGER,
                created_at TEXT,
                FOREIGN KEY(case_id) REFERENCES cases(id),
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        ''')
        
        # 4. Связи
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS connections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                object_id_1 INTEGER,
                object_id_2 INTEGER,
                connection_type TEXT,
                description TEXT,
                case_id INTEGER,
                user_id INTEGER,
                created_at TEXT,
                FOREIGN KEY(object_id_1) REFERENCES investigation_objects(id),
                FOREIGN KEY(object_id_2) REFERENCES investigation_objects(id),
                FOREIGN KEY(case_id) REFERENCES cases(id),
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        ''')
        
        # 5. События
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_date TEXT NOT NULL,
                description TEXT,
                location TEXT,
                case_id INTEGER,
                user_id INTEGER,
                created_at TEXT,
                FOREIGN KEY(case_id) REFERENCES cases(id),
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        ''')
        
        # 6. Схемы
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS board_schemes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                case_id INTEGER,
                scheme_name TEXT,
                image_path TEXT,
                user_id INTEGER,
                created_at TEXT,
                FOREIGN KEY(case_id) REFERENCES cases(id),
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        ''')
        
        # Проверяем и добавляем user_id если нет
        self._add_column_if_not_exists('cases', 'user_id', 'INTEGER')
        self._add_column_if_not_exists('investigation_objects', 'user_id', 'INTEGER')
        self._add_column_if_not_exists('connections', 'user_id', 'INTEGER')
        self._add_column_if_not_exists('events', 'user_id', 'INTEGER')
        self._add_column_if_not_exists('board_schemes', 'user_id', 'INTEGER')
        
        self.conn.commit()
    
    def _add_column_if_not_exists(self, table_name, column_name, column_type):
        """Добавляет колонку если её нет"""
        self.cursor.execute(f"PRAGMA table_info({table_name})")
        columns = [col[1] for col in self.cursor.fetchall()]
        if column_name not in columns:
            try:
                self.cursor.execute(f'ALTER TABLE {table_name} ADD COLUMN {column_name} {column_type}')
            except sqlite3.OperationalError:
                pass

    # Авторизация
    def register_user(self, username, password, role='user'):
        try:
            hashed_pw = hashlib.sha256(password.encode()).hexdigest()
            self.cursor.execute(
                'INSERT INTO users (username, password_hash, role, created_at) VALUES (?, ?, ?, ?)',
                (username, hashed_pw, role, datetime.now().isoformat())
            )
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def login_user(self, username, password):
        hashed_pw = hashlib.sha256(password.encode()).hexdigest()
        self.cursor.execute(
            'SELECT * FROM users WHERE username=? AND password_hash=?',
            (username, hashed_pw)
        )
        return self.cursor.fetchone()

    def get_user_by_id(self, user_id):
        self.cursor.execute('SELECT * FROM users WHERE id=?', (user_id,))
        return self.cursor.fetchone()

    # CRUD (с учетом user_id)
    def add_object(self, obj_type, name, description, details, case_id, user_id):
        self.cursor.execute(
            'INSERT INTO investigation_objects (obj_type, name, description, details, case_id, user_id, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)',
            (obj_type, name, description, details, case_id, user_id, datetime.now().isoformat())
        )
        self.conn.commit()
        return self.cursor.lastrowid

    def get_all_objects(self, case_id=None, user_id=None, is_admin=False):
        if case_id:
            if is_admin:
                self.cursor.execute('SELECT * FROM investigation_objects WHERE case_id=?', (case_id,))
            else:
                self.cursor.execute('SELECT * FROM investigation_objects WHERE case_id=? AND user_id=?', (case_id, user_id))
        else:
            if is_admin:
                self.cursor.execute('SELECT * FROM investigation_objects')
            else:
                self.cursor.execute('SELECT * FROM investigation_objects WHERE user_id=?', (user_id,))
        return self.cursor.fetchall()

    def update_object(self, obj_id, **kwargs):
        set_clause = ', '.join([f'{k} = ?' for k in kwargs.keys()])
        values = list(kwargs.values()) + [obj_id]
        self.cursor.execute(f'UPDATE investigation_objects SET {set_clause} WHERE id=?', values)
        self.conn.commit()

    def delete_object(self, obj_id):
        self.cursor.execute('DELETE FROM investigation_objects WHERE id=?', (obj_id,))
        self.conn.commit()

    # Связи (с учетом user_id)
    def add_connection(self, obj_id_1, obj_id_2, conn_type, description, case_id, user_id):
        self.cursor.execute(
            'INSERT INTO connections (object_id_1, object_id_2, connection_type, description, case_id, user_id, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)',
            (obj_id_1, obj_id_2, conn_type, description, case_id, user_id, datetime.now().isoformat())
        )
        self.conn.commit()
        return self.cursor.lastrowid

    def get_all_connections(self, case_id=None, user_id=None, is_admin=False):
        if case_id:
            if is_admin:
                self.cursor.execute('SELECT * FROM connections WHERE case_id=?', (case_id,))
            else:
                self.cursor.execute('SELECT * FROM connections WHERE case_id=? AND user_id=?', (case_id, user_id))
        else:
            if is_admin:
                self.cursor.execute('SELECT * FROM connections')
            else:
                self.cursor.execute('SELECT * FROM connections WHERE user_id=?', (user_id,))
        return self.cursor.fetchall()

    def delete_connection(self, conn_id):
        self.cursor.execute('DELETE FROM connections WHERE id=?', (conn_id,))
        self.conn.commit()

    # Дела (с учетом user_id)
    def get_all_cases(self, user_id=None, is_admin=False):
        if is_admin:
            self.cursor.execute('SELECT * FROM cases')
        else:
            if user_id is None:
                return []
            self.cursor.execute('SELECT * FROM cases WHERE user_id=?', (user_id,))
        return self.cursor.fetchall()

    def add_case(self, title, description, user_id):
        if user_id is None:
            raise ValueError("user_id не может быть None")
        self.cursor.execute(
            'INSERT INTO cases (title, description, user_id, created_at, updated_at) VALUES (?, ?, ?, ?, ?)',
            (title, description, user_id, datetime.now().isoformat(), datetime.now().isoformat())
        )
        self.conn.commit()
        return self.cursor.lastrowid

    # События (с учетом user_id)
    def add_event(self, event_date, description, location, case_id, user_id):
        self.cursor.execute(
            'INSERT INTO events (event_date, description, location, case_id, user_id, created_at) VALUES (?, ?, ?, ?, ?, ?)',
            (event_date, description, location, case_id, user_id, datetime.now().isoformat())
        )
        self.conn.commit()

    def get_events(self, case_id, user_id=None, is_admin=False):
        if is_admin:
            self.cursor.execute('SELECT * FROM events WHERE case_id=? ORDER BY event_date', (case_id,))
        else:
            self.cursor.execute('SELECT * FROM events WHERE case_id=? AND user_id=? ORDER BY event_date', (case_id, user_id))
        return self.cursor.fetchall()

    # Схемы (с учетом user_id)
    def save_scheme(self, case_id, scheme_name, image_path, user_id):
        self.cursor.execute(
            'INSERT INTO board_schemes (case_id, scheme_name, image_path, user_id, created_at) VALUES (?, ?, ?, ?, ?)',
            (case_id, scheme_name, image_path, user_id, datetime.now().isoformat())
        )
        self.conn.commit()

    def get_schemes(self, case_id, user_id=None, is_admin=False):
        if is_admin:
            self.cursor.execute('SELECT * FROM board_schemes WHERE case_id=?', (case_id,))
        else:
            self.cursor.execute('SELECT * FROM board_schemes WHERE case_id=? AND user_id=?', (case_id, user_id))
        return self.cursor.fetchall()

    # Для AI анализа
    def get_investigation_context(self, case_id, user_id=None, is_admin=False):
        '''Собирает всю информацию по делу для контекста AI'''
        context = {'case': None, 'objects': [], 'connections': [], 'events': []}
        
        if is_admin:
            self.cursor.execute('SELECT * FROM cases WHERE id=?', (case_id,))
        else:
            self.cursor.execute('SELECT * FROM cases WHERE id=? AND user_id=?', (case_id, user_id))
        case = self.cursor.fetchone()
        if case:
            context['case'] = {'id': case[0], 'title': case[1], 'status': case[2], 'description': case[3]}
        
        if is_admin:
            self.cursor.execute('SELECT * FROM investigation_objects WHERE case_id=?', (case_id,))
        else:
            self.cursor.execute('SELECT * FROM investigation_objects WHERE case_id=? AND user_id=?', (case_id, user_id))
        for obj in self.cursor.fetchall():
            context['objects'].append({
                'id': obj[0], 'type': obj[1], 'name': obj[2],
                'description': obj[3], 'details': obj[4]
            })
        
        if is_admin:
            self.cursor.execute('SELECT * FROM connections WHERE case_id=?', (case_id,))
        else:
            self.cursor.execute('SELECT * FROM connections WHERE case_id=? AND user_id=?', (case_id, user_id))
        for conn in self.cursor.fetchall():
            context['connections'].append({
                'id': conn[0], 'obj1': conn[1], 'obj2': conn[2],
                'type': conn[3], 'description': conn[4]
            })
        
        if is_admin:
            self.cursor.execute('SELECT * FROM events WHERE case_id=? ORDER BY event_date', (case_id,))
        else:
            self.cursor.execute('SELECT * FROM events WHERE case_id=? AND user_id=? ORDER BY event_date', (case_id, user_id))
        for event in self.cursor.fetchall():
            context['events'].append({
                'date': event[1], 'description': event[2], 'location': event[3]
            })
        
        return context