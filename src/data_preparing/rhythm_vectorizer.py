import json

def recognize_chord(chord_data, chord_dict):
    # Преобразование ноты из (value, string) в общую числовую шкалу
    notes = []
    for note in chord_data:
        if note[1] > 2:  # струны 3-6
            notes.append(note[0] + 5 * (6 - note[1]))
        else:  # струны 1-2
            notes.append(note[0] - 1 + 5 * (6 - note[1]))

    # Сортирование сверху вниз и сводим к 12-тонной шкале
    notes = notes[::-1]
    notes = set([(note + 4) % 12 for note in notes])

    # Поиск точного совпадения с первым тремя нотами аккорда
    for chord_name, chord_variants in chord_dict.items():
        for chord_notes in chord_variants:
            if set(chord_notes) == set(list(notes)[:3]):
                return list(chord_dict.keys()).index(chord_name)

    # Если точного совпадения нет — поиск аккорда с максимальным пересечением
    max_match = 0
    recognized_chord = ""
    for chord_name, chord_variants in chord_dict.items():
        for chord_notes in chord_variants:
            match_count = len(notes.intersection(set(chord_notes)))
            if match_count > max_match:
                max_match = match_count
                recognized_chord = chord_name

    return list(chord_dict.keys()).index(recognized_chord)


def vectorize_rhythm(raw_rhythm_data, signature):
    # Общая длительность в четвертях
    full_duration = int(sum([i[0] for i in raw_rhythm_data]) / signature * 4)

    # Загрузка словаря аккордов
    path = "data/metadata/chord_dict.json"
    try:
        with open(path, 'r', encoding='utf-8') as f:
            chord_dict = json.load(f)
    except Exception as e:
        print(f"Ошибка загрузки словаря аккордов: {e}")
        exit()

    last_chord = [-1, 0]  # индекс текущего аккорда и момент окончания
    rhythm_vector = []

    # Дискретизация: 1 единица = 1/12 четверти
    for unit in range(full_duration * 12 * signature):
        # Если достигли конца предыдущего аккорда — берётся новый
        if unit / 12 / signature >= last_chord[1]:
            last_chord[0] += 1
            last_chord[1] += raw_rhythm_data[last_chord[0]][0] / signature * 4

            # Корректировка накопленной ошибки float
            if abs(last_chord[1] - round(last_chord[1])) < 1e-6:
                last_chord[1] = round(last_chord[1])

            # Если ноты отсутствуют — повторяем предыдущий аккорд
            if raw_rhythm_data[last_chord[0]][1] == []:
                if rhythm_vector:
                    rhythm_vector.append(rhythm_vector[-1])
                else:
                    # Находим первый непустой аккорд, если в начале пусто
                    idx = 0
                    while rhythm_vector == []:
                        if raw_rhythm_data[idx][1] != []:
                            chord = recognize_chord(raw_rhythm_data[idx][1], chord_dict)
                            rhythm_vector.append(chord)
                        idx += 1
            else:
                # Распознование текущго аккорд
                current_chord = recognize_chord(raw_rhythm_data[last_chord[0]][1], chord_dict)
                rhythm_vector.append(current_chord)
        else:
            # Продложение предыдущего аккорда
            rhythm_vector.append(rhythm_vector[-1])

    return rhythm_vector