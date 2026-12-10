# -*- coding: utf-8 -*-
"""Генератор отчёта по ЛР №4 (вариант 1) в форматах DOCX и PDF."""
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "out")

CODE = open(os.path.join(BASE, "src", "main.cpp"), encoding="utf-8").read().rstrip("\n")
CONFIG = open(os.path.join(BASE, "config", "lambert.json"), encoding="utf-8").read().rstrip("\n")
CONSOLE = open(os.path.join(OUT, "run_lambert.txt"), encoding="utf-8").read().rstrip("\n")

GIT_URL = "https://github.com/RaufAliev789/mmtsvr-lab4"

# ---------------------------------------------------------------------------
# Содержимое отчёта в виде блоков (общее для DOCX и PDF)
# ---------------------------------------------------------------------------
BODY = []
A = BODY.append

A(("h1", "1  Задание и вариант"))
A(("h2", "1.1  Цель работы"))
A(("p", "Цель работы — освоить формирование изображения трехмерной поверхности: "
        "научиться читать карту глубины из бинарного файла, строить по ней полигональную "
        "оболочку, рассчитывать освещение поверхности одной из моделей отражения света и "
        "выводить результат в растровое изображение, а также экспортировать оболочку в "
        "обменные форматы трехмерных моделей."))

A(("h2", "1.2  Задача"))
A(("p", "Разработать программу, которая позволяет:"))
A(("bullet", "1) считать карту глубины заданной размерности из исходного файла "
             "(Height, Width, массив значений double);"))
A(("bullet", "2) визуализировать трехмерную оболочку объекта так, чтобы можно было "
             "проверить правильность чтения карты глубины и сравнить результат с "
             "содержимым выходного файла;"))
A(("bullet", "3) сформировать изображение объекта в формате .bmp при заданных в JSON "
             "положении источника света и наблюдателя, выбрав одну из трех моделей отражения;"))
A(("bullet", "4) экспортировать оболочку не менее чем в три формата из таблицы 1 "
             "методических указаний;"))
A(("bullet", "5) хранить все параметры программы в конфигурационном файле JSON;"))
A(("bullet", "6) разместить исходный код в Git-репозитории (ЛР №3 и ЛР №4 — в одном "
             "репозитории, отдельными коммитами)."))

A(("h2", "1.3  Описание варианта"))
A(("p", "Номер варианта вычисляется как N mod 24, где N — номер студента в списке группы "
        "по алфавиту. Для варианта №1 (таблица 2 методических указаний) заданы:"))
A(("bullet", "язык программирования — C++;"))
A(("bullet", "модели отражения — Ламберта, Фонга и Торренса–Сперроу; обработка JSON должна "
             "обеспечивать выбор одной из трех моделей;"))
A(("bullet", "формат вывода изображения — BMP;"))
A(("bullet", "формат вывода оболочки — не менее трех форматов из таблицы 1; в работе "
             "реализованы STL, OBJ и PLY в ASCII."))
A(("caption", "Таблица 1 – Вариант задания к лабораторной работе №4"))
A(("table", ["Вариант", "Язык", "Модели отражения", "Вывод изображения", "Экспорт оболочки"],
   [["1", "C++", "Ламберта, Фонга, Торренса–Сперроу", "BMP", "STL / OBJ / PLY (ASCII)"]],
   [1.8, 2.0, 5.5, 3.5, 3.7], 10))
A(("p", "Программа написана на C++17 без сторонних библиотек: разбор JSON, чтение карты "
        "глубины, построение оболочки, экспорт моделей, программная растеризация и запись BMP "
        "реализованы вручную. Такой выбор позволяет полностью контролировать расчет каждой "
        "модели отражения (в частности, Торренса–Сперроу, которой нет в фиксированном "
        "конвейере OpenGL) и не зависит от наличия GPU. Сборка: "
        "g++ -O2 -std=c++17 src/main.cpp -o lab4; запуск: ./lab4 config/lambert.json."))

A(("h1", "2  Исходные данные и форматы файлов"))
A(("h2", "2.1  Формат исходной карты глубины"))
A(("p", "Карта глубины хранится в бинарном файле: в начале записаны Height и Width, затем "
        "построчно Height×Width значений типа double (8 байт). Нулевое значение означает фон "
        "и при построении оболочки пропускается. Тип полей заголовка в методических указаниях "
        "не задан, поэтому программа определяет его по размеру файла: 8 + 8·H·W байт — два "
        "int32; 16 + 8·H·W байт — два double или два int64. Байты читаются в порядке "
        "little-endian."))
A(("p", "В качестве тестовой использована карта DepthMap_Test.dat размером 320×240 с "
        "фрагментом поверхности сферы радиуса 100. Значения — расстояние от камеры до "
        "поверхности: в центре 300, к краю растет до 356,388. Ненулевых точек 25 433, "
        "остальные — фон. Эти же числа использованы в ЛР №3, что позволяет сравнивать "
        "результаты."))
