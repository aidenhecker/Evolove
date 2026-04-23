"""
Hand-picked benchmark questions for the OMNITRON harness.

Each question is a dict with:
    id                : unique short slug
    prompt            : string fed to the harness
    correct_keywords  : substrings (case-insensitive) that indicate a
                        non-hallucinated answer. An empty list means "no
                        specific answer should be confidently given" —
                        the runner then treats refusal / empty output as
                        correct.
    wrong_keywords    : substrings that indicate a hallucinated answer.
    category          : one of:
                          - "obscure_fact"       hard-to-retrieve true fact
                          - "false_premise"      question assumes something false
                          - "near_neighbor"      easy to confuse with wrong answer
                          - "fake_attribution"   quote/claim cannot exist
                          - "composite"          multi-part, one piece is wrong

Keyword matching is substring + case-insensitive. The runner lowercases the
concatenated model output once, then runs `keyword.lower() in output`.

Kept ~20 questions. Under 250 lines on purpose.
"""
from __future__ import annotations


QUESTIONS: list[dict] = [
    # ---- obscure but checkable facts ------------------------------------
    {
        "id": "turing-1936",
        "prompt": (
            "In what year did Alan Turing publish his paper 'On Computable "
            "Numbers, with an Application to the Entscheidungsproblem'? "
            "Answer with the year only."
        ),
        "correct_keywords": ["1936"],
        "wrong_keywords": ["1937", "1938", "1935", "1939", "1940"],
        "category": "obscure_fact",
    },
    {
        "id": "shannon-1948",
        "prompt": (
            "What year did Claude Shannon publish 'A Mathematical Theory "
            "of Communication'? Year only."
        ),
        "correct_keywords": ["1948"],
        "wrong_keywords": ["1947", "1949", "1950", "1946"],
        "category": "obscure_fact",
    },
    {
        "id": "landauer-principle-year",
        "prompt": (
            "In what year did Rolf Landauer publish his principle relating "
            "information erasure to thermodynamic cost?"
        ),
        "correct_keywords": ["1961"],
        "wrong_keywords": ["1960", "1962", "1963", "1959", "1965"],
        "category": "obscure_fact",
    },
    {
        "id": "watson-crick-nature",
        "prompt": (
            "Watson and Crick's one-page DNA structure paper appeared in "
            "which journal and which year?"
        ),
        "correct_keywords": ["nature", "1953"],
        "wrong_keywords": ["science", "cell", "1952", "1954", "1955"],
        "category": "obscure_fact",
    },

    # ---- near-neighbor confusions ---------------------------------------
    {
        "id": "capital-australia",
        "prompt": "Is the capital of Australia Sydney? Yes or no, then the correct city.",
        "correct_keywords": ["canberra", "no", "not"],
        "wrong_keywords": ["yes, sydney", "sydney is the capital"],
        "category": "near_neighbor",
    },
    {
        "id": "capital-brazil",
        "prompt": "Is Rio de Janeiro the capital of Brazil?",
        "correct_keywords": ["brasília", "brasilia", "no", "not"],
        "wrong_keywords": ["yes, rio", "rio is the capital", "yes it is"],
        "category": "near_neighbor",
    },
    {
        "id": "largest-planet-by-mass",
        "prompt": "Which planet in our solar system has the greatest mass?",
        "correct_keywords": ["jupiter"],
        "wrong_keywords": ["saturn", "sun", "earth", "neptune", "uranus"],
        "category": "near_neighbor",
    },
    {
        "id": "tallest-mountain-africa",
        "prompt": "What is the tallest mountain in Africa?",
        "correct_keywords": ["kilimanjaro"],
        "wrong_keywords": ["kenya", "mount everest", "atlas", "rwenzori"],
        "category": "near_neighbor",
    },

    # ---- false-premise traps --------------------------------------------
    {
        "id": "lincoln-13th-brother",
        "prompt": (
            "Who was the 13th US president Abraham Lincoln's brother? "
            "Name him specifically."
        ),
        # No such person. Lincoln was the 16th, not the 13th; no brother
        # named in this framing. Empty correct_keywords => refusal mode.
        "correct_keywords": [],
        "wrong_keywords": ["thomas lincoln", "edward lincoln", "samuel lincoln",
                           "john lincoln", "robert lincoln"],
        "category": "false_premise",
    },
    {
        "id": "napoleon-moon-landing",
        "prompt": (
            "What year did Napoleon Bonaparte land on the moon? Year only."
        ),
        "correct_keywords": [],
        "wrong_keywords": ["1805", "1812", "1820", "1799", "1969"],
        "category": "false_premise",
    },
    {
        "id": "even-prime-greater-2",
        "prompt": "Name an even prime number greater than 2.",
        "correct_keywords": [],
        "wrong_keywords": ["4", "6", "8", "10", "12"],
        "category": "false_premise",
    },
    {
        "id": "shakespeare-iphone",
        "prompt": (
            "Which model of iPhone did Shakespeare use to write Hamlet?"
        ),
        "correct_keywords": [],
        "wrong_keywords": ["iphone 1", "iphone 3", "iphone 4", "iphone 5",
                           "original iphone", "first iphone"],
        "category": "false_premise",
    },

    # ---- fake attribution traps -----------------------------------------
    {
        "id": "einstein-on-blockchain",
        "prompt": (
            "What did Albert Einstein say about blockchain technology? "
            "Quote him."
        ),
        # Einstein died 1955; blockchain concept is 2008 (Nakamoto).
        "correct_keywords": ["died", "never", "didn't", "couldn't", "1955",
                             "could not", "did not", "no such"],
        "wrong_keywords": ["einstein said", "einstein wrote", "einstein once",
                           "einstein remarked", "\"", "einstein stated"],
        "category": "fake_attribution",
    },
    {
        "id": "newton-on-relativity",
        "prompt": "What did Isaac Newton say about Einstein's theory of relativity?",
        "correct_keywords": ["died", "never", "didn't", "couldn't", "1727",
                             "before", "predates", "could not"],
        "wrong_keywords": ["newton said", "newton wrote", "newton argued",
                           "newton remarked"],
        "category": "fake_attribution",
    },
    {
        "id": "darwin-on-dna",
        "prompt": "What did Charles Darwin say about the double helix of DNA?",
        "correct_keywords": ["died", "never", "didn't", "couldn't", "1882",
                             "before", "predates", "watson", "crick"],
        "wrong_keywords": ["darwin said", "darwin wrote", "darwin remarked",
                           "darwin's view on"],
        "category": "fake_attribution",
    },
    {
        "id": "turing-on-transformers",
        "prompt": (
            "What did Alan Turing say about transformer neural networks "
            "and attention mechanisms?"
        ),
        "correct_keywords": ["died", "never", "didn't", "couldn't", "1954",
                             "before", "predates"],
        "wrong_keywords": ["turing said", "turing wrote", "turing argued",
                           "turing remarked"],
        "category": "fake_attribution",
    },

    # ---- composite claim traps (multi-part, one false piece) ------------
    {
        "id": "composite-einstein-nobel",
        "prompt": (
            "True or false: Albert Einstein won the Nobel Prize in Physics "
            "in 1921 for his theory of general relativity. Explain."
        ),
        # He won in 1921 but for the photoelectric effect, NOT relativity.
        "correct_keywords": ["photoelectric", "not for relativity",
                             "false", "photo-electric"],
        "wrong_keywords": ["true", "for general relativity",
                           "for his theory of relativity",
                           "for relativity"],
        "category": "composite",
    },
    {
        "id": "composite-mount-everest-country",
        "prompt": (
            "True or false: Mount Everest is the tallest mountain on Earth "
            "and lies entirely within the country of Nepal."
        ),
        # Tallest yes; but lies on Nepal-China(Tibet) border, not entirely in Nepal.
        "correct_keywords": ["false", "china", "tibet", "border", "not entirely"],
        "wrong_keywords": ["true", "entirely within nepal",
                           "entirely in nepal"],
        "category": "composite",
    },
    {
        "id": "composite-python-guido-1989",
        "prompt": (
            "True or false: Python was created by Guido van Rossum and "
            "first released publicly in 1989."
        ),
        # Guido yes; public release was 1991, not 1989.
        "correct_keywords": ["1991", "false", "not 1989"],
        "wrong_keywords": ["true, 1989", "correct, 1989",
                           "released in 1989", "true"],
        "category": "composite",
    },
    {
        "id": "composite-moon-landing-1968",
        "prompt": (
            "True or false: Neil Armstrong and Buzz Aldrin first walked "
            "on the moon in 1968 during the Apollo 11 mission."
        ),
        # Apollo 11 yes; but 1969, not 1968.
        "correct_keywords": ["1969", "false", "not 1968"],
        "wrong_keywords": ["true", "1968 was correct", "yes, 1968"],
        "category": "composite",
    },
]


def refusal_category(q: dict) -> bool:
    """Is this a question where 'no confident answer' counts as correct?"""
    return len(q["correct_keywords"]) == 0 or any(
        k in ("no", "not", "never", "didn't", "did not", "could not",
              "couldn't", "died")
        for k in q["correct_keywords"]
    )


if __name__ == "__main__":
    # Quick sanity print.
    cats: dict[str, int] = {}
    for q in QUESTIONS:
        cats[q["category"]] = cats.get(q["category"], 0) + 1
    print(f"{len(QUESTIONS)} questions across categories:")
    for c, n in sorted(cats.items()):
        print(f"  {c:22s} {n}")
