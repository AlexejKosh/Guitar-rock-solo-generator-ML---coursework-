import re
import json
import os, sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))
from src.utils.utils import NOTES, MODE_INTERVALS, FLAT_TO_SHARP

# Функция для нормализации и проверки корректности введённого аккорда
def normalize_and_validate(chord):
    chord = chord.lower().capitalize()
    
    # Смена бемолей на диезы для единообразия
    for flat, sharp in FLAT_TO_SHARP.items():
        if chord.startswith(flat):
            chord = sharp + chord[len(flat):]
            break

    # Проверка формата: нота + лад + длительность
    regex = re.compile(
        rf'^({"|".join(NOTES)})({"|".join(MODE_INTERVALS.keys())}).*?-([1-9])(/([1-9]))?$',
        re.IGNORECASE
    )

    match = regex.match(chord)
    if match:
        note, mode, num, _, num2 = match.groups()
        result = f"{note}{mode}-{num}"
        if num2:
            result += f"/{num2}"
        return result

    return None

# Функция для векторизации введённой пользователем последовательности аккордов
def chord_input_vectorize(chord_input, signature):
    chord_dict = {}
    path = "data/metadata/chord_dict.json"
    try:
        with open(path, 'r', encoding='utf-8') as f:
            chord_dict = json.load(f)
    except Exception as e:
        print(f"Ошибка загрузки словаря аккордов: {e}")
        exit()

    chord_names = list(chord_dict.keys())

    # Разделение входной строки на отдельные аккорды
    raw_chords = chord_input.split()
    chord_sequence = []
    chord_durations = []

    for raw_chord in raw_chords:
        normalized_chord = normalize_and_validate(raw_chord)
        if normalized_chord is None:
            return None

        chord_part, duration_part = normalized_chord.split('-')
        # Вычисление длительности в условных единицах (1/12 четверти)
        if '/' in duration_part:
            num, denom = map(int, duration_part.split('/'))
            duration = 12 * signature * num // denom
        else:
            duration = 12 * signature * int(duration_part)

        chord_sequence.append(chord_names.index(chord_part))
        chord_durations.append(duration)

    # Формирование ритм-вектор, повторяя индекс аккорда нужное количество раз
    rhythm_vector = []
    for chord_idx, duration in zip(chord_sequence, chord_durations):
        rhythm_vector.extend([chord_idx] * duration)

    return rhythm_vector