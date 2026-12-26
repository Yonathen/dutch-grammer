# Dutch Grammar — from zero to advanced

A free Dutch grammar workbook explained in simple English, from your first Dutch sound (A1) to advanced grammar (B2–C1). There are 44 topics. Each one has examples you can listen to, a pronunciation guide in English letters and in Amharic letters (ፊደል), common mistakes, new words and practice exercises.

## Levels

| Level | File | Topics |
|---|---|---|
| A: Foundations (A1) | [index.html](index.html) | 1–14: pronunciation, pronouns, zijn/hebben, present tense, de/het, plurals, word order, questions, negation, numbers and time, adjectives |
| B: Elementary (A2) | [Dutch_Grammar_Level_B.html](Dutch_Grammar_Level_B.html) | 15–27: object pronouns, modal verbs, future, imperative, separable and reflexive verbs, prepositions, perfect and simple past, irregular verbs, comparatives, diminutives |
| C: Intermediate (B1) | [Dutch_Grammar_Level_C.html](Dutch_Grammar_Level_C.html) | 28–36: joining words, subordinate and relative clauses, *er*, *te/om te*, past perfect, *zou*, reported speech, *ervan/daarmee* |
| D: Advanced (B2–C1) | [Dutch_Grammar_Level_D.html](Dutch_Grammar_Level_D.html) | 37–44: passive, verb clusters, double infinitive, participles, old forms, little words (*maar, toch, wel*), formal and informal, idioms |

The same content is also available as an Excel workbook: [Dutch_Grammar.xlsx](Dutch_Grammar.xlsx).

## How each topic is built

Each topic starts with **🃏 flash cards** made from that topic: its examples, new words, common mistakes and practice exercises. Tap a card to turn it over; 🔊 plays the Dutch, and you can choose Dutch → English or English → Dutch, shuffle, and practise again the cards you missed. On a phone you can swipe between cards.

After the flash cards come six parts:

1. **English first:** the grammar idea explained in plain English.
2. **The Dutch rule:** step by step, with tables.
3. **Examples:** each has the Dutch sentence, how to say it, the English, a word-by-word translation and a 🔊 sound button.
4. **Common mistakes:** the wrong and right sentence side by side.
5. **New words:** the vocabulary used in the topic.
6. **Practice:** exercises. Cover the answer, try it yourself, then check.

## How to use it

- **Online:** open the site and start on the *Start Here* tab. Use the tabs at the bottom to move between topics, and the *Level A–D* buttons to switch between levels.
- **On your computer:** download or clone this repository and open `index.html` in Chrome or Safari. Keep the `audio/` folder next to the HTML files, or the sound buttons stop working.
- **On a phone:** the pages adapt to small screens. Tables turn into easy-to-read cards and the play buttons are large enough to tap.
- **Keyboard:** <kbd>Alt</kbd> + <kbd>←</kbd> / <kbd>→</kbd> goes to the previous or next topic.

## Pronunciation help

- **🔊 Play** plays a recording of the Dutch (a Netherlands-Dutch computer voice). If a file cannot play, the page falls back to the browser's built-in Dutch voice.
- **How to say it** spells each word with English-style letters, and the stressed syllable is in CAPITALS.
- **The purple Amharic line** gives the same pronunciation in ፊደል:
  - **bold** = the stressed syllable
  - **ː** = a long vowel
  - **underlined** = a round-lips sound that Amharic doesn't have (eu, ui, uu)
  - **ኸ / ኽ** = the Dutch throat sound (g, ch)

## Folder layout

```
index.html                      Level A (start here)
Dutch_Grammar_Level_B/C/D.html  Levels B, C and D
Dutch_Grammar.xlsx              the same workbook in Excel
audio/                          sound files, one folder per topic
_build/                         Python scripts that generated the workbook
```

## Building

The lessons live in `_build/content/` (one Python file per topic). `_build/build.py` makes the Excel file and the audio, and `_build/to_html.py` turns the Excel file into HTML. Audio is recorded with the macOS `say` command (voice *Xander*), so the build needs macOS and `openpyxl`.

```bash
python3 _build/build.py            # workbook + audio + HTML
python3 _build/build.py --no-audio # skip the sound files
python3 _build/add_flashcards.py   # put the flash-card decks at the top of every topic
```

> **Note:** some features were added straight into the HTML files and are not yet in the build scripts: the Amharic pronunciation lines, the mobile layout, the extra sound columns in topic 1 (vowel combinations and consonants), and the `index.html` name for Level A. Running the build will overwrite them.

Veel succes! (Good luck!)
# dutch-vocabulary
