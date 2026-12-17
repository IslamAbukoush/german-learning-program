"""Complete German pronoun reference tables for covered-cell study.

Covers all seven German pronoun families with plain-English role labels
alongside traditional grammatical case names so beginners can learn forms
in context without studying grammar rules first.
"""

PRONOUN_GROUPS = [
    {
        "id": "personal",
        "title": "Personal",
        "summary": "I, me, to me — people and things",
        "tables": [
            {
                "title": "Personal pronouns",
                "note": "Start with Subject, Direct, and Indirect. Genitive forms are rare and mostly formal.",
                "columns": [
                    {"label": "Subject", "sub": "Nominative"},
                    {"label": "Direct object", "sub": "Accusative"},
                    {"label": "Indirect object", "sub": "Dative"},
                    {"label": "Of whom", "sub": "Genitive · formal"},
                ],
                "rows": [
                    {"label": "I", "sub": "1st sg.", "cells": ["ich", "mich", "mir", "meiner"]},
                    {"label": "you", "sub": "informal sg.", "cells": ["du", "dich", "dir", "deiner"]},
                    {"label": "he", "sub": "masculine", "cells": ["er", "ihn", "ihm", "seiner"]},
                    {"label": "she", "sub": "feminine", "cells": ["sie", "sie", "ihr", "ihrer"]},
                    {"label": "it", "sub": "neuter", "cells": ["es", "es", "ihm", "seiner"]},
                    {"label": "we", "sub": "1st pl.", "cells": ["wir", "uns", "uns", "unser"]},
                    {"label": "you all", "sub": "informal pl.", "cells": ["ihr", "euch", "euch", "euer"]},
                    {"label": "they", "sub": "3rd pl.", "cells": ["sie", "sie", "ihnen", "ihrer"]},
                    {"label": "you", "sub": "formal sg. / pl.", "cells": ["Sie", "Sie", "Ihnen", "Ihrer"]},
                ],
            }
        ],
    },
    {
        "id": "reflexive",
        "title": "Reflexive",
        "summary": "myself, yourself, oneself, each other",
        "tables": [
            {
                "title": "Reflexive pronouns",
                "note": "Used when the subject acts on itself. Only ich and du differ between direct and indirect.",
                "columns": [
                    {"label": "Direct", "sub": "Accusative"},
                    {"label": "Indirect", "sub": "Dative"},
                ],
                "rows": [
                    {"label": "myself", "sub": "ich", "cells": ["mich", "mir"]},
                    {"label": "yourself", "sub": "du", "cells": ["dich", "dir"]},
                    {"label": "himself / herself / itself", "sub": "er / sie / es", "cells": ["sich", "sich"]},
                    {"label": "ourselves", "sub": "wir", "cells": ["uns", "uns"]},
                    {"label": "yourselves", "sub": "ihr", "cells": ["euch", "euch"]},
                    {"label": "themselves", "sub": "sie", "cells": ["sich", "sich"]},
                    {"label": "yourself / yourselves", "sub": "Sie · formal", "cells": ["sich", "sich"]},
                ],
            },
            {
                "title": "Reciprocal & emphatic",
                "note": "Always invariable — they never change for case or gender.",
                "columns": [
                    {"label": "German", "sub": "Invariable"},
                ],
                "rows": [
                    {"label": "each other / one another", "sub": "reciprocal", "cells": ["einander"]},
                    {"label": "oneself / in person", "sub": "standard", "cells": ["selbst"]},
                    {"label": "oneself / in person", "sub": "colloquial", "cells": ["selber"]},
                ],
            },
        ],
    },
    {
        "id": "possessive",
        "title": "Possessive",
        "summary": "my, your, his, her, our, their",
        "tables": [
            {
                "title": "Owner stems & standalone forms",
                "note": "Choose the stem by who owns it. Standalone forms replace the noun (e.g. mine, yours).",
                "columns": [
                    {"label": "Base stem", "sub": "Before masc. / neut."},
                    {"label": "Standalone masc.", "sub": "Nominative"},
                    {"label": "Fem. / plural", "sub": "Nominative"},
                    {"label": "Standalone neut.", "sub": "Nominative"},
                ],
                "rows": [
                    {"label": "my / mine", "sub": "ich", "cells": ["mein", "meiner", "meine", "meines"]},
                    {"label": "your / yours", "sub": "du · informal", "cells": ["dein", "deiner", "deine", "deines"]},
                    {"label": "his", "sub": "er", "cells": ["sein", "seiner", "seine", "seines"]},
                    {"label": "her / hers", "sub": "sie", "cells": ["ihr", "ihrer", "ihre", "ihres"]},
                    {"label": "its", "sub": "es", "cells": ["sein", "seiner", "seine", "seines"]},
                    {"label": "our / ours", "sub": "wir", "cells": ["unser", "unserer", "unsere", "unseres"]},
                    {"label": "your / yours", "sub": "ihr · pl.", "cells": ["euer", "eurer", "eure", "eures"]},
                    {"label": "their / theirs", "sub": "sie · pl.", "cells": ["ihr", "ihrer", "ihre", "ihres"]},
                    {"label": "your / yours", "sub": "Sie · formal", "cells": ["Ihr", "Ihrer", "Ihre", "Ihres"]},
                ],
            },
            {
                "title": "Case endings (model: mein-)",
                "note": "Every owner stem above takes these exact endings according to the owned noun’s gender and case.",
                "columns": [
                    {"label": "Masculine", "sub": "der-noun"},
                    {"label": "Feminine", "sub": "die-noun"},
                    {"label": "Neuter", "sub": "das-noun"},
                    {"label": "Plural", "sub": "die-nouns"},
                ],
                "rows": [
                    {"label": "Subject", "sub": "Nominative", "cells": ["mein", "meine", "mein", "meine"]},
                    {"label": "Direct object", "sub": "Accusative", "cells": ["meinen", "meine", "mein", "meine"]},
                    {"label": "Indirect object", "sub": "Dative", "cells": ["meinem", "meiner", "meinem", "meinen"]},
                    {"label": "Of whom", "sub": "Genitive", "cells": ["meines", "meiner", "meines", "meiner"]},
                ],
            },
        ],
    },
    {
        "id": "demonstrative",
        "title": "Demonstrative",
        "summary": "that one, this one, such, the same",
        "tables": [
            {
                "title": "That one (der / die / das)",
                "note": "Very common in spoken German for pointing back to someone or something.",
                "columns": [
                    {"label": "Masculine", "sub": "der"},
                    {"label": "Feminine", "sub": "die"},
                    {"label": "Neuter", "sub": "das"},
                    {"label": "Plural", "sub": "die"},
                ],
                "rows": [
                    {"label": "Subject", "sub": "Nominative", "cells": ["der", "die", "das", "die"]},
                    {"label": "Direct object", "sub": "Accusative", "cells": ["den", "die", "das", "die"]},
                    {"label": "Indirect object", "sub": "Dative", "cells": ["dem", "der", "dem", "denen"]},
                    {"label": "Of that one", "sub": "Genitive", "cells": ["dessen", "deren", "dessen", "deren"]},
                ],
            },
            {
                "title": "This one (dieser)",
                "note": "Points to something close or just mentioned.",
                "columns": [
                    {"label": "Masculine", "sub": "der"},
                    {"label": "Feminine", "sub": "die"},
                    {"label": "Neuter", "sub": "das"},
                    {"label": "Plural", "sub": "die"},
                ],
                "rows": [
                    {"label": "Subject", "sub": "Nominative", "cells": ["dieser", "diese", "dieses", "diese"]},
                    {"label": "Direct object", "sub": "Accusative", "cells": ["diesen", "diese", "dieses", "diese"]},
                    {"label": "Indirect object", "sub": "Dative", "cells": ["diesem", "dieser", "diesem", "diesen"]},
                    {"label": "Of this one", "sub": "Genitive", "cells": ["dieses", "dieser", "dieses", "dieser"]},
                ],
            },
            {
                "title": "Other demonstratives",
                "note": "Shown in the subject (nominative) form.",
                "columns": [
                    {"label": "Masculine", "sub": "der"},
                    {"label": "Feminine", "sub": "die"},
                    {"label": "Neuter", "sub": "das"},
                    {"label": "Plural", "sub": "die"},
                ],
                "rows": [
                    {"label": "this", "sub": "short · invariable", "cells": [None, None, "dies", None]},
                    {"label": "that one over there", "sub": "formal", "cells": ["jener", "jene", "jenes", "jene"]},
                    {"label": "such a one", "sub": "like this", "cells": ["solcher", "solche", "solches", "solche"]},
                    {"label": "the very same one", "sub": "identical", "cells": ["derselbe", "dieselbe", "dasselbe", "dieselben"]},
                    {"label": "the same kind", "sub": "matching", "cells": ["dergleiche", "diegleiche", "dasgleiche", "diegleichen"]},
                ],
            },
        ],
    },
    {
        "id": "relative",
        "title": "Relative",
        "summary": "who, which, that, whose",
        "tables": [
            {
                "title": "who / which / that (der / die / das)",
                "note": "Matches the gender of the noun it refers to, and the case of its role in the new clause.",
                "columns": [
                    {"label": "Masculine", "sub": "der"},
                    {"label": "Feminine", "sub": "die"},
                    {"label": "Neuter", "sub": "das"},
                    {"label": "Plural", "sub": "die"},
                ],
                "rows": [
                    {"label": "Subject", "sub": "Nominative", "cells": ["der", "die", "das", "die"]},
                    {"label": "Direct object", "sub": "Accusative", "cells": ["den", "die", "das", "die"]},
                    {"label": "Indirect object", "sub": "Dative", "cells": ["dem", "der", "dem", "denen"]},
                    {"label": "Whose", "sub": "Genitive", "cells": ["dessen", "deren", "dessen", "deren"]},
                ],
            },
            {
                "title": "whoever / whatever",
                "note": "Used when there is no specific noun beforehand (e.g. whoever knows, whatever happens).",
                "columns": [
                    {"label": "Subject", "sub": "Nominative"},
                    {"label": "Direct object", "sub": "Accusative"},
                    {"label": "Indirect object", "sub": "Dative"},
                    {"label": "Whose", "sub": "Genitive"},
                ],
                "rows": [
                    {"label": "whoever", "sub": "person", "cells": ["wer", "wen", "wem", "wessen"]},
                    {"label": "whatever / which", "sub": "thing or idea", "cells": ["was", "was", None, "wessen"]},
                ],
            },
            {
                "title": "Formal alternative (welcher)",
                "note": "Same meaning as der / die / das; mostly written or formal.",
                "columns": [
                    {"label": "Masculine", "sub": "der"},
                    {"label": "Feminine", "sub": "die"},
                    {"label": "Neuter", "sub": "das"},
                    {"label": "Plural", "sub": "die"},
                ],
                "rows": [
                    {"label": "who / which", "sub": "Nominative", "cells": ["welcher", "welche", "welches", "welche"]},
                ],
            },
        ],
    },
    {
        "id": "interrogative",
        "title": "Interrogative",
        "summary": "who?, what?, which one?",
        "tables": [
            {
                "title": "Who? & What?",
                "note": "Same forms for singular and plural.",
                "columns": [
                    {"label": "Subject", "sub": "Nominative"},
                    {"label": "Direct object", "sub": "Accusative"},
                    {"label": "Indirect object", "sub": "Dative"},
                    {"label": "Whose", "sub": "Genitive"},
                ],
                "rows": [
                    {"label": "who?", "sub": "person", "cells": ["wer", "wen", "wem", "wessen"]},
                    {"label": "what?", "sub": "thing", "cells": ["was", "was", None, "wessen"]},
                ],
            },
            {
                "title": "Which one? (welcher)",
                "note": "Matches the gender and case of the thing you are asking about.",
                "columns": [
                    {"label": "Masculine", "sub": "der"},
                    {"label": "Feminine", "sub": "die"},
                    {"label": "Neuter", "sub": "das"},
                    {"label": "Plural", "sub": "die"},
                ],
                "rows": [
                    {"label": "Subject", "sub": "Nominative", "cells": ["welcher", "welche", "welches", "welche"]},
                    {"label": "Direct object", "sub": "Accusative", "cells": ["welchen", "welche", "welches", "welche"]},
                    {"label": "Indirect object", "sub": "Dative", "cells": ["welchem", "welcher", "welchem", "welchen"]},
                    {"label": "Of which", "sub": "Genitive", "cells": ["welches", "welcher", "welches", "welcher"]},
                ],
            },
            {
                "title": "What kind of one?",
                "note": "Shown in the subject (nominative) form.",
                "columns": [
                    {"label": "Masculine", "sub": "der"},
                    {"label": "Feminine", "sub": "die"},
                    {"label": "Neuter", "sub": "das"},
                    {"label": "Plural", "sub": "die"},
                ],
                "rows": [
                    {"label": "what kind of one?", "sub": "Nominative", "cells": ["was für einer", "was für eine", "was für eines", "was für welche"]},
                ],
            },
        ],
    },
    {
        "id": "indefinite",
        "title": "Indefinite",
        "summary": "one, someone, nobody, everyone, something, nothing",
        "tables": [
            {
                "title": "People (by case)",
                "note": "General or unspecified people.",
                "columns": [
                    {"label": "Subject", "sub": "Nominative"},
                    {"label": "Direct object", "sub": "Accusative"},
                    {"label": "Indirect object", "sub": "Dative"},
                    {"label": "Of whom", "sub": "Genitive"},
                ],
                "rows": [
                    {"label": "one / people in general", "sub": "general", "cells": ["man", "einen", "einem", None]},
                    {"label": "someone / somebody", "sub": "affirmative", "cells": ["jemand", "jemanden", "jemandem", "jemandes"]},
                    {"label": "nobody / no one", "sub": "negative", "cells": ["niemand", "niemanden", "niemandem", "niemandes"]},
                    {"label": "someone or other", "sub": "unspecified", "cells": ["irgendjemand", "irgendjemanden", "irgendjemandem", None]},
                    {"label": "someone or other", "sub": "colloquial", "cells": ["irgendwer", "irgendwen", "irgendwem", None]},
                ],
            },
            {
                "title": "Quantity & identity (by gender)",
                "note": "Shown in the subject (nominative) form.",
                "columns": [
                    {"label": "Masculine", "sub": "der"},
                    {"label": "Feminine", "sub": "die"},
                    {"label": "Neuter", "sub": "das"},
                    {"label": "Plural", "sub": "die"},
                ],
                "rows": [
                    {"label": "every / everyone", "sub": "all", "cells": ["jeder", "jede", "jedes", "alle"]},
                    {"label": "one / a single one", "sub": "singular", "cells": ["einer", "eine", "eines", None]},
                    {"label": "none / no one", "sub": "negative", "cells": ["keiner", "keine", "keines", "keine"]},
                    {"label": "some / many a", "sub": "subset", "cells": ["mancher", "manche", "manches", "manche"]},
                    {"label": "some or other", "sub": "unspecified", "cells": ["irgendwelcher", "irgendwelche", "irgendwelches", "irgendwelche"]},
                    {"label": "another one", "sub": "different", "cells": ["ein anderer", "eine andere", "ein anderes", "andere"]},
                ],
            },
            {
                "title": "Invariable & plural-only",
                "note": "Common standalone indefinite pronouns.",
                "columns": [
                    {"label": "German", "sub": "Pronoun"},
                ],
                "rows": [
                    {"label": "everything / all", "sub": "singular", "cells": ["alles"]},
                    {"label": "something", "sub": "standard", "cells": ["etwas"]},
                    {"label": "something or other", "sub": "unspecified", "cells": ["irgendetwas"]},
                    {"label": "nothing", "sub": "negative", "cells": ["nichts"]},
                    {"label": "both", "sub": "plural", "cells": ["beide"]},
                    {"label": "some / a few", "sub": "plural", "cells": ["einige"]},
                    {"label": "several", "sub": "plural", "cells": ["mehrere"]},
                    {"label": "much / a lot", "sub": "uncountable", "cells": ["viel"]},
                    {"label": "many", "sub": "plural", "cells": ["viele"]},
                    {"label": "little / not much", "sub": "uncountable", "cells": ["wenig"]},
                    {"label": "few", "sub": "plural", "cells": ["wenige"]},
                    {"label": "a few / a couple", "sub": "invariable", "cells": ["ein paar"]},
                    {"label": "a little bit", "sub": "invariable", "cells": ["ein bisschen"]},
                    {"label": "all (entire set)", "sub": "plural", "cells": ["sämtliche"]},
                ],
            },
        ],
    },
]


def pronoun_phrases():
    phrases = []
    for group in PRONOUN_GROUPS:
        for table in group["tables"]:
            for row in table["rows"]:
                for cell in row["cells"]:
                    if cell:
                        phrases.append(cell)
    return list(dict.fromkeys(phrases))