A(("img", "depthmap_preview.png", "Рисунок 1 – Карта глубины DepthMap_Test.dat "
                                  "(чем ближе поверхность, тем светлее)", 11.0))

A(("h2", "2.2  Форматы выходных файлов"))
A(("p", "Оболочка экспортируется в три текстовых формата (таблица 2)."))
A(("caption", "Таблица 2 – Реализованные форматы экспорта оболочки"))
A(("table", ["Формат", "Способ записи", "Что хранит"],
   [["STL", "ASCII", "Набор треугольников: для каждой грани — нормаль и три вершины "
                     "(вершины дублируются)."],
    ["OBJ", "ASCII", "Общие списки вершин (v), нормалей (vn) и граней (f a//na ...)."],
    ["PLY", "ASCII", "Заголовок с числом вершин и граней; координаты и нормали вершин, "
                     "грани-треугольники."]],
   [2.5, 2.5, 11.5], 10))
A(("p", "Формат STL не хранит общих вершин, поэтому его файл самый большой; OBJ и PLY "
        "используют индексированные вершины и компактнее. Изображение сохраняется в "
        "24-битный BMP без сжатия функциями saveBMP/put16/put32."))

A(("h1", "3  Ссылка на Git-репозиторий"))
A(("p", "Исходный код ЛР №3 и ЛР №4 размещен в одном открытом репозитории: исходный код "
        "ЛР №3 загружен ранее, исходный код ЛР №4 добавлен отдельным коммитом. Ссылка "
        "указывает на корень репозитория:"))
A(("url", GIT_URL))

A(("h1", "4  Модели отражения света"))
A(("p", "Освещение принимается за параллельные лучи одинаковой интенсивности, задаваемые "
        "направлением L (в JSON поле light.direction хранит направление распространения "
        "лучей, поэтому в расчете используется вектор на источник L = −direction). Для каждой "
        "точки поверхности вводятся: N — нормаль, V = (P_камеры − P)/|P_камеры − P| — "
        "направление на наблюдателя, L — направление на источник, H = (L + V)/|L + V| — "
        "полувектор, R = 2(N·L)N − L — отраженный луч. Используется сумма ambient + diffuse + "
        "specular; при N·V < 0 нормаль переворачивается, чтобы корректно освещать обратную "
        "сторону оболочки."))

A(("h2", "4.1  Модель Ламберта"))
A(("p", "Идеально диффузная поверхность: яркость зависит только от угла падения света."))
A(("formula", "I = k_a·I_a + k_d·I_l·max(0, N·L)"))
A(("p", "Зеркальная составляющая отсутствует (k_s = 0), поэтому поверхность выглядит матовой, "
        "без бликов."))

A(("h2", "4.2  Модель Фонга"))
A(("p", "К диффузной составляющей добавлен зеркальный блик, зависящий от угла между "
        "отраженным лучом R и направлением на наблюдателя V."))
A(("formula", "I = k_a·I_a + k_d·I_l·max(0, N·L) + k_s·I_l·max(0, R·V)^p"))
A(("p", "Показатель p (shininess) задает размер блика: чем больше p, тем блик уже и ярче. "
        "В работе p = 64."))

A(("h2", "4.3  Модель Торренса–Сперроу"))
A(("p", "Микрофасетная модель: поверхность считается набором мелких зеркальных граней с "
        "распределением наклона по Бекману. Зеркальная составляющая учитывает распределение "
        "нормалей D, геометрическое затенение G и коэффициент Френеля F."))
A(("formula", "I = k_a·I_a + k_d·I_l·(N·L) + k_s·I_l·(F·D·G) / (4·(N·L)·(N·V))"))
A(("formula", "D = exp(−tan²α / m²) / (π·m²·cos^4 α),   α = arccos(N·H)"))
A(("formula", "G = min(1, 2(N·H)(N·V)/(V·H), 2(N·H)(N·L)/(V·H))"))
A(("formula", "F = F0 + (1 − F0)·(1 − V·H)^5,   H = (L + V)/|L + V|"))
A(("p", "Параметр шероховатости m задает ширину блика, F0 — отражательную способность при "
        "нормальном падении. В работе m = 0,18, F0 = 0,06. Модель дает более широкий и "
        "физически корректный блик, чем модель Фонга. Общие параметры материалов и света "
        "приведены в таблице 3."))
A(("caption", "Таблица 3 – Параметры освещения и материалов"))
A(("table", ["Параметр", "Значение", "Комментарий"],
   [["Направление на источник L", "(0,421; 0,551; 0,721)",
     "нормированный вектор; light.direction = (−0,42; −0,55; −0,72)"],
    ["Цвет источника / интенсивность", "(1,00; 0,98; 0,94) / 1,15",
     "light.color, light.intensity"],
    ["Альбедо поверхности", "(0,62; 0,72; 0,86)", "голубовато-серый материал"],
    ["k_a (ambient)", "0,16", "одинаково для всех моделей"],
    ["k_d (diffuse)", "0,62", "одинаково для всех моделей"],
    ["k_s (specular)", "0 / 0,90 / 1,50", "Ламберт / Фонг / Торренс–Сперроу"],
    ["p (shininess)", "64", "только для модели Фонга"],
    ["m (roughness), F0", "0,18; 0,06", "только для Торренса–Сперроу"]],
   [5.0, 6.0, 5.5], 10))

