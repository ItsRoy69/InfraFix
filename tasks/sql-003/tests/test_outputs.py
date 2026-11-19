import sqlite3

def test_sql_repair():
    with sqlite3.connect("/app/seed.db") as db:
        query = open("/app/query.sql", encoding="utf-8").read()
        actual = db.execute(query).fetchall()
        expected = [(1, "Ada", 25.5), (2, "Grace", 0), (3, "Linus", 0)]
        assert actual == expected
