from .spec import module, task, write

schema = """CREATE TABLE purchases(
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 owner int NOT NULL,
 key text NOT NULL,
 sku int NOT NULL REFERENCES stock(id),
 units int NOT NULL CHECK(units>0),
 state text NOT NULL DEFAULT 'reserved' CHECK(state IN ('reserved','cancelled')),
 UNIQUE(owner,key)
);
CREATE TABLE outbox(
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 purchase_id bigint NOT NULL REFERENCES purchases(id),
 kind text NOT NULL,
 sent boolean NOT NULL DEFAULT false,
 UNIQUE(purchase_id,kind)
);
CREATE TABLE inbox(event_id bigint PRIMARY KEY, purchase_id bigint NOT NULL, kind text NOT NULL);"""
module(
    33,
    "Проект",
    "Сервис бронирования",
    "Собери API с транзакциями, повторными запросами и обработкой событий.",
    """На складе пять единиц товара 1. Магазин просит две. Ответ потерялся, и магазин повторяет запрос. Если остаток стал единицей, мы списали две единицы дважды. Если он остался равен трём, проверь ещё число покупок и событий. Ошибку можно спрятать в любой из этих таблиц.

Здесь восемь этапов одного API. В начале каждого в solution.py лежит готовая версия предыдущего этапа. Твоя задача — дописать очередную часть. Собственные правки из предыдущего контейнера не переносятся. Проверка повторяет и ранние сценарии. Изучи project.sql и заголовки функций. В stock у товара 2 есть запись с нулевым остатком. Для чтения это нормальный ответ 200. Неизвестный товар даёт 404.

Функция actor определяет, кто отправил запрос. Для этого стенда заголовок Authorization со значением Bearer blue означает пользователя 1, а Bearer green — пользователя 2. Одна операция определяется парой из владельца и Idempotency-Key. Уникальность пары обеспечивает PostgreSQL. Если запись уже существует, сравни товар и количество. При совпадении верни прежний id со статусом 200. Другое тело при том же ключе конфликтует с первой заявкой. У другого владельца такой же ключ может обозначать самостоятельную покупку.

Для новой брони вставка покупки, условное уменьшение остатка и запись reserved через event должны завершиться вместе. При нехватке товара исключение должно выйти из блока соединения, чтобы начатая операция откатилась. При отмене сначала добейся перехода из reserved в cancelled для владельца. Только изменившаяся запись даёт право вернуть единицы на склад и создать событие отмены. Если владелец повторно отменит ту же бронь, верни 204 и оставь остаток прежним. Для чужого или неизвестного заказа верни 404.

Отправщик берёт старейшую неотправленную строку outbox, сериализует словарь через json.dumps и добавляет его в конец списка deliveries методом rpush. Сбой Redis до записи должен оставить событие доступным. Сбой после записи, но до отметки sent, допускает повтор. Получатель consume принимает разобранный словарь и сохраняет в inbox номер события как event_id. Нельзя устранять повторы по purchase_id. У одной покупки должны остаться и резерв, и отмена. Здесь один отправщик. Рабочая очередь с несколькими процессами потребовала бы координации и отдельного восстановления доставки.

Пусть у пользователя две активные покупки на 3 и 1 единицу и одна отменённая на 2. Отчёт должен показать reserved=2, cancelled=1, units=4. Сначала ограничь выборку по владельцу. Для разных подсчётов в одном SQL-запросе используй FILTER (WHERE ...). В PostgreSQL сумма по пустому набору вернёт NULL. Через COALESCE замени её нулём. В /ready по договору нужны обе зависимости. Проверь PostgreSQL через SELECT 1 и Redis через queue.ping(). При отказе верни 503 без внутренних деталей.

Для ручного опыта запусти uvicorn solution:app --port 8000 >api.log 2>&1 & и сразу запомни PID командой server=$!. Когда добавишь обработчик POST, выполни запрос ниже дважды. При сохранении новой версии файла перезапусти процесс. Остановить запущенный в этой оболочке сервер можно через kill "$server". Автоматическая проверка вызывает приложение напрямую, заново наполняет учебные таблицы и очищает Redis этого стенда. Не рассчитывай увидеть после проверки свои ручные записи.

В финале шесть одновременных запросов с одним ключом просят по единице. Успешная новая бронь только одна, пять остальных получают её номер. Остаётся четыре единицы. Затем приходят семь разных заявок по одной единице. Успеть могут любые четыре. Для проверки важны четыре ответа 201, три конфликта 409, нулевой остаток и пять событий резервирования в итоге. Порядок завершения конкурентных запросов заранее неизвестен.""",
    (
        """curl -i -X POST http://127.0.0.1:8000/purchases \\
  -H 'Authorization: Bearer blue' \\
  -H 'Idempotency-Key: demo1' \\
  -H 'Content-Type: application/json' \\
  -d '{"sku":1,"units":2}'""",
        "Начиная со второго этапа новый запрос должен создать покупку. Точный повтор возвращает тот же id. С другим количеством и тем же ключом сервер отвечает 409.",
    ),
    "Как отличить повторную попытку от новой такой же покупки?",
    "По стабильному ключу операции внутри области пользователя. Для новой покупки с тем же товаром и количеством клиент обязан создать новый ключ.",
    "both",
    write("project.sql", schema) + "\npsql -X -v ON_ERROR_STOP=1 -f project.sql",
)

