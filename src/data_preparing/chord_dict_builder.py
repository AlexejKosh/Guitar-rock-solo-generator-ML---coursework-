import json
import os, sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))
from src.utils.utils import NOTES, MODE_INTERVALS

chord_dict = {}

# Перебор всех нот и всех типов аккордов (мажор, минор, power и т.д.)
for note_id in range(len(NOTES)):
    for mode in MODE_INTERVALS.items():
        chord_name = f"{NOTES[note_id]}{mode[0]}"
        intervals = mode[1]

        # Обычные аккорды: строим интервально
        if intervals != [7]:
            chord_notes = [[note_id]]
            # Каждый интервал добавляем по цепочке (модуль 12 — круг нот)
            for interval in intervals:
                chord_notes[0].append((chord_notes[0][-1] + interval) % len(NOTES))

        # Power-аккорды (intervals == [7]): две возможные аппликатуры
        else:
            chord_notes = [[note_id], [note_id]]
            # Стандартный power: корень + квинта
            chord_notes[0].append((chord_notes[0][0] + intervals[0]) % len(NOTES))
            # Альтернативная аппликатура (через октаву)
            chord_notes[1].append((chord_notes[1][0] + intervals[0] + 2) % len(NOTES))

        chord_dict[chord_name] = chord_notes

# Сохранение словаря аккордов
try:
    out_path = "data/metadata/chord_dict.json"
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(chord_dict, f, ensure_ascii=False, indent=2)
    print(f"Словарь аккордов сохранён по пути от корневого каталога: {out_path}")
except Exception as e:
    print(f"Ошибка сохранения: {e}")
