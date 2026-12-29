from .spec import api, fn, module, task, write

module(
    24,
    "HTTP и API",
    "REST на FastAPI",
    "Спроектируй контракт и реализуй обработчики запросов.",
    """Заказ открывается по адресу /orders/42. Клиенту важно знать, как получить ответ, что в нём будет и как отличить ошибку адреса от отсутствия заказа. Это и есть контракт API. В файле solution.py уже созданы приложение app и словарь orders. Каждая задача начинается заново. Добавляй обработчик к готовому приложению. Если создать второе, на нём не окажется уже объявленных маршрутов.

Декоратор @app.get связывает функцию с методом GET и шаблоном пути. Часть в фигурных скобках становится параметром с тем же именем. Когда параметр объявлен как int, FastAPI преобразует строку из адреса в число. Для букв вместо числа ответит 422 ещё до входа в функцию. Если число допустимо, но записи нет, обработчик может прервать работу через raise HTTPException(404).

Параметр простого типа, которого нет в шаблоне пути, обычно берётся из строки после знака вопроса. В /orders?limit=2&offset=1 пропускаем одну запись и берём до двух следующих. В Query(10, ge=1, le=30) первое число задаёт значение по умолчанию, ge и le задают включительные границы. Сначала определи устойчивый порядок записей, затем примени срез. Верхняя граница среза в Python не включается.

Для POST клиент присылает JSON. Объяви поля в классе, унаследованном от BaseModel, и укажи этот класс как тип аргумента обработчика. В модели Pydantic параметр strict=True у Field запрещает превращать строку "7" в число, gt=0 требует значение больше нуля. Настройка model_config = {"extra": "forbid"} отклоняет незнакомые ключи. Для нового заказа сервер сам назначает id. Словарь в памяти пригоден для опыта в одном процессе.

Статус создания 201 задают через status_code в декораторе. Для пути созданного объекта запиши Location в response.headers у параметра типа Response. Когда по договору тела быть не должно, верни отдельный Response без содержимого. Так поступают при удалении с 204 и при условном GET с 304. В упражнении сравниваем ровно одну метку. У параметра if_none_match с Header(None) подчёркивания соответствуют дефисам в заголовке. Кавычки в значении ETag значимы.

Формат успешного ответа можно задать через response_model в декораторе. Укажи сам класс модели. Поле count: int без значения по умолчанию обязательно. В /openapi.json появится описание для клиента. Проверка использует TestClient и вызывает приложение в том же процессе, отдельный сервер ей не нужен. Для ручного опыта запусти uvicorn solution:app --port 8000 в терминале. Остановить его можно через Ctrl+C.""",
    (
        """from fastapi import FastAPI
app=FastAPI()

@app.get("/hello/{name}")
def hello(name: str, loud: bool=False):
    return {"text":name.upper() if loud else name}""",
        "Запрос GET /hello/Ada?loud=true вернёт JSON с полем text и значением ADA. Валидация параметра выполняется до вызова функции.",
    ),
    "Чем ошибочный тип идентификатора отличается от отсутствующего заказа?",
    "В этом контракте неподходящий тип даёт 422. Для целого идентификатора, которого нет в хранилище, обработчик возвращает 404.",
)
api(
    "one",
    "Карточка заказа",
    "Реализуй GET /orders/{oid} с целым oid. Верни объект заказа, 404 при отсутствии и 422 при неверном типе.",
    "Объявление типа позволяет валидировать путь до чтения из хранилища.",
    "Для отсутствующего ключа выброси HTTPException.",
    """@app.get("/orders/{oid}")
def get_order(oid:int):
    if oid not in orders:
        raise HTTPException(404,"missing")
    return orders[oid]""",
    """assert client.get('/orders/1').json()=={'id':1,'amount':500}
assert client.get('/orders/2').json()['amount']==300
assert client.get('/orders/8').status_code==404 and client.get('/orders/x').status_code==422""",
)
api(
    "list",
    "Ограниченная выдача",
    "GET /orders возвращает массив по id. Параметр limit от 1 до 50 по умолчанию 20, offset ≥ 0 по умолчанию 0. Нарушение границ даёт 422.",
    "Верхняя граница размера страницы ограничивает стоимость одного запроса. Для крупных таблиц используй курсор.",
    "Query задаёт ge и le. Сортируй до среза.",
    """@app.get("/orders")
def listing(limit:int=Query(20,ge=1,le=50),offset:int=Query(0,ge=0)):
    return [orders[k] for k in sorted(orders)[offset:offset+limit]]""",
    """assert [r['id'] for r in client.get('/orders').json()]==[1,2]
assert client.get('/orders?limit=1&offset=1').json()==[orders[2]]
assert client.get('/orders?offset=9').json()==[]
for q in ('limit=0','limit=51','offset=-1'): assert client.get('/orders?'+q).status_code==422""",
)
api(
    "post",
    "Создание заказа",
    "POST /orders принимает JSON с единственным полем amount, строго положительным целым. Верни 201, объект с последовательным id от 3 и amount, заголовок Location с путём /orders/{id}. Запиши в orders. Некорректное тело даёт 422.",
    "Pydantic по умолчанию может приводить типы и игнорировать лишние ключи. Для строгого контракта задай политику явно.",
    "Используй Field(strict=True,gt=0) и extra='forbid'.",
    """class NewOrder(BaseModel):
    model_config={"extra":"forbid"}
    amount:int=Field(strict=True,gt=0)

@app.post("/orders",status_code=201)
def create(body:NewOrder,response:Response):
    oid=max(orders,default=0)+1
    orders[oid]={"id":oid,"amount":body.amount}
    response.headers["Location"]=f"/orders/{oid}"
    return orders[oid]""",
    """for data in [{},{'amount':0},{'amount':True},{'amount':'7'},{'amount':3,'id':90}]:
    assert client.post('/orders',json=data).status_code==422,data
for i in [3,4]:
    r=client.post('/orders',json={'amount':i*100})
    assert r.status_code==201 and r.json()==orders[i]==dict(id=i,amount=i*100)
    assert r.headers.get('location')==f'/orders/{i}'""",
)
api(
    "delete",
    "Удаление",
    "DELETE /orders/{oid} удаляет заказ из orders, возвращает 204 с пустым телом, при отсутствии 404.",
    "Состояние после второго запроса остаётся тем же, несмотря на другой код ответа.",
    "Верни Response(status_code=204).",
    """@app.delete("/orders/{oid}",status_code=204)
def delete(oid:int):
    if orders.pop(oid,None) is None:
        raise HTTPException(404,"missing")
    return Response(status_code=204)""",
    """r=client.delete('/orders/1')
assert r.status_code==204 and r.content==b'' and set(orders)=={2}
assert client.delete('/orders/1').status_code==404""",
)
api(
    "etag",
    "Повторное чтение",
    'GET /version возвращает JSON {"version":3} и заголовок ETag со значением "v3" вместе с кавычками. Для точного совпадения If-None-Match верни пустой 304 с тем же ETag.',
    "Условный запрос экономит передачу тела. Упражнение ограничено одним точным тегом. Полный протокол также предусматривает списки и слабые валидаторы.",
    "Header преобразует подчёркивания в дефисы.",
    """@app.get("/version")
def version(response:Response,if_none_match:str|None=Header(None)):
    tag='"v3"'
    if if_none_match==tag:
        return Response(status_code=304,headers={"ETag":tag})
    response.headers["ETag"]=tag
    return {"version":3}""",
    """for tag in ['"v2"','"v3"']:
    r=client.get('/version',headers={'If-None-Match':tag})
    assert r.headers.get('etag')=='"v3"'
    if tag=='"v3"': assert r.status_code==304 and not r.content
    else: assert r.status_code==200 and r.json()=={'version':3}
assert client.get('/version').json()=={'version':3}""",
)
api(
    "contract",
    "Схема ответа",
    'GET /summary возвращает {"count":2} по текущему числу заказов. В OpenAPI опиши ответ 200 через отдельную модель с обязательным целым count.',
    "Схема нужна генераторам клиентов. Если вернуть произвольный dict без аннотации, клиент не узнает обязательные поля.",
    "Укажи класс модели в параметре response_model декоратора.",
    """class Summary(BaseModel):
    count:int

@app.get("/summary",response_model=Summary)
def summary():
    return {"count":len(orders)}""",
    """assert client.get('/summary').json()=={'count':2}
orders.clear()
assert client.get('/summary').json()=={'count':0}
s=client.get('/openapi.json').json()
name=s['paths']['/summary']['get']['responses']['200']['content']['application/json']['schema']['$ref'].split('/')[-1]
model=s['components']['schemas'][name]
assert 'count' in model['required'] and model['properties']['count']['type']=='integer'""",
)

