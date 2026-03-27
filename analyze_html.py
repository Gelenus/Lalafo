import re

# Читаем HTML файл
with open('lalafo_after_scroll.html', 'r', encoding='utf-8') as f:
    html = f.read()

# Ищем ссылки на объявления (паттерн: /bishkek/категория/число)
ad_urls = re.findall(r'href=["\'](/bishkek/[^/]+/\d+)', html)
print(f"Найдено ссылок на объявления (паттерн /bishkek/категория/число): {len(ad_urls)}")
unique_urls = list(set(ad_urls))
print(f"Уникальных ссылок: {len(unique_urls)}")
for url in unique_urls[:10]:
    print(f"  - {url}")

# Ищем классы, содержащие AdTile
ad_tile_classes = re.findall(r'class=["\'][^"\']*[Aa]d[Tt]ile[^"\']*["\']', html)
print(f"\nНайдено элементов с классами AdTile/ad-tile: {len(ad_tile_classes)}")
for cls in ad_tile_classes[:3]:
    print(f"  - {cls[:150]}")

# Ищем ReactVirtualized
react_grid = re.findall(r'class=["\'][^"\']*ReactVirtualized[^"\']*["\']', html)
print(f"\nНайдено элементов ReactVirtualized: {len(react_grid)}")
for grid in react_grid[:2]:
    print(f"  - {grid[:150]}")

