import tkinter as tk
from tkinter import ttk, colorchooser, messagebox
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont
import os


class DraggableObject:
    COLORS = {
        'Подозреваемый': '#ff6b6b', 'Улика': '#4ecdc4', 'Свидетель': '#ffe66d',
        'Жертва': '#95a5a6', 'Мотив': '#9b59b6', 'Локация': '#3498db',
        'Событие': '#e67e22', 'Другое': '#2ecc71'
    }

    def __init__(self, canvas, x, y, obj_id, obj_type, name, description, details):
        self.canvas = canvas
        self.x = x
        self.y = y
        self.obj_id = obj_id
        self.obj_type = obj_type
        self.name = name
        self.description = description
        self.details = details
        self.width = 140
        self.height = 70
        self.color = self.COLORS.get(obj_type, self.COLORS['Другое'])
        self.rect = None
        self.text_name = None
        self.text_type = None
        self.draw()
        self.canvas.tag_bind(self.rect, '<ButtonPress-1>', self.on_press)
        self.canvas.tag_bind(self.rect, '<B1-Motion>', self.on_drag)
        self.canvas.tag_bind(self.text_name, '<ButtonPress-1>', self.on_press)
        self.canvas.tag_bind(self.text_name, '<B1-Motion>', self.on_drag)
        self.drag_data = {'x': 0, 'y': 0}

    def draw(self):
        x1, y1 = self.x, self.y
        x2, y2 = self.x + self.width, self.y + self.height
        self.rect = self.canvas.create_rectangle(x1, y1, x2, y2, fill=self.color, 
                                                 outline='#2c3e50', width=2, tags=f'obj_{self.obj_id}')

        self.text_type = self.canvas.create_text(x1 + 5, y1 + 5, text=self.obj_type.upper(), 
                                                 anchor='nw', font=('Arial', 7, 'bold'), fill='white')
        
        short_name = self.name if len(self.name) <= 18 else self.name[:15] + '...'
        self.text_name = self.canvas.create_text(x1 + self.width/2, y1 + self.height/2 + 5, text=short_name, 
                                                 font=('Arial', 9, 'bold'), fill='white', width=self.width-10)
    
    def on_press(self, event):
        self.drag_data['x'] = event.x
        self.drag_data['y'] = event.y
    
    def on_drag(self, event):
        dx = event.x - self.drag_data['x']
        dy = event.y - self.drag_data['y']
        self.canvas.move(self.rect, dx, dy)
        self.canvas.move(self.text_name, dx, dy)
        self.canvas.move(self.text_type, dx, dy)
        self.x += dx
        self.y += dy
        self.drag_data['x'] = event.x
        self.drag_data['y'] = event.y
        if hasattr(self.canvas, 'update_connections'):
            self.canvas.update_connections(self.obj_id)
    
    def get_position(self):
        return (self.x + self.width/2, self.y + self.height/2)
    
    def get_edge_point(self, target_x, target_y):
        cx = self.x + self.width/2
        cy = self.y + self.height/2
        dx = target_x - cx
        dy = target_y - cy
        if dx == 0 and dy == 0:
            return (cx, cy)
        hw = self.width / 2
        hh = self.height / 2
        if abs(dx) * hh > abs(dy) * hw:
            sign = 1 if dx > 0 else -1
            return (cx + sign * hw, cy + dy * hw / abs(dx))
        else:
            sign = 1 if dy > 0 else -1
            return (cx + dx * hh / abs(dy), cy + sign * hh)
    
    def update_data(self, name, description, details):
        self.name = name
        self.description = description
        self.details = details
        short_name = name if len(name) <= 18 else name[:15] + '...'
        self.canvas.itemconfig(self.text_name, text=short_name)