A(("h1", "5  Структура программы и конфигурационный файл JSON"))
A(("h2", "5.1  Состав программы"))
A(("p", "Программа состоит из одного файла main.cpp и логически делится на пять частей: "
        "разбор JSON, чтение карты глубины и построение оболочки, экспорт оболочки, "
        "программный растеризатор с моделями освещения и запись BMP. Основные функции "
        "приведены в таблице 4."))
A(("caption", "Таблица 4 – Функции программы"))
A(("table", ["Функция", "Назначение"],
   [["loadDepthMap", "Чтение карты глубины, определение типа заголовка по размеру файла."],
    ["depthRange", "Поиск min/max глубины и подсчет ненулевых точек."],
    ["buildMesh", "Триангуляция сетки, построение индексированной оболочки, усреднение нормалей."],
    ["exportSTL / exportOBJ / exportPLY", "Запись оболочки в STL, OBJ и PLY (ASCII)."],
    ["saveBMP / put16 / put32", "Формирование 24-битного BMP-файла."],
    ["JsonParser::parse*", "Минимальный разбор JSON (объекты, массивы, числа, строки, bool)."],
    ["jsonVec", "Чтение вектора [x, y, z] из JSON."],
    ["parseModel", "Выбор модели отражения по строке type."],
    ["shade", "Расчет цвета точки для Ламберта, Фонга или Торренса–Сперроу."],
    ["Projector::project", "Перспективная проекция мировых координат в экранные."],
    ["renderShaded", "Растеризация с z-буфером и перспективно-корректной интерполяцией."],
    ["renderWireframe", "Отрисовка каркаса для проверки оболочки."],
    ["renderWithNormals", "Отрисовка оболочки с векторами нормалей."],
    ["computeBounds", "Габариты модели и автоматическая установка камеры."],
    ["main", "Разбор аргументов, сборка сцены, экспорт и рендеринг."]],
   [4.5, 12.0], 9.5))
A(("p", "Растеризатор для каждого треугольника вычисляет экранные координаты вершин, "
        "барицентрические координаты пикселя и с помощью z-буфера оставляет ближайшую "
        "поверхность. Нормали и мировые координаты интерполируются с перспективной коррекцией "
        "(делением на глубину), после чего функция shade считает освещенность в каждом "
        "пикселе. Это дает попиксельное затенение, а усредненные по граням нормали — гладкую "
        "поверхность без фасеток."))

A(("h2", "5.2  Структура конфигурационного файла JSON"))
A(("p", "Параметры программы полностью вынесены в JSON. Верхний уровень содержит блоки "
        "input, output, reflection_model, light, camera и background (листинг 1)."))
A(("code", CONFIG))
A(("caption", "Листинг 1 – Пример конфигурационного файла config/lambert.json"))
A(("p", "Поля: input.file_name — имя карты глубины; input.invert_depth — направление оси Z "
        "(значения карты являются расстоянием до камеры, поэтому при invert_depth = true "
        "ближние точки поднимаются вверх); input.z_scale — масштаб по Z. Поля output.file_name "
        "и output.format задают файл и формат оболочки (stl, obj или ply); output.image_file, "
        "image_width, image_height — параметры BMP; image_mode — режим (shaded, wireframe, "
        "normals). Поле reflection_model.type принимает значения lambert, phong, "
        "torrance-sparrow; остальные поля блока — параметры материала соответствующей модели. "
        "Поля light.direction, light.color, light.intensity задают источник; camera.direction, "
        "camera.up, camera.fov_y, camera.margin — положение наблюдателя и перспективную "
        "проекцию (камера автоматически подстраивается под габариты модели); background — цвет "
        "фона."))
A(("p", "Возможность выбора одной из трех моделей обеспечивает поле reflection_model.type, а "
        "выбор формата оболочки — поле output.format. Для каждой модели подготовлен отдельный "
        "файл: config/lambert.json, config/phong.json и config/torrance.json."))

A(("h1", "6  Листинг программы"))
A(("p", "Ниже приведен полный текст файла src/main.cpp. Сборка: "
        "g++ -O2 -std=c++17 src/main.cpp -o lab4. Запуск: ./lab4 config/<модель>.json."))
A(("code", CODE))
A(("caption", "Листинг 2 – Исходный код программы (src/main.cpp)"))

