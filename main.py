import argparse
import configparser
import time
from datetime import datetime
from scraper import Scraper


def parse_args():
    """Парсинг аргументов командной строки"""
    parser = argparse.ArgumentParser(
        description='Скрапер объявлений Lalafo.kg',
        formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )
    parser.add_argument('--config', type=str, default='config.txt',
                        help='Путь к файлу конфигурации')
    parser.add_argument('--start_url', type=str,
                        help='URL стартовой страницы')
    parser.add_argument('--max_ads', type=int,
                        help='Максимальное количество объявлений')
    parser.add_argument('--delay_min', type=int,
                        help='Минимальная задержка между запросами (сек)')
    parser.add_argument('--delay_max', type=int,
                        help='Максимальная задержка между запросами (сек)')
    parser.add_argument('--db_name', type=str,
                        help='Имя файла базы данных')
    parser.add_argument('--log_level', type=str,
                        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
                        help='Уровень логирования')
    parser.add_argument('--max_iterations', type=int,
                        help='Максимальное количество итераций')
    return parser.parse_args()


def load_config(config_file: str = "config.txt") -> dict:
    """
    Загрузка конфигурации из файла
    
    Args:
        config_file: путь к файлу конфигурации
        
    Returns:
        Словарь с параметрами конфигурации
    """
    config = configparser.ConfigParser()
    config.read(config_file, encoding='utf-8')
    
    # Получаем параметры из секции DEFAULT
    start_url = config.get('DEFAULT', 'start_url', fallback='https://lalafo.kg/bishkek/elektronika')
    max_ads = config.getint('DEFAULT', 'max_ads', fallback=10)
    delay_min = config.getint('DEFAULT', 'delay_min', fallback=10)
    delay_max = config.getint('DEFAULT', 'delay_max', fallback=15)
    db_name = config.get('DEFAULT', 'db_name', fallback='lalafo_ads.db')
    log_level = config.get('DEFAULT', 'log_level', fallback='INFO')
    max_iterations = config.getint('DEFAULT', 'max_iterations', fallback=10)
    
    return {
        'start_url': start_url,
        'max_ads': max_ads,
        'delay_min': delay_min,
        'delay_max': delay_max,
        'db_name': db_name,
        'log_level': log_level,
        'max_iterations': max_iterations
    }


def main():
    """Главная функция приложения"""
    print("=" * 50)
    print("Скрапер объявлений Lalafo.kg")
    print("=" * 50)
    
    # Парсим аргументы командной строки
    args = parse_args()
    
    # Загружаем конфигурацию из файла
    try:
        config = load_config(args.config)
    except Exception as e:
        print(f"Ошибка при загрузке конфигурации: {e}")
        print("Используются значения по умолчанию")
        config = {
            'start_url': 'https://lalafo.kg/bishkek/elektronika',
            'max_ads': 10,
            'delay_min': 10,
            'delay_max': 15,
            'db_name': 'lalafo_ads.db',
            'log_level': 'INFO',
            'max_iterations': 10
        }
    
    # Переопределяем значения из командной строки (если указаны)
    if args.start_url is not None:
        config['start_url'] = args.start_url
    if args.max_ads is not None:
        config['max_ads'] = args.max_ads
    if args.delay_min is not None:
        config['delay_min'] = args.delay_min
    if args.delay_max is not None:
        config['delay_max'] = args.delay_max
    if args.db_name is not None:
        config['db_name'] = args.db_name
    if args.log_level is not None:
        config['log_level'] = args.log_level
    if args.max_iterations is not None:
        config['max_iterations'] = args.max_iterations
    
    print(f"\nКонфигурация:")
    print(f"  Стартовая страница: {config['start_url']}")
    print(f"  Максимум объявлений: {config['max_ads']}")
    print(f"  Задержка: {config['delay_min']}-{config['delay_max']} сек")
    print(f"  База данных: {config['db_name']}")
    print(f"  Макс. итераций: {config['max_iterations']}\n")
    
    # Создаем и запускаем скрапер
    scraper = Scraper(
        start_url=config['start_url'],
        max_ads=config['max_ads'],
        delay_min=config['delay_min'],
        delay_max=config['delay_max'],
        db_name=config['db_name'],
        log_level=config['log_level'],
        max_iterations=config['max_iterations']
    )
    
    # Засекаем время начала работы
    start_time = time.time()
    
    scraper.run()
    
    # Вычисляем время работы
    end_time = time.time()
    elapsed_time = end_time - start_time
    hours = int(elapsed_time // 3600)
    minutes = int((elapsed_time % 3600) // 60)
    seconds = int(elapsed_time % 60)
    
    # Выводим статистику
    print(f"Время работы: {hours:02d}:{minutes:02d}:{seconds:02d} ({elapsed_time:.2f} секунд)")
    print(f"Количество итераций: {scraper.iterations}")
    print(f"Завершено: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}")
    print("=" * 50)


if __name__ == "__main__":
    main()

