from bs4 import BeautifulSoup
from typing import List, Dict, Optional, Any
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains
import re
import time
import logging
from datetime import datetime


class HTMLParser:
    """Класс для парсинга HTML страниц"""
    fileNo = 0  # глобальная переменная класса для отслеживания номера файла
    chrome_driver_error_no = 0 # глобальная переменная номера ошибки драйвера парсигна
    
    def __init__(self, driver: WebDriver, numeric_log_level: int):
        """
        Инициализация парсера
        
        Args:
            driver: экземпляр WebDriver Selenium
        """
        self.driver = driver
        cls = self.__class__
        cls.fileNo = 0
        # Настройка логирования
        logging.basicConfig(
            level=numeric_log_level,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)
        self.log_level = numeric_log_level
    
    def _save_ad_elements_before_bs(self, ad_elements: List[WebElement]):
        """
        Сохранение найденных элементов в текстовый файл перед парсингом BeautifulSoup
        
        Args:
            ad_elements: список элементов для сохранения
        """
        if self.log_level == logging.DEBUG:
            try:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"ad_elements_before_bs_{timestamp}.txt"
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(f"Найденные элементы (всего: {len(ad_elements)})\n")
                    f.write("=" * 80 + "\n\n")
                    for i, el in enumerate(ad_elements, 1):
                        try:
                            href = el.get_attribute("href")
                        except Exception:
                            href = "None"
                        try:
                            class_attr = el.get_attribute("class")
                        except Exception:
                            class_attr = "None"
                        try:
                            text = el.text
                        except Exception:
                            text = "None"
                        f.write(f"{i}. class: {class_attr} | href: {href} | text: {text[:80]}\n")
                    print(f"Список ad_elements сохранен в файл: {filename}")
            except Exception as ef:
                print(f"Ошибка при сохранении ad_elements в файл: {ef}")

    def _save_ads_before_bs(self, ads: List[Dict[str, str]]):
        """
        Сохранение найденных объявлений в текстовый файл перед парсингом BeautifulSoup
        
        Args:
            ads: список объявлений для сохранения
        """
        if self.log_level == logging.DEBUG:
            try:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"ads_before_bs_{timestamp}.txt.debug"
                
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(f"Объявления, найденные через Selenium (всего: {len(ads)})\n")
                    f.write("=" * 80 + "\n\n")
                    for i, ad in enumerate(ads, 1):
                        f.write(f"{i}. URL: {ad.get('url', 'N/A')}\n")
                        f.write(f"   Title: {ad.get('title', 'N/A')}\n")
                        f.write(f"   PRO: {ad.get('pro', False)}\n")
                        f.write(f"   Категория: {ad.get('category', 'N/A')}\n")
                        f.write(f"   User URL: {ad.get('user_url', 'N/A')}\n")
                        f.write("\n")
                
                print(f"\nСписок объявлений сохранен в файл перед BeautifulSoup: {filename}")
            
            except Exception as e:
                print(f"Ошибка при сохранении объявлений перед BeautifulSoup: {e}")
    
    def _save_element_html(self, element: WebElement):
        """
        Сохранение HTML элемента в текстовый файл
        
        Args:
            element: элемент для сохранения
        """
        cls = self.__class__
        outer_html = ""
        inner_html = ""
        try:
            outer_html = element.get_attribute("outerHTML")
            inner_html = element.get_attribute("innerHTML")
        except Exception:
            outer_html = "None"
            inner_html = "None"
        if outer_html == "None" or inner_html == "None":
            print("outer_html или inner_html равен None")
        else: 
            try:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"element_html_{timestamp}_{cls.fileNo}.txt"
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write("=== outerHTML ===\n")
                    f.write(outer_html)
                    f.write("\n\n=== innerHTML ===\n")
                    f.write(inner_html)
                print(f"HTML элемента сохранен в файл: {filename}")
                cls.fileNo += 1
                #print("Нажмите ENTER для продолжения...")
                #input()
            except Exception as e:
                print(f"Ошибка при сохранении HTML элемента: {e}")
    
    def _get_user_url_from_hover(self, ad_element: WebElement) -> Optional[str]:
        """
        Получение URL продавца при наведении мыши на элемент с классом 
        LFAdTileHorizontalHeader_adTileHorizontalHeaderLinkUser__1UDyj
        
        Args:
            ad_element: элемент объявления, в котором нужно найти ссылку продавца
            
        Returns:
            URL продавца или None, если не удалось получить
        """
        try:
            # Ищем элемент с классом LFAdTileHorizontalHeader_adTileHorizontalHeaderLinkUser__1UDyj
            user_link_elem = None
            try:
                user_link_elem = ad_element.find_element(
                    By.CSS_SELECTOR, 
                    "[class*='LFAdTileHorizontalHeader_adTileHorizontalHeaderLinkUser__1UDyj']"
                )
            except:
                # Пробуем найти вложенный элемент с классом LFCaption
                try:
                    # Ищем элемент, который содержит все три класса
                    caption_elem = ad_element.find_element(
                        By.XPATH,
                        ".//*[contains(@class, 'LFCaption') and contains(@class, 'LFCaption_LFCaption__Q4aKz') and contains(@class, 'LFCaption_size-12__J5Ipd')]"
                    )
                    # Ищем родительский элемент-ссылку
                    user_link_elem = caption_elem.find_element(By.XPATH, "./ancestor::a[1]")
                except:
                    # Пробуем найти элемент с классом LFCaption без всех условий
                    try:
                        caption_elem = ad_element.find_element(
                            By.CSS_SELECTOR,
                            "[class*='LFCaption']"
                        )
                        # Ищем родительский элемент-ссылку
                        user_link_elem = caption_elem.find_element(By.XPATH, "./ancestor::a[1]")
                    except:
                        pass
            
            if not user_link_elem:
                return None
            
            # Наводим мышь на элемент
            actions = ActionChains(self.driver)
            actions.move_to_element(user_link_elem).perform()
            
            # Даем время на появление подсказки/ссылки
            time.sleep(0.5)
            
            # Пробуем получить href напрямую из элемента
            user_url = user_link_elem.get_attribute('href')
            if user_url:
                if not user_url.startswith('http'):
                    user_url = 'https://lalafo.kg' + user_url
                return user_url
            
            # Пробуем получить из атрибута title (может содержать URL при наведении)
            title_attr = user_link_elem.get_attribute('title')
            if title_attr and ('/profile/' in title_attr or 'lalafo.kg' in title_attr):
                # Извлекаем URL из title, если он там есть
                url_match = re.search(r'https?://[^\s]+|/profile/[^\s]+', title_attr)
                if url_match:
                    user_url = url_match.group()
                    if not user_url.startswith('http'):
                        user_url = 'https://lalafo.kg' + user_url
                    return user_url
            
            # Если href нет, ищем в появившемся элементе после наведения
            # Пробуем найти ссылку в появившемся тултипе или подсказке
            try:
                # Ищем ссылку на профиль в появившихся элементах (всплывающий тултип)
                # Сначала ищем в родительском элементе объявления
                profile_link = ad_element.find_element(
                    By.CSS_SELECTOR,
                    "a[href*='/profile/']"
                )
                user_url = profile_link.get_attribute('href')
                if user_url:
                    if not user_url.startswith('http'):
                        user_url = 'https://lalafo.kg' + user_url
                    return user_url
            except:
                try:
                    # Пробуем найти на всей странице (всплывающий элемент)
                    profile_link = self.driver.find_element(
                        By.CSS_SELECTOR,
                        "a[href*='/profile/']"
                    )
                    user_url = profile_link.get_attribute('href')
                    if user_url:
                        if not user_url.startswith('http'):
                            user_url = 'https://lalafo.kg' + user_url
                        return user_url
                except:
                    pass
            
            # Пробуем получить из data-атрибутов или других атрибутов
            user_url = user_link_elem.get_attribute('data-href') or \
                      user_link_elem.get_attribute('data-url') or \
                      user_link_elem.get_attribute('data-link')
            
            if user_url:
                if not user_url.startswith('http'):
                    user_url = 'https://lalafo.kg' + user_url
                return user_url
            
            return None
            
        except Exception as e:
            print(f"Ошибка при получении user_url при наведении: {e}")
            return None
    
    def parse_list_page_old_format(self) -> List[Dict[str, str]]:
        """
        Парсинг страницы со списком объявлений в старом формате (LFAdTileHorizontal)
        Без прокрутки, для первой страницы
        
        Returns:
            Список словарей с данными объявлений (url, pro, category)
        """
        cls = self.__class__
        ads = []
        try:
            # Ждем загрузки страницы
            time.sleep(3)  # Даем время на загрузку динамического контента
            
            for i in range(3):
                #self.driver.execute_script("window.scrollBy(0, window.innerHeight);")
                #self.driver.execute_script("window.scrollBy(0, 500);")
                self.driver.find_element("tag name", "body").send_keys(Keys.PAGE_DOWN)

            # Ждем загрузки React-компонентов
            print("Ожидаем загрузки объявлений (старый формат, без прокрутки)...")
            try:
                WebDriverWait(self.driver, 20).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "[class*='ReactVirtualized__Grid']"))
                )
            except:
                pass
            
            # Даем дополнительное время на рендеринг
            time.sleep(5)
            
            # Ищем объявления в старом формате через Selenium
            print("Ищем объявления в старом формате (LFAdTileHorizontal)...")
            ad_elements = []
            
            # Сохраняем всю страницу в HTML файл
            print(self.log_level, logging.DEBUG)
            if self.log_level == logging.DEBUG:
                try:
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    filename = f"page_{timestamp}.html"
                    page_source = self.driver.page_source
                    with open(filename, 'w', encoding='utf-8') as f:
                        f.write(page_source)
                    print(f"HTML страницы сохранен в файл: {filename}")
                except Exception as e:
                    print(f"Ошибка при сохранении HTML страницы: {e}")

            try:
                ad_elements = self.driver.find_elements(By.CSS_SELECTOR, "[class*='LFAdTileHorizontal']")
                print(f"Найдено элементов LFAdTileHorizontal: {len(ad_elements)}")
            except Exception as e:
                print(f"Ошибка при поиске LFAdTileHorizontal: {e}")
            
            # Если нашли через Selenium, используем их
            if ad_elements:
                # Сохраняем найденные элементы в файл для отладки
                self._save_ad_elements_before_bs(ad_elements)
                
                print(f"Обрабатываем {len(ad_elements)} объявлений (старый формат)...")
                process_num = 0
                for ad_element in ad_elements:
                    process_num += 1
                    if process_num % 10 == 0:
                        print(".", end='', flush=True)
                    try:
                        ad_data = {}
                        
                        if self.log_level == logging.DEBUG:
                            self._save_element_html(ad_element)
                        
                        # Получаем URL объявления
                        url = None
                        if ad_element.tag_name == 'a':
                            url = ad_element.get_attribute('href')
                        else:
                            # Ищем ссылку внутри элемента
                            try:
                                link_elem = ad_element.find_element(By.CSS_SELECTOR, "a[href*='/bishkek/']")
                                url = link_elem.get_attribute('href')
                            except:
                                try:
                                    link_elem = ad_element.find_element(By.TAG_NAME, "a")
                                    url = link_elem.get_attribute('href')
                                except:
                                    pass
                        #print(f"url: {url}")

                        # Проверяем, что это ссылка на объявление (не категорию)
                        if url:
                            if not url.startswith('http'):
                                url = 'https://lalafo.kg' + url
                                #print("-1-")
                            if re.match(r'.*\/bishkek\/[^/]+\/.*-id-\d+', url):
                                ad_data['url'] = url
                            else:
                                #print("-2-")
                                continue
                        else:
                            #print("-3-")
                            continue
                        #print(f"ad_data['url']: {ad_data['url']}")
                        
                        # Проверяем наличие PRO статуса (старый формат)
                        try:
                            pro_elem = ad_element.find_elements(By.CSS_SELECTOR, "[class*='adTileHorizontalHeaderLinkUser']")
                            ad_data['pro'] = len(pro_elem) > 0
                        except:
                            ad_data['pro'] = False
                        #print(f"ad_data['pro']: {ad_data['pro']}")
                        
                        # Получаем user_url для PRO объявлений
                        if ad_data.get('pro', False):
                            user_url = self._get_user_url_from_hover(ad_element)
                            ad_data['user_url'] = user_url
                        else:
                            ad_data['user_url'] = None
                        
                        # Получаем категорию из контейнера LFAdTileHorizontal_adTileHorizontalContentContainer__Id2o4
                        try:
                            container = ad_element.find_element(By.CSS_SELECTOR, "[class*='LFAdTileHorizontal_adTileHorizontalContentContainer__Id2o4']")
                            category_elem = container.find_element(By.CSS_SELECTOR, "[class*='adTileHorizontalHeaderDescription']")
                            ad_data['category'] = category_elem.text.strip()
                        except:
                            # Если не нашли через контейнер, пробуем напрямую
                            try:
                                category_elem = ad_element.find_element(By.CSS_SELECTOR, "[class*='adTileHorizontalHeaderDescription']")
                                ad_data['category'] = category_elem.text.strip()
                            except:
                                ad_data['category'] = None
                        #print(f"ad_data['category']: {ad_data['category']}")
                        #print("--------------------------------")
                        ads.append(ad_data)
                    except Exception as e:
                        if cls.chrome_driver_error_no < 1:
                            cls.chrome_driver_error_no += 1
                            #print(f"Ошибка при обработке элемента: {e}")
                            print(f"chromedriver - ошибка при обработке элемента")
                            self._save_element_html(ad_element)
                        else:
                            #print(f"chromedriver - ошибка при обработке элемента")
                            print("x",end='',flush=True)
                        continue
            
            print("\n")
            # Сохраняем найденные объявления в текстовый файл
            if ads:
                self._save_ads_before_bs(ads)
            
        except Exception as e:
            print(f"Ошибка при парсинге страницы списка (старый формат): {e}")
            import traceback
            traceback.print_exc()
        
        return ads
    
    def parse_list_page(self) -> List[Dict[str, str]]:
        """
        Парсинг страницы со списком объявлений (новый формат после прокрутки)
        
        Returns:
            Список словарей с данными объявлений (url, pro, title, category)
        """
        ads = []
        try:
            # Ждем загрузки страницы
            time.sleep(3)  # Даем время на загрузку динамического контента
            
            # Прокручиваем страницу вниз для загрузки объявлений
            print("Прокручиваем страницу для загрузки объявлений...")
            for i in range(5):
                #self.driver.execute_script("window.scrollBy(0, window.innerHeight);") #прокрутка от текущей позиции
                #self.driver.execute_script("window.scrollBy(0, 500);")
                self.driver.find_element("tag name", "body").send_keys(Keys.PAGE_DOWN)
                time.sleep(2)            
            
            # Ждем загрузки React-компонентов
            print("Ожидаем загрузки объявлений...")
            try:
                WebDriverWait(self.driver, 20).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "[class*='ReactVirtualized__Grid']"))
                )
            except:
                pass
            
            # Даем дополнительное время на рендеринг
            time.sleep(5)
            
            # Пробуем найти объявления через Selenium
            print("Ищем объявления через Selenium...")
            ad_elements = []
            
            # Вариант 1: Ищем по классу LFAdTile_lfAdTileLink__JXQ_j (новый формат)
            try:
                ad_elements = self.driver.find_elements(By.CSS_SELECTOR, "[class*='LFAdTile_lfAdTileLink__JXQ_j']")
                print(f"Вариант 1: Найдено элементов LFAdTile_lfAdTileLink__JXQ_j: {len(ad_elements)}")
            except Exception as e:
                print(f"Ошибка при варианте 1: {e}")
            
            # Вариант 2: Ищем все ссылки внутри ReactVirtualized__Grid
            if not ad_elements:
                try:
                    grid = self.driver.find_element(By.CSS_SELECTOR, "[class*='ReactVirtualized__Grid']")
                    ad_elements = grid.find_elements(By.CSS_SELECTOR, "a[href*='/bishkek/']")
                    print(f"Вариант 2: Найдено ссылок в Grid: {len(ad_elements)}")
                except Exception as e:
                    print(f"Ошибка при варианте 2: {e}")
            
            # Вариант 3: Ищем все ссылки на странице с паттерном /bishkek/категория/число
            if not ad_elements:
                try:
                    all_links = self.driver.find_elements(By.CSS_SELECTOR, "a[href*='/bishkek/']")
                    # Фильтруем ссылки на объявления (исключаем категории)
                    for link in all_links:
                        href = link.get_attribute('href')
                        if href and re.match(r'.*\/bishkek\/[^/]+\/.*-id-\d+', href):
                            ad_elements.append(link)
                    print(f"Вариант 3: Найдено ссылок на объявления: {len(ad_elements)}")
                except Exception as e:
                    print(f"Ошибка при варианте 3: {e}")
            
            # Вариант 3: Ищем все ссылки внутри ReactVirtualized__Grid
            if not ad_elements:
                try:
                    grid = self.driver.find_element(By.CSS_SELECTOR, "[class*='ReactVirtualized__Grid']")
                    ad_elements = grid.find_elements(By.CSS_SELECTOR, "a[href*='/bishkek/']")
                    print(f"Вариант 3: Найдено ссылок в Grid: {len(ad_elements)}")
                except Exception as e:
                    print(f"Ошибка при варианте 3: {e}")
            
            # Вариант 4: Ищем все ссылки на странице с паттерном /bishkek/категория/число
            if not ad_elements:
                try:
                    all_links = self.driver.find_elements(By.CSS_SELECTOR, "a[href*='/bishkek/']")
                    # Фильтруем ссылки на объявления (исключаем категории)
                    for link in all_links:
                        href = link.get_attribute('href')
                        if href and re.match(r'.*\/bishkek\/[^/]+\/.*-id-\d+', href):
                            ad_elements.append(link)
                    print(f"Вариант 4: Найдено ссылок на объявления: {len(ad_elements)}")
                except Exception as e:
                    print(f"Ошибка при варианте 4: {e}")
            
            # Если нашли через Selenium, используем их
            if ad_elements:
                # Сохраняем найденные элементы в файл для отладки
                self._save_ad_elements_before_bs(ad_elements)

                print(f"Обрабатываем {len(ad_elements)} объявлений...")
                for ad_element in ad_elements:
                    try:
                        ad_data = {}
                        
                        # Проверяем, является ли элемент ссылкой с классом LFAdTile_lfAdTileLink__JXQ_j
                        is_new_format = False
                        if ad_element.tag_name == 'a':
                            class_attr = ad_element.get_attribute('class') or ''
                            if 'LFAdTile_lfAdTileLink__JXQ_j' in class_attr:
                                is_new_format = True
                        
                        # Получаем URL и title из элемента LFAdTile_lfAdTileLink__JXQ_j
                        url = None
                        title = None
                        
                        if is_new_format:
                            # Новый формат: элемент сам является ссылкой
                            url = ad_element.get_attribute('href')
                            title = ad_element.get_attribute('title')
                            if not title:
                                title = ad_element.text.strip()
                        else:
                            # Старый формат или поиск внутри элемента
                            if ad_element.tag_name == 'a':
                                url = ad_element.get_attribute('href')
                            else:
                                # Ищем ссылку внутри элемента
                                try:
                                    link_elem = ad_element.find_element(By.CSS_SELECTOR, "[class*='LFAdTile_lfAdTileLink__JXQ_j']")
                                    url = link_elem.get_attribute('href')
                                    title = link_elem.get_attribute('title')
                                    if not title:
                                        title = link_elem.text.strip()
                                except:
                                    try:
                                        link_elem = ad_element.find_element(By.CSS_SELECTOR, "a[href*='/bishkek/']")
                                        url = link_elem.get_attribute('href')
                                    except:

                                        try:
                                            link_elem = ad_element.find_element(By.TAG_NAME, "a")
                                            url = link_elem.get_attribute('href')
                                        except:
                                            pass
                        
                        # Проверяем, что это ссылка на объявление (не категорию)
                        if url:
                            if not url.startswith('http'):
                                url = 'https://lalafo.kg' + url
                            if re.match(r'.*\/bishkek\/[^/]+\/.*-id-\d+', url):
                                ad_data['url'] = url
                                ad_data['title'] = title
                            else:
                                continue
                        else:
                            continue
                        
                        # Проверяем наличие PRO статуса через LFUserAvatar_proLabel__SM0gR
                        try:
                            # Ищем PRO метку в родительском элементе или рядом
                            if is_new_format:
                                # Для нового формата ищем в родительском article
                                parent = ad_element.find_element(By.XPATH, "./ancestor::article[1]")
                                pro_elem = parent.find_elements(By.CSS_SELECTOR, "[class*='LFUserAvatar_proLabel__SM0gR']")
                            else:
                                # Для старого формата ищем в элементе
                                pro_elem = ad_element.find_elements(By.CSS_SELECTOR, "[class*='LFUserAvatar_proLabel__SM0gR']")
                                if not pro_elem:
                                    # Пробуем найти в родительском элементе
                                    try:
                                        parent = ad_element.find_element(By.XPATH, "./ancestor::*[contains(@class, 'LFAdTile')][1]")
                                        pro_elem = parent.find_elements(By.CSS_SELECTOR, "[class*='LFUserAvatar_proLabel__SM0gR']")
                                    except:
                                        pass
                            
                            ad_data['pro'] = len(pro_elem) > 0
                        except:
                            # Если не нашли новый формат, пробуем старый
                            try:
                                pro_elem = ad_element.find_elements(By.CSS_SELECTOR, "[class*='adTileHorizontalHeaderLinkUser']")
                                ad_data['pro'] = len(pro_elem) > 0
                            except:
                                ad_data['pro'] = False
                        
                        # Получаем user_url для PRO объявлений
                        if ad_data.get('pro', False):
                            # Для нового формата ищем родительский элемент article
                            try:
                                if is_new_format:
                                    parent = ad_element.find_element(By.XPATH, "./ancestor::article[1]")
                                    user_url = self._get_user_url_from_hover(parent)
                                else:
                                    user_url = self._get_user_url_from_hover(ad_element)
                                ad_data['user_url'] = user_url
                            except:
                                ad_data['user_url'] = None
                        else:
                            ad_data['user_url'] = None
                        
                        # Получаем категорию из контейнера LFAdTileHorizontal_adTileHorizontalContentContainer__Id2o4
                        try:
                            if is_new_format:
                                # Для нового формата ищем категорию в родительском элементе
                                parent = ad_element.find_element(By.XPATH, "./ancestor::article[1]")
                                container = parent.find_element(By.CSS_SELECTOR, "[class*='LFAdTileHorizontal_adTileHorizontalContentContainer__Id2o4']")
                                category_elem = container.find_element(By.CSS_SELECTOR, "[class*='adTileHorizontalHeaderDescription']")
                                ad_data['category'] = category_elem.text.strip()
                            else:
                                # Старый формат
                                container = ad_element.find_element(By.CSS_SELECTOR, "[class*='LFAdTileHorizontal_adTileHorizontalContentContainer__Id2o4']")
                                category_elem = container.find_element(By.CSS_SELECTOR, "[class*='adTileHorizontalHeaderDescription']")
                                ad_data['category'] = category_elem.text.strip()
                        except:
                            # Если не нашли через контейнер, пробуем напрямую
                            try:
                                category_elem = ad_element.find_element(By.CSS_SELECTOR, "[class*='adTileHorizontalHeaderDescription']")
                                ad_data['category'] = category_elem.text.strip()
                            except:
                                ad_data['category'] = None
                        
                        ads.append(ad_data)
                    except Exception as e:
                        print(f"Ошибка при обработке элемента: {e}")
                        continue
            
            # Сохраняем найденные объявления в текстовый файл перед парсингом BeautifulSoup
            if ads:
                self._save_ads_before_bs(ads)
            
            # Если не нашли через Selenium, пробуем через BeautifulSoup
            if not ads:
                print("Пробуем парсинг через BeautifulSoup...")
                html = self.driver.page_source
                soup = BeautifulSoup(html, 'lxml')
                
                # Пробуем разные варианты поиска
                # Вариант 1: ищем ссылки с классом LFAdTile_lfAdTileLink__JXQ_j (новый формат)
                ad_links = soup.find_all('a', class_=lambda x: x and 'LFAdTile_lfAdTileLink__JXQ_j' in str(x))
                
                # Вариант 2: ищем article с классом LFAdTile
                if not ad_links:
                    ad_tiles = soup.find_all('article', class_=lambda x: x and 'LFAdTile' in str(x))
                    for ad_tile in ad_tiles:
                        link_elem = ad_tile.find('a', class_=lambda x: x and 'LFAdTile_lfAdTileLink__JXQ_j' in str(x))
                        if link_elem:
                            ad_links.append(link_elem)
                
                # Вариант 3: по полному классу LFAdTileHorizontal (старый формат)
                if not ad_links:
                    ad_tiles = soup.find_all('div', class_=lambda x: x and 'LFAdTileHorizontal_adTileHorizontal__aGHpj' in str(x))
                    for ad_tile in ad_tiles:
                        link_elem = ad_tile.find('a', href=lambda x: x and '/bishkek/' in str(x))
                        if link_elem:
                            ad_links.append(link_elem)
                
                # Вариант 4: по частичному совпадению LFAdTileHorizontal
                if not ad_links:
                    ad_tiles = soup.find_all('div', class_=lambda x: x and 'LFAdTileHorizontal' in str(x))
                    for ad_tile in ad_tiles:
                        link_elem = ad_tile.find('a', href=lambda x: x and '/bishkek/' in str(x))
                        if link_elem:
                            ad_links.append(link_elem)
                
                # Вариант 5: ищем по ссылкам на объявления
                if not ad_links:
                    links = soup.find_all('a', href=lambda x: x and '/bishkek/' in str(x) and x.startswith('/'))
                    print(f"Найдено ссылок на объявления: {len(links)}")
                    # Фильтруем только ссылки на объявления (не категории)
                    for link in links[:50]:  # Ограничиваем первыми 50
                        href = link.get('href')
                        if href and re.match(r'.*\/bishkek\/[^/]+\/.*-id-\d+', href):
                            ad_links.append(link)
                
                # Обрабатываем найденные ссылки
                for link_elem in ad_links:
                    ad_data = {}
                    
                    # Получаем URL и title из ссылки
                    url = link_elem.get('href')
                    if not url:
                        continue
                    
                    if not url.startswith('http'):
                        url = 'https://lalafo.kg' + url
                    
                    # Проверяем, что это ссылка на объявление (не категорию)
                    if not re.match(r'.*\/bishkek\/[^/]+\/.*-id-\d+', url):
                        continue
                    
                    ad_data['url'] = url
                    
                    # Получаем title из атрибута или текста
                    title = link_elem.get('title')
                    if not title:
                        title = link_elem.get_text(strip=True)
                    ad_data['title'] = title
                    
                    # Проверяем наличие PRO статуса через LFUserAvatar_proLabel__SM0gR
                    # Ищем в родительском article
                    parent_article = link_elem.find_parent('article')
                    if parent_article:
                        pro_elem = parent_article.find('span', class_=lambda x: x and 'LFUserAvatar_proLabel__SM0gR' in str(x))
                        ad_data['pro'] = pro_elem is not None
                    else:
                        # Если не нашли article, ищем в других родительских элементах
                        pro_elem = link_elem.find_parent().find('span', class_=lambda x: x and 'LFUserAvatar_proLabel__SM0gR' in str(x))
                        if not pro_elem:
                            # Пробуем старый формат
                            pro_elem = link_elem.find_parent().find('a', class_=lambda x: x and 'adTileHorizontalHeaderLinkUser' in str(x))
                        ad_data['pro'] = pro_elem is not None
                    
                    # Получаем user_url для PRO объявлений через Selenium
                    if ad_data.get('pro', False):
                        try:
                            # Находим соответствующий элемент через Selenium по URL
                            ad_url = ad_data.get('url')
                            if ad_url:
                                # Ищем элемент объявления на странице через Selenium
                                try:
                                    # Извлекаем относительный путь из URL
                                    href_path = link_elem.get('href')
                                    if href_path:
                                        # Экранируем кавычки для XPath
                                        href_path_escaped = href_path.replace("'", "\\'")
                                        # Пробуем найти через родительский article
                                        if parent_article:
                                            # Находим элемент через XPath с contains для частичного совпадения
                                            try:
                                                ad_selenium_elem = self.driver.find_element(
                                                    By.XPATH,
                                                    f"//a[contains(@href, '{href_path_escaped}')]/ancestor::article[1]"
                                                )
                                            except:
                                                # Пробуем точное совпадение
                                                ad_selenium_elem = self.driver.find_element(
                                                    By.XPATH,
                                                    f"//a[@href='{href_path_escaped}']/ancestor::article[1]"
                                                )
                                        else:
                                            try:
                                                ad_selenium_elem = self.driver.find_element(
                                                    By.XPATH,
                                                    f"//a[contains(@href, '{href_path_escaped}')]"
                                                )
                                            except:
                                                ad_selenium_elem = self.driver.find_element(
                                                    By.XPATH,
                                                    f"//a[@href='{href_path_escaped}']"
                                                )
                                        user_url = self._get_user_url_from_hover(ad_selenium_elem)
                                        ad_data['user_url'] = user_url
                                    else:
                                        ad_data['user_url'] = None
                                except Exception as e:
                                    print(f"Не удалось найти элемент для получения user_url: {e}")
                                    ad_data['user_url'] = None
                            else:
                                ad_data['user_url'] = None
                        except Exception as e:
                            print(f"Ошибка при получении user_url: {e}")
                            ad_data['user_url'] = None
                    else:
                        ad_data['user_url'] = None
                    
                    # Получаем категорию из контейнера LFAdTileHorizontal_adTileHorizontalContentContainer__Id2o4
                    if parent_article:
                        container = parent_article.find('div', class_=lambda x: x and 'LFAdTileHorizontal_adTileHorizontalContentContainer__Id2o4' in str(x))
                        if container:
                            category_elem = container.find('div', class_=lambda x: x and 'adTileHorizontalHeaderDescription' in str(x))
                            if category_elem:
                                ad_data['category'] = category_elem.get_text(strip=True)
                            else:
                                ad_data['category'] = None
                        else:
                            # Если не нашли через контейнер, пробуем напрямую
                            category_elem = parent_article.find('div', class_=lambda x: x and 'adTileHorizontalHeaderDescription' in str(x))
                            if category_elem:
                                ad_data['category'] = category_elem.get_text(strip=True)
                            else:
                                ad_data['category'] = None
                    else:
                        ad_data['category'] = None
                    
                    ads.append(ad_data)
            
            # Удаляем дубликаты по URL
            seen_urls = set()
            unique_ads = []
            for ad in ads:
                if ad['url'] not in seen_urls:
                    seen_urls.add(ad['url'])
                    unique_ads.append(ad)
            
            ads = unique_ads
            print(f"Найдено уникальных объявлений: {len(ads)}")
            
        except Exception as e:
            print(f"Ошибка при парсинге страницы списка: {e}")
            import traceback
            traceback.print_exc()
        
        return ads
    
    def parse_ad_page(self) -> Optional[Dict[str, Any]]:
        """
        Парсинг страницы отдельного объявления
        
        Returns:
            Словарь с данными объявления или None в случае ошибки
        """
        ad_data = {}
        
        try:
            # Ждем загрузки страницы
            WebDriverWait(self.driver, 20).until(
                EC.presence_of_element_located((By.CLASS_NAME, "AdDetailAsideInfo_adDetailAsideInfoContainer__zNtzv"))
            )
            
            html = self.driver.page_source
            soup = BeautifulSoup(html, 'lxml')
            
            # Получаем URL текущей страницы
            ad_data['url'] = self.driver.current_url
            
            # Получаем lalafo_id
            lalafo_id_elem = soup.find('span', class_=lambda x: x and 'AdDetailDateInfo_adDetailMetaId__J6d8j' in x)
            if lalafo_id_elem:
                ad_data['lalafo_id'] = lalafo_id_elem.get_text(strip=True)
            else:
                ad_data['lalafo_id'] = None
            
            # Получаем название объявления
            title_elem = soup.find('div', class_=lambda x: x and 'AdDetailTitle_adDetailTitleContainer___MbF7' in x)
            if title_elem:
                ad_data['title'] = title_elem.get_text(strip=True)
            else:
                ad_data['title'] = None
            
            # Получаем город
            # Сначала находим родительский контейнер с классом AdDetailMap_adDetailMapContainer__87WZ9
            map_container = soup.find('div', class_=lambda x: x and isinstance(x, (list, tuple)) and 
                                     'AdDetailMap_adDetailMapContainer__87WZ9' in x)
            if map_container:
                # Внутри контейнера ищем элемент с классом "LFParagraph LFParagraph_LFParagraph__7Blf1 LFParagraph_size-16__SrXOu LFParagraph_weight-400__HS327"
                required_classes = [
                    'LFParagraph',
                    'LFParagraph_LFParagraph__7Blf1',
                    'LFParagraph_size-16__SrXOu',
                    'LFParagraph_weight-400__HS327'
                ]
                city_elem = map_container.find('p', class_=lambda x: x and isinstance(x, (list, tuple)) and 
                                              all(cls in x for cls in required_classes))
                if city_elem:
                    ad_data['city'] = city_elem.get_text(strip=True)
                else:
                    ad_data['city'] = None
            else:
                ad_data['city'] = None
            
            # Получаем описание
            desc_elems = soup.find_all('span', class_=lambda x: x and 'AdDetailDescription_adDetailDescription__26FAe' in x)
            if desc_elems:
                description_parts = [elem.get_text(strip=True) for elem in desc_elems]
                ad_data['description'] = ' '.join(description_parts)
            else:
                ad_data['description'] = None
            
            # Получаем цену и валюту
            price_container = soup.find('div', class_=lambda x: x and 'AdDetailPrice_adDetailPriceContainer__ZmxD6' in x)
            if price_container:
                price_text = price_container.get_text(strip=True)
                # Извлекаем число (цену)
                price_match = re.search(r'[\d\s]+', price_text.replace(' ', ''))
                if price_match:
                    try:
                        ad_data['price'] = float(price_match.group().replace(' ', ''))
                    except ValueError:
                        ad_data['price'] = None
                else:
                    ad_data['price'] = None
                
                # Извлекаем валюту (3-буквенный код)
                currency_match = re.search(r'[A-Z]{3}', price_text)
                if currency_match:
                    ad_data['currency'] = currency_match.group()
                else:
                    ad_data['currency'] = None
            else:
                ad_data['price'] = None
                ad_data['currency'] = None
            
            # Получаем имя продавца
            username_elem = soup.find('span', class_=lambda x: x and 'LFUserAvatar_userNameText__hVTqv' in x)
            if username_elem:
                ad_data['username'] = username_elem.get_text(strip=True)
            else:
                ad_data['username'] = None
            
            # Получаем URL продавца
            user_link = soup.find('a', href=lambda x: x and '/profile/' in x)
            if user_link:
                user_url = user_link.get('href')
                if not user_url.startswith('http'):
                    user_url = 'https://lalafo.kg' + user_url
                ad_data['user_url'] = user_url
            else:
                ad_data['user_url'] = None
            
            # Проверяем PRO статус продавца
            pro_elem = soup.find('a', class_=lambda x: x and 'LFAdTileHorizontalHeader_adTileHorizontalHeaderLinkUser__1UDyj' in x)
            ad_data['pro'] = pro_elem is not None
            
            # Получаем телефоны
            phones = self._get_phones()
            ad_data['phones'] = phones
            
        except Exception as e:
            print(f"Ошибка при парсинге страницы объявления: {e}")
            return None
        
        return ad_data
    
    def _get_phones(self) -> str:
        """
        Получение телефонов с объявления
        
        Returns:
            Строка с телефонами, разделенными запятыми
        """
        phones = []
        try:
            # Ищем кнопку "Показать телефон"
            show_button = self.driver.find_elements(By.CLASS_NAME, "show-button")
            
            if show_button:
                # Нажимаем на кнопку
                self.driver.execute_script("arguments[0].click();", show_button[0])
                
                # Ждем появления телефонов
                WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.CLASS_NAME, "phone-item"))
                )
                
                # Получаем HTML после клика
                html = self.driver.page_source
                soup = BeautifulSoup(html, 'lxml')
                
                # Находим все телефоны
                phone_elems = soup.find_all('div', class_='phone-item')
                for phone_elem in phone_elems:
                    phone_text = phone_elem.get_text(strip=True)
                    if phone_text:
                        phones.append(phone_text)
        
        except Exception as e:
            print(f"Ошибка при получении телефонов: {e}")
        
        return ', '.join(phones) if phones else None