A(("h1", "7  Результаты работы программы"))
A(("h2", "7.1  Проверка чтения карты глубины"))
A(("p", "При запуске на тестовой карте программа вывела следующие сообщения:"))
A(("code", CONSOLE))
A(("p", "Заголовок распознан как два int32, размеры и диапазон глубины совпадают с "
        "параметрами тестовой сферы из ЛР №3. Число вершин равно числу ненулевых точек карты "
        "(25 433), а число треугольников (50 356) близко к удвоенному числу точек, как и "
        "должно быть для регулярной сетки. На рисунке 1 показана сама карта глубины, на "
        "рисунках 2–4 — оболочка при различных моделях отражения; форма оболочки повторяет "
        "сферический сегмент карты."))

A(("h2", "7.2  Модель Ламберта"))
A(("p", "Параметры: k_s = 0; k_a = 0,16; k_d = 0,62; остальные — из таблицы 3."))
A(("img", "lambert.png", "Рисунок 2 – Оболочка, модель Ламберта", 15.0))
A(("p", "Поверхность матовая, блик отсутствует; яркость плавно убывает от освещенной верхней "
        "левой части к правой нижней."))

A(("h2", "7.3  Модель Фонга"))
A(("p", "Параметры: k_s = 0,90; p = 64; k_a = 0,16; k_d = 0,62."))
A(("img", "phong.png", "Рисунок 3 – Оболочка, модель Фонга", 15.0))
A(("p", "Появился четкий компактный блик в верхней левой части поверхности (яркость "
        "достигает 255), что соответствует узкому зеркальному отражению при p = 64."))

A(("h2", "7.4  Модель Торренса–Сперроу"))
A(("p", "Параметры: k_s = 1,50; m = 0,18; F0 = 0,06; k_a = 0,16; k_d = 0,62."))
A(("img", "torrance.png", "Рисунок 4 – Оболочка, модель Торренса–Сперроу", 15.0))
A(("p", "Блик шире и мягче, чем у Фонга, и имеет плавные края; пиковая яркость ниже (около "
        "218), что объясняется микрофасетным распределением Бекмана и геометрическим "
        "затенением. Различие бликов на рисунках 3 и 4 наглядно показывает влияние выбранной "
        "модели."))

A(("h2", "7.5  Проверка трехмерной оболочки"))
A(("p", "Каркасный режим (image_mode = wireframe) показывает регулярную сетку из пар "
        "треугольников; через нее просвечивает обратная сторона оболочки (рисунок 5). В режиме "
        "normals поверх оболочки построены усредненные нормали (рисунок 6): все они направлены "
        "наружу от поверхности, то есть порядок вершин в треугольниках выбран верно и нормали "
        "ориентированы правильно."))
A(("img", "wireframe.png", "Рисунок 5 – Каркасный режим (проверка триангуляции)", 15.0))
A(("img", "normals.png", "Рисунок 6 – Нормали к поверхности оболочки", 15.0))
A(("p", "Корректность экспорта проверена независимым разбором сохраненных файлов "
        "(таблица 5): во всех трех форматах число треугольников равно 50 356, а в OBJ и PLY "
        "совпадает и число вершин (25 433); файл STL завершается строкой endsolid. Размер STL "
        "(12,69 МБ) совпадает с результатом ЛР №3, где та же оболочка сохранялась в STL."))
A(("caption", "Таблица 5 – Результаты экспорта оболочки"))
A(("table", ["Формат", "Файл", "Размер", "Вершин", "Треугольников", "Проверка"],
   [["STL (ASCII)", "out/mesh.stl", "12,69 МБ", "—", "50 356", "есть endsolid, 50 356 блоков facet"],
    ["OBJ (ASCII)", "out/mesh.obj", "3,14 МБ", "25 433", "50 356", "числа v и f совпадают"],
    ["PLY (ASCII)", "out/mesh.ply", "2,03 МБ", "25 433", "50 356", "заголовок и грани совпадают"],
    ["BMP", "out/*.bmp", "2,25 МБ", "—", "—", "1000×750, 24 бита"]],
   [2.4, 3.2, 2.3, 2.3, 2.8, 3.5], 9))
A(("p", "Изображения сохранены в BMP размером 1000×750; для каждой модели создан отдельный "
        "файл (lambert.bmp, phong.bmp, torrance.bmp), а также wireframe.bmp и normals.bmp. "
        "Таким образом, требования варианта выполнены: реализованы три модели отражения, вывод "
        "изображения в BMP и экспорт более чем в три формата оболочки."))

A(("h1", "8  Использование потока стереокамеры"))
A(("p", "Поток со стереокамеры в работе не использовался: в качестве исходных данных "
        "применяется файл карты глубины DepthMap_Test.dat. Программа читает карту из файла, "
        "имя которого задается в JSON, поэтому при наличии технической возможности достаточно "
        "заменить источник на поток стереокамеры, приводя его к тому же формату "
        "(Height, Width, массив double)."))

