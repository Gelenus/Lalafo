from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
import time
import random
import os
import shutil
import json
import logging
from datetime import datetime
from typing import List, Dict
from html_parser import HTMLParser
from db import Database


class Scraper:
    """Класс для скрапинга объявлений с сайта Lalafo"""
    
    def __init__(self, start_url: str, max_ads: int = 10, delay_min: int = 10, delay_max: int = 15, db_name: str = "lalafo_ads.db", log_level: str = "INFO", max_iterations: int = 10):
        """
        Инициализация скрапера
        
        Args:
            start_url: URL стартовой страницы
            max_ads: максимальное количество объявлений для обработки
            delay_min: минимальная задержка между запросами (секунды)
            delay_max: максимальная задержка между запросами (секунды)
            db_name: имя файла базы данных
            log_level: уровень логирования (DEBUG, INFO, WARNING, ERROR, CRITICAL)
            max_iterations: максимальное количество итераций для избежания бесконечного цикла
        """
        self.start_url = start_url
        self.max_ads = max_ads
        self.delay_min = delay_min
        self.delay_max = delay_max
        self.max_iterations = max_iterations
        self.driver = None
        self.parser = None
        self.db = Database(db_name)
        self.ads_processed = 0  # Счетчик успешно обработанных объявлений
        self.iterations = 0  # Счетчик итераций
        
        # Настройка логирования
        numeric_level = getattr(logging, log_level.upper(), logging.INFO)
        logging.basicConfig(
            level=numeric_level,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)
        self.log_level = numeric_level
    
    def _clear_selenium_cache(self):
        """Очистка кеша Selenium ChromeDriver"""
        cache_path = os.path.expanduser("~/.cache/selenium")
        if os.path.exists(cache_path):
            try:
                print(f"Очистка кеша Selenium: {cache_path}")
                shutil.rmtree(cache_path)
                print("Кеш очищен успешно")
            except Exception as e:
                print(f"Не удалось очистить кеш: {e}")
    
    def _init_browser(self):
        """Инициализация браузера Chrome"""
        chrome_options = Options()
        # Раскомментируйте следующую строку для запуска в headless режиме
        # chrome_options.add_argument('--headless')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        
        # Подавление предупреждений и ошибок Chrome
        chrome_options.add_argument('--log-level=3')  # Показывать только критические ошибки
        chrome_options.add_argument('--disable-logging')
        chrome_options.add_argument('--disable-gpu-logging')
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation", "enable-logging"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        
        # Устанавливаем user agent
        chrome_options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        
        # Пробуем несколько способов инициализации
        last_error = None
        
        # Попытка 1: С явным Service и настройками
        try:
            service = Service()
            service.service_args = ['--silent', '--log-level=3']
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            print("Браузер успешно инициализирован (способ 1)")
        except Exception as e1:
            last_error = e1
            print(f"Попытка 1 не удалась: {str(e1)[:100]}")
            
            # Попытка 2: Без явного Service
            try:
                print("Пробуем способ 2: без явного Service...")
                self.driver = webdriver.Chrome(options=chrome_options)
                print("Браузер успешно инициализирован (способ 2)")
            except Exception as e2:
                last_error = e2
                print(f"Попытка 2 не удалась: {str(e2)[:100]}")
                
                # Попытка 3: С минимальными опциями
                try:
                    print("Пробуем способ 3: с минимальными опциями...")
                    minimal_options = Options()
                    minimal_options.add_argument('--no-sandbox')
                    minimal_options.add_argument('--disable-dev-shm-usage')
                    minimal_options.add_argument('--disable-gpu')
                    self.driver = webdriver.Chrome(options=minimal_options)
                    print("Браузер успешно инициализирован (способ 3)")
                except Exception as e3:
                    last_error = e3
                    print(f"Попытка 3 не удалась: {str(e3)[:100]}")
                    
                    # Попытка 4: Очистка кеша и повторная попытка
                    try:
                        print("Пробуем способ 4: очистка кеша и повторная попытка...")
                        self._clear_selenium_cache()
                        time.sleep(2)  # Даем время на очистку
                        self.driver = webdriver.Chrome(options=chrome_options)
                        print("Браузер успешно инициализирован (способ 4)")
                    except Exception as e4:
                        last_error = e4
                        print(f"Попытка 4 не удалась: {str(e4)[:100]}")
                        raise Exception(f"Все попытки инициализации браузера не удались. Последняя ошибка: {last_error}")
        
        # Проверяем, что драйвер создан
        if not self.driver:
            print(f"\nКритическая ошибка при инициализации браузера: {last_error}")
            print("\nВозможные решения:")
            print("1. Убедитесь, что Google Chrome установлен и обновлен до последней версии")
            print("2. Обновите Selenium: pip install --upgrade selenium")
            print("3. Закройте все открытые окна Chrome и попробуйте снова")
            print("4. Удалите кеш Selenium вручную: удалите папку C:\\Users\\Yuriy\\.cache\\selenium")
            print("5. Перезагрузите компьютер и попробуйте снова")
            print("6. Проверьте антивирус - он может блокировать ChromeDriver")
            raise Exception("Не удалось инициализировать браузер. Проверьте установку Chrome.")
        
        self.driver.maximize_window()
        self.parser = HTMLParser(self.driver, self.log_level)
    
    def _wait_for_cloudflare(self):
        """
        Ожидание прохождения проверки CloudFlare вручную
        """
        print("Пожалуйста, пройдите проверку CloudFlare в браузере, если она появилась.")
        print("Нажмите Enter после того, как страница полностью загрузится...")
        input()
    
    def _save_ads_list(self, ads: List[Dict[str, str]]):
        """
        Сохранение списка объявлений в файл
        
        Args:
            ads: список объявлений для сохранения
        """
        if self.log_level == logging.DEBUG:
            try:
                # Создаем имя файла с временной меткой
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"ads_list_{timestamp}.json.debug"
                
                # Сохраняем в JSON формате
                with open(filename, 'w', encoding='utf-8') as f:
                    json.dump(ads, f, ensure_ascii=False, indent=2)
                
                print(f"Список из {len(ads)} объявлений сохранен в файл: {filename}")
                
                # Также сохраняем в текстовый файл для удобства просмотра только при уровне DEBUG
                if self.log_level <= logging.DEBUG:
                    txt_filename = f"ads_list_{timestamp}.txt.debug"
                    with open(txt_filename, 'w', encoding='utf-8') as f:
                        f.write(f"Список объявлений (всего: {len(ads)})\n")
                        f.write("=" * 80 + "\n\n")
                        for i, ad in enumerate(ads, 1):
                            f.write(f"{i}. URL: {ad.get('url', 'N/A')}\n")
                            f.write(f"   Title: {ad.get('title', 'N/A')}\n")
                            f.write(f"   PRO: {ad.get('pro', False)}\n")
                            f.write(f"   Категория: {ad.get('category', 'N/A')}\n")
                            f.write(f"   User URL: {ad.get('user_url', 'N/A')}\n")
                            f.write("\n")
                    
                    print(f"Текстовый список сохранен в файл: {txt_filename}")
            
            except Exception as e:
                print(f"Ошибка при сохранении списка объявлений: {e}")
    
    def _scroll_page_for_more_ads(self):
        """
        Прокрутка страницы для загрузки дополнительных объявлений
        """
        print("Прокручиваем страницу для загрузки новых объявлений...")
        # Прокручиваем вниз несколько раз
        for i in range(3):
            #self.driver.execute_script("window.scrollBy(0, document.body.scrollHeight);")
            #self.driver.execute_script("window.scrollBy(0, 800);")
            self.driver.find_element("tag name", "body").send_keys(Keys.PAGE_DOWN)
            time.sleep(2)  # Даем время на загрузку
        
        # # Прокручиваем немного вверх, чтобы активировать загрузку
        # self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        # time.sleep(2)
        
        # # Снова вниз
        # self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        # time.sleep(3)  # Даем время на загрузку новых объявлений
    
    def scrape_ads_list(self, scroll_first: bool = False, use_old_format: bool = False, page_already_open: bool = False) -> List[Dict[str, str]]:
        """
        Получение списка объявлений со стартовой страницы
        
        Args:
            scroll_first: если True, сначала прокручивает страницу перед парсингом
            use_old_format: если True, использует старый формат (LFAdTileHorizontal) без прокрутки
            page_already_open: если True, страница уже открыта и не нужно открывать ее снова
        
        Returns:
            Список словарей с данными объявлений (url, pro)
        """
        print(f"scroll_first:    {scroll_first}")
        print(f"use_old_format: {use_old_format}")
        print(f"page_already_open: {page_already_open}")

        if scroll_first:
            print(f"Прокручиваем страницу перед парсингом...")
            self._scroll_page_for_more_ads()
        elif not page_already_open:
            print(f"Открываем страницу: {self.start_url}")
            self.driver.get(self.start_url)
            
            # Даем время на загрузку и возможную проверку CloudFlare
            time.sleep(5)
            
            # Проверяем наличие проверки CloudFlare (только при первой загрузке)
            try:
                # Если есть проверка CloudFlare, ждем ручного прохождения
                if "challenge" in self.driver.current_url.lower() or "cloudflare" in self.driver.page_source.lower():
                    self._wait_for_cloudflare()
            except:
                pass
        
        # Парсим список объявлений
        if use_old_format:
            print("Используем старый формат парсинга (LFAdTileHorizontal, без прокрутки)...")
            ads = self.parser.parse_list_page_old_format()
        else:
            print("Используем новый формат парсинга (с прокруткой)...")
            #ads = self.parser.parse_list_page()
            ads = self.parser.parse_list_page_old_format()
        
        print(f"Найдено объявлений: {len(ads)}")
        # Удаляем дубли по url, но если встречается pro=True для одинаковых url, сохраняем только pro=True
        # Также приоритет отдаем объявлениям с заполненным атрибутом category
        unique_ads_dict = {}
        for ad in ads:
            url = ad.get('url')
            if not url:
                continue
            pro = ad.get('pro', False)
            category = ad.get('category')
            has_category = category and category.strip()  # Проверяем, что category заполнен
            if url not in unique_ads_dict:
                unique_ads_dict[url] = ad
            else:
                existing_ad = unique_ads_dict[url]
                existing_pro = existing_ad.get('pro', False)
                existing_category = existing_ad.get('category')
                existing_has_category = existing_category and existing_category.strip()
                
                # Если новый вариант pro=True, а старый pro=False - заменяем
                if pro and not existing_pro:
                    unique_ads_dict[url] = ad
                # Иначе, если у нового есть category, а у старого нет - заменяем
                elif has_category and not existing_has_category:
                    unique_ads_dict[url] = ad
                # Иначе, если у старого есть category, а у нового нет - оставляем старый
                # (ничего не делаем, unique_ads_dict[url] уже содержит правильное значение)
                # Иначе оставляем как есть
        ads = list(unique_ads_dict.values())
        print(f"Найдено уникальных объявлений: {len(ads)}")
        
        # Сохраняем список объявлений в файл
        if ads:
            self._save_ads_list(ads)
        
        return ads
    
    def scrape_ad(self, ad_info: Dict[str, str]) -> bool:
        """
        Скрапинг отдельного объявления
        
        Args:
            ad_info: словарь с информацией об объявлении (url, pro)
            
        Returns:
            True, если объявление успешно обработано, False иначе
        """
        url = ad_info.get('url')
        is_pro = ad_info.get('pro', False)
        user_url = ad_info.get('user_url')
        
        # Проверяем наличие в БД
        if self.db.ad_exists(url):
            print(f"Объявление уже есть в БД: {url}")
            return False
            
        # Обработка PRO объявлений
        if is_pro:
            # Если объявление PRO и такой user_url уже есть в БД
            if user_url and self.db.user_url_exists(user_url):
                print(f"PRO объявление этого продавца уже есть в БД: {url}")
                # Увеличиваем pro_cnt для всех записей с таким user_url
                if self.db.increment_pro_cnt(user_url):
                    print(f"Увеличен pro_cnt для user_url: {user_url}")
                return False
        
        print(f"Обрабатываем объявление: {url}")
        
        # Сохраняем текущую вкладку
        original_window = self.driver.current_window_handle
        original_windows = self.driver.window_handles
        new_window = None
        
        try:
            # Открываем новую вкладку
            self.driver.execute_script("window.open('');")
            # Ждем появления новой вкладки
            time.sleep(0.5)
            # Находим новую вкладку (та, которой не было в списке)
            new_windows = self.driver.window_handles
            new_window = [w for w in new_windows if w not in original_windows][0]
            
            # Переключаемся на новую вкладку
            self.driver.switch_to.window(new_window)
            
            # Открываем страницу объявления
            self.driver.get(url)
            time.sleep(3)  # Даем время на загрузку
            
            # Парсим данные объявления
            ad_data = self.parser.parse_ad_page()
            
            if not ad_data:
                print(f"Не удалось получить данные объявления: {url}")
                # Закрываем вкладку перед возвратом
                self.driver.close()
                # Возвращаемся к исходной вкладке
                self.driver.switch_to.window(original_window)
                return False
            
            # Добавляем pro из списка объявлений (если она была там)
            if 'pro' in ad_info:
                ad_data['pro'] = ad_info['pro']
            else:
                ad_data['pro'] = False

            # Добавляем категорию из списка объявлений (если она была там)
            if 'category' in ad_info:
                ad_data['category'] = ad_info['category']
            
            # Добавляем user_url из списка объявлений (если она была там)
            if 'user_url' in ad_info:
                ad_data['user_url'] = ad_info['user_url']
            else:
                ad_data['user_url'] = None
            
            is_phones = True # мы успешно нашли телефон в объявлении
            # Проверяем, что телефон найден 
            if 'phones' not in ad_data:
                print("телефон не распознан (-хх)")
                is_phones = False
            # Проверяем, что телефон распознан (не оканчивается на "xx")
            elif 'phones' in ad_data and isinstance(ad_data['phones'], str) and ad_data['phones'].strip().endswith('xx'):
                print("телефон не распознан (-хх)")
                is_phones = False

            if not is_phones:
                # Закрываем вкладку перед возвратом
                self.driver.close()
                # Возвращаемся к исходной вкладке
                self.driver.switch_to.window(original_window)
                return False
            
            '''# Добавляем username из списка объявлений (если она была там)
            if 'username' in ad_info:
                ad_data['username'] = ad_info['username']
            else:
                ad_data['username'] = None'''
            
            # Сохраняем результат перед закрытием вкладки
            result = False
            if self.db.insert_ad(ad_data):
                #print(f"Объявление успешно сохранено: {url}")
                print(f"Объявление успешно сохранено")
                self.ads_processed += 1  # Увеличиваем счетчик успешно обработанных объявлений
                result = True
            else:
                print(f"Не удалось сохранить объявление: {url}")
            
            # Закрываем вкладку
            self.driver.close()
            # Возвращаемся к исходной вкладке
            self.driver.switch_to.window(original_window)
            
            return result
        
        except Exception as e:
            print(f"Ошибка при обработке объявления {url}: {e}")
            # Убеждаемся, что вкладка закрыта и мы вернулись к исходной
            try:
                if new_window:
                    current_windows = self.driver.window_handles
                    if new_window in current_windows:
                        self.driver.switch_to.window(new_window)
                        self.driver.close()
                self.driver.switch_to.window(original_window)
            except:
                pass
            return False
    
    def run(self):
        """Запуск процесса скрапинга"""
        try:
            # Инициализируем браузер
            print("Инициализация браузера...")
            print("Примечание: предупреждения Chrome в консоли (GCM, SSL) не критичны и могут быть проигнорированы.")
            self._init_browser()
            
            # Обнуляем счетчики
            self.ads_processed = 0
            total_found = 0
            
            # Открываем стартовую страницу
            print(f"Открываем страницу: {self.start_url}")
            self.driver.get(self.start_url)
            
            # Даем время на загрузку и возможную проверку CloudFlare
            time.sleep(5)
            
            # Проверяем наличие проверки CloudFlare (только один раз в начале)
            try:
                if "challenge" in self.driver.current_url.lower() or "cloudflare" in self.driver.page_source.lower():
                    self._wait_for_cloudflare()
            except:
                pass
            
            # Цикл до достижения нужного количества обработанных объявлений
            while self.ads_processed < self.max_ads:

                self.iterations += 1
                print(f"\n{'='*60}")
                print(f"Итерация {self.iterations}")
                print(f"{'='*60}")
                print(f"Обработано объявлений: {self.ads_processed}")
                print(f"Целевое количество: {self.max_ads}")
                
                if self.iterations > self.max_iterations:
                    print(f"Достигнуто максимальное количество итераций: {self.max_iterations}")
                    break
                
                # Получаем список объявлений
                # На первой итерации используем старый формат без прокрутки
                # На последующих - новый формат с прокруткой
                ads_list = self.scrape_ads_list(
                    scroll_first=True, #(iteration > 1),
                    use_old_format=(self.iterations == 1),
                    page_already_open=(self.iterations == 1)  # На первой итерации страница уже открыта
                )
                print(f"Найдено объявлений на странице: {len(ads_list)}")
                total_found += len(ads_list)
                
                if not ads_list:
                    print("Не найдено объявлений для обработки. Прокручиваем страницу...")
                    self._scroll_page_for_more_ads()
                    continue
                
                # Обрабатываем объявления
                processed_in_iteration = 0
                for i, ad_info in enumerate(ads_list, 1):
                    # Проверяем, не достигли ли мы нужного количества
                    if self.ads_processed >= self.max_ads:
                        print(f"Достигнуто целевое количество объявлений: {self.ads_processed} >= {self.max_ads}")
                        break
                    
                    print(f"\n--- Обработка объявления {i}/{len(ads_list)} (обработано: {self.ads_processed}) ---")
                    
                    is_pro = ad_info.get('pro', False)
                    was_processed = self.scrape_ad(ad_info)
                    
                    if was_processed:
                        processed_in_iteration += 1
                    
                    # Задержка перед следующим объявлением: если was_processed
                    if was_processed and self.ads_processed < self.max_ads:
                        delay = random.randint(self.delay_min, self.delay_max)
                        print(f"Ожидание {delay} секунд перед следующим объявлением...")
                        time.sleep(delay)
                    else:
                        print("пропускаем задержку")
                
                print(f"\nВ этой итерации обработано объявлений: {processed_in_iteration}")
                print(f"Всего обработано объявлений: {self.ads_processed}")
                
                # Если обработали все объявления, но не достигли цели, прокручиваем страницу
                if self.ads_processed < self.max_ads:
                    print(f"Недостаточно объявлений ({self.ads_processed} < {self.max_ads}). Прокручиваем страницу для загрузки новых...")
                    self._scroll_page_for_more_ads()
            
            final_count = self.db.count_ads()
            print(f"\n{'='*60}")
            print(f"Обработка завершена. Найдено объявлений: {total_found}, сохранено: {self.ads_processed}")
            print(f"Всего объявлений в БД: {final_count}")
        
        except Exception as e:
            print(f"Критическая ошибка: {e}")
            import traceback
            traceback.print_exc()
        finally:
            self.cleanup()
    
    def cleanup(self):
        """Очистка ресурсов"""
        if self.driver:
            self.driver.quit()
        if self.db:
            self.db.close()