base = """import json
import psycopg
import redis
from fastapi import FastAPI, Header, HTTPException, Response, Depends
from pydantic import BaseModel, Field

app = FastAPI()
queue = redis.Redis(decode_responses=True)
sessions = {"Bearer blue":1, "Bearer green":2}

def actor(authorization:str|None=Header(None)):
    if authorization not in sessions:
        raise HTTPException(401,headers={"WWW-Authenticate":"Bearer"})
    return sessions[authorization]

class Purchase(BaseModel):
    model_config={"extra":"forbid"}
    sku:int=Field(strict=True,gt=0)
    units:int=Field(strict=True,ge=1,le=20)

def event(conn,pid,kind):
    conn.execute("INSERT INTO outbox(purchase_id,kind) VALUES(%s,%s)",(pid,kind))

"""
checks = """import psycopg, redis, json
from fastapi.testclient import TestClient
from solution import *
def reset():
    with psycopg.connect() as conn:
        conn.execute("TRUNCATE inbox,outbox,purchases RESTART IDENTITY")
        conn.execute("UPDATE stock SET qty=CASE id WHEN 1 THEN 5 ELSE 0 END")
    queue.flushdb()
def db(sql):
    with psycopg.connect() as conn:
        return conn.execute(sql).fetchall()
reset()
client=TestClient(app)
h={"Authorization":"Bearer blue"}
g={"Authorization":"Bearer green"}
def order(key,units=2,user=h,sku=1):
    return client.post("/purchases",headers={**user,"Idempotency-Key":key},json={"sku":sku,"units":units})
"""


def stage(slug, title, goal, note, hint, answer, test, starter=""):
    global base, checks
    checks += test + "\n"
    full = base + answer + "\n\n"
    task(
        slug,
        title,
        goal,
        note,
        hint,
        full,
        "python3 - <<'PROJECT_CHECK'\n" + checks + "\nPROJECT_CHECK",
        file="solution.py",
        starter=base + starter,
    )
    base = full


