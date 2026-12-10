# ЛР №4 — Формирование изображения трехмерной поверхности

Вариант 1: C++17, модели отражения **Ламберта / Фонга / Торренса–Сперроу**,
вывод изображения в **BMP**, экспорт оболочки в **STL / OBJ / PLY** (ASCII).

## Структура

```
src/main.cpp          исходный код программы
config/*.json         конфигурация (lambert, phong, torrance, wireframe, normals)
out/                  результаты: DepthMap_Test.dat, *.bmp, mesh.stl/.obj/.ply
report/               готовый отчёт: ОтчетЛР4_Алиев.docx и .pdf
make_report.py        генератор отчёта (DOCX + PDF)
```

## Сборка и запуск

```bash
g++ -O2 -std=c++17 src/main.cpp -o lab4
./lab4 config/lambert.json      # модель Ламберта  -> out/lambert.bmp, out/mesh.obj
./lab4 config/phong.json        # модель Фонга     -> out/phong.bmp, out/mesh.ply
./lab4 config/torrance.json     # Торренс–Сперроу  -> out/torrance.bmp, out/mesh.stl
./lab4 config/wireframe.json    # каркас           -> out/wireframe.bmp
./lab4 config/normals.json      # нормали          -> out/normals.bmp
```

## Исходные данные

`out/DepthMap_Test.dat` — тестовая карта 320×240 с фрагментом сферы
(25 433 ненулевых точки, глубина 300…356,388), совпадает с тестовым файлом ЛР №3.
Для окончательной проверки замените `input.file_name` в JSON на файл варианта из
папки `DepthMaps1-20` и перезапустите нужную конфигурацию.

## Отчёт

Готовый отчёт: `report/ОтчетЛР4_Алиев.pdf` (и редактируемый `.docx`).
В разделе «Ссылка на Git-репозиторий» указан
`https://github.com/RaufAliev789/mmtsvr-lab4` — создайте репозиторий с таким именем
(или замените ссылку на фактический URL корня репозитория).