module(
    25,
    "HTTP и API",
    "Доступ и защита данных",
    "Проверяй права на каждый ресурс и контролируй выходные данные.",
    """Пользователь открыл заказ 2. Затем изменил адрес на /orders/1. Тот факт, что он вошёл на сайт, остался прежним. Право увидеть конкретный заказ изменилось. Сначала установи личность отправителя запроса, затем проверь разрешённое действие с выбранным объектом. Эти шаги называют аутентификацией и авторизацией.

На стенде словарь sessions сопоставляет полную строку Bearer blue с пользователем 1, Bearer green с пользователем 2. Это учебные значения. Параметр authorization: str | None = Header(None) позволяет обработать отсутствие заголовка самостоятельно. Обязательное поле без значения по умолчанию могло бы дать ошибку валидации раньше проверки сессии. При неизвестной сессии верни 401. В HTTPException можно передать headers со значением Bearer для WWW-Authenticate.

В следующих задачах есть готовая функция actor. Запись uid: int = Depends(actor) просит FastAPI вызвать её для текущего запроса и передать результат обработчику. Если пользователь 1 прочитает заказ 1, совпадение номеров его не спасёт. Владелец записи указан в owner, здесь это 2. В упражнении отсутствующий и чужой заказ получают один и тот же 404. При запросе списка ограничивай выборку тем же uid, даже если в адресе передали owner с другим значением.

Словарь заказа содержит внутренний адрес. Возврат всего словаря выдаст его даже тогда, когда API обещал показать только сумму и номер. Сформируй новый объект из разрешённых полей. Такой же принцип работает для ролей. Опиши допустимые действия каждой роли и считай неизвестные сочетания запрещёнными. Даже скрытая кнопка интерфейса не мешает другому клиенту отправить запрос.

Для времени действия сессии важна граница. Если expires равно 120 и сейчас 120, доступ уже закончился. Отозванная сессия недействительна даже до этого момента. В задаче now передан в функцию. Так результат одной и той же проверки не зависит от того, успела ли пройти секунда на компьютере.

Для журнала выбери разрешённые имена и отдельно проверь тип каждого значения. Поле с безопасным названием может содержать целый вложенный объект. Отдельно исключи bool, если контракт разрешает только строки и целые. Не записывай токены. В браузерных приложениях с автоматически отправляемыми cookie отдельно нужна защита от подделки запросов (CSRF). Настройка CORS ограничивает доступ страниц другого происхождения к ответам, но сама по себе не проверяет владельца заказа.""",
    (
        "def may_edit(uid, item):\n    return (uid is not None and item[\"owner\"] == uid\n            and item[\"state\"] == \"new\")\n\ncard = {\"owner\": 2, \"state\": \"new\"}\nprint(may_edit(1, card), may_edit(2, card))",
        "В отдельном примере для редактирования увидишь False и True. Если заменить new на paid, оба получат False. В задании на чтение поля state нет, там проверяется только принадлежность заказа после входа.",
    ),
    "Если интерфейс спрятал кнопку удаления, нужна ли серверная проверка?",
    "Да. Любой клиент может сформировать запрос независимо от видимых элементов интерфейса.",
)
base = """from fastapi import FastAPI,Header,HTTPException,Depends
app=FastAPI()
sessions={"Bearer blue":1,"Bearer green":2}
orders={1:{"id":1,"owner":2,"amount":70,"address":"private"},2:{"id":2,"owner":1,"amount":90,"address":"internal"}}
"""
identity = """
def actor(authorization:str|None=Header(None)):
    if authorization not in sessions:
        raise HTTPException(401,headers={"WWW-Authenticate":"Bearer"})
    return sessions[authorization]
"""
headers = """h={'Authorization':'Bearer blue'}
g={'Authorization':'Bearer green'}
"""
api(
    "me",
    "Кто вошёл",
    'Реализуй GET /me. По заголовку Authorization найди пользователя в sessions и верни {"id": число}. Для неизвестной или отсутствующей сессии верни 401 и WWW-Authenticate: Bearer.',
    "Лабораторные значения не являются настоящими токенами. Сопоставляй всю строку.",
    "Вынеси получение пользователя в зависимость Depends.",
    identity
    + """
@app.get("/me")
def me(uid:int=Depends(actor)):
    return {"id":uid}""",
    headers
    + """for v in ({},{'Authorization':'Bearer other'}):
    r=client.get('/me',headers=v)
    assert r.status_code==401 and r.headers.get('www-authenticate')=='Bearer'
assert client.get('/me',headers=h).json()=={'id':1}
assert client.get('/me',headers=g).json()=={'id':2}""",
    base,
)
api(
    "owner",
    "Изоляция владельцев",
    "GET /orders/{oid} с готовой зависимостью actor выдаёт только id и amount своего заказа. Чужой и отсутствующий дают одинаковый 404, гость получает 401.",
    "Владельца берём из проверенного контекста, а не из query-параметров.",
    "Используй Depends(actor) и сравни owner до сериализации.",
    """@app.get("/orders/{oid}")
def one(oid:int,uid:int=Depends(actor)):
    row=orders.get(oid)
    if not row or row["owner"]!=uid:
        raise HTTPException(404,"missing")
    return {"id":oid,"amount":row["amount"]}""",
    headers
    + """assert client.get('/orders/1').status_code==401
a=client.get('/orders/1?owner=2',headers=h)
b=client.get('/orders/8',headers=h)
assert a.status_code==b.status_code==404 and a.json()==b.json()
assert client.get('/orders/1',headers=g).json()=={'id':1,'amount':70}
assert client.get('/orders/2',headers=h).json()=={'id':2,'amount':90}""",
    base + identity,
)
api(
    "scope",
    "Лента пользователя",
    "GET /mine возвращает список только собственных id по возрастанию. Гостю 401. Не учитывай переданный клиентом owner.",
    "Даже если карточка защищена, список может раскрывать чужие записи. Область видимости общая для обоих обработчиков.",
    "Фильтруй orders.values() до сортировки.",
    """@app.get("/mine")
def mine(uid:int=Depends(actor)):
    return sorted(o["id"] for o in orders.values() if o["owner"]==uid)""",
    headers
    + """orders[5]={'id':5,'owner':1}
assert client.get('/mine').status_code==401
assert client.get('/mine?owner=2',headers=h).json()==[2,5]
assert client.get('/mine',headers=g).json()==[1]""",
    base + identity,
)
fn(
    "role",
    "Проверка полномочий",
    "allowed(role,action) разрешает reader только read, editor — read и write, admin — read, write и delete. Всё неизвестное запрещено.",
    "Явная матрица разрешений снижает риск выдачи доступа новой роли по умолчанию.",
    "Для неизвестной роли верни пустое множество.",
    "allowed(role, action)",
    """rules={"reader":{"read"},"editor":{"read","write"},"admin":{"read","write","delete"}}
return action in rules.get(role,set())""",
    """for role,n in [('reader',1),('editor',2),('admin',3),('new',0),(None,0)]:
    for i,op in enumerate(['read','write','delete','unknown']):
        assert allowed(role,op) is (i<n),(role,op)""",
)
fn(
    "log",
    "Безопасный журнал",
    "audit(event) оставляет только существующие ключи request_id, method, status с простыми строковыми или целыми значениями. Пропускай bool, вложенные объекты и все остальные поля. Вход не меняй.",
    "Логирование полного тела может записать секреты и персональные данные. В рабочем сервисе проверяй также происхождение и длину разрешённых значений.",
    "Собери новый словарь с двумя условиями.",
    "audit(event)",
    """return {k:v for k,v in event.items() if k in {"request_id","method","status"} and type(v) in (str,int)}""",
    """x={'request_id':'xyz','method':'GET','status':200,'password':'x','other':'token'}
assert audit(x)==dict(request_id='xyz',method='GET',status=200) and len(x)==5
assert audit(dict(status=True,method={'secret':'s'}))=={}""",
)
fn(
    "session",
    "Срок сессии",
    "active(session,now) принимает None либо словарь с expires и revoked. Верни True только для неотозванной сессии со сроком строго позже now. Время в секундах UTC.",
    "Переданное время делает тесты детерминированными. Ровно в момент окончания сессия уже недействительна.",
    "Сначала исключи None.",
    "active(session, now)",
    """return session is not None and not session["revoked"] and session["expires"]>now""",
    """assert active(None,1) is False
for t,r,v in [(8,False,False),(9,False,False),(10,True,False),(10,False,True)]:
    assert active(dict(expires=t,revoked=r),9) is v""",
)