class ConnectionLine:
    def __init__(self, canvas, conn_id, obj1, obj2, conn_type, description):
        self.canvas = canvas
        self.conn_id = conn_id
        self.obj1 = obj1
        self.obj2 = obj2
        self.conn_type = conn_type
        self.description = description
        self.line = None
        self.text_bg = None
        self.text = None
        self.draw()
    
    def draw(self):
        if not self.obj1 or not self.obj2:
            return
        p1 = self.obj1.get_edge_point(*self.obj2.get_position())
        p2 = self.obj2.get_edge_point(*self.obj1.get_position())
        self.line = self.canvas.create_line(p1[0], p1[1], p2[0], p2[1], fill='red', width=2, tags=f'conn_{self.conn_id}')
        mid_x = (p1[0] + p2[0]) / 2
        mid_y = (p1[1] + p2[1]) / 2
        self.text_bg = self.canvas.create_rectangle(mid_x - 35, mid_y - 9, mid_x + 35, mid_y + 9, fill='white', outline='red', width=1, tags=f'conn_{self.conn_id}')
        self.text = self.canvas.create_text(mid_x, mid_y, text=self.conn_type, font=('Arial', 7, 'bold'), fill='black', tags=f'conn_{self.conn_id}')
    
    def update(self):
        if self.line:
            self.canvas.delete(self.line)
        if self.text_bg:
            self.canvas.delete(self.text_bg)
        if self.text:
            self.canvas.delete(self.text)
        self.draw()


