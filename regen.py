import pandas as pd
import numpy as np

# 1. Загружаем данные
try:
    df = pd.read_csv('data.csv')
except FileNotFoundError:
    df = pd.DataFrame({
        'price': np.random.randint(3000, 10000, 100),
        'nights': np.random.randint(1, 10, 100),
        'rating': np.random.uniform(1, 6, 100),
        'occ': np.random.uniform(0, 120, 100)
    })

# Переименовываем базовые столбцы на русский
mapping = {
    'price': 'Цена',
    'nights': 'Ночи',
    'rating': 'Рейтинг',
    'occ': 'Загрузка'
}
df = df.rename(columns=mapping)

# 2. Добавляем 4 новых признака
n = len(df)
df['Дата'] = pd.to_datetime('2023-01-01') + pd.to_timedelta(np.arange(n), unit='h')
df['Регион'] = np.random.choice(['Центр', 'Север', 'Юг', 'Запад', 'Восток'], n)
df['Тип_номера'] = np.random.choice(['Стандарт', 'Делюкс', 'Люкс', 'Апартаменты'], n)
df['Метод_оплаты'] = np.random.choice(['Карта', 'Наличные', 'Крипто'], n)

# Сохраняем с поддержкой кириллицы
df.to_csv('data_extended_ru.csv', index=False, encoding='utf-8-sig')
print("Файл data_extended_ru.csv успешно создан.")