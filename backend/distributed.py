from .database import dbfn
from .spec import fn, module

module(
    27,
    "Надёжность",
    "Асинхронность и пределы",
    "Управляй параллелизмом, таймаутами и отменой в asyncio.",
    """
У вызова async def результатом сначала будет объект корутины. await передаёт управление циклу событий на период ожидания. Два последовательных await не запускают операции одновременно. Для независимых действий есть asyncio.gather, возвращающий значения в порядке аргументов. Для группы задач, в которой отказ одной должен отменять соседей, изучи asyncio.TaskGroup в Python 3.11. Блокирующие функции вроде time.sleep внутри корутины тормозят весь цикл.

Слишком много одновременных запросов может исчерпать пул соединений или перегрузить соседа. Semaphore ограничивает число активных операций. Для огромного входного потока даже создание миллиона ожидающих корутин дорого. Выбирай ограниченную очередь и фиксированное число работников. В заданиях списки конечны. asyncio.to_thread помогает перенести блокирующий ввод-вывод в поток. Отмена ожидания не останавливает уже запущенный поток автоматически.

Назначь общий срок запроса и долю каждой зависимости. asyncio.wait_for отменяет ожидаемую задачу при таймауте и ждёт завершения отмены, поэтому реальное время может превысить бюджет. Освобождай ресурс через finally. Не скрывай отмену. Повторы нужны только для временных сбоев у операций, которые допускают повтор. Добавляй ограничение попыток, возрастающую паузу и в рабочей среде случайный разброс. Несколько уровней повторов могут многократно увеличить нагрузку.

Для запуска отдельной корутины в сценарии подойдёт asyncio.run(main()). В обработчике FastAPI уже работает цикл событий, там используй await. Здесь проверка передаёт учебные функции вместо сети и контролирует пересечение вызовов, порядок, ошибки и отмену.
""",
    (
        """import asyncio
async def main():
    async with asyncio.timeout(1):
        a,b = await asyncio.gather(asyncio.sleep(.1,1),asyncio.sleep(.1,2))
    print(a+b)
asyncio.run(main())""",
        "Обе паузы перекрываются. Вывод равен 3. Внешний контекст ограничивает общий бюджет двух операций.",
    ),
    "Ускорит ли async def тяжёлый расчёт без единого await?",
    "Нет. Расчёт занимает поток цикла событий. Измерь стоимость и при необходимости вынеси работу в другой процесс.",
)


def af(slug, title, goal, note, hint, sig, body, tests):
    fn(
        slug,
        title,
        goal,
        note,
        hint,
        "async " + sig,
        body,
        "import asyncio\nasync def test():\n"
        + "\n".join("    " + s for s in tests.splitlines())
        + "\nasyncio.run(asyncio.wait_for(test(),3))",
        "import asyncio",
    )


