import os
from inference.chord_input_vectorizer import chord_input_vectorize
from inference.solo_generator import generate_solo
from inference.solo_txt_exporter import txt_export
from inference.menu_text import (
    main_menu_text, enter_chords_example_text, project_info
)

cls = lambda : os.system('cls' if os.name=='nt' else 'clear')

if __name__ == "__main__":
    while True:
        cls()
        print(main_menu_text)
        choice = input("> ").strip()
        match choice:
            case "1":
                while True:
                    cls()
                    print("Выберите музыкальный размер:\n1. 4/4\n2. 3/4")
                    signature_choice = input("> ").strip()
                    signature = 0
                    match signature_choice:
                        case "1":
                            signature = 4
                        case "2":
                            signature = 3
                        case _:
                            continue
                    break
                cls()
                print(enter_chords_example_text)
                chord_input = input("> ").strip()
                chords = chord_input_vectorize(chord_input, signature)
                if chords is None:
                    print("Ошибка: неверный формат ввода аккордов. Попробуйте ещё раз.")
                    input("Нажмите Enter, чтобы продолжить...")
                    continue
                solo_notes = []
                while True:
                    try:
                        solo_notes = generate_solo(chords)
                    except:
                        continue
                    break
                solo_filepath = txt_export(solo_notes, signature)
                print("Соло сгенерировано успешно в файл:", solo_filepath)
                input("Нажмите Enter, чтобы продолжить...")
            case "2":
                cls()
                print(project_info)
                input("\nНажмите Enter, чтобы продолжить...")
            case "3":
                break