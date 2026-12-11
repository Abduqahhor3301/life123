import sqlite3

c = sqlite3.connect("site.db")

fixes = [
    ("Life",       "What am I doing?"),
    ("Philosophy", "Seneca's letter to Lucius"),
    ("Ideas",      "Naval Ravikant"),
    ("Ideas",      "Ethical letters to Lucius"),
]

for topic, title in fixes:
    c.execute("UPDATE articles SET topic = ? WHERE title = ?", (topic, title))

c.commit()

for row in c.execute("SELECT title, topic FROM articles"):
    print(row)

c.close()