af(
    "parallel",
    "Независимые запросы",
    "fetch_all(ids,fetch) вызывает await fetch(id) конкурентно для всех ID и возвращает список результатов в исходном порядке.",
    "Скорость завершения запроса не связана с порядком результата.",
    "Распакуй генератор корутин через * в gather.",
    "fetch_all(ids, fetch)",
    "return await asyncio.gather(*(fetch(i) for i in ids))",
    """started=[]
async def fetch(i):
    started.append(i)
    await asyncio.sleep(.01*i)
    assert len(started)==3
    return i*10
assert await fetch_all([3,1,2],fetch)==[30,10,20]
assert await fetch_all([],fetch)==[]""",
)
af(
    "semaphore",
    "Защита пула",
    "limited(ids,fetch,limit) возвращает список результатов по порядку. Для положительного limit выполняй до limit вызовов одновременно, заполняя свободные места.",
    "Семафор создают один на весь пакет. Отдельный семафор на каждую задачу ничего не ограничит.",
    "Оберни await fetch(i) в async with sem.",
    "limited(ids, fetch, limit)",
    """sem=asyncio.Semaphore(limit)
async def one(i):
    async with sem:
        return await fetch(i)
return await asyncio.gather(*(one(i) for i in ids))""",
    """active=peak=0
async def fetch(i):
    nonlocal active,peak
    active+=1
    peak=max(peak,active)
    await asyncio.sleep(.01)
    active-=1
    return i*2
for k in [2,3]:
    peak=0
    assert await limited(range(6),fetch,k)==list(range(0,12,2))
    assert peak==k,peak""",
)
af(
    "deadline",
    "Предел ожидания",
    "fallback(call,seconds) ожидает call(), при TimeoutError возвращает None. Другие ошибки пробрасывай.",
    "Локальный таймаут не снимает неопределённость внешней записи. Здесь операция только читает.",
    "Перехвати конкретный TimeoutError у wait_for.",
    "fallback(call, seconds)",
    """try:
    return await asyncio.wait_for(call(),seconds)
except TimeoutError:
    return None""",
    """assert await fallback(lambda: asyncio.sleep(0,7),1)==7
assert await fallback(lambda: asyncio.sleep(.3,8),.01) is None
async def bad():raise ValueError
try:await fallback(bad,1)
except ValueError:pass
else:raise AssertionError""",
)
af(
    "retry",
    "Ограниченные повторы",
    "retry(call,pause) делает до трёх попыток call(). Повторяй только ConnectionError. Перед повторами вызывай await pause(1), потом pause(2). Последнюю ошибку пробрось.",
    "Встроенная пауза перед первой попыткой зря увеличит обычную задержку. В тесте время подменено.",
    "Проверь номер попытки внутри except.",
    "retry(call, pause)",
    """for n in range(3):
    try:
        return await call()
    except ConnectionError:
        if n==2: raise
        await pause(2**n)""",
    """log=[]
async def pause(n):log.append(n)
async def call():
    if len(log)<2:raise ConnectionError
    return 7
assert await retry(call,pause)==7 and log==[1,2]
for error,expected in [(ValueError,[]),(ConnectionError,[1,2])]:
    log.clear()
    async def fail():raise error
    try:await retry(fail,pause)
    except error:pass
    else:raise AssertionError
    assert log==expected""",
)
af(
    "cleanup",
    "Освобождение при отмене",
    "managed(work,release) возвращает результат await work(). Всегда ровно один раз вызывает синхронную release(), включая отмену. Отмену пробрось.",
    "Отмена может прийти во время любого ожидания. finally работает и при return, и при исключениях.",
    "Помести await внутрь try, а release в finally.",
    "managed(work, release)",
    """try:
    return await work()
finally:
    release()""",
    """log=[]
def release():log.append(1)
assert await managed(lambda:asyncio.sleep(0,42),release)==42
task=asyncio.create_task(managed(lambda:asyncio.sleep(1),release))
await asyncio.sleep(.01)
task.cancel()
try:await task
except asyncio.CancelledError:pass
else:raise AssertionError
assert log==[1,1]""",
)
af(
    "thread",
    "Блокирующая библиотека",
    "bridge(read,key) вызывает синхронную read(key) в другом потоке и возвращает результат.",
    "Блокировка потока цикла событий задерживает все запросы данного работника.",
    "Используй asyncio.to_thread с функцией и аргументом.",
    "bridge(read, key)",
    "return await asyncio.to_thread(read,key)",
    """import threading
main=threading.get_ident()
def read(key):
    assert threading.get_ident()!=main
    return key.upper()
assert await bridge(read,'order')=='ORDER'""",
)

module(
    28,
    "Надёжность",
    "Redis и кеширование",
    "Ограничь устаревание данных, разберись с гонками и повторными запросами.",
    """
В стенде работает локальный Redis. Для просмотра открой redis-cli. Команды SET ticket 7 EX 30, GET ticket, TTL ticket, DEL ticket позволяют проверить запись со сроком жизни. В Python проверка передаёт r = redis.Redis(decode_responses=True). Строковые значения возвращаются как str, отсутствие как None. Для просмотра собственных ключей используй SCAN. Тест очищает учебную базу перед повтором в одноразовой среде.

В cache-aside приложение читает кеш, при промахе идёт в первичный источник и сохраняет ответ на ограниченное время. Источник истины здесь PostgreSQL. Отрицательный ответ и техническая ошибка различаются. Для кеша, общий для которого ключ может раскрыть чужой заказ, включай идентификатор области доступа в ключ и проверяй права независимо от кеша. При изменении данных сначала фиксируй запись, затем удаляй старое значение. Возможна гонка с одновременным чтением. Для строгой согласованности нужна версия или более сильный протокол.

Две отдельные команды GET и SET допускают потерю обновления. INCR выполняется атомарно. Установка времени жизни отдельной командой может не успеть до падения приложения. Для короткой атомарной операции можно использовать Lua через r.eval(script, количество_ключей, ключи..., параметры...). Скрипт блокирует другие команды во время выполнения, поэтому не запускай долгие циклы.

SET с NX и EX атомарно занимает ключ на время. Истечение аренды не гарантирует завершения прежнего владельца. Освобождение делай только после атомарной сверки токена. Данные Redis не заменяют уникальное ограничение в базе для важных финансовых операций.
""",
    (
        "import redis\nr=redis.Redis(decode_responses=True)\nprint(r.set('demo','one',nx=True,ex=30))\nprint(r.set('demo','two',nx=True,ex=30))\nprint(r.get('demo'))",
        "При первом запуске получишь True, None, one. Вторая запись отклонена, пока ключ существует.",
    ),
    "Почему TTL в 60 секунд не обещает ровно 60 секунд актуальности?",
    "Первичная запись может измениться сразу после наполнения кеша. Значение может устареть раньше истечения TTL.",
    "redis",
)


