# wot-xml-vehicle-parser

Парсер бинарных XML-файлов техники (`PackedSection`, BigWorld Engine) из **World of Tanks** и **«Мира танков» (Lesta)** без сторонних зависимостей. Извлекает реальные серверные ТТХ машины, включая скрытую и тестовую технику, недоступную в клиенте для сравнения.

Zero-dependency Python parser for binary vehicle XML files (`PackedSection`, BigWorld Engine) from **World of Tanks** and **Mir Tankov (Lesta)**. Extracts actual server-side vehicle stats, including hidden and supertest vehicles unavailable in the in-game comparison tool.

---

## Возможности / Features

* **Без сторонних библиотек / Zero dependencies:** работает на чистом Python 3 (`struct`, `os`, `sys`, `base64`, `xml.etree.ElementTree`).
* **Декодирование BigWorld `PackedSection`:** напрямую читает бинарные `.xml` файлы (`0x62A14E45`) без предварительной конвертации.
* **Автоматическая сборка ТТХ / Full stats aggregation:** подтягивает данные о топовом орудии, снарядах, двигателе и рации из соседней папки `components/`.
* **Полная сводка в консоли / Console summary:**
  * **Огневая мощь:** УВН, разброс, время сведения, перезарядка, параметры барабана/ленты/автопушки, стабилизация, типы снарядов (урон, бронепробитие на 100/500 м, скорость полёта).
  * **Живучесть:** суммарная прочность (корпус + башня), бронирование лба/бортов/кормы в миллиметрах.
  * **Мобильность:** максимальная скорость вперёд/назад, мощность двигателя, боевая масса, удельная мощность (л.с./т), скорость поворота шасси и башни, проходимость по грунтам.
  * **Незаметность и наблюдение:** маскировка в неподвижном состоянии, в движении и после выстрела, базовый обзор и дальность связи.

---

## Использование / Usage

Убедитесь, что сохранена стандартная структура директорий из ресурсов игры (`...\scripts\item_defs\vehicles\<нация>\`, например `germany`, `ussr`, `usa` и т.д.), чтобы рядом с файлом танка находилась папка `components` (`guns.xml`, `shells.xml`, `engines.xml`, `radios.xml`).

Make sure the standard directory structure from the game resources (`...\scripts\item_defs\vehicles\<nation>\`, e.g. `germany`, `ussr`, `usa`, etc.) is preserved so that the `components` folder (`guns.xml`, `shells.xml`, `engines.xml`, `radios.xml`) is located next to the vehicle XML file.

### Запуск / Run

Язык вывода определяется автоматически по локали системы, но при необходимости его можно задать принудительно через флаг `--lang` (`ru` или `en`).

The output language is automatically detected from your system locale, or can be forced using the `--lang` flag (`ru` or `en`).

```bash
# Автоопределение языка / Auto-detected language
python tank_stats.py "\scripts\item_defs\vehicles\germany\G20_Marder_II.xml"

# Принудительный выбор языка / Force specific language
python tank_stats.py "\scripts\item_defs\vehicles\germany\G20_Marder_II.xml" --lang en
python tank_stats.py "\scripts\item_defs\vehicles\germany\G20_Marder_II.xml" --lang ru
```
python tank_stats.py "\scripts\item_defs\vehicles\germany\G20_Marder_II.xml"
```

---

## Пример вывода / Example Output

```text
==================================================
 ТАНК: G20_Marder_II
==================================================

[ ОГНЕВАЯ МОЩЬ ] (_75mm_PaK_40_2)
  УВН:                -8° / +10°
  Разброс на 100 м:   0.4
  Время сведения:     1.6 с
  Перезарядка:        4.8 с
  Стабилизация:       движ. 0.24 / пов. шасси 0.24 / башня 0.10 / выстрел 2
  Снаряды:
    - ARMOR_PIERCING     | Урон: 110   | Пробитие (100/500м): 108 / 94    | Скорость: 790 м/с
    - ARMOR_PIERCING_CR  | Урон: 110   | Пробитие (100/500м): 154 / 132   | Скорость: 988 м/с
    - HIGH_EXPLOSIVE     | Урон: 175   | Пробитие (100/500м): 38 / 38     | Скорость: 790 м/с

[ ЖИВУЧЕСТЬ ]
  Прочность:          500 ед. (корпус 450 + башня 50)
  Бронирование (Л/Б/К): корпус 30 / 14.5 / 14.5 мм | башня — мм

[ МОБИЛЬНОСТЬ ]
  Макс. скорость:     40 / 16 км/ч
  Мощность / Масса:   140 л.с. / 10.71 т (13.07 л.с./т)
  Поворот шасси:      38 град/с
  Поворот башни:      26 град/с
  Сопр. грунтам:      1.1 / 1.3 / 2.3

[ НЕЗАМЕТНОСТЬ И НАБЛЮДЕНИЕ ]
  Неподвижная машина: 37.60% (после выстрела: 21.21%)
  В движении:         22.60% (после выстрела: 12.75%)
  Обзор:              310 м
  Дальность связи:    550 м
==================================================
```

---

## Лицензия / License

[MIT](LICENSE)
