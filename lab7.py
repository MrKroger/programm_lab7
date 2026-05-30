import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

# ==========================================
# ГЛОБАЛЬНЫЕ ПЕРЕМЕННЫЕ
# ==========================================
# Загружаем файл с русскими названиями
df_raw = pd.read_csv('data_extended_ru.csv', encoding='utf-8-sig')
df_raw['Дата'] = pd.to_datetime(df_raw['Дата'])
df_work = df_raw.copy()

fig = plt.Figure(figsize=(9, 5), dpi=100)
canvas = None
current_chart = "line"

# Настройка шрифтов для поддержки кириллицы (Arial обычно есть на всех Windows)
plt.rcParams['font.sans-serif'] = ['Arial']
plt.rcParams['axes.unicode_minus'] = False

# ==========================================
# ЛОГИКА ОБРАБОТКИ ДАННЫХ (PANDAS)
# ==========================================

def preprocess_data(filter_region="Все", filter_room="Все"):
    df = df_raw.copy()

    #     1. Оптимизация категориальных полей 
    # Переводим строки в категории для экономии памяти и ускорения фильтрации
    for col in ['Регион', 'Тип_номера', 'Метод_оплаты']:
        df[col] = df[col].astype('category')

    #     2. Фильтрация по условию варианта
    if filter_region != "Все":
        df = df[df['Регион'] == filter_region]
    if filter_room != "Все":
        df = df[df['Тип_номера'] == filter_room]

    #     3. Обрезка выбросов (IQR по группам)
    # Рассчитываем границы цен отдельно для каждого региона
    def remove_group_outliers(group):
        q1 = group.quantile(0.25)
        q3 = group.quantile(0.75)
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        if lower < 0: lower=0 # Дополнительная проверка выброса для цен
        upper = q3 + 1.5 * iqr
        return group.clip(lower, upper)

    # Применяем фильтр IQR к цене внутри каждой группы
    if not df.empty:
        df['Цена'] = df.groupby('Регион', observed=True)['Цена'].transform(remove_group_outliers)

    # --- 4. Безопасное вычисление производного признака ---
    # Заполняем пустоты нулями и считаем выручку, исключая ошибки
    df['Цена'] = df['Цена'].fillna(0)
    df['Ночи'] = df['Ночи'].fillna(1).clip(lower=1) # Ночи не могут быть < 1
    df['Выручка'] = df['Цена'] * df['Ночи']
    
    # Дополнительная очистка по условию варианта
    df['Рейтинг'] = df['Рейтинг'].clip(1, 5)
    df['Загрузка'] = df['Загрузка'].clip(0, 100)

    return df

# ==========================================
# ФУНКЦИИ ОТРИСОВКИ (SEABORN)
# ==========================================

def update_plot():
    """Центральная функция перерисовки"""
    fig.clear()
    ax = fig.add_subplot(111)
    
    # Получаем данные из фильтров
    region = combo_region.get()
    room = combo_room.get()
    df_plot = preprocess_data(region, room)
    
    if df_plot.empty:
        ax.text(0.5, 0.5, "Нет данных для отображения", ha='center')
        canvas.draw()
        return

    if current_chart == "line":
        # Тренд выручки по времени
        resampled = df_plot.set_index('Дата').resample('D')['Выручка'].sum().reset_index()
        sns.lineplot(data=resampled, x='Дата', y='Выручка', ax=ax, color='blue')
        ax.set_title("Динамика выручки по дням (₽)")
        ax.set_xlabel("Дата")
        ax.set_ylabel("Выручка")
        
    elif current_chart == "bar":
        # Средняя загрузка по регионам
        sns.barplot(data=df_plot, x='Регион', y='Загрузка', ax=ax, palette='viridis', errorbar=None)
        ax.set_title("Средняя загрузка отелей по регионам (%)")
        ax.set_xlabel("Регион")
        ax.set_ylabel("Загрузка %")
        
    elif current_chart == "scatter":
        # Взаимосвязь цены и рейтинга
        sns.scatterplot(data=df_plot, x='Цена', y='Рейтинг', hue='Тип_номера', ax=ax)
        ax.set_title("Связь Цены и Рейтинга")
        ax.set_xlabel("Цена за ночь")
        ax.set_ylabel("Рейтинг")
        
    elif current_chart == "heatmap":
        # Корреляция числовых признаков (только существующие на русском)
        cols = ['Цена', 'Загрузка', 'Рейтинг', 'Ночи', 'Выручка']
        corr = df_plot[cols].corr()
        sns.heatmap(corr, annot=True, cmap='coolwarm', ax=ax, center=0)
        ax.set_title("Матрица корреляции показателей")

    fig.tight_layout()
    canvas.draw()