def cache(slug, title, goal, note, hint, sig, body, tests):
    fn(
        slug,
        title,
        goal,
        note,
        hint,
        sig,
        body,
        tests,
        "import redis\nimport json",
        before="import redis\nr=redis.Redis(decode_responses=True)\nr.flushdb()",
    )


cache(
    "read",
    "Cache-aside",
    "cached(r,uid,load) возвращает строку по ключу user:{uid}. При промахе вызови load(uid), сохрани на 60 секунд. Пустая строка является попаданием.",
    "Если проверять if not value, пустая строка приведёт к лишнему запросу.",
    "Сравни ответ GET с None.",
    "cached(r, uid, load)",
    """key=f"user:{uid}"
value=r.get(key)
if value is None:
    value=load(uid)
    r.set(key,value,ex=60)
return value""",
    """calls=[]
def load(i):calls.append(i);return 'Ada'
assert cached(r,7,load)==cached(r,7,load)=='Ada' and calls==[7]
assert 55<=r.ttl('user:7')<=60
r.set('user:8','')
assert cached(r,8,load)=='' and calls==[7]""",
)
cache(
    "invalidate",
    "Сброс после записи",
    "save(r,uid,write) вызывает write(uid) и удаляет user:{uid} только после успеха. Верни результат write. При ошибке сохрани кеш и пробрось исключение.",
    "Удаление до записи позволяет другому клиенту прочитать старое значение и снова заполнить кеш.",
    "Сохрани результат записи до вызова delete.",
    "save(r, uid, write)",
    """result=write(uid)
r.delete(f"user:{uid}")
return result""",
    """r.mset({'user:1':'a','user:2':'b'})
def fail(i):raise ValueError
try:save(r,1,fail)
except ValueError:pass
else:raise AssertionError
assert r.get('user:1')=='a'
assert save(r,1,lambda i:i+3)==4 and r.get('user:1') is None and r.get('user:2')=='b'""",
)
cache(
    "mget",
    "Пакетное чтение",
    "users(r,ids) читает user:{id} через один MGET. Порядок и повторы сохрани, пропуск даёт None. Для пустого списка верни [] без запроса.",
    "Одна команда уменьшает число сетевых обменов даже при отсутствии части значений.",
    "Собери список ключей и передай в r.mget.",
    "users(r, ids)",
    """return r.mget([f"user:{i}" for i in ids]) if ids else []""",
    """from unittest.mock import patch
r.mset({'user:1':'a','user:2':'b'})
with patch.object(r,'execute_command',wraps=r.execute_command) as call:
    assert users(r,[])==[]
    assert users(r,[2,9,1,2])==['b',None,'a','b']
    assert call.call_count==1 and call.call_args.args[0]=='MGET'""",
)
cache(
    "lease",
    "Аренда задания",
    "acquire(r,key,token) за одну команду сохраняет token на 20 секунд, если key отсутствует. Верни строго bool.",
    "Токен идентифицирует владельца. На каждый захват в рабочей системе нужен новый независимый токен.",
    "Применяй set с nx=True, ex=20.",
    "acquire(r, key, token)",
    "return bool(r.set(key,token,nx=True,ex=20))",
    """assert acquire(r,'job','A') is True
assert acquire(r,'job','B') is False and r.get('job')=='A'
assert 16<=r.ttl('job')<=20""",
)
cache(
    "release",
    "Только свой ключ",
    "release(r,key,token) удаляет ключ только при совпадении владельца. Верни bool. Сравнение и удаление выполни одним вызовом EVAL.",
    "Между GET и DEL срок старого ключа может истечь, а новый работник успеет получить ключ.",
    "В Lua ключ доступен как KEYS[1], токен как ARGV[1].",
    "release(r, key, token)",
    '''script="""if redis.call('GET',KEYS[1]) == ARGV[1] then
    return redis.call('DEL',KEYS[1])
end
return 0"""
return bool(r.eval(script,1,key,token))''',
    """from unittest.mock import patch
r.set('x','B')
with patch.object(r,'execute_command',wraps=r.execute_command) as call:
    assert release(r,'x','A') is False
    assert release(r,'x','B') is True and release(r,'x','B') is False
    assert call.call_count==3 and all(c.args[0]=='EVAL' for c in call.call_args_list)
assert not r.exists('x')""",
)
cache(
    "rate",
    "Лимит запросов",
    "allow(r,key,limit) за одну операцию EVAL увеличивает счётчик. Первый запрос устанавливает TTL 60 секунд, последующие не продлевают окно. Верни bool, разрешая первые limit запросов.",
    "Скользящее продление TTL при каждом запросе может оставить активного клиента заблокированным навсегда. Здесь окно фиксировано относительно первого запроса.",
    "После INCR ставь EXPIRE только для результата 1.",
    "allow(r, key, limit)",
    '''script="""local n=redis.call('INCR',KEYS[1])
if n==1 then redis.call('EXPIRE',KEYS[1],60) end
return n"""
return r.eval(script,1,key)<=limit''',
    """from unittest.mock import patch
with patch.object(r,'eval',wraps=r.eval) as call:
    assert allow(r,'q',2) is True and 55<=r.ttl('q')<=60
    r.expire('q',12)
    assert allow(r,'q',2) is True and allow(r,'q',2) is False
    assert call.call_count==3 and 0<r.ttl('q')<=12 and r.get('q')=='3'""",
)