module(
    26,
    "Качество",
    "Тестирование с pytest",
    "Поймай реальную ошибку тестом и сохрани проверку от регрессии.",
    """В этом уроке ты пишешь тесты для чужой функции. Открой cat service.py, прочитай условие и допиши test_service.py. Название тестовой функции начинается с test_. Команда python3 -m pytest -q покажет краткий результат. Функции из service уже импортированы в заготовке. Саму реализацию оставь неизменной.

Тест полезен, если ошибочный вариант даёт на нём другой результат. Представь, что скидка начинается с трёх билетов. Условия n > 3 и n >= 3 одинаково ведут себя для двух и четырёх. Только три различают их. Оператор assert проверяет истинность выражения. Сначала укажи вход, затем вызови функцию и сравни с ожидаемым результатом. Ожидаемое значение возьми из условия задачи.

Если договор требует исключения, помести один интересующий вызов в блок with pytest.raises(ValueError). Отсутствие ошибки или другой тип исключения должны провалить проверку. Положительный случай вынеси за пределы блока. Код после команды, выбросившей исключение, внутри того же блока не выполнится. Для денежных сумм подбери точную половину, на которой округление к чётному и округление вверх разойдутся.

Иногда полезный результат — сам вызов внешней функции. Вместо настоящей отправки передай функцию, которая запоминает каждое обращение. В Python можно передать метод списка без скобок, например calls.append. После операции сравни весь список. Проверка последнего значения не заметит, что обработчик отправил его дважды.

Перед сортировкой запомни отдельную копию входа, например через xs.copy(). Запись before = xs даёт второе имя тому же объекту. Если функция изменит его, сравнение с before по-прежнему пройдёт. Другая ловушка — список в значении аргумента по умолчанию. Он создаётся при объявлении функции и может пережить несколько вызовов. Проверь два последовательных запроса с разными данными.

Автопроверка запускает твой тест в отдельной папке сначала с исправной функцией, затем с вариантом, где одно правило нарушено. Первая версия должна пройти, вторая — провалить тест. Ошибка импорта или отсутствие найденных тестов не засчитываются. Если оба запуска прошли, назови конкретное различие в поведении, которое пока не отражено в assert.""",
    (
        """import pytest

def discount(tickets):
    return tickets >= 3

@pytest.mark.parametrize("tickets,expected", [(2, False), (3, True), (4, True)])
def test_discount(tickets, expected):
    assert discount(tickets) is expected""",
        "Параметризация создаёт три отдельных случая. Мысленно убери знак равенства в discount. Проверка для трёх билетов станет красной, две соседние останутся зелёными. В упражнении функцию, которую тестируешь, импортируй из service.",
    ),
    "Почему строка кода может быть покрыта, а ошибка остаться?",
    "Тест мог выполнить строку, но не проверить её эффект. Важны входные данные и утверждения о результате.",
)