# Обработчики переключения
def set_chart(chart_type):
    global current_chart
    current_chart = chart_type
    update_plot()

def export_plot():
    file_path = filedialog.asksaveasfilename(defaultextension=".png", 
                                             filetypes=[("PNG файл", "*.png"), ("Все файлы", "*.*")])
    if file_path:
        fig.savefig(file_path, dpi=300)
        messagebox.showinfo("Экспорт", "График успешно сохранен!")

# ==========================================
# ИНТЕРФЕЙС TKINTER
# ==========================================

root = tk.Tk()
root.title("Аналитическая панель: Бронирования отелей")
root.geometry("1100x750")
root.configure(bg="#f0f2f5")

#     Верхняя панель управления:
ctrl_frame = tk.Frame(root, bg="#ffffff", pady=10)
ctrl_frame.pack(side=tk.TOP, fill=tk.X, padx=10, pady=5)

# Фильтры
tk.Label(ctrl_frame, text="Регион:", bg="white").pack(side=tk.LEFT, padx=5)
combo_region = ttk.Combobox(ctrl_frame, values=["Все"] + list(df_raw['Регион'].unique()))
combo_region.set("Все")
combo_region.pack(side=tk.LEFT, padx=5)

tk.Label(ctrl_frame, text="Тип номера:", bg="white").pack(side=tk.LEFT, padx=5)
combo_room = ttk.Combobox(ctrl_frame, values=["Все"] + list(df_raw['Тип_номера'].unique()))
combo_room.set("Все")
combo_room.pack(side=tk.LEFT, padx=5)

btn_update = tk.Button(ctrl_frame, text="Обновить", command=update_plot, bg="#2196F3", fg="white", width=12)
btn_update.pack(side=tk.LEFT, padx=20)
btn_export = tk.Button(ctrl_frame, text="Экспорт в PNG", command=export_plot, bg="#4CAF50", fg="white")
btn_export.pack(side=tk.RIGHT, padx=10)

#     Боковая панель:
side_frame = tk.Frame(root, bg="#ffffff", width=200)
side_frame.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=5)

tk.Label(side_frame, text="Тип анализа", font=("Arial", 12, "bold"), bg="white").pack(pady=10)
btn_style = {"width": 20, "pady": 5, "relief": tk.FLAT, "cursor": "hand2"}
tk.Button(side_frame, text="Тренд выручки", command=lambda: set_chart("line"), **btn_style).pack(pady=2)
tk.Button(side_frame, text="Загрузка по регионам", command=lambda: set_chart("bar"), **btn_style).pack(pady=2)
tk.Button(side_frame, text="Цена vs Рейтинг", command=lambda: set_chart("scatter"), **btn_style).pack(pady=2)
tk.Button(side_frame, text="Матрица корреляции", command=lambda: set_chart("heatmap"), **btn_style).pack(pady=2)

#     Область графика:
plot_frame = tk.Frame(root, bg="white")
plot_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=5)

canvas = FigureCanvasTkAgg(fig, master=plot_frame)
canvas_widget = canvas.get_tk_widget()
canvas_widget.pack(fill=tk.BOTH, expand=True)

toolbar = NavigationToolbar2Tk(canvas, plot_frame)
toolbar.update()

# Первый запуск
update_plot()
root.mainloop()