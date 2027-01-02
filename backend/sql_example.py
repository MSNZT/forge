"""One-off SQL previews. Only the container executes the embedded program."""

LESSONS = frozenset({"102", "103", "21", "91", "92", "148"})

PREVIEW = r'''
import json, re, secrets, sys
import psycopg
from psycopg import sql

def preview(schema, query):
    name = "preview_" + secrets.token_hex(8)
    ident = sql.Identifier(name)
    with psycopg.connect(autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE DATABASE {} TEMPLATE template0").format(ident))
        try:
            with psycopg.connect(dbname=name) as connection:
                connection.execute(schema)
                connection.commit()
                connection.read_only = True
                connection.execute("SET LOCAL statement_timeout = '4s'")
                # Extended protocol accepts a single statement. Fetch only one page.
                connection.execute("DECLARE result_page NO SCROLL CURSOR FOR " + query, prepare=True)
                result = connection.execute("FETCH FORWARD 51 FROM result_page")
                rows = result.fetchall()
                return dict(ok=True, output="", columns=[col.name for col in result.description],
                            rows=[[None if x is None else str(x) if len(str(x))<=512 else str(x)[:512]+"…" for x in row] for row in rows[:50]],
                            more=len(rows)>50)
        finally:
            admin.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(ident))

try:
    args = json.load(sys.stdin)
    if re.match(r"^\s*(SELECT|WITH)\b", args["query"], re.I):
        response = preview(**args)
    else:
        response = dict(ok=False, output="Начни запрос с SELECT или WITH. Изменять данные в примере нельзя.")
except psycopg.Error as error:
    message = error.diag.message_primary or str(error)
    if error.diag.message_hint:
        message += "\n" + error.diag.message_hint
    response = dict(ok=False, output=message)
payload = json.dumps(response,ensure_ascii=False)
if len(payload.encode()) > 120000:
    payload = json.dumps(dict(ok=False,output="Слишком много данных для просмотра. Выбери меньше столбцов или добавь LIMIT."))
print(payload)
'''