module(
    29,
    "Надёжность",
    "События и фоновые задачи",
    "Сохрани событие вместе с заказом и переживи повторную доставку.",
    """
Представь, что обработчик подтвердил оплату и начал отправлять письмо. Если процесс остановится после commit, но до отправки, письмо потеряется. Если сначала отправить письмо, а потом откатить оплату, клиент получит ложное подтверждение. Паттерн transactional outbox сохраняет событие в той же транзакции, что и бизнес-изменение. Отдельный работник читает подтверждённые записи и отправляет их дальше.

Даже с outbox возможен сбой после успешной публикации до пометки sent. Получатель должен допускать повторную доставку. В пределах одной базы запись идентификатора события и полезный эффект сохраняют в одной транзакции. Для внешней системы передавай стабильный ключ идемпотентности, если она поддерживает такой контракт. Возврат ошибки по таймауту не говорит, был ли выполнен запрос на другой стороне.

Для распределения работы можно быстро захватить событие короткой транзакцией с арендой, затем отпустить соединение и выполнить внешний вызов. При падении работника после истечения аренды задачу возьмёт другой. Повторы ограничивают по числу попыток и возрасту сообщения. Постоянные ошибки направляют в очередь разбора. Измеряй возраст старейшего необработанного события и число неудач, а не только длину очереди.

В лаборатории PostgreSQL есть orders(id,status,...) и events(id,order_id UNIQUE,sent DEFAULT false). Это модель одного уведомления об оплате на заказ. В тестах заказ 1 уже paid, заказ 2 имеет статус new. requests(key,amount) в упражнении потребителя служит журналом применённых операций. Функции получают открытое соединение без права самостоятельно делать commit. Интеграцию с внешним получателем моделирует переданная функция.
""",
    (
        "BEGIN;\nWITH changed AS (\n  UPDATE orders SET status='paid'\n  WHERE id=2 AND status='new' RETURNING id\n)\nINSERT INTO events(order_id) SELECT id FROM changed;\nROLLBACK;",
        "Изменение статуса и событие откатываются вместе. При повторном запросе к уже оплаченному заказу changed будет пустым.",
    ),
    "Устраняет ли outbox все дубли?",
    "Нет. После внешнего успеха и до фиксации статуса остаётся окно сбоя. Получатель должен устойчиво обрабатывать повторы.",
    "pg",
)
dbfn(
    "outbox",
    "Платёж и событие",
    "pay(conn,oid) переводит только new в paid и создаёт одну строку events с order_id. Верни True лишь при изменении, при отсутствии и повторе False. Не делай commit.",
    "Проверь, что rollback отменит и статус, и событие.",
    "UPDATE с RETURNING определит, было ли изменение.",
    "pay(conn, oid)",
    """changed=conn.execute("UPDATE orders SET status='paid' WHERE id=%s AND status='new' RETURNING id",(oid,)).fetchone()
if not changed: return False
conn.execute("INSERT INTO events(order_id) VALUES(%s)",(oid,))
return True""",
    """assert pay(c,2) is True and pay(c,2) is False and pay(c,1) is False and pay(c,30) is False
assert q('select order_id,sent from events').fetchall()==[(2,False)]
assert q('select status from orders where id=2').fetchone()==('paid',)
c.rollback()
assert q('select count(*) from events').fetchone()==(0,) and q('select status from orders where id=2').fetchone()==('new',)""",
)
dbfn(
    "ack",
    "Подтверждение доставки",
    "ack(conn,eid) переводит sent в true для неотправленного события по events.id. Возвращает True один раз, иначе False. Соседние события не меняй.",
    "Идентификаторы события и заказа могут отличаться. ACK привязан к конкретной записи.",
    "Используй WHERE id=%s AND NOT sent.",
    "ack(conn, eid)",
    """return conn.execute("UPDATE events SET sent=true WHERE id=%s AND NOT sent",(eid,)).rowcount==1""",
    """q('insert into events(order_id) values(2),(1)')
assert ack(c,1) is True and ack(c,1) is False and ack(c,8) is False
assert q('select id,sent from events order by id').fetchall()==[(1,True),(2,False)]""",
)
dbfn(
    "consume",
    "Получатель без дублей",
    "apply(conn,eid,n) один раз увеличивает stock.qty товара 1 на n. Сохрани ключ event:{eid} в requests и n в amount. Повтор того же eid игнорируй. Верни bool изменения.",
    "Уникальный ключ защищает от повторного эффекта при конкурентных доставках. Оба изменения должны откатиться вместе.",
    "Вставь ключ с ON CONFLICT DO NOTHING перед изменением остатка.",
    "apply(conn, eid, n)",
    """if not conn.execute("INSERT INTO requests VALUES(%s,%s) ON CONFLICT DO NOTHING",(f"event:{eid}",n)).rowcount:
    return False
conn.execute("UPDATE stock SET qty=qty+%s WHERE id=1",(n,))
return True""",
    """assert apply(c,12,2) is True and apply(c,12,2) is False and apply(c,13,1) is True
assert q('select qty from stock where id=1').fetchone()==(8,)
assert q('select * from requests order by key').fetchall()==[('event:12',2),('event:13',1)]
c.rollback()
assert q('select qty from stock where id=1').fetchone()==(5,)""",
)
fn(
    "delivery",
    "Ключ внешней отправки",
    "deliver(event,send,ack) вызывает send(key,order_id), где key равен paid:{id события}. После успешного возврата вызывает ack(id события). При исключении send его пробрось без ack.",
    "Даже после успешного send может упасть ack. Ключ должен оставаться одинаковым на следующей попытке.",
    "Не ставь ack в finally.",
    "deliver(event, send, ack)",
    """eid=event["id"]
send(f"paid:{eid}",event["order_id"])
ack(eid)""",
    """seen=[]
event={'id':8,'order_id':4}
def send(k,v):seen.append((k,v))
def fail(k,v):raise TimeoutError
try:deliver(event,fail,seen.append)
except TimeoutError:pass
else:raise AssertionError
assert seen==[]
for _ in range(2):deliver(event,send,seen.append)
assert seen==[('paid:8',4),8]*2""",
)
fn(
    "dead",
    "Очередь разбора",
    "route(status,attempt) возвращает 'ack' для 2xx. При 429 или 5xx и номере попытки меньше 4 верни 'retry'. В остальных случаях 'dead'.",
    "В этой политике невалидные данные не исправятся при повторе. Для 429 учитывай Retry-After в рабочем клиенте.",
    "Сначала распознай успех, затем временную ошибку.",
    "route(status, attempt)",
    '''if 200<=status<300: return "ack"
if attempt<4 and (status==429 or 500<=status<600): return "retry"
return "dead"''',
    """for a,b,r in [(201,4,'ack'),(204,1,'ack'),(429,3,'retry'),(503,4,'dead'),(500,1,'retry'),(422,1,'dead'),(302,2,'dead')]:
    assert route(a,b)==r,(a,b)""",
)
fn(
    "age",
    "Возраст очереди",
    "lag(now,events) возвращает возраст самого старого неотправленного события в секундах по полю created. Пропускай sent=True. Для пустой очереди и будущего времени верни 0.",
    "Маленькая очередь может скрывать одну застрявшую задачу. Возраст делает её заметной.",
    "Возьми максимум разностей с нижней границей ноль.",
    "lag(now, events)",
    """return max(0,max((now-e["created"] for e in events if not e["sent"]),default=0))""",
    """assert lag(100,[])==0
assert lag(100,[dict(sent=True,created=0),dict(sent=False,created=12),dict(sent=False,created=80)])==88
assert lag(5,[dict(sent=False,created=12)])==0""",
)