A(("h1", "Вывод"))
A(("p", "В ходе лабораторной работы разработана программа на C++17, которая читает карту "
        "глубины, строит по ней трехмерную оболочку, рассчитывает освещение одной из трех "
        "моделей отражения (Ламберта, Фонга, Торренса–Сперроу), выводит изображение в BMP и "
        "экспортирует оболочку в STL, OBJ и PLY. Для тестовой карты 320×240 получено "
        "25 433 вершины и 50 356 треугольников."))
A(("p", "Все требования варианта №1 выполнены. Сравнение моделей показало, что Ламберт дает "
        "матовую поверхность без блика, Фонг — узкий яркий блик, а Торренс–Сперроу — более "
        "широкий и мягкий блик за счет микрофасетного распределения, геометрического затенения "
        "и коэффициента Френеля. Правильность оболочки подтверждена каркасным режимом, "
        "отображением нормалей и независимой проверкой экспортированных файлов."))
A(("p", "В ходе работы решены два вопроса, не описанные в методических указаниях полностью: "
        "тип полей Height/Width определяется по размеру файла, а значения карты трактуются как "
        "расстояние до камеры (поэтому глубина откладывается от максимума вниз). Основное "
        "ограничение — большой размер STL из-за дублирования вершин; для больших карт "
        "предпочтительнее индексированные форматы OBJ и PLY, которые также реализованы."))

A(("h1", "Список источников"))
A(("ref", "[1] Bui-Tuong Phong. Illumination for computer generated images. "
          "Comm ACM 18, 6. 311–317, 1975."))
A(("ref", "[2] J. F. Blinn. Models of light reflection for computer synthesized pictures. "
          "ACM Computer Graphics (SIGGRAPH 77), 19(10):542–547, 1977."))
A(("ref", "[3] Torrance, K. E.; Sparrow, E. M. Theory for off-specular reflection from "
          "roughened surfaces. J. Opt. Soc. Am. 57 (9): 1105–1114, 1967. "
          "doi:10.1364/JOSA.57.001105"))
A(("ref", "[4] Oren, M.; Nayar, S. K. Generalization of Lambert's Reflectance Model. "
          "SIGGRAPH '94: Proceedings of the 21st annual conference on Computer graphics and "
          "interactive techniques: 239–246, 1994. doi:10.1145/192161.192213"))
A(("ref", "[5] Кузнецов В. А. Лабораторная работа №4 «Формирование изображения трехмерной "
          "поверхности»: методические указания. СПб.: ГУАП, 2026."))


# ===========================================================================
# DOCX
# ===========================================================================
def set_run_font(run, name, size, bold=False, italic=False, color=None):
    run.font.name = name
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color:
        run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(a), name)


def docx_para(doc, text, align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent=1.25, size=14,
              bold=False, italic=False, before=0, after=0, line=1.5,
              font="Times New Roman", keep_next=False, left=0.0):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.alignment = align
    pf.first_line_indent = Cm(indent) if indent else Cm(0)
    pf.left_indent = Cm(left)
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line
    pf.keep_with_next = keep_next
    r = p.add_run(text)
    set_run_font(r, font, size, bold, italic)
    return p


def shade_paragraph(p, fill="F5F5F5"):
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    pPr.append(shd)


def shade_cell(cell, fill="E8ECF2"):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def docx_code(doc, text, size=7.0):
    lines = text.split("\n")
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf.first_line_indent = Cm(0)
    pf.left_indent = Cm(0)
    pf.space_before = Pt(2)
    pf.space_after = Pt(6)
    pf.line_spacing = 1.0
    pf.keep_together = False
    shade_paragraph(p)
    r = p.add_run()
    set_run_font(r, "Courier New", size)
    for i, line in enumerate(lines):
        if i:
            r.add_break()
        r.add_text(line if line else " ")
    return p


def docx_table(doc, headers, rows, widths, font_size):
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for j, htxt in enumerate(headers):
        cell = t.rows[0].cells[j]
        cell.text = ""
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(htxt)
        set_run_font(r, "Times New Roman", font_size, bold=True)
        shade_cell(cell)
    for i, row in enumerate(rows, start=1):
        for j, val in enumerate(row):
            cell = t.rows[i].cells[j]
            cell.text = ""
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(val)
            set_run_font(r, "Times New Roman", font_size)
    for j, w in enumerate(widths):
        for row in t.rows:
            row.cells[j].width = Cm(w)
    # небольшая пауза после таблицы
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(2)
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.line_spacing = 1.0
    r = sp.add_run("")
    set_run_font(r, "Times New Roman", 6)


def docx_image(doc, path, width_cm):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.first_line_indent = Cm(0)
    run = p.add_run()
    run.add_picture(path, width=Cm(width_cm))


def add_page_number(paragraph):
    run = paragraph.add_run()
    f1 = OxmlElement("w:fldChar"); f1.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = "PAGE"
    f2 = OxmlElement("w:fldChar"); f2.set(qn("w:fldCharType"), "end")
    run._r.append(f1); run._r.append(it); run._r.append(f2)
    set_run_font(run, "Times New Roman", 10)


