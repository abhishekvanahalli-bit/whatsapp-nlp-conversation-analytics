"""
Optional Hindi / Marathi function-word list (Devanagari and romanised), OFF by default.

This is a small, hand-written list of very frequent function words (pronouns, postpositions, auxiliaries,
conjunctions, question words). It is NOT taken from a published resource and has NOT been validated against a
corpus, so it makes no recall claim: words it misses will still appear in rankings. Precision was preferred over
coverage, so a word is left out when it is also an ordinary English word, a common name or a content word in
chats, for example: hi (greeting), main, jo, tab, mat, pan, kal, aaj, abhi, bas.

The default analysis uses the English list only (preprocessor.STOPWORDS) and is unchanged. Turn this list on
with `--indic-stopwords` (command line), the dashboard sidebar option, or WA_INDIC_STOPWORDS=1.
Romanised spellings vary widely; only common spellings are listed. See docs/language_and_keyword_design.md.
"""

DEVANAGARI = """
है हैं था थी थे हो होगा होगी होंगे का की के को से में पर और या भी ही नहीं न तो कि क्या क्यों कैसे कहाँ कौन
यह ये वह वो इस उस इन उन मेरा मेरी मेरे तेरा तेरी तेरे आप हम तुम मैं कुछ कोई एक बहुत जब तब अगर लेकिन फिर सब
रहा रही रहे गया गई गए कर करो करना किया लिए साथ तक मत चाहिए वाला वाली वाले
आहे आहेत होते होती होता नाही नाहीत आणि व किंवा पण का काय कसे कसा कसं कुठे कोण हे हा ही ते तो ती त्या
तिला त्याला मला तुला आम्ही तुम्ही आपण मी तू माझे माझी माझा तुझे तुझी तुझा आपले पासून मध्ये साठी वर खाली
ला ना तर आता इथे तिथे असे असा अशी या ह्या त्यात ज्या जे जो जी म्हणून झाले झाला झाली करा करू करणे
असल्यास असेल आले आली आला येणार
""".split()

ROMANISED = """
hai hain tha thi ho hoga hogi honge ka ke ki ko se mein par aur ya bhi nahi nahin na kya kyun kyu kaise kahan kaun
ye yeh wo woh un mera meri mere tera teri tere tu tum aap hum kuch koi ek bahut bohot toh jab agar lekin phir sab
raha rahi rahe gaya gayi gaye kar karo karna kiya kiye liye saath tak chahiye wala wali wale
ahe aahe ahet aahet hote hoti hota nahi nahit ani kay kasa kasi kase kuthe kon mi majha majhi mazha mazhi tujha
tujhi tumhi amhi aamhi aapan mala tula tyala tila ata hoy asa ashi ase mhanun jhala jhali jhale kara karu
""".split()

HINDI_MARATHI_STOPWORDS = frozenset(DEVANAGARI) | frozenset(ROMANISED)

# Words that must stay out of the list (ordinary English words, names or content words); checked by a test.
EXCLUDED_ON_PURPOSE = frozenset("hi main jo tab mat pan kal aaj abhi bas the are me to in is us ok".split())
