def recognize_note_effect(note):
    # Определение типа приёма (эффекта) для данной ноты:
    # 1 — обычное извлечение, 2 — слайд, 3 — хаммер, 4 — пулл, 5 — бенд, 6 — связанная нота, 0 — нет ноты
    if note is None:
        return 0
    effect = note[2]
    note_type = note[3]

    if str(note_type).endswith("tie"):
        return 6

    if effect is not None:
        if effect.hammer:
            return 3
        elif len(effect.slides) > 0:
            return 2
        elif effect.bend is not None:
            return 5
        elif effect.grace is not None:
            return 4

    return 1

def recognize_note_value(value, string):    
    # Перевод высоты ноты с учётом струны (для уникализации одинаковых нот на разных струнах)
    if string > 2:
        return value + 1 + 5 * (6 - string)
    else:
        return value + 5 * (6 - string)

def process_new_note(raw_solo_data, note_idx, note_slot, infos_note, col_index):
    # Обработка новой ноты в последовательности
    note_slot[0] += 1
    note_slot[1] += raw_solo_data[note_slot[0]][0]

    # Коррекция накопленной ошибки при работе с плавающей точкой
    if abs(note_slot[1] - int(note_slot[1])) < 1e-6:
        note_slot[1] = int(note_slot[1])

    note_data = raw_solo_data[note_slot[0]][col_index]

    # Рассчёт время окончания ноты с учётом sustain (durationPercent)
    if note_data is not None:
        note_slot[2] = note_slot[1] + raw_solo_data[note_slot[0]][0] * note_data[4]
    else:
        note_slot[2] = note_slot[1] + raw_solo_data[note_slot[0]][0]

    note_effect = recognize_note_effect(note_data)

    # Добавление ноты в итоговый вектор
    if note_effect == 0:
        infos_note.append([0, 0])  # Пауза
    elif note_effect == 6:
        infos_note.append([infos_note[-1][0], note_effect])  # Связанная нота
    else:
        note_value = recognize_note_value(note_data[0], note_data[1])
        infos_note.append([note_value, note_effect])

def vectorize_solo(raw_solo_data, signature):
    # Преобразование данных соло-гитары в дискретный вектор
    full_duration = int(sum([i[0] for i in raw_solo_data]))

    infos_note1 = []
    infos_note2 = []
    solo_vector = []

    # note_slot = [индекс, время начала, время окончания]
    last_note1 = [-1, 0, 0]
    last_note2 = [-1, 0, 0]
    
    # Основной цикл дискретизации (1 единица — 1/12 от четверти)
    for unit in range(full_duration * 12 * signature):
        # Проверка, начинается ли новая нота
        if unit / 12 / signature >= last_note1[1]:
            process_new_note(raw_solo_data, last_note1[0], last_note1, infos_note1, 1)
            process_new_note(raw_solo_data, last_note2[0], last_note2, infos_note2, 2)
        else:
            # Продолжение звучания предыдущих нот
            if unit / 12 / signature < last_note1[2]:
                if infos_note1[-1][1] != 0:
                    infos_note1.append([infos_note1[-1][0], 6])     # Связанная
                else:
                    infos_note1.append(infos_note1[-1])             # Продолжение
            else:
                infos_note1.append([0, 0])                          # Пауза

            if unit / 12 / signature < last_note2[2]:
                if infos_note2[-1][1] != 0:
                    infos_note2.append([infos_note2[-1][0], 6])
                else:
                    infos_note2.append(infos_note2[-1])
            else:
                infos_note2.append([0, 0])

    # Соединение результатов по двум нотам в один общий вектор
    for idx in range(len(infos_note1)):
        solo_vector.append(infos_note1[idx] + infos_note2[idx])

    return solo_vector