def docx_title_page(doc):
    def c(text, size=10, bold=False, before=0, after=0, italic=False, align=WD_ALIGN_PARAGRAPH.CENTER):
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.alignment = align
        pf.first_line_indent = Cm(0)
        pf.space_before = Pt(before)
        pf.space_after = Pt(after)
        pf.line_spacing = 1.0
        r = p.add_run(text)
        set_run_font(r, "Times New Roman", size, bold, italic)

    c("МИНИСТЕРСТВО НАУКИ И ВЫСШЕГО ОБРАЗОВАНИЯ РОССИЙСКОЙ ФЕДЕРАЦИИ", 10, True)
    c("Федеральное государственное автономное образовательное учреждение", 9)
    c("высшего образования", 9)
    c("«Санкт-Петербургский государственный университет", 9, True)
    c("аэрокосмического приборостроения»", 9, True)
    c("Кафедра № 42", 11, before=10)

    c("ОТЧЕТ", 22, True, before=34, after=4)

    c("ЗАЩИЩЕН С ОЦЕНКОЙ ___________________", 10, align=WD_ALIGN_PARAGRAPH.RIGHT, before=6)
    c("ПРЕПОДАВАТЕЛЬ", 9, align=WD_ALIGN_PARAGRAPH.RIGHT)
    c("доцент, канд. техн. наук", 9, align=WD_ALIGN_PARAGRAPH.RIGHT)
    c("В.А. Кузнецов", 10, align=WD_ALIGN_PARAGRAPH.RIGHT, after=2)
    c("должность, уч. степень, звание", 7, italic=True, align=WD_ALIGN_PARAGRAPH.RIGHT)
    c("инициалы, фамилия", 7, italic=True, align=WD_ALIGN_PARAGRAPH.RIGHT, after=18)

    c("ОТЧЕТ О ЛАБОРАТОРНОЙ РАБОТЕ №4", 16, True, before=18)
    c("Формирование изображения трехмерной поверхности", 16, True, after=10)
    c("по курсу:", 11, after=2)
    c("МОДЕЛИРОВАНИЕ ТРЕХМЕРНЫХ СЦЕН И ВИРТУАЛЬНАЯ РЕАЛЬНОСТЬ", 11, True, after=18)

    c("РАБОТУ ВЫПОЛНИЛ", 10, align=WD_ALIGN_PARAGRAPH.LEFT, before=10)
    c("СТУДЕНТ гр. № 4328", 10, align=WD_ALIGN_PARAGRAPH.LEFT)
    c("Алиев Р.Д.", 10, align=WD_ALIGN_PARAGRAPH.LEFT, after=1)
    c("подпись, дата", 7, italic=True, align=WD_ALIGN_PARAGRAPH.LEFT)
    c("инициалы, фамилия", 7, italic=True, align=WD_ALIGN_PARAGRAPH.LEFT)

    for _ in range(4):
        c("", 10)
    c("Санкт-Петербург 2026", 12, after=0)
    doc.add_page_break()


def build_docx(path):
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.left_margin = Cm(3.0)
    sec.right_margin = Cm(1.5)
    sec.top_margin = Cm(2.0)
    sec.bottom_margin = Cm(2.0)

    st = doc.styles["Normal"]
    st.font.name = "Times New Roman"
    st.font.size = Pt(14)
    rpr = st.element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts"); rpr.append(rf)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(a), "Times New Roman")

    # нижний колонтитул с номером страницы
    footer = sec.footer
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_page_number(fp)

    docx_title_page(doc)

    for b in BODY:
        kind = b[0]
        if kind == "h1":
            docx_para(doc, b[1], align=WD_ALIGN_PARAGRAPH.LEFT, indent=0, size=16,
                      bold=True, before=14, after=8, line=1.15, keep_next=True)
        elif kind == "h2":
            docx_para(doc, b[1], align=WD_ALIGN_PARAGRAPH.LEFT, indent=0, size=14,
                      bold=True, before=10, after=6, line=1.15, keep_next=True)
        elif kind == "p":
            docx_para(doc, b[1])
        elif kind == "bullet":
            docx_para(doc, "– " + b[1], indent=0, left=0.75, after=2)
        elif kind == "formula":
            docx_para(doc, b[1], align=WD_ALIGN_PARAGRAPH.CENTER, indent=0, size=13,
                      italic=True, before=4, after=4, line=1.15)
        elif kind == "caption":
            docx_para(doc, b[1], align=WD_ALIGN_PARAGRAPH.CENTER, indent=0, size=12,
                      before=6, after=3, line=1.0)
        elif kind == "url":
            docx_para(doc, b[1], align=WD_ALIGN_PARAGRAPH.CENTER, indent=0, size=12,
                      font="Courier New", before=2, after=6)
        elif kind == "ref":
            docx_para(doc, b[1], indent=0, left=0.0, size=12, after=3, line=1.15)
        elif kind == "code":
            docx_code(doc, b[1])
        elif kind == "img":
            docx_image(doc, os.path.join(OUT, b[1]), b[3])
            docx_para(doc, b[2], align=WD_ALIGN_PARAGRAPH.CENTER, indent=0, size=12,
                      before=3, after=8, line=1.0)
        elif kind == "table":
            docx_table(doc, b[1], b[2], b[3], b[4])
        else:
            raise ValueError(kind)

    doc.core_properties.title = "ОТЧЕТ О ЛАБОРАТОРНОЙ РАБОТЕ №4"
    doc.core_properties.author = "Алиев Р.Д."
    doc.save(path)
    print("DOCX saved:", path)


