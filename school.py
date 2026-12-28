"""Each lesson belongs to one track. Related lessons link across tracks."""
from pathlib import Path

tracks=[
 ("go","Go","От первой функции до сервиса","Данные, ошибки, конкурентность, сетевые обработчики и тесты.",[76,77,78,79,34,35,36,37,69,38,73,39,40,41,70,60]),
 ("linux","Linux и Bash","Рабочая среда","Ориентируйся в терминале, работай с файлами, правами и процессами.",[1,2,3,4,5,6,7,8,17]),
 ("data","Базы данных","SQL и PostgreSQL","Научись отбирать данные, сохранять их целостность и разбирать медленные запросы.",[11,21,22,52]),
 ("containers","Docker и Kubernetes","От образа до кластера","Собери образ, подключи данные и свяжи сервисы. Для практики используй учебную виртуальную машину. Для кластера нужен kind.",[12,13,14,82,15,18,63,59,72]),
 ("algo","Алгоритмы","Структуры данных на Go","Проследи алгоритм по шагам, напиши его и объясни сложность.",list(range(42,52))),
 ("web","Сети и API","HTTP, прокси и доступ","Проследи путь запроса от адреса до обработчика и проверь полномочия клиента.",[10,81,32,56,75]),
 ("events","Архитектура и очереди","Kafka и RabbitMQ","Рассчитай нагрузку, воспроизведи сбой доставки и защити операцию от повтора.",[53,54,64,55,65,66]),
 ("ops","Эксплуатация","Метрики и дежурства","Найди причину отказа, измерь задержки и проверь восстановление.",[16,61,57,67,71,58,68,74]),
 ("git","Git и выпуск","Версии и поставка","Отбери правки для коммита, проверь сборку и верни рабочую версию.",[9,80,31,62]),
 ("python","Python и FastAPI","Дополнительный путь","Построй API на Python, подключи базу и добавь тесты.",[19,20,23,24,25,26,27,28,29,30,33]),
]
def school(modules):
    by={int(m['id']):m for m in modules}
    groups=[dict(key=k,name=n,title=t,description=d,ids=[by[i]['id'] for i in ids]) for k,n,t,d,ids in tracks]
    coaching={}
    for line in Path(__file__).with_name("coaching.txt").read_text().splitlines():
        key,title,intro,code,why,question,answer=line.split("~")
        coaching[key]=dict(title=title,intro=intro,code=code.replace("↵","\n"),why=why,question=question,answer=answer)
    return dict(tracks=groups,coaching=coaching)