def mutant(slug, title, goal, note, hint, start, good, bad, answer):
    check = (
        """set -eu
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
cp test_service.py "$d/"
cd "$d"
export PYTHONDONTWRITEBYTECODE=1
"""
        + write("service.py", good)
        + """
python3 -m pytest -q --tb=short -p no:cacheprovider
"""
        + write("service.py", bad)
        + """
rc=0
python3 -m pytest -q --tb=short -p no:cacheprovider >report 2>&1 || rc=$?
if [ "$rc" != 1 ]; then echo 'Тест не выявил дефект или не смог выполниться'; exit 1; fi"""
    )
    task(
        slug,
        title,
        goal,
        note,
        hint,
        start + answer,
        check,
        write("service.py", good),
        "test_service.py",
        start,
    )


def test(slug, title, goal, note, hint, name, good, bad, answer):
    mutant(
        slug,
        title,
        goal,
        note,
        hint,
        f"import pytest\nfrom service import {name}\n\n",
        good,
        bad,
        answer,
    )


test(
    "edge",
    "Порог доставки",
    "Проверь free(amount). Доставка бесплатна от 1000 включительно. Найди ошибку сравнения.",
    "Для строгого и нестрогого знака поведение отличается на самой границе.",
    "Выбери 999, 1000 и 1001.",
    "free",
    "def free(amount): return amount>=1000",
    "def free(amount): return amount>1000",
    "def test_edge():\n    assert not free(999)\n    assert free(1000) and free(1001)",
)
test(
    "error",
    "Невалидное количество",
    "Тестируй validate(n). При n ≤ 0 ожидается ValueError. Иначе вернётся n.",
    "Возврат нуля вместо ошибки может тихо пройти дальше по цепочке.",
    "Проверь ноль через pytest.raises.",
    "validate",
    "def validate(n):\n    if n<=0: raise ValueError\n    return n",
    "def validate(n):\n    if n<0: raise ValueError\n    return n",
    "def test_zero():\n    with pytest.raises(ValueError):\n        validate(0)\n    assert validate(2)==2",
)
test(
    "mutate",
    "Побочный эффект",
    "ordered(xs) возвращает отсортированный список и сохраняет исходный порядок xs. Поймай нарушение второго условия.",
    "Сравнение двух ссылок на один изменённый список бесполезно. Сохрани отдельный снимок.",
    "Выбери неотсортированные данные.",
    "ordered",
    "def ordered(xs): return sorted(xs)",
    "def ordered(xs):\n    xs.sort()\n    return xs",
    "def test_original():\n    xs=[3,1]\n    assert ordered(xs)==[1,3]\n    assert xs==[3,1]",
)
test(
    "io",
    "Лишний вызов",
    "charge(send) вызывает переданную функцию ровно один раз с числом 500. Поймай двойной вызов.",
    "Проверка только результата не заметит второе списание.",
    "Передай append пустого списка.",
    "charge",
    "def charge(send): send(500)",
    "def charge(send): send(500); send(500)",
    "def test_once():\n    calls=[]\n    charge(calls.append)\n    assert calls==[500]",
)
test(
    "round",
    "Деньги и округление",
    "cents(s) переводит десятичную строку в копейки и округляет половины вверх. Поймай округление к чётному.",
    "Нужна точная половина, у которой следующий вниз результат чётный.",
    "Используй строку 1.005.",
    "cents",
    "from decimal import Decimal\ndef cents(s): return int((Decimal(s)*100).to_integral_value(rounding='ROUND_HALF_UP'))",
    "from decimal import Decimal\ndef cents(s): return round(Decimal(s)*100)",
    "def test_half():\n    assert cents('1.005')==101",
)
test(
    "isolate",
    "Независимые запросы",
    "add(item) возвращает новый список из одного элемента для каждого вызова. Найди утечку состояния между запросами.",
    "Изменяемое значение параметра по умолчанию создаётся один раз при определении функции.",
    "Вызови дважды с разными значениями.",
    "add",
    "def add(item): return [item]",
    "def add(item,items=[]):\n    items.append(item)\n    return items",
    "def test_independent():\n    add(1)\n    assert add(2)==[2]",
)