# ===========================================================================
# PDF
# ===========================================================================
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer,
                                Image, Table, TableStyle, PageBreak, Preformatted)
from PIL import Image as PILImage

FD = "/System/Library/Fonts/Supplemental/"
pdfmetrics.registerFont(TTFont("TNR", FD + "Times New Roman.ttf"))
pdfmetrics.registerFont(TTFont("TNR-B", FD + "Times New Roman Bold.ttf"))
pdfmetrics.registerFont(TTFont("TNR-I", FD + "Times New Roman Italic.ttf"))
pdfmetrics.registerFont(TTFont("TNR-BI", FD + "Times New Roman Bold Italic.ttf"))
pdfmetrics.registerFont(TTFont("CN", FD + "Courier New.ttf"))
pdfmetrics.registerFontFamily("TNR", normal="TNR", bold="TNR-B", italic="TNR-I", boldItalic="TNR-BI")

PAGE_W, PAGE_H = A4
LM, RM, TM, BM = 3.0 * cm, 1.5 * cm, 2.0 * cm, 2.0 * cm
TEXT_W = PAGE_W - LM - RM

S = {
    "body": ParagraphStyle("body", fontName="TNR", fontSize=12, leading=17, alignment=TA_JUSTIFY,
                           firstLineIndent=1.25 * cm, spaceBefore=0, spaceAfter=4),
    "bullet": ParagraphStyle("bullet", fontName="TNR", fontSize=12, leading=16.5, alignment=TA_JUSTIFY,
                             leftIndent=0.75 * cm, firstLineIndent=-0.75 * cm, spaceAfter=2),
    "h1": ParagraphStyle("h1", fontName="TNR-B", fontSize=15, leading=19, alignment=TA_LEFT,
                         spaceBefore=14, spaceAfter=8),
    "h2": ParagraphStyle("h2", fontName="TNR-B", fontSize=12.5, leading=16, alignment=TA_LEFT,
                         spaceBefore=10, spaceAfter=5),
    "caption": ParagraphStyle("caption", fontName="TNR", fontSize=10.5, leading=13,
                              alignment=TA_CENTER, spaceBefore=6, spaceAfter=4),
    "formula": ParagraphStyle("formula", fontName="TNR-I", fontSize=11.5, leading=15,
                              alignment=TA_CENTER, spaceBefore=3, spaceAfter=3),
    "url": ParagraphStyle("url", fontName="CN", fontSize=10.5, leading=14, alignment=TA_CENTER,
                          spaceBefore=2, spaceAfter=6),
    "ref": ParagraphStyle("ref", fontName="TNR", fontSize=10.5, leading=14, alignment=TA_JUSTIFY,
                          spaceAfter=3),
    "code": ParagraphStyle("code", fontName="CN", fontSize=6.5, leading=7.6,
                           alignment=TA_LEFT, spaceBefore=0, spaceAfter=0),
    "title": ParagraphStyle("title", fontName="TNR", fontSize=10, leading=13, alignment=TA_CENTER),
}


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def pdf_code(text, chunk=64):
    lines = text.split("\n")
    out = []
    for i in range(0, len(lines), chunk):
        part = "\n".join(lines[i:i + chunk])
        out.append(Preformatted(part, S["code"]))
    return out


def pdf_table(headers, rows, widths, font_size):
    data = [[Paragraph("<b>%s</b>" % esc(h), ParagraphStyle(
        "th", fontName="TNR-B", fontSize=font_size, leading=font_size + 2, alignment=TA_CENTER))
        for h in headers]]
    for row in rows:
        data.append([Paragraph(esc(v), ParagraphStyle(
            "td", fontName="TNR", fontSize=font_size, leading=font_size + 2, alignment=TA_LEFT))
            for v in row])
    t = Table(data, colWidths=[w * cm for w in widths], repeatRows=1)
    t.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#7f7f7f")),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E8ECF2")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t