class InteractiveBoard:
    def __init__(self, parent, db, ai_assistant=None, case_id=None, user_id=None, is_admin=False):
        self.parent = parent
        self.db = db
        self.ai_assistant = ai_assistant
        self.case_id = case_id
        self.user_id = user_id
        self.is_admin = is_admin
        self.frame = ttk.Frame(parent)
        self.frame.pack(fill='both', expand=True)
        self.objects = {}
        self.connections = {}
        self.setup_ui()
        self.load_objects()
        self.connection_mode = False
        self.connection_start_obj = None
    
    def setup_ui(self):
        toolbar = ttk.Frame(self.frame)
        toolbar.pack(fill='x', padx=5, pady=5)
        ttk.Label(toolbar, text='Тип:').pack(side='left', padx=5)
        self.obj_type_var = tk.StringVar(value='Подозреваемый')
        obj_types = ['Подозреваемый', 'Улика', 'Свидетель', 'Жертва', 'Мотив', 'Локация', 'Событие', 'Другое']
        self.obj_type_cb = ttk.Combobox(toolbar, textvariable=self.obj_type_var, values=obj_types, width=12, state='readonly')
        self.obj_type_cb.pack(side='left', padx=5)
        ttk.Button(toolbar, text='Добавить', command=self.add_object_dialog).pack(side='left', padx=5)
        ttk.Button(toolbar, text='Связь', command=self.show_connection_dialog).pack(side='left', padx=5)
        ttk.Button(toolbar, text='Сохранить', command=self.save_scheme).pack(side='left', padx=5)
        
        self.canvas_frame = ttk.Frame(self.frame)
        self.canvas_frame.pack(fill='both', expand=True, padx=5, pady=5)
        
        self.canvas = tk.Canvas(self.canvas_frame, bg='#ecf0f1')
        
        self.v_scroll = ttk.Scrollbar(self.canvas_frame, orient='vertical', command=self.canvas.yview)
        self.h_scroll = ttk.Scrollbar(self.canvas_frame, orient='horizontal', command=self.canvas.xview)
        
        self.canvas.configure(yscrollcommand=self.v_scroll.set, xscrollcommand=self.h_scroll.set)
        
        self.canvas.grid(row=0, column=0, sticky='nsew')
        self.v_scroll.grid(row=0, column=1, sticky='ns')
        self.h_scroll.grid(row=1, column=0, sticky='ew')
        
        self.canvas_frame.grid_rowconfigure(0, weight=1)
        self.canvas_frame.grid_columnconfigure(0, weight=1)
        
        self.canvas.bind('<Button-1>', self.on_canvas_click)
        self.canvas.bind('<MouseWheel>', self.on_mousewheel)
        self.canvas.bind('<Button-4>', self.on_mousewheel)
        self.canvas.bind('<Button-5>', self.on_mousewheel)
        self.canvas.bind('<Shift-MouseWheel>', self.on_mousewheel_shift)
        
        self.canvas.update_connections = self.update_connections
        
        info_frame = ttk.LabelFrame(self.frame, text='Инфо')
        info_frame.pack(fill='x', padx=5, pady=5)
        self.info_text = tk.Text(info_frame, height=3, font=('Arial', 9))
        self.info_text.pack(fill='x', padx=5, pady=5)
    
    def on_mousewheel(self, event):
        if event.num == 4 or event.delta > 0:
            self.canvas.yview_scroll(-1, 'units')
        elif event.num == 5 or event.delta < 0:
            self.canvas.yview_scroll(1, 'units')
    
    def on_mousewheel_shift(self, event):
        if event.delta > 0:
            self.canvas.xview_scroll(-1, 'units')
        elif event.delta < 0:
            self.canvas.xview_scroll(1, 'units')
    
    def on_canvas_click(self, event):
        items = self.canvas.find_overlapping(event.x-10, event.y-10, event.x+10, event.y+10)
        
        clicked_obj_id = None
        for item in items:
            tags = self.canvas.gettags(item)
            for tag in tags:
                if tag.startswith('obj_'):
                    clicked_obj_id = int(tag.split('_')[1])
                    break
            if clicked_obj_id:
                break
        
        if clicked_obj_id:
            self.show_object_info(clicked_obj_id)

    def show_object_info(self, obj_id):
        obj = self.objects.get(obj_id)
        if obj:
            self.info_text.delete('1.0', tk.END)
            info = (f'Тип: {obj.obj_type}\n'
                    f'Название: {obj.name}\n'
                    f'Описание: {obj.description}\n'
                    f'Детали: {obj.details}')
            self.info_text.insert('1.0', info)

    def add_object_dialog(self):
        if not self.case_id:
            messagebox.showerror('Ошибка', 'Сначала выберите или создайте дело!')
            return
            
        dialog = tk.Toplevel(self.parent)
        dialog.title('Добавить объект')
        dialog.geometry('500x450')
        dialog.resizable(True, True)
        dialog.transient(self.parent)
        dialog.grab_set()
        
        ttk.Label(dialog, text='Название:').pack(anchor='w', padx=20, pady=(20, 5))
        name_ent = ttk.Entry(dialog, width=50)
        name_ent.pack(padx=20, fill='x')
        
        ttk.Label(dialog, text='Описание:').pack(anchor='w', padx=20, pady=(15, 5))
        desc_ent = ttk.Entry(dialog, width=50)
        desc_ent.pack(padx=20, fill='x')
        
        ttk.Label(dialog, text='Детали:').pack(anchor='w', padx=20, pady=(15, 5))
        details_text = tk.Text(dialog, width=50, height=8)
        details_text.pack(padx=20, fill='both', expand=True)
        
        def save():
            name = name_ent.get()
            desc = desc_ent.get()
            details = details_text.get('1.0', tk.END).strip()
            
            if not name:
                messagebox.showerror('Ошибка', 'Введите название')
                return
            
            if not self.case_id:
                messagebox.showerror('Ошибка', 'Сначала выберите или создайте дело!')
                return
            
            try:
                obj_id = self.db.add_object(self.obj_type_var.get(), name, desc, details, self.case_id, self.user_id)
                self.add_object_to_board(obj_id, self.obj_type_var.get(), name, desc, details)
                dialog.destroy()
            except Exception as e:
                messagebox.showerror('Ошибка', f'Не удалось добавить объект:\n{str(e)}')
        
        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(pady=20)
        ttk.Button(btn_frame, text='Сохранить', command=save).pack(side='left', padx=10)
        ttk.Button(btn_frame, text='Отмена', command=dialog.destroy).pack(side='left', padx=10)
        
        dialog.update_idletasks()
        w = dialog.winfo_width()
        h = dialog.winfo_height()
        x = (dialog.winfo_screenwidth() // 2) - (w // 2)
        y = (dialog.winfo_screenheight() // 2) - (h // 2)
        dialog.geometry(f'{w}x{h}+{x}+{y}')
    
    def add_object_to_board(self, obj_id, obj_type, name, description, details, x=None, y=None):
        if x is None: x = 50 + len(self.objects) * 30
        if y is None: y = 50 + len(self.objects) * 30
        obj = DraggableObject(self.canvas, x, y, obj_id, obj_type, name, description, details)
        self.objects[obj_id] = obj
    
    def get_object_position(self, obj_id, obj_type, index_in_type):
        type_positions = {
            'Подозреваемый': (100, 50),
            'Жертва': (100, 200),
            'Свидетель': (300, 200),
            'Улика': (100, 350),
            'Мотив': (500, 200),
            'Локация': (500, 350),
            'Событие': (700, 350),
            'Другое': (700, 50)
        }
        base_x, base_y = type_positions.get(obj_type, (100, 50))
        x = base_x + (index_in_type % 4) * 200
        y = base_y + (index_in_type // 4) * 130
        return x, y
    
    def load_objects(self):
        if not self.case_id: return
        self.canvas.delete('all')
        self.objects.clear()
        self.connections.clear()
        
        objects = self.db.get_all_objects(self.case_id, self.user_id, self.is_admin)
        type_counters = {}
        for obj in objects:
            obj_type = obj[1]
            if obj_type not in type_counters:
                type_counters[obj_type] = 0
            index = type_counters[obj_type]
            type_counters[obj_type] += 1
            x, y = self.get_object_position(obj[0], obj_type, index)
            self.add_object_to_board(obj[0], obj[1], obj[2], obj[3], obj[4], x=x, y=y)
        
        connections = self.db.get_all_connections(self.case_id, self.user_id, self.is_admin)
        for conn in connections:
            obj1 = self.objects.get(conn[1])
            obj2 = self.objects.get(conn[2])
            if obj1 and obj2:
                line = ConnectionLine(self.canvas, conn[0], obj1, obj2, conn[3], conn[4])
                self.connections[conn[0]] = line
        
        self.update_scroll_region()
    
    def update_scroll_region(self):
        self.canvas.update_idletasks()
        bbox = self.canvas.bbox('all')
        if bbox:
            padding = 50
            self.canvas.configure(scrollregion=(bbox[0]-padding, bbox[1]-padding, bbox[2]+padding, bbox[3]+padding))
    
    def show_connection_dialog(self):
        if not self.case_id:
            messagebox.showerror('Ошибка', 'Сначала выберите или создайте дело!')
            return
            
        if len(self.objects) < 2:
            messagebox.showwarning('Внимание', 'Нужно минимум 2 объекта для создания связи')
            return
        
        dialog = tk.Toplevel(self.parent)
        dialog.title('Создать связь')
        dialog.geometry('500x350')
        dialog.transient(self.parent)
        dialog.grab_set()
        
        ttk.Label(dialog, text='Выберите первый объект:').pack(pady=10)
        
        obj1_var = tk.StringVar()
        obj1_list = [f"{obj_id} - {obj.name} ({obj.obj_type})" for obj_id, obj in self.objects.items()]
        obj1_combo = ttk.Combobox(dialog, textvariable=obj1_var, values=obj1_list, width=60, state='readonly')
        obj1_combo.pack(pady=5)
        if obj1_list:
            obj1_combo.current(0)
        
        ttk.Label(dialog, text='Выберите второй объект:').pack(pady=10)
        
        obj2_var = tk.StringVar()
        obj2_combo = ttk.Combobox(dialog, textvariable=obj2_var, values=obj1_list, width=60, state='readonly')
        obj2_combo.pack(pady=5)
        if len(obj1_list) > 1:
            obj2_combo.current(1)
        
        ttk.Label(dialog, text='Тип связи:').pack(pady=10)
        conn_type_ent = ttk.Entry(dialog, width=50)
        conn_type_ent.pack(pady=5)
        conn_type_ent.insert(0, 'связан с')
        
        ttk.Label(dialog, text='Описание связи:').pack(pady=5)
        desc_ent = ttk.Entry(dialog, width=50)
        desc_ent.pack(pady=5)
        
        def create_connection():
            try:
                obj1_id = int(obj1_var.get().split(' - ')[0])
                obj2_id = int(obj2_var.get().split(' - ')[0])
                
                if obj1_id == obj2_id:
                    messagebox.showerror('Ошибка', 'Выберите разные объекты')
                    return
                
                conn_type = conn_type_ent.get().strip()
                desc = desc_ent.get().strip()
                
                conn_id = self.db.add_connection(obj1_id, obj2_id, conn_type, desc, self.case_id, self.user_id)
                
                obj1 = self.objects[obj1_id]
                obj2 = self.objects[obj2_id]
                line = ConnectionLine(self.canvas, conn_id, obj1, obj2, conn_type, desc)
                self.connections[conn_id] = line
                
                self.update_scroll_region()
                messagebox.showinfo('Успех', 'Связь создана!')
                dialog.destroy()
                
            except Exception as e:
                messagebox.showerror('Ошибка', f'Не удалось создать связь: {e}')
        
        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(pady=20)
        ttk.Button(btn_frame, text='Создать связь', command=create_connection).pack(side='left', padx=10)
        ttk.Button(btn_frame, text='Отмена', command=dialog.destroy).pack(side='left', padx=10)
    
    def update_connections(self, obj_id):
        for conn in self.connections.values():
            if conn.obj1.obj_id == obj_id or conn.obj2.obj_id == obj_id:
                conn.update()
        self.update_scroll_region()
    
    def save_scheme(self):
        if not self.case_id:
            messagebox.showerror('Ошибка', 'Выберите дело')
            return
        
        dialog = tk.Toplevel(self.parent)
        dialog.title('Сохранить схему')
        dialog.geometry('400x150')
        
        ttk.Label(dialog, text='Название схемы:').pack(pady=10)
        name_ent = ttk.Entry(dialog, width=40)
        name_ent.pack(pady=5)
        
        def save():
            name = name_ent.get()
            if not name:
                messagebox.showerror('Ошибка', 'Введите название')
                return
            
            filepath = self.export_image_as_png(name)
            self.db.save_scheme(self.case_id, name, filepath, self.user_id)
            messagebox.showinfo('Успех', f'Схема сохранена:\n{filepath}')
            dialog.destroy()
        
        ttk.Button(dialog, text='Сохранить', command=save).pack(pady=10)
    
    def export_image_as_png(self, name):
        try:
            bbox = self.canvas.bbox('all')
            if bbox:
                width = int(bbox[2] - bbox[0]) + 100
                height = int(bbox[3] - bbox[1]) + 100
            else:
                width = 1200
                height = 700
        except:
            width = 1200
            height = 700
        
        img = Image.new('RGB', (width, height), color='#ecf0f1')
        draw = ImageDraw.Draw(img)
        
        try:
            font_type = ImageFont.truetype("arial.ttf", 12)
            font_name = ImageFont.truetype("arialbd.ttf", 14)
        except:
            font_type = ImageFont.load_default()
            font_name = ImageFont.load_default()
        
        for conn in self.connections.values():
            if conn.obj1 and conn.obj2:
                p1 = conn.obj1.get_edge_point(*conn.obj2.get_position())
                p2 = conn.obj2.get_edge_point(*conn.obj1.get_position())
                draw.line([int(p1[0]), int(p1[1]), int(p2[0]), int(p2[1])], fill='red', width=3)
        
        for obj in self.objects.values():
            x1 = int(obj.x)
            y1 = int(obj.y)
            x2 = int(obj.x + obj.width)
            y2 = int(obj.y + obj.height)
            draw.rectangle([x1, y1, x2, y2], fill=obj.color, outline='#2c3e50', width=2)
            
            try:
                draw.text((x1+7, y1+7), obj.obj_type.upper(), fill='white', font=font_type)
                short_name = obj.name if len(obj.name) <= 20 else obj.name[:17] + '...'
                draw.text((x1 + obj.width/2 - 60, y1 + obj.height/2 - 8), 
                         short_name, fill='white', font=font_name)
            except:
                draw.text((x1+7, y1+7), obj.obj_type.upper(), fill='white')
                draw.text((x1+10, y1+30), obj.name, fill='white')
        
        filepath = f'scheme_{self.case_id}_{name}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.png'
        img.save(filepath, 'PNG')
        return filepath
    
    def reload_board(self):
        self.load_objects()