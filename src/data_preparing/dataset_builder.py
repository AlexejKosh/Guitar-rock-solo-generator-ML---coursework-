from rhythm_vectorizer import vectorize_rhythm
from solo_vectorizer import vectorize_solo
import guitarpro
import os, sys
import csv
import json

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

if __name__ == "__main__":
    # Основные контейнеры для данных
    rhythm_vectors = []     # Векторы ритм-гитары
    solo_vectors = []       # Векторы соло-гитары
    errors = []             # Список ошибок для отчёта
    songs = []              # Список с метаданными обработки песен

    # Загрузка инструкций по обработке песен
    # [имя файла, начало_интервала, конец_интервала, трек_ритма, трек_соло, размер_такта]
    with open("data/metadata/instructions.csv", newline='', encoding='utf-8') as csvfile:
        reader = csv.reader(csvfile)
        next(reader)  # пропускаем заголовок
        for row in reader:
            songs.append(row)

    # Основная обработка песен
    for song_info in songs:
        try:
            # Построение из параметров CSV пути и настройки
            song_path = os.path.join("data/raw/", song_info[0])
            interval = [int(song_info[1]), int(song_info[2])]
            rhythm_track, solo_track = int(song_info[3]), int(song_info[4])
            signature = int(song_info[5])  # например, 4 для 4/4

            # PPQ у GuitarPro всегда 3840 → вычисляем длину одного такта
            tick = 3840 * signature / 4

            song = guitarpro.parse(song_path)

            # Коррекция временного сдвига: некоторые GP-файлы имеют стартовые offset'ы
            # Берём минимальный start среди треков, вычитаем теоретическое положение такта
            shift_interval = min(
                track.measures[interval[0] - 1].voices[0].beats[0].start for track in song.tracks
            ) - (interval[0] - 1) * tick

            raw_rhythm_data = []
            raw_solo_data = []

            # Цикл по тактам указанного интервала
            for bar in range(interval[0] - 1, interval[1]):
                rhythm_bar_duration = 0

                # Извлечение ритм-гитары: длительность ноты + список нот (value, string)
                for voice in song.tracks[rhythm_track].measures[bar].voices:
                    for beat in voice.beats:
                        # Пересчёт длительности с учётом tuplets (триоли и т.п.)
                        real_duration = (
                            beat.duration.tuplet.times /
                            beat.duration.tuplet.enters /
                            beat.duration.value
                        )

                        raw_rhythm_data.append([
                            real_duration,
                            [[note.value, note.string] for note in beat.notes]
                        ])

                        rhythm_bar_duration += real_duration

                # GP-файлы иногда дают суммарную длину такта не точно = signature/4
                # → исправляем последнюю ноту
                if rhythm_bar_duration < signature / 4:
                    raw_rhythm_data[-1][0] += signature / 4 - rhythm_bar_duration
                elif rhythm_bar_duration > signature / 4:
                    # Исправление лишний пустой beat в конце
                    if not raw_rhythm_data[-1][1]:
                        raw_rhythm_data.pop()

                # Извлечение соло-гитары
                for voice in song.tracks[solo_track].measures[bar].voices:
                    for beat in voice.beats:
                        # Вычисление начального момента beat в тактовой сетке
                        # Исправвление GP-offset через shift_interval
                        start_time = round(
                            (beat.start - shift_interval) / tick - (interval[0] - 1), 5
                        )

                        # В редких GP-файлах появляются дубликаты одинакового start_time
                        if start_time in [rec[0] for rec in raw_solo_data]:
                            continue

                        # Извлечение максимум двух ноты из партии соло-гитары
                        if len(beat.notes) >= 2:
                            note1, note2 = beat.notes[-1], beat.notes[0]
                        elif len(beat.notes) == 1:
                            note1, note2 = beat.notes[0], None
                        else:
                            note1 = note2 = None

                        # Сжатие объекта ноты GP в простой список для сериализации
                        def note_to_list(note):
                            return [note.value, note.string, note.effect, note.type, note.durationPercent]

                        note1 = note_to_list(note1) if note1 else None
                        note2 = note_to_list(note2) if note2 else None

                        raw_solo_data.append([start_time, note1, note2])

            # Превращение start_time → длительность (разница между соседними beat)
            # Последний beat длится до конца последнего такта интервала
            for i in range(len(raw_solo_data)):
                if i != len(raw_solo_data) - 1:
                    raw_solo_data[i][0] = round(
                        raw_solo_data[i + 1][0] - raw_solo_data[i][0], 5
                    )
                else:
                    raw_solo_data[i][0] = round(
                        (interval[1] - interval[0] + 1) - raw_solo_data[i][0], 5
                    )

            # Векторизация ритма и соло
            rhythm_vector = vectorize_rhythm(raw_rhythm_data, signature)
            solo_vector = vectorize_solo(raw_solo_data, signature)

            # Важная проверка: вектора должны быть синхронны по длине
            if len(rhythm_vector) != len(solo_vector):
                raise Exception(
                    f"Размеры rhythm и solo не совпадают: {len(rhythm_vector)} vs {len(solo_vector)}"
                )

            rhythm_vectors.append(rhythm_vector)
            solo_vectors.append(solo_vector)
            print(f"✅ Успешно обработано: {song_info[0]}")

        except Exception as e:
            errors.append(f'{song_info[0]} - {e}')

    if errors:
        print("\n❌ Ошибки обработки:")
        for er in errors:
            print(er)

    # Создание множества уникальных аккордов для вычисления похожести песен
    chord_sets = {}
    for idx, vector in enumerate(rhythm_vectors):
        chord_sets[idx] = set(vector)

    print(f"\nЛог последовательности песен:\n0) {songs[0][0].split('.')[0]}")

    # Поиск процента пересечения меньшего множества с большим
    def similarity(a, b):
        if not a or not b:
            return 0.0
        small = a if len(a) <= len(b) else b
        big = b if small is a else a
        return int(len(small & big) / len(small) * 100)

    # Сортировка песен по принципу максимальной похожести
    keys_sorted = list(chord_sets.keys())
    sum_scores = 0

    for i in range(len(keys_sorted) - 1):
        cur = keys_sorted[i]
        best_j = i + 1
        best_score = -1

        for j in range(i + 1, len(keys_sorted)):
            score = similarity(chord_sets[cur], chord_sets[keys_sorted[j]])
            if score > best_score:
                best_score = score
                best_j = j

        keys_sorted[i + 1], keys_sorted[best_j] = keys_sorted[best_j], keys_sorted[i + 1]
        sum_scores += best_score
        print(f"{i+1}) {songs[keys_sorted[i+1]][0].split('.')[0]} — {best_score}%")

    print(f"\n✅ Средняя похожесть: {sum_scores/(len(keys_sorted)-1):.2f}%")

    # Переставление данных в порядке похожести
    rhythm_vectors_sorted = [rhythm_vectors[i] for i in keys_sorted]
    solo_vectors_sorted = [solo_vectors[i] for i in keys_sorted]

    # Формирование двух больших вектора
    big_rhythm = []
    big_solo = []

    for v in rhythm_vectors_sorted:
        big_rhythm.extend(v)
    for v in solo_vectors_sorted:
        big_solo.extend(v)

    if len(big_rhythm) != len(big_solo):
        raise Exception(f"Итоговые вектора разной длины: {len(big_rhythm)} vs {len(big_solo)}")

    combined_vectors = {
        "rhythm": big_rhythm,
        "solo": big_solo
    }

    # Сохранение результата
    output = 'data/processed/train_vectors.json'
    with open(output, 'w', encoding='utf-8') as f:
        json.dump(combined_vectors, f, ensure_ascii=False, indent=4)

    print(f"\n💾 Сохранено: {output}")
    print(f"📏 Длина в тактах (4/4): {len(big_rhythm) / 48}")