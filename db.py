import sqlite3
from typing import Optional, Dict, Any
import datetime

class Database:
    """Класс для работы с базой данных SQLite"""
    
    def __init__(self, db_name: str = "lalafo_ads.db"):
        """
        Инициализация подключения к БД
        
        Args:
            db_name: имя файла базы данных
        """
        self.db_name = db_name
        self.conn = None
        self.cursor = None
        self._connect()
        self._create_table()
    
    def _connect(self):
        """Установка соединения с БД"""
        self.conn = sqlite3.connect(self.db_name)
        self.cursor = self.conn.cursor()
    
    def _create_table(self):
        """Создание таблицы ad, если она не существует"""
        create_table_query = """
        CREATE TABLE IF NOT EXISTS ad (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            user_url TEXT,
            pro BOOLEAN,
            title TEXT,
            category TEXT,
            phones TEXT,
            price REAL,
            currency TEXT,
            description TEXT,
            city TEXT,
            url TEXT UNIQUE,
            lalafo_id TEXT,
            created_at TEXT,
            pro_cnt INTEGER DEFAULT 1
        )
        """
        self.cursor.execute(create_table_query)
        self.conn.commit()

    
    def ad_exists(self, url: str) -> bool:
        """
        Проверка существования объявления по URL
        
        Args:
            url: URL объявления
            
        Returns:
            True, если объявление существует, False иначе
        """
        query = "SELECT COUNT(*) FROM ad WHERE url = ?"
        self.cursor.execute(query, (url,))
        result = self.cursor.fetchone()
        return result[0] > 0
    
    def insert_ad(self, ad_data: Dict[str, Any]) -> bool:
        """
        Вставка объявления в БД
        
        Args:
            ad_data: словарь с данными объявления
            
        Returns:
            True, если вставка успешна, False иначе
        """
        try:
            insert_query = """
            INSERT INTO ad (
                username, user_url, pro, title, category, phones,
                price, currency, description, city, url, lalafo_id, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            values = (
                ad_data.get('username'),
                ad_data.get('user_url'),
                ad_data.get('pro', False),
                ad_data.get('title'),
                ad_data.get('category'),
                ad_data.get('phones'),
                ad_data.get('price'),
                ad_data.get('currency'),
                ad_data.get('description'),
                ad_data.get('city'),
                ad_data.get('url'),
                ad_data.get('lalafo_id'),
                datetime.datetime.now().isoformat()
            )
            self.cursor.execute(insert_query, values)
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            # Объявление уже существует
            print(f"ERROR: sqlite3.IntegrityError для: {insert_query} :: {values}")
            return False
        except Exception as e:
            print(f"Ошибка при вставке объявления: {e}")
            return False
    
    def user_url_exists(self, user_url: str) -> bool:
        """
        Проверка существования объявлений с указанным user_url
        
        Args:
            user_url: URL продавца
            
        Returns:
            True, если есть объявления с таким user_url, False иначе
        """
        if not user_url:
            return False
        query = "SELECT COUNT(*) FROM ad WHERE user_url = ?"
        self.cursor.execute(query, (user_url,))
        result = self.cursor.fetchone()
        return result[0] > 0 if result else False
    
    def increment_pro_cnt(self, user_url: str) -> bool:
        """
        Увеличение счетчика pro_cnt на 1 для всех записей с указанным user_url
        
        Args:
            user_url: URL продавца
            
        Returns:
            True, если обновление успешно, False иначе
        """
        if not user_url:
            return False
        try:
            query = "UPDATE ad SET pro_cnt = pro_cnt + 1 WHERE user_url = ?"
            self.cursor.execute(query, (user_url,))
            self.conn.commit()
            return self.cursor.rowcount > 0
        except Exception as e:
            print(f"Ошибка при увеличении pro_cnt: {e}")
            return False
    
    def count_ads(self) -> int:
        """
        Подсчет количества объявлений в БД
        
        Returns:
            Количество объявлений в БД
        """
        query = "SELECT COUNT(*) FROM ad"
        self.cursor.execute(query)
        result = self.cursor.fetchone()
        return result[0] if result else 0
    
    def close(self):
        """Закрытие соединения с БД"""
        if self.conn:
            self.conn.close()

