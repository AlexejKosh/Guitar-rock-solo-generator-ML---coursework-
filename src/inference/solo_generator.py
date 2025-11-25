import numpy as np
import os, sys
import json
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"
from tensorflow.keras.models import load_model

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

MODEL_PATH = "models/generate_solo_lstm.keras"
META_PATH = "models/lstm_meta.json"
TEMPERATURE = 0.1

# Формирование входного окна для модели
def prepare_window(window_size, last_chords):
    # Заполнение окна нулями слева
    pad_len = window_size - len(last_chords)
    if pad_len > 0:
        window = [0] * pad_len + last_chords
    else:
        window = last_chords[-window_size:]
    return np.array(window, dtype=np.int32).reshape(1, window_size)

# Проверка позиции ноты на "странность", возвращает куда следует сдвинуть ноту
def check_strange_note_position(pos):
    shift = (pos - 1) % 12
    if shift in (1, 7, 10):
        return 'left'
    if shift in (2, 5, 11):
        return 'right'
    return None

# Корректировка эффектов паузы
def fix_pause_effect(note):
    # Если нота 0, эффект тоже должен быть 0
    if note[0] == 0 and note[1] != 0:
        note[1] = 0
    if note[2] == 0 and note[3] != 0:
        note[3] = 0

# Корректировка эффектов первой ноты
def fix_first_note_effect(note):
    # Первая нота не может иметь "продолжение" или нулевой эффект
    if note[0] != 0 and note[1] in [0, 6]:
        note[1] = 1
    if note[2] != 0 and note[3] in [0, 6]:
        note[3] = 1
    # Корректировка эффектов паузы
    if note[0] == 0 and note[1] != 0:
        note[1] = 0
    if note[2] == 0 and note[3] != 0:
        note[3] = 0

# Корректировка эффектов повторяющихся и новых нот
def fix_continue_effect(curr, prev):
    # Повтор ноты → эффект = 6 (продолжение)
    if curr[0] == prev[0] and curr[1] != 6:
        curr[1] = 6
    if curr[2] == prev[2] and curr[3] != 6:
        curr[3] = 6

    # Новая нота → эффект не может быть 6
    if curr[0] != prev[0] and curr[1] in [0, 6]:
        curr[1] = 1
    if curr[2] != prev[2] and curr[3] in [0, 6]:
        curr[3] = 1

    fix_pause_effect(curr)

# Убираем подряд идущие одинаковые интервалы, оставляя только первый
def remove_duplicate_intervals(intervals):
    result = []
    for i in range(len(intervals)):
        if i > 0 and intervals[i][2] == intervals[i - 1][2]:
            continue
        result.append(intervals[i])
    return result

# Редактирование и правка сгенерированного соло
def edit_solo(solo_notes):
    solo_edit_1 = [row[:] for row in solo_notes]
    solo_edit_2 = []

    # Интервалы начала нот
    note1_intervals = [[solo_edit_1[0][0], solo_edit_1[0][1], 1]]
    note2_intervals = [[solo_edit_1[0][2], solo_edit_1[0][3], 1]]

    fix_first_note_effect(solo_edit_1[0])

    # Проход по нотам и сбор интервалов
    for i in range(1, len(solo_edit_1)):
        curr = solo_edit_1[i]
        prev = solo_edit_1[i - 1]

        fix_continue_effect(curr, prev)

        if curr[0] != prev[0]:
            note1_intervals.append([curr[0], curr[1], i + 1])
        if curr[2] != prev[2]:
            note2_intervals.append([curr[2], curr[3], i + 1])

    # Обработка "странных" позиций нот
    def process_intervals(intervals, length):
        for idx in range(len(intervals)):
            pos_type = check_strange_note_position(intervals[idx][2])
            if pos_type == 'left':
                if intervals[idx - 1][2] == intervals[idx][2] - 1:
                    intervals[idx - 1][0] = None
                intervals[idx][2] -= 1

            elif pos_type == 'right':
                if idx < len(intervals) - 1:
                    if intervals[idx + 1][2] == intervals[idx][2] + 1:
                        intervals[idx + 1][0] = None
                    intervals[idx][2] += 1
                else:
                    intervals[idx][0] = None

        # Удаление помеченных пустых интервалов
        intervals = [x for x in intervals if x[0] is not None]

        # Добавление финального интервала
        cleaned = []
        for idx in range(len(intervals)):
            if idx < len(intervals) - 1:
                if intervals[idx][2] == intervals[idx + 1][2] - 1:
                    continue
            cleaned.append(intervals[idx])
        return cleaned + [[None, None, length + 1]]

    # Удаление дубликатов интервалов
    note1_intervals = remove_duplicate_intervals(note1_intervals)
    note2_intervals = remove_duplicate_intervals(note2_intervals)

    note1_intervals = process_intervals(note1_intervals, len(solo_edit_1))
    note2_intervals = process_intervals(note2_intervals, len(solo_edit_1))

    # Восстановление окончательной последовательности нот с эффектами
    for idx in range(len(note1_intervals) - 1):
        note, effect, start = note1_intervals[idx]
        end = note1_intervals[idx + 1][2]

        duration = end - start
        if effect != 0:
            for _ in range(duration):
                solo_edit_2.append([note, 6, 0, 0])
            solo_edit_2[start - 1][1] = effect
        else:
            for _ in range(duration):
                solo_edit_2.append([note, 0, 0, 0])

    # Восстановление второй ноты с эффектами
    for idx in range(len(note2_intervals) - 1):
        note, effect, start = note2_intervals[idx]
        end = note2_intervals[idx + 1][2]

        if effect != 0:
            for pos in range(start - 1, end - 1):
                solo_edit_2[pos][2] = note
                solo_edit_2[pos][3] = 6
            solo_edit_2[start - 1][3] = effect

    # Корректировка эффектов первой ноты финального соло
    fix_first_note_effect(solo_edit_2[0])

    return solo_edit_2

# Семплирование с температурой
def sample_with_temperature(probs, temperature):
    probs = np.asarray(probs).astype("float64")
    logits = np.log(probs + 1e-8) / temperature
    exp = np.exp(logits)
    adjusted = exp / np.sum(exp)
    return np.random.choice(len(probs), p=adjusted)

# Генерация соло на основе аккордов
def generate_solo(chords):
    model = load_model(MODEL_PATH)
    meta = json.load(open(META_PATH, "r", encoding="utf-8"))
    solo = []

    for i in range(len(chords)):
        window = prepare_window(meta["window_size"], chords[:i+1])
        pn1, pe1, pn2, pe2 = model.predict(window, verbose=0)

        solo.append([
            sample_with_temperature(pn1[0, -1], TEMPERATURE),
            sample_with_temperature(pe1[0, -1], TEMPERATURE),
            sample_with_temperature(pn2[0, -1], TEMPERATURE),
            sample_with_temperature(pe2[0, -1], TEMPERATURE)
        ])

    return edit_solo(solo)