import os, sys
from datetime import datetime

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

# Стартовое состояние табулатуры для нового такта
EMPTY_STRINGS = {
    'e': "e| -",
    'B': "B| -",
    'G': "G| -",
    'D': "D| -",
    'A': "A| -",
    'E': "E| -"
}


def recognize_string(note, effect):
    # Определение, на какой струне и какой лад
    if note == 0:
        return ()
    if 1 <= note <= 8:
        string, fret = 'E', str(note - 1)
    elif 9 <= note <= 15:
        string, fret = 'A', str(note - 6)
    elif 16 <= note <= 22:
        string, fret = 'D', str(note - 11)
    elif 23 <= note <= 29:
        string, fret = 'G', str(note - 16)
    elif 30 <= note <= 35:
        string, fret = 'B', str(note - 20)
    else:
        string, fret = 'e', str(note - 26)

    # Применение эффектов
    if effect == 2:
        fret = '/' + fret
    elif effect == 3:
        fret = 'h' + fret
    elif effect == 4:
        fret = fret + 'p'
    elif effect == 5:
        fret = fret + 'b'
    return string, fret

# Добавление нот в табулатуру
def add_note_to_tab(strings, note1, note2):
    # Добавляем одну или две ноты в текущую табулатуру
    if note1 != () and note2 == ():
        other_strings = [s for s in strings if s != note1[0]]
        note_1_text = note1[1]
        for s in other_strings:
            strings[s] += '-' * len(note_1_text)
        strings[note1[0]] += note_1_text
    elif note1 == () and note2 != ():
        other_strings = [s for s in strings if s != note2[0]]
        note_2_text = note2[1]
        for s in other_strings:
            strings[s] += '-' * len(note_2_text)
        strings[note2[0]] += note_2_text
    elif note1 != () and note2 != ():
        # Две ноты на разных или одной струне
        other_strings = [s for s in strings if s not in (note1[0], note2[0])]
        note_1_text, note_2_text = note1[1], note2[1]
        if note1[0] != note2[0]:
            # Выравнивание длин для табуляции
            max_len = max(len(note_1_text), len(note_2_text))
            note_1_text = note_1_text.ljust(max_len, '-')
            note_2_text = note_2_text.ljust(max_len, '-')
            for s in other_strings:
                strings[s] += '-' * max_len
            strings[note1[0]] += note_1_text
            strings[note2[0]] += note_2_text
        else:
            # Обе ноты на одной струне — объединяем
            for s in other_strings:
                strings[s] += '-' * (len(note_1_text) + len(note_2_text) + 1)
            strings[note1[0]] += f"{note_1_text}+{note_2_text}"

    # Добавление разделителя между нотами
    for s in strings:
        strings[s] += '-'

# Экспорт соло в текстовую табулатуру
def txt_export(solo, signature):
    final_tab = f"Музыкальный размер: {signature}/4.\n\n"
    last_duration = 0
    strings = EMPTY_STRINGS.copy()
    bar = 1

    for i in range(len(solo)):
        if i == 0:
            # Первый такт
            note1 = recognize_string(solo[i][0], solo[i][1])
            note2 = recognize_string(solo[i][2], solo[i][3])
            add_note_to_tab(strings, note1, note2)
        elif i == len(solo) - 1:
            # Последний такт
            final_tab += f"Такт {bar}:\n"
            for s in strings.values():
                final_tab += s + '|\n'
        else:
            # Новый такт
            if i % (12 * signature) == 0:
                final_tab += f"Такт {bar}:\n"
                for s in strings.values():
                    final_tab += s + '|\n'
                bar += 1
                final_tab += '\n'
                last_duration = 0
                strings = EMPTY_STRINGS.copy()
                # Дублирование предыдущих ноты в скобках
                if solo[i][0] == solo[i-1][0] and solo[i][2] == solo[i-1][2]:
                    note1 = recognize_string(solo[i][0], solo[i][1])
                    note2 = recognize_string(solo[i][2], solo[i][3])
                    if note1 != () and note2 != ():
                        add_note_to_tab(strings, (note1[0], f"({note1[1]})"), (note2[0], f"({note2[1]})"))
                    elif note1 != ():
                        add_note_to_tab(strings, (note1[0], f"({note1[1]})"), ())
                    elif note2 != ():
                        add_note_to_tab(strings, (), (note2[0], f"({note2[1]})"))

            # Обработка повторов и новых нот
            if solo[i][0] == solo[i-1][0] and solo[i][2] == solo[i-1][2]:
                last_duration += 1
                if last_duration == 3:
                    add_note_to_tab(strings, (), ())
                    last_duration = 0
            else:
                note1 = recognize_string(solo[i][0], solo[i][1])
                note2 = recognize_string(solo[i][2], solo[i][3])
                if solo[i][1] in [0, 6] and note1 != ():
                    note1 = (note1[0], f"({note1[1]})")
                if solo[i][3] in [0, 6] and note2 != ():
                    note2 = (note2[0], f"({note2[1]})")
                add_note_to_tab(strings, note1, note2)
                last_duration = 0

    # Сохранение табулатуры в файл
    filepath = 'data/generated/generated_solo_' + datetime.now().strftime("%Y%m%d_%H%M%S") + '.txt'
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(final_tab)

    return filepath