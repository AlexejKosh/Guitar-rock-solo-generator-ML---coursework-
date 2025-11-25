import json
import numpy as np
import os, sys
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"
from tensorflow.keras.models import Model
from tensorflow.keras.layers import (
    Input, Embedding, LSTM, Dense, TimeDistributed, LayerNormalization
)
from tensorflow.keras.callbacks import ModelCheckpoint, ReduceLROnPlateau, EarlyStopping
from tensorflow.keras.optimizers import Adam

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

WINDOW_SIZE = 384
DATA_PATH = "data/processed/train_vectors.json"
MODEL_PATH = "models/generate_solo_lstm.keras"
META_PATH = "models/lstm_meta.json"

def build_windows(rhythm, solo, window_size):
    X = []
    Y = []

    last_effect_1, last_effect_2 = 1, 1

    for i in range(0, len(rhythm) - window_size + 1, 2):
        x_window = rhythm[i : i + window_size]
        y_window = solo[i : i + window_size]

        last_effect_1 = y_window[0][1] if y_window[0][1] != 6 else last_effect_1
        last_effect_2 = y_window[0][3] if y_window[0][3] != 6 else last_effect_2
        y_window[0][1] = last_effect_1
        y_window[0][3] = last_effect_2

        X.append(x_window)
        Y.append(y_window)

    X = np.array(X, dtype=np.int32)
    Y = np.array(Y, dtype=np.int32)
    return X, Y

def build_model(window_size, meta_data):

    inp = Input(shape=(window_size,), dtype='int32', name='chords_input')
    x = Embedding(input_dim=meta_data["num_chords"], output_dim=64, name='chord_embedding')(inp)
    x = LSTM(128, return_sequences=True, name='lstm_1')(x)
    x = LSTM(128, return_sequences=True, name='lstm_2')(x)
    x = LayerNormalization(name='layer_norm')(x)

    note1_out = TimeDistributed(Dense(meta_data["num_note1"], activation='softmax'), name='note1')(x)
    effect1_out = TimeDistributed(Dense(meta_data["num_effect1"], activation='softmax'), name='effect1')(x)
    note2_out = TimeDistributed(Dense(meta_data["num_note2"], activation='softmax'), name='note2')(x)
    effect2_out = TimeDistributed(Dense(meta_data["num_effect2"], activation='softmax'), name='effect2')(x)

    model = Model(inputs=inp, outputs=[note1_out, effect1_out, note2_out, effect2_out])
    model.compile(
        optimizer=Adam(0.0005),
        loss={
            'note1': 'sparse_categorical_crossentropy',
            'effect1': 'sparse_categorical_crossentropy',
            'note2': 'sparse_categorical_crossentropy',
            'effect2': 'sparse_categorical_crossentropy'
        }
    )
    return model

if __name__ == "__main__":
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    rhythm = data["rhythm"]
    solo = data["solo"]
    print(f"Датасет для обучения: {DATA_PATH} - успешно загружен. Длина : {len(rhythm)}")

    meta_data = {
        "num_chords": max(rhythm)+1,
        "num_note1": max(note[0] for note in solo)+1,
        "num_effect1": max(note[1] for note in solo)+1,
        "num_note2": max(note[2] for note in solo)+1,
        "num_effect2": max(note[3] for note in solo)+1,
        "window_size": WINDOW_SIZE,
    }
    with open(META_PATH, "w", encoding="utf-8") as f:
        json.dump(meta_data, f, indent=4)
    print(f"\nМетаданные для обучения сохранены в: {META_PATH}")

    X, Y = build_windows(rhythm, solo, WINDOW_SIZE)
    print(f"\nОкна для обучения построены.\nX-shape: {X.shape}\nY-shape: {Y.shape}\n")

    Y_note1 = Y[:,:,0]
    Y_effect1 = Y[:,:,1]
    Y_note2 = Y[:,:,2]
    Y_effect2 = Y[:,:,3]    

    checkpoint = ModelCheckpoint(MODEL_PATH, monitor='loss', save_best_only=True, verbose=0)
    reduce_lr = ReduceLROnPlateau(monitor='loss', factor=0.5, patience=6, min_lr=1e-6, verbose=0)
    early_stop = EarlyStopping(monitor='loss', patience=20, restore_best_weights=True, verbose=0)

    model = build_model(WINDOW_SIZE, meta_data)
    model.fit(
        X,
        {'note1': Y_note1, 'effect1': Y_effect1, 'note2': Y_note2, 'effect2': Y_effect2},
        epochs=100,
        batch_size=32,
        callbacks=[checkpoint, reduce_lr, early_stop]
    )

    print("\nОбучение успешно завершено. Модель сохранена в:", MODEL_PATH)