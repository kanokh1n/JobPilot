"""The starting content of the mentoring section: plan stages, topics, the question bank and the placement test.

Stages and the placement test live only here. Topics and questions are copied into the database once (schema v7)
and are edited on the site from then on, so changing them here does not touch a database that already has them.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Stage:
    n: int
    title: str
    goal: str            # what the stage is about, one line
    practice: str
    done_when: str       # the "сдано" criterion
    links: tuple[tuple[str, str], ...] = ()


STAGES: tuple[Stage, ...] = (
    Stage(0, "Инструменты", "Git, терминал, IDE, go mod.",
          "Репозиторий на GitHub, первый коммит и PR.",
          "Делает ветку, PR и сам решает конфликт.",
          (("Learn Git Branching", "https://learngitbranching.js.org/"),)),
    Stage(1, "База Go", "Типы, функции, структуры, указатели, слайсы, мапы, строки, интерфейсы, ошибки, defer.",
          "20–30 простых задач на LeetCode на Go.",
          "Отвечает на базовые вопросы этапа без подсказок.",
          (("A Tour of Go", "https://go.dev/tour/"), ("Effective Go", "https://go.dev/doc/effective_go"),
           ("Go by Example", "https://gobyexample.com/"),
           ("Видеокурс nilchanpub, часть 1", "https://www.youtube.com/watch?v=dpvRDJjUJf8&t=4080s"))),
    Stage(2, "Go изнутри", "Устройство слайсов, мап, интерфейсов и строк; стек, куча, GC; дженерики.",
          "Задачи «что выведет код» на слайсы, мапы, defer, интерфейсы.",
          "Объясняет, что выведет код с append, map и nil-интерфейсом, и почему.",
          (("Go Slices: usage and internals", "https://go.dev/blog/slices-intro"),
           ("Strings, bytes, runes", "https://go.dev/blog/strings"), ("100 Go Mistakes", "https://100go.co/"))),
    Stage(3, "Тесты и HTTP-сервис", "testing, table-driven, моки, net/http, JSON, middleware, слои сервиса.",
          "«Чек-лист» v1: API-сервис с хранением в памяти и тестами.",
          "Проект запускается, основная логика покрыта тестами (больше 70%).",
          (("Learn Go with Tests", "https://github.com/quii/learn-go-with-tests"),
           ("Видеокурс nilchanpub, часть 2", "https://www.youtube.com/watch?v=4xST8IWJFZc"))),
    Stage(4, "Конкурентность", "Горутины, GMP, каналы, select, sync, atomic, context, гонки, паттерны.",
          "Worker pool с отменой по context, graceful shutdown в проекте.",
          "Пишет worker pool с отменой по context без гонок (go test -race).",
          (("Pipelines and cancellation", "https://go.dev/blog/pipelines"),
           ("Go Concurrency Patterns: Context", "https://go.dev/blog/context"),
           ("The Go Memory Model", "https://go.dev/ref/mem"))),
    Stage(5, "SQL и PostgreSQL", "Запросы, JOIN, индексы, транзакции, изоляция, MVCC, EXPLAIN, миграции, pgx.",
          "«Чек-лист» v2: БД-сервис на PostgreSQL с миграциями.",
          "Объясняет аномалии изоляции, читает EXPLAIN, в коде есть транзакция.",
          (("SQL Academy", "https://sql-academy.org/ru"), ("SQLBolt", "https://sqlbolt.com/"),
           ("Use The Index, Luke", "https://use-the-index-luke.com/"),
           ("Индексы (make chan name)", "https://www.youtube.com/watch?v=DyqtBiDrz3g"),
           ("Транзакции и блокировки", "https://www.youtube.com/watch?v=e9a4ESSHQ74"))),
    Stage(6, "Docker и сеть", "Образы, Dockerfile, compose; DNS, TCP, HTTP/1.1 и HTTP/2, REST.",
          "«Чек-лист» v3: всё поднимается docker compose up.",
          "Чистый клон репозитория запускается одной командой.",
          (("Docker: Get started", "https://docs.docker.com/get-started/"),
           ("Docker in 100 seconds", "https://www.youtube.com/watch?v=Gjnup-PuquQ"))),
    Stage(7, "Redis, Kafka, gRPC", "Кеширование и инвалидация, топики и consumer group, гарантии доставки, protobuf.",
          "«Чек-лист» v4: кеш в Redis, события в Kafka, БД-сервис по gRPC.",
          "Объясняет, что будет при падении консьюмера и как не потерять событие.",
          (("Redis за 20 минут", "https://www.youtube.com/watch?v=QpBaA6B1U90"),
           ("Про Kafka (основы)", "https://www.youtube.com/watch?v=-AZOi3kP9Js"),
           ("gRPC Go Quickstart", "https://grpc.io/docs/languages/go/quickstart/"))),
    Stage(8, "Middle-блок", "Kubernetes, наблюдаемость, pprof, паттерны микросервисов, System Design.",
          "Метрики Prometheus в проекте; 3–5 мок-задач по System Design.",
          "Проходит мок System Design на 45 минут.",
          (("Kubernetes Basics", "https://kubernetes.io/docs/tutorials/kubernetes-basics/"),
           ("System Design Primer", "https://github.com/donnemartin/system-design-primer"))),
    Stage(9, "Собеседования", "Резюме, легенда, мок-интервью, разбор записей.",
          "2–3 мок-интервью с ментором, затем реальные собесы.",
          "Получает приглашения на технические этапы и проходит их."),
)

STAGE_BY_N = {s.n: s for s in STAGES}

# (key, stage, title, level, practice)
TOPICS: tuple[tuple[str, int, str, str, str], ...] = (
    ("git", 0, "Git и терминал", "junior", "Ветка, PR, конфликт, rebase"),
    ("env", 0, "Окружение Go", "junior", "go mod init, go run, go test, IDE"),
    ("basics", 1, "Типы, переменные, функции", "junior", "Задачи на LeetCode"),
    ("structs", 1, "Структуры, методы, указатели", "junior", ""),
    ("collections", 1, "Слайсы и мапы", "junior", ""),
    ("strings", 1, "Строки и руны", "junior", ""),
    ("interfaces", 1, "Интерфейсы", "junior", ""),
    ("errors", 1, "Ошибки, defer, panic", "junior", ""),
    ("slices-inside", 2, "Слайсы и мапы изнутри", "junior", "Задачи «что выведет код»"),
    ("iface-inside", 2, "Интерфейсы изнутри", "junior", ""),
    ("memory", 2, "Память: стек, куча, GC", "middle", ""),
    ("generics", 2, "Дженерики", "junior", ""),
    ("testing", 3, "Тестирование", "junior", "Тесты к «Чек-листу» v1"),
    ("http", 3, "HTTP-сервер и REST", "junior", "«Чек-лист» v1"),
    ("arch", 3, "Архитектура сервиса", "junior", ""),
    ("goroutines", 4, "Горутины и планировщик", "junior", ""),
    ("channels", 4, "Каналы и select", "junior", ""),
    ("sync", 4, "sync и atomic, гонки", "junior", ""),
    ("context", 4, "context", "junior", "Graceful shutdown в проекте"),
    ("patterns", 4, "Паттерны конкурентности", "junior", "Worker pool"),
    ("sql", 5, "SQL-запросы", "junior", "Задачи SQL Academy"),
    ("indexes", 5, "Индексы", "junior", ""),
    ("tx", 5, "Транзакции и изоляция", "junior", ""),
    ("pg-go", 5, "PostgreSQL из Go", "junior", "«Чек-лист» v2"),
    ("docker", 6, "Docker", "junior", "«Чек-лист» v3"),
    ("network", 6, "Сеть и HTTP", "junior", ""),
    ("redis", 7, "Redis и кеширование", "junior", "Кеш в «Чек-листе»"),
    ("kafka", 7, "Kafka", "junior", "События в «Чек-листе»"),
    ("grpc", 7, "gRPC", "junior", "БД-сервис по gRPC"),
    ("k8s", 8, "Kubernetes", "middle", ""),
    ("observability", 8, "Наблюдаемость и профилирование", "middle", "Метрики Prometheus"),
    ("microservices", 8, "Паттерны микросервисов", "middle", ""),
    ("sysdesign", 8, "System Design", "middle", "3–5 мок-задач"),
    ("resume", 9, "Резюме и легенда", "junior", ""),
    ("mock", 9, "Мок-интервью", "junior", "2–3 мока с ментором"),
)

LEVELS = {"base": "база", "deep": "глубже", "tricky": "с подвохом"}
KINDS = {"theory": "теория", "code": "что выведет код", "live": "лайвкодинг", "design": "ситуация"}


@dataclass(frozen=True)
class Q:
    topic: str
    level: str
    text: str
    answer: str
    code: str = ""
    kind: str = "theory"


QUESTIONS: tuple[Q, ...] = (
    Q("collections", "base", "Чем массив отличается от слайса?",
      "Массив фиксированной длины и копируется целиком; слайс — заголовок (указатель, len, cap) над массивом."),
    Q("structs", "base", "Какие типы в Go передаются «по ссылке»?",
      "Всё передаётся по значению; слайс, мапа, канал, указатель содержат ссылку внутри."),
    Q("structs", "base", "Чем отличаются value и pointer receiver? Когда что выбирать?",
      "Мутация, размер структуры, единообразие; влияет на method set и реализацию интерфейса."),
    Q("errors", "base", "Как в Go устроена обработка ошибок? Что делают errors.Is и errors.As?",
      "error — интерфейс; оборачивание через %w; Is сравнивает по цепочке, As ищет тип."),
    Q("errors", "base", "В каком порядке выполняются defer и когда вычисляются их аргументы?",
      "LIFO; аргументы вычисляются в момент объявления defer; defer может менять именованный результат."),
    Q("strings", "base", "Что такое rune и чем len(s) отличается от количества символов?",
      "Строка — байты в UTF-8; rune = int32 код символа; len — байты, utf8.RuneCountInString — символы."),
    Q("strings", "deep", "Можно ли изменить строку? Как эффективно склеивать много строк?",
      "Строки неизменяемы; strings.Builder вместо + в цикле."),
    Q("slices-inside", "base", "Что происходит при append, когда cap закончился?",
      "Новый массив и копирование; рост примерно ×2 до 256 элементов, дальше плавнее."),
    Q("slices-inside", "tricky", "Что выведет код и почему?",
      "[1 2 99]: у b cap = 3, append пишет в тот же массив и затирает a[2].",
      "a := []int{1, 2, 3}\nb := a[:2]\nb = append(b, 99)\nfmt.Println(a)", "code"),
    Q("slices-inside", "deep", "Как устроена map? Почему порядок обхода случайный?",
      "Хеш-таблица с бакетами (с Go 1.24 — Swiss Tables); рандомизация намеренная."),
    Q("slices-inside", "deep", "Почему нельзя взять адрес элемента мапы?",
      "При росте элементы переезжают — указатель стал бы невалидным."),
    Q("slices-inside", "base", "Что будет при записи в nil-мапу? А при чтении?",
      "Запись — panic; чтение — нулевое значение."),
    Q("iface-inside", "tricky", "Почему этот код печатает false?",
      "Интерфейс = (тип, значение); тип *MyErr задан, значит не nil. Возвращать нужно буквальный nil.",
      "func do() error {\n\tvar e *MyErr = nil\n\treturn e\n}\nfmt.Println(do() == nil)", "code"),
    Q("memory", "deep", "Что такое escape analysis? Как посмотреть, что ушло в кучу?",
      "Компилятор решает стек/куча; go build -gcflags=-m."),
    Q("memory", "deep", "Как работает GC в Go?",
      "Конкурентный трёхцветный mark-and-sweep, write barrier, GOGC и GOMEMLIMIT."),
    Q("testing", "base", "Что такое table-driven тесты и зачем t.Run?",
      "Набор кейсов в слайсе, подтесты с именами, можно запускать отдельно и параллельно."),
    Q("testing", "base", "Как замокать зависимость в Go?",
      "Зависимость через интерфейс, мок руками или gomock/mockery."),
    Q("testing", "deep", "Чем unit-тест отличается от интеграционного? Как тестировать работу с БД?",
      "Изоляция; testcontainers или тестовая БД в docker."),
    Q("http", "base", "Как устроен http.Handler и middleware?",
      "Интерфейс ServeHTTP; middleware — функция, оборачивающая handler."),
    Q("http", "deep", "Как сделать graceful shutdown HTTP-сервера?",
      "signal.NotifyContext, server.Shutdown(ctx), дождаться завершения запросов."),
    Q("arch", "base", "Зачем делить сервис на слои handler / service / repository?",
      "Разделение ответственности, тестируемость, замена хранилища."),
    Q("goroutines", "base", "Чем горутина отличается от потока ОС?",
      "Маленький растущий стек (~2 КБ), планируется рантаймом, M:N."),
    Q("goroutines", "deep", "Как устроен планировщик GMP?",
      "G — горутины, M — потоки, P — логические процессоры; локальные очереди, work stealing, вытеснение."),
    Q("channels", "base", "Что будет при чтении/записи в закрытый канал? В nil-канал?",
      "Чтение из закрытого — нулевое значение и ok=false; запись — panic; nil-канал блокирует навсегда."),
    Q("channels", "base", "Буферизованный vs небуферизованный канал?",
      "Синхронная передача против очереди; когда что."),
    Q("sync", "deep", "Mutex vs RWMutex vs atomic — когда что?",
      "Частота чтений и записей, простые счётчики через atomic."),
    Q("sync", "base", "Что такое data race и как его найти?",
      "Одновременный доступ с записью без синхронизации; go test -race."),
    Q("context", "deep", "Как остановить горутину? Как избежать утечки горутин?",
      "context / done-канал; всегда понимать, кто и когда завершает горутину."),
    Q("patterns", "base", "Напиши worker pool на N воркеров с отменой по context",
      "Каналы задач и результатов, WaitGroup, закрытие каналов, select с ctx.Done().", kind="live"),
    Q("goroutines", "tricky", "Что выведет цикл с go func(){ fmt.Println(i) }() без синхронизации?",
      "Порядок не гарантирован, main может выйти раньше; с Go 1.22 i своя на итерацию.", kind="code"),
    Q("sql", "base", "Разница между INNER и LEFT JOIN; WHERE vs HAVING",
      "Без путаницы, на примере."),
    Q("indexes", "base", "Что такое индекс? Почему не индексировать всё?",
      "B-tree, ускоряет чтение, замедляет запись, занимает место."),
    Q("indexes", "deep", "Какие индексы бывают в PostgreSQL? Что такое составной индекс и правило левого префикса?",
      "B-tree, Hash, GIN, GiST, BRIN; порядок колонок важен."),
    Q("tx", "base", "Расшифруй ACID",
      "Атомарность, согласованность, изоляция, долговечность — каждое своими словами."),
    Q("tx", "deep", "Уровни изоляции и какие аномалии они допускают",
      "Read Committed по умолчанию в PG; неповторяющееся чтение, фантомы, lost update."),
    Q("tx", "deep", "Что такое MVCC?", "Версии строк, читатели не блокируют писателей, VACUUM."),
    Q("indexes", "deep", "Как понять, почему запрос медленный?",
      "EXPLAIN ANALYZE, Seq Scan vs Index Scan, статистика."),
    Q("pg-go", "base", "Как сделать транзакцию в Go-коде?",
      "BeginTx, defer Rollback, Commit; передача tx в репозиторий."),
    Q("docker", "base", "Чем контейнер отличается от виртуальной машины?", "Общее ядро, namespaces и cgroups."),
    Q("docker", "base", "Что такое образ и слои? Зачем multi-stage build?",
      "Слои кешируются; маленький итоговый образ без компилятора."),
    Q("network", "deep", "Что происходит, когда вводишь адрес сайта в браузере?", "DNS, TCP, TLS, HTTP-запрос, ответ."),
    Q("network", "base", "Какие HTTP-методы идемпотентны?", "GET, PUT, DELETE — да; POST — нет."),
    Q("network", "deep", "Чем HTTP/2 отличается от HTTP/1.1?",
      "Мультиплексирование, бинарный протокол, сжатие заголовков."),
    Q("redis", "base", "Какие стратегии кеширования знаешь?", "Cache-aside, write-through, write-back; TTL."),
    Q("redis", "deep", "Как инвалидировать кеш при обновлении данных?",
      "Удаление ключа после записи в БД, гонки, короткий TTL."),
    Q("kafka", "base", "Topic, partition, offset, consumer group — что это?", "Каждое своими словами."),
    Q("kafka", "deep", "Как Kafka гарантирует порядок сообщений?", "Только внутри партиции; ключ сообщения."),
    Q("kafka", "deep", "At-most-once, at-least-once, exactly-once — как достичь?",
      "Коммит оффсета до/после обработки, идемпотентный консьюмер."),
    Q("microservices", "tricky", "Как гарантировать, что событие отправится, если запись в БД прошла?",
      "Transactional outbox.", kind="design"),
    Q("grpc", "base", "Чем gRPC отличается от REST?", "HTTP/2, protobuf, контракт, стриминг."),
    Q("k8s", "base", "Pod, Deployment, Service — что это?", "Базовые объекты Kubernetes своими словами."),
    Q("k8s", "deep", "Что такое liveness и readiness probe?", "Перезапуск vs исключение из балансировки."),
    Q("observability", "deep", "Какие метрики сервиса ты бы снимал?",
      "RED/USE: запросы, ошибки, латентность (перцентили)."),
    Q("observability", "deep", "Как найти утечку памяти в Go-сервисе?", "pprof heap, goroutine-профиль."),
    Q("sysdesign", "base", "Спроектируй сокращатель ссылок",
      "Требования, оценка нагрузки, API, хранилище, кеш, генерация ID.", kind="design"),
)


# --- placement test ---

@dataclass(frozen=True)
class PlacementQ:
    key: str
    text: str
    answer: str
    code: str = ""


@dataclass(frozen=True)
class Block:
    key: str
    title: str
    stage: int           # the stage a student starts at when this block is the first one not passed
    questions: tuple[PlacementQ, ...] = field(default_factory=tuple)


SURVEY: tuple[tuple[str, str], ...] = (
    ("experience", "Опыт программирования: язык, сколько, коммерческий или учебный"),
    ("written", "Что уже писал руками: скрипты, сайты, бэкенд, LeetCode"),
    ("tools", "Git, терминал, SQL, Docker: что уже трогал"),
    ("english", "Английский: читает документацию, смотрит видео без субтитров?"),
    ("hours", "Сколько часов в неделю реально готов уделять"),
    ("goal", "Цель и сроки: первая работа, переход из другого языка, рост до миддла"),
    ("style", "Как лучше учится: видео, текст, сразу практика"),
)

PLACEMENT: tuple[Block, ...] = (
    Block("B", "Основы программирования", 0, (
        PlacementQ("B1", "Что такое переменная и тип данных? Чем int отличается от string?",
                   "Именованная ячейка памяти; тип определяет допустимые значения и операции."),
        PlacementQ("B2", "Что такое функция, аргументы и возвращаемое значение?",
                   "Переиспользуемый кусок кода; аргументы — вход, return — результат."),
        PlacementQ("B3", "Как найти максимальный элемент в массиве чисел?",
                   "Первый элемент как максимум, цикл со сравнением. Плюс: пустой массив."),
        PlacementQ("B4", "Чем массив отличается от словаря (map / dict)?",
                   "Массив — по индексу и упорядочен; словарь — пары ключ-значение."),
        PlacementQ("B5", "Что значит «сложность O(n)»? Поиск в массиве и в словаре?",
                   "Как растёт время с ростом входа; массив O(n), хеш-таблица в среднем O(1)."),
    )),
    Block("C", "База Go", 1, (
        PlacementQ("C1", "Чем массив отличается от слайса в Go?",
                   "Массив фиксированной длины, длина — часть типа; слайс — указатель, len, cap, растёт через append."),
        PlacementQ("C2", "Как в Go обрабатываются ошибки? Почему нет исключений?",
                   "error — интерфейс, последним значением, if err != nil; panic только для неисправимого."),
        PlacementQ("C3", "Что такое интерфейс и как тип его реализует?",
                   "Набор методов; реализация неявная, без implements."),
        PlacementQ("C4", "Value receiver vs pointer receiver?",
                   "Копия против оригинала; плюс method set: *T реализует интерфейс, T может нет."),
        PlacementQ("C5", "Что выведет код?", "2, 1, 0: defer — LIFO, аргументы вычисляются сразу.",
                   "for i := 0; i < 3; i++ {\n\tdefer fmt.Println(i)\n}"),
        PlacementQ("C6", "Zero value у int, string, слайса, мапы, указателя?",
                   "0, \"\", nil, nil, nil; в nil-слайс можно append, в nil-мапу писать нельзя."),
    )),
    Block("D", "Go изнутри", 2, (
        PlacementQ("D1", "Что выведет код?", "[1 2 99]: cap = 3, append пишет в тот же массив.",
                   "a := []int{1, 2, 3}\nb := a[:2]\nb = append(b, 99)\nfmt.Println(a)"),
        PlacementQ("D2", "Что выведет код?",
                   "[100 2 3]: заголовок скопирован, элементы общие; append создал новый массив.",
                   "func modify(s []int) {\n\ts[0] = 100\n\ts = append(s, 4)\n}\n\ns := []int{1, 2, 3}\nmodify(s)\nfmt.Println(s)"),
        PlacementQ("D3", "Почему печатает false?", "Интерфейс = (тип, значение); тип задан, значит не nil.",
                   "func do() error {\n\tvar e *MyErr = nil\n\treturn e\n}\nfmt.Println(do() == nil)"),
        PlacementQ("D4", "Как устроена map, почему обход случайный, почему нельзя &m[k]?",
                   "Хеш-таблица (Swiss Tables с 1.24); рандомизация намеренная; элементы переезжают."),
        PlacementQ("D5", "Стек или куча? Как узнать?", "Escape analysis; go build -gcflags=-m."),
    )),
    Block("E", "Конкурентность", 3, (
        PlacementQ("E1", "Чем горутина отличается от потока ОС?", "Лёгкая, растущий стек, M:N, планировщик рантайма (GMP)."),
        PlacementQ("E2", "Запись в закрытый канал, чтение из закрытого, чтение из nil-канала?",
                   "panic; нулевое значение и ok=false; блокировка навсегда."),
        PlacementQ("E3", "Что не так и как починить?", "Data race и main не ждёт; WaitGroup + Mutex/atomic, -race.",
                   "counter := 0\nfor i := 0; i < 1000; i++ {\n\tgo func() { counter++ }()\n}\nfmt.Println(counter)"),
        PlacementQ("E4", "Зачем context? Как остановить горутину?",
                   "Отмена, дедлайны, request-scoped значения; горутина слушает ctx.Done()."),
        PlacementQ("E5", "Буферизованный vs небуферизованный канал?",
                   "Синхронная передача против буфера, блокировка только при полном буфере."),
    )),
    Block("F", "Бэкенд: HTTP, SQL, Docker", 5, (
        PlacementQ("F1", "Что происходит, когда вводишь адрес сайта?", "DNS → TCP → TLS → HTTP → ответ."),
        PlacementQ("F2", "GET, POST, PUT, DELETE: какие идемпотентны?", "GET, PUT, DELETE — да; POST — нет."),
        PlacementQ("F3", "users(id, name), orders(user_id, amount): имена и сумма заказов, включая тех, у кого их нет",
                   "SELECT u.name, COALESCE(SUM(o.amount), 0) FROM users u LEFT JOIN orders o ON o.user_id = u.id"
                   " GROUP BY u.id, u.name"),
        PlacementQ("F4", "Что такое индекс и почему не на все колонки?", "B-tree для поиска; замедляет запись, занимает место."),
        PlacementQ("F5", "Транзакция и ACID?", "«Всё или ничего»; каждое из четырёх своими словами."),
        PlacementQ("F6", "Контейнер vs виртуальная машина? Что такое образ?",
                   "Общее ядро (namespaces, cgroups) против своей ОС; образ — шаблон из слоёв."),
    )),
)

ALL_PASSED_STAGE = 7
PASS_SHARE = 0.7
MARK_POINTS = {"ok": 1.0, "partial": 0.5, "no": 0.0}
MARKS = {"ok": "засчитано", "partial": "частично", "no": "не засчитано"}


def block_score(block: Block, marks: dict[str, str]) -> float | None:
    """Share of points in the block, or None when nothing in it was asked."""
    asked = [MARK_POINTS[marks[q.key]] for q in block.questions if marks.get(q.key) in MARK_POINTS]
    if not asked:
        return None
    return sum(asked) / len(block.questions)


def start_stage(marks: dict[str, str]) -> int:
    """The first block not passed sets the stage to start from; everything passed starts at the Redis/Kafka stage.

    A block nobody asked about counts as passed only when a later block was passed (the mentor skipped the easy one).
    """
    scores = [block_score(b, marks) for b in PLACEMENT]
    for i, (block, score) in enumerate(zip(PLACEMENT, scores)):
        later_passed = any(s is not None and s >= PASS_SHARE for s in scores[i + 1:])
        if score is None and later_passed:
            continue
        if score is None or score < PASS_SHARE:
            return block.stage
    return ALL_PASSED_STAGE
