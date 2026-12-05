import random

MAX_MISTAKES = 6
WORD_FILE = "words.txt"

# ---------- 1. Load the words from the downloaded file ----------
def load_words(filename):
    try:
        with open(filename, encoding="utf-8") as f:
            text = f.read()
    except FileNotFoundError:
        print(f"Error: '{filename}' not found.")
        print("Put it in the same folder as hangman.py and try again.")
        raise SystemExit

    # split() works for one-word-per-line AND words separated by spaces/commas
    words = [w.lower() for w in text.replace(",", " ").split()
             if w.isalpha() and len(w) >= 5]

    if not words:
        print("Error: no usable words found in the file.")
        raise SystemExit
    return words


WORDS = load_words(WORD_FILE)

# ---------- 2. ASCII art: one picture for each number of mistakes (0 to 6) ----------
STAGES = [
r"""
  +---+
  |   |
      |
      |
      |
      |
=========""",
r"""
  +---+
  |   |
  O   |
      |
      |
      |
=========""",
r"""
  +---+
  |   |
  O   |
  |   |
      |
      |
=========""",
r"""
  +---+
  |   |
  O   |
 /|   |
      |
      |
=========""",
r"""
  +---+
  |   |
  O   |
 /|\  |
      |
      |
=========""",
r"""
  +---+
  |   |
  O   |
 /|\  |
 /    |
      |
=========""",
r"""
  +---+
  |   |
  O   |
 /|\  |
 / \  |
      |
=========""",
]


# ---------- 3. Helper functions ----------
def masked(word, correct):
    """Return the word with blanks, e.g. _ A _ H E O N"""
    return " ".join(c.upper() if c in correct else "_" for c in word)


def show_state(word, correct, wrong):
    print(STAGES[len(wrong)])
    print("\nWord:", masked(word, correct))
    print("Wrong letters:", " ".join(sorted(wrong)).upper() or "-")
    print(f"Lives left: {MAX_MISTAKES - len(wrong)}\n")


def get_guess(guessed):
    """Keep asking until the player gives one NEW letter."""
    while True:
        guess = input("Guess a letter: ").strip().lower()
        if len(guess) != 1 or not guess.isalpha():
            print("Please type one letter (A-Z).")
        elif guess in guessed:
            print(f"You already guessed '{guess.upper()}'. No life lost, try again.")
        else:
            return guess


# ---------- 4. One full game ----------
def play():
    word = random.choice(WORDS)
    correct = set()   # right letters
    wrong = set()     # wrong letters

    while True:
        show_state(word, correct, wrong)

        # Win: every letter of the word has been guessed
        if set(word) <= correct:
            print("*" * 30)
            print("   YOU WIN! Great job!")
            print("*" * 30)
            return

        # Lose: used all 6 mistakes
        if len(wrong) >= MAX_MISTAKES:
            print("#" * 30)
            print("   GAME OVER! You lost.")
            print(f"   The word was: {word.upper()}")
            print("#" * 30)
            return

        guess = get_guess(correct | wrong)
        if guess in word:
            correct.add(guess)
            print("Good guess!")
        else:
            wrong.add(guess)
            print("Wrong guess!")


# ---------- 5. Main menu / play again ----------
def main():
    print("=== HANGMAN ===")
    print(f"Loaded {len(WORDS)} words.")
    while True:
        play()
        again = input("\nPlay again? (y/n): ").strip().lower()
        if again != "y":
            print("Thanks for playing!")
            break


if __name__ == "__main__":
    main()