def pdf_title_page():
    story = []
    def c(text, size=10, bold=False, align=TA_CENTER, before=0, after=0, italic=False):
        st = ParagraphStyle("t", fontName=("TNR-B" if bold else ("TNR-I" if italic else "TNR")),
                            fontSize=size, leading=size + 3, alignment=align,
                            spaceBefore=before, spaceAfter=after)
        story.append(Paragraph(esc(text), st))
    c("МИНИСТЕРСТВО НАУКИ И ВЫСШЕГО ОБРАЗОВАНИЯ РОССИЙСКОЙ ФЕДЕРАЦИИ", 10, True)
    c("Федеральное государственное автономное образовательное учреждение", 9)
    c("высшего образования", 9)
    c("«Санкт-Петербургский государственный университет", 9, True)
    c("аэрокосмического приборостроения»", 9, True)
    c("Кафедра № 42", 11, before=10)
    c("ОТЧЕТ", 22, True, before=34, after=4)
    c("ЗАЩИЩЕН С ОЦЕНКОЙ ___________________", 10, align=TA_RIGHT, before=6)
    c("ПРЕПОДАВАТЕЛЬ", 9, align=TA_RIGHT)
    c("доцент, канд. техн. наук", 9, align=TA_RIGHT)
    c("В.А. Кузнецов", 10, align=TA_RIGHT, after=2)
    c("должность, уч. степень, звание", 7, italic=True, align=TA_RIGHT)
    c("инициалы, фамилия", 7, italic=True, align=TA_RIGHT, after=18)
    c("ОТЧЕТ О ЛАБОРАТОРНОЙ РАБОТЕ №4", 16, True, before=18)
    c("Формирование изображения трехмерной поверхности", 16, True, after=10)
    c("по курсу:", 11, after=2)
    c("МОДЕЛИРОВАНИЕ ТРЕХМЕРНЫХ СЦЕН И ВИРТУАЛЬНАЯ РЕАЛЬНОСТЬ", 11, True, after=18)
    c("РАБОТУ ВЫПОЛНИЛ", 10, align=TA_LEFT, before=10)
    c("СТУДЕНТ гр. № 4328", 10, align=TA_LEFT)
    c("Алиев Р.Д.", 10, align=TA_LEFT, after=1)
    c("подпись, дата", 7, italic=True, align=TA_LEFT)
    c("инициалы, фамилия", 7, italic=True, align=TA_LEFT)
    story.append(Spacer(1, 4 * 26))
    c("Санкт-Петербург 2026", 12)
    story.append(PageBreak())
    return story


def build_pdf(path):
    doc = BaseDocTemplate(path, pagesize=A4, leftMargin=LM, rightMargin=RM,
                          topMargin=TM, bottomMargin=BM, title="Отчет ЛР №4",
                          author="Алиев Р.Д.")
    frame = Frame(LM, BM, TEXT_W, PAGE_H - TM - BM, id="normal")

    def on_page(canvas, doc_):
        canvas.saveState()
        canvas.setFont("TNR", 10)
        canvas.drawCentredString(PAGE_W / 2, 1.1 * cm, str(doc_.page))
        canvas.restoreState()

    doc.addPageTemplates([PageTemplate(id="main", frames=[frame], onPage=on_page)])

    story = pdf_title_page()
    for b in BODY:
        kind = b[0]
        if kind == "h1":
            story.append(Paragraph(esc(b[1]), S["h1"]))
        elif kind == "h2":
            story.append(Paragraph(esc(b[1]), S["h2"]))
        elif kind == "p":
            story.append(Paragraph(esc(b[1]), S["body"]))
        elif kind == "bullet":
            story.append(Paragraph(esc("– " + b[1]), S["bullet"]))
        elif kind == "formula":
            story.append(Paragraph(esc(b[1]), S["formula"]))
        elif kind == "caption":
            story.append(Paragraph(esc(b[1]), S["caption"]))
        elif kind == "url":
            story.append(Paragraph(esc(b[1]), S["url"]))
        elif kind == "ref":
            story.append(Paragraph(esc(b[1]), S["ref"]))
        elif kind == "code":
            story.extend(pdf_code(b[1]))
            story.append(Spacer(1, 6))
        elif kind == "img":
            img_path = os.path.join(OUT, b[1])
            w = b[3] * cm
            with PILImage.open(img_path) as im:
                iw, ih = im.size
            h = w * ih / iw
            story.append(Spacer(1, 4))
            story.append(Image(img_path, width=w, height=h))
            story.append(Paragraph(esc(b[2]), S["caption"]))
            story.append(Spacer(1, 2))
        elif kind == "table":
            story.append(Spacer(1, 2))
            story.append(pdf_table(b[1], b[2], b[3], b[4]))
            story.append(Spacer(1, 6))
        else:
            raise ValueError(kind)
    doc.build(story)
    print("PDF saved:", path)


if __name__ == "__main__":
    os.makedirs(os.path.join(BASE, "report"), exist_ok=True)
    build_docx(os.path.join(BASE, "report", "ОтчетЛР4_Алиев.docx"))
    build_pdf(os.path.join(BASE, "report", "ОтчетЛР4_Алиев.pdf"))