stage(
    "stock",
    "Остатки",
    "Добавь GET /stock/{sku}. Только для вошедшего пользователя. Прочитай stock из PostgreSQL и верни {sku,qty}, включая нулевой остаток. Неизвестный SKU даёт 404.",
    "Словарь в памяти устареет сразу после первого заказа. Обработчик должен читать актуальное значение.",
    "Используй Depends(actor) и with psycopg.connect() as conn.",
    """@app.get("/stock/{sku}")
def stock(sku:int,uid:int=Depends(actor)):
    with psycopg.connect() as conn:
        row=conn.execute("SELECT qty FROM stock WHERE id=%s",(sku,)).fetchone()
        if not row:
            raise HTTPException(404)
        return {"sku":sku,"qty":row[0]}""",
    """assert client.get('/stock/1').status_code==401
assert client.get('/stock/1',headers=h).json()==dict(sku=1,qty=5)
assert client.get('/stock/2',headers=g).json()==dict(sku=2,qty=0)
assert client.get('/stock/17',headers=g).status_code==404""",
    """@app.get("/stock/{sku}")
def stock(sku:int,uid:int=Depends(actor)):
    raise NotImplementedError
""",
)
stage(
    "reserve",
    "Резерв и идемпотентность",
    "POST /purchases с Purchase, авторизацией и обязательным непустым Idempotency-Key. Новая бронь возвращает 201 и только {id}. Совпадающий повтор — 200 с тем же id. Другое тело того же владельца с этим ключом или нехватка — 409. Неизвестный SKU — 404. При успехе создай purchases, спиши stock и добавь событие reserved в одной транзакции.",
    "Уникальный индекс разрешает конкурентную гонку за ключ. Проверяй, что и при отказе база осталась согласованной.",
    "INSERT ... ON CONFLICT DO NOTHING RETURNING id. Если строка уже есть, сравни sku и units до списания.",
    '''@app.post("/purchases",status_code=201)
def create(p:Purchase,response:Response,uid:int=Depends(actor),
           idempotency_key:str=Header(min_length=1)):
    with psycopg.connect() as conn:
        q=conn.execute
        if not q("SELECT 1 FROM stock WHERE id=%s",(p.sku,)).fetchone():
            raise HTTPException(404)
        row=q("""INSERT INTO purchases(owner,key,sku,units) VALUES(%s,%s,%s,%s)
                 ON CONFLICT(owner,key) DO NOTHING RETURNING id""",
              (uid,idempotency_key,p.sku,p.units)).fetchone()
        if row is None:
            old=q("SELECT id,sku,units FROM purchases WHERE owner=%s AND key=%s",
                  (uid,idempotency_key)).fetchone()
            if old[1:]!=(p.sku,p.units):
                raise HTTPException(409)
            response.status_code=200
            return {"id":old[0]}
        if not q("UPDATE stock SET qty=qty-%s WHERE id=%s AND qty>=%s",
                 (p.units,p.sku,p.units)).rowcount:
            raise HTTPException(409)
        event(conn,row[0],"reserved")
        return {"id":row[0]}''',
    """assert order('x',user={}).status_code==401
assert order('bad',0).status_code==422 and order('bad',True).status_code==422
assert order('',1).status_code==422
assert order('x',sku=9).status_code==404
assert order('z',sku=2).status_code==409
assert db('select count(*) from purchases')==[(0,)],'После отказа осталась покупка'
a=order('x')
assert a.status_code==201 and set(a.json())=={'id'},a.text
pid=a.json()['id']
b=order('x')
assert b.status_code==200 and b.json()==a.json()
assert order('x',1).status_code==409
assert order('x',1,g).status_code==201
assert order('y',3).status_code==409
assert client.get('/stock/1',headers=h).json()['qty']==2
assert db('select owner,units from purchases order by owner')==[(1,2),(2,1)]
assert db('select kind,sent from outbox')==[('reserved',False)]*2""",
    """@app.post("/purchases",status_code=201)
def create(p:Purchase,response:Response,uid:int=Depends(actor),
           idempotency_key:str=Header(min_length=1)):
    raise NotImplementedError
""",
)
stage(
    "read",
    "Принадлежность",
    "Добавь GET /purchases/{pid}. Владельцу верни только id, sku, units, state. Для чужого и отсутствующего объекта одинаковый 404. Гостю 401.",
    "Не возвращай ключ идемпотентности и owner в публичном представлении.",
    "Ограничь запрос одновременно по id и owner.",
    """@app.get("/purchases/{pid}")
def detail(pid:int,uid:int=Depends(actor)):
    with psycopg.connect() as conn:
        row=conn.execute("SELECT id,sku,units,state FROM purchases WHERE id=%s AND owner=%s",(pid,uid)).fetchone()
        if not row: raise HTTPException(404)
        return dict(zip(("id","sku","units","state"),row))""",
    """url=f'/purchases/{pid}'
assert client.get(url).status_code==401
assert client.get(url,headers=h).json()==dict(id=pid,sku=1,units=2,state='reserved')
assert client.get(url,headers=g).status_code==client.get('/purchases/999',headers=h).status_code==404
assert client.get(url,headers=g).json()==client.get('/purchases/999',headers=h).json()""",
)
stage(
    "cancel",
    "Отмена",
    "DELETE /purchases/{pid} меняет reserved на cancelled, возвращает товар и создаёт одно событие cancelled в транзакции. Владельцу 204 даже при повторе. Для чужого и неизвестного id верни 404, для гостя 401.",
    "Два параллельных запроса на отмену не должны дважды вернуть остаток. Используй условное обновление.",
    "Получай sku и units через RETURNING. При отсутствии изменённой строки проверь принадлежность.",
    '''@app.delete("/purchases/{pid}",status_code=204)
def cancel(pid:int,uid:int=Depends(actor)):
    with psycopg.connect() as conn:
        q=conn.execute
        row=q("""UPDATE purchases SET state='cancelled'
                 WHERE id=%s AND owner=%s AND state='reserved' RETURNING sku,units""",(pid,uid)).fetchone()
        if row:
            q("UPDATE stock SET qty=qty+%s WHERE id=%s",(row[1],row[0]))
            event(conn,pid,"cancelled")
        elif not q("SELECT 1 FROM purchases WHERE id=%s AND owner=%s",(pid,uid)).fetchone():
            raise HTTPException(404)
    return Response(status_code=204)''',
    """assert client.delete(url,headers=g).status_code==404
assert client.delete('/purchases/99',headers=h).status_code==404 and client.delete(url).status_code==401
for _ in range(2):
    assert client.delete(url,headers=h).status_code==204
assert client.get(url,headers=h).json()['state']=='cancelled'
assert db('select qty from stock where id=1')==[(4,)]
assert db("select purchase_id from outbox where kind='cancelled'")==[(pid,)]""",
)
stage(
    "emit",
    "Публикация",
    "Напиши publish_one() для одного работника. Возьми старейшее неотправленное событие по id. В конец списка Redis deliveries добавь JSON с полями id, purchase_id, kind. Только после успеха пометь sent. Верни True при отправке, False при пустой очереди. Ошибку Redis пробрось.",
    "В этом варианте обработчик один. Несколько работников потребуют координации и отдельного протокола захвата. Дубликат после сбоя допустим.",
    "Сначала SELECT, затем queue.rpush, затем UPDATE по id события.",
    """def publish_one():
    with psycopg.connect() as conn:
        row=conn.execute("SELECT id,purchase_id,kind FROM outbox WHERE NOT sent ORDER BY id LIMIT 1").fetchone()
    if not row: return False
    payload=dict(zip(("id","purchase_id","kind"),row))
    queue.rpush("deliveries",json.dumps(payload))
    with psycopg.connect() as conn:
        conn.execute("UPDATE outbox SET sent=true WHERE id=%s",(row[0],))
    return True""",
    """from unittest.mock import patch
with patch.object(queue,'rpush',side_effect=redis.ConnectionError):
    try:publish_one()
    except redis.ConnectionError:pass
    else:raise AssertionError('Ошибка брокера не передана')
assert db('select count(*) from outbox where sent')==[(0,)]
expected=db('select id,purchase_id,kind from outbox order by id')
for _ in expected: assert publish_one() is True
assert publish_one() is False
rows=[json.loads(s) for s in queue.lrange('deliveries',0,-1)]
assert rows==[dict(id=i,purchase_id=p,kind=k) for i,p,k in expected]
assert db('select count(*) from outbox where not sent')==[(0,)]""",
    "def publish_one():\n    raise NotImplementedError\n",
)
stage(
    "inbox",
    "Приём события",
    "consume(payload) принимает уже разобранный словарь сообщения. Запиши id как event_id вместе с purchase_id и kind в inbox. Верни True при вставке и False при повторе того же id. Другие события той же покупки сохраняй.",
    "Ключ дедупликации относится к событию. Отмена и резервирование одного заказа являются разными событиями.",
    "В PostgreSQL используй ON CONFLICT(event_id) DO NOTHING.",
    '''def consume(payload):
    with psycopg.connect() as conn:
        return conn.execute("""INSERT INTO inbox(event_id,purchase_id,kind)
            VALUES(%s,%s,%s) ON CONFLICT(event_id) DO NOTHING""",
            (payload["id"],payload["purchase_id"],payload["kind"])).rowcount==1''',
    """for payload in rows:
    assert consume(payload) is True and consume(payload) is False
assert db('select event_id,purchase_id,kind from inbox order by event_id')==expected""",
    "def consume(payload):\n    raise NotImplementedError\n",
)
stage(
    "health",
    "Готовность",
    'Добавь GET /ready без авторизации. Проверь PostgreSQL через SELECT 1 и Redis через queue.ping(). Пока обе зависимости доступны, верни 200 с {"ready":true}. При psycopg.Error или redis.RedisError верни 503 с {"ready":false} без технических подробностей.',
    "Для этого учебного контракта обе зависимости обязательны. Для независимого от Redis приёма бронирований в реальном сервисе можно выделить отдельную проверку работника.",
    "Перехвати конкретные ошибки вокруг обоих вызовов.",
    """@app.get("/ready")
def ready(response:Response):
    try:
        with psycopg.connect(connect_timeout=2) as conn:
            conn.execute("SELECT 1")
        queue.ping()
        return {"ready":True}
    except (psycopg.Error,redis.RedisError):
        response.status_code=503
        return {"ready":False}""",
    """r=client.get('/ready')
assert r.status_code==200 and r.json()==dict(ready=True)
for target,attr,exc in [(queue,'ping',redis.ConnectionError),(psycopg,'connect',psycopg.OperationalError)]:
    with patch.object(target,attr,side_effect=exc('confidential')):
        r=client.get('/ready')
        assert r.status_code==503 and r.json()==dict(ready=False)""",
)
stage(
    "audit",
    "Итоговая приёмка",
    "Добавь GET /mine/stats. Для текущего пользователя верни {reserved, cancelled, units}. Первые два поля — числа покупок каждого статуса, units — сумма единиц только в reserved. При отсутствии покупок верни нули, гостю 401. Проверка повторит предыдущие сценарии и конкурентный запуск.",
    "В конце сверь инвариант. Сумма зарезервированных единиц и остатка равна исходному запасу. Конфликт ключей и повторная доставка проверяются независимо.",
    "Используй агрегаты с FILTER, COALESCE и условие по owner.",
    '''@app.get("/mine/stats")
def stats(uid:int=Depends(actor)):
    with psycopg.connect() as conn:
        row=conn.execute("""SELECT count(*) FILTER(WHERE state='reserved'),
                count(*) FILTER(WHERE state='cancelled'),
                coalesce(sum(units) FILTER(WHERE state='reserved'),0)
                FROM purchases WHERE owner=%s""",(uid,)).fetchone()
        return dict(zip(("reserved","cancelled","units"),row))''',
    """def stats_for(headers):
    return client.get('/mine/stats',headers=headers).json()
assert client.get('/mine/stats').status_code==401
assert stats_for(h)==dict(reserved=0,cancelled=1,units=0)
assert stats_for(g)==dict(reserved=1,cancelled=0,units=1)
from concurrent.futures import ThreadPoolExecutor
reset()
assert stats_for(h)==dict(reserved=0,cancelled=0,units=0)
with ThreadPoolExecutor(6) as pool:
    codes=sorted(pool.map(lambda i:order('same',1).status_code,range(6)))
    assert codes==[200]*5+[201], codes
    codes=sorted(pool.map(lambda i:order(str(i),1).status_code,range(7)))
    assert codes==[201]*4+[409]*3,codes
assert db('select qty from stock where id=1')==[(0,)]
assert stats_for(h)==dict(reserved=5,cancelled=0,units=5)
assert db('select count(*) from outbox')==[(5,)]""",
)
