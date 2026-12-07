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

LEVELS = {"base": "junior", "deep": "middle", "tricky": "middle+"}
KINDS = {"theory": "теория", "code": "что выведет код", "live": "лайвкодинг", "review": "код-ревью", "sql": "SQL-задача",
         "design": "system design"}
FREQ = {3: "★★★", 2: "★★", 1: "★"}


@dataclass(frozen=True)
class Q:
    topic: str
    level: str
    text: str
    answer: str
    code: str = ""
    kind: str = "theory"
    freq: int = 1        # how often it comes up at interviews: 3 often, 2 sometimes, 1 rarely
    source: str = ""     # where it was seen


# Topics added in v8, after the interview research of December 2026: (key, stage, title, level, practice, after_key)
TOPICS_V8: tuple[tuple[str, int, str, str, str, str], ...] = (
    ("livecoding", 4, "Live coding на конкурентность", "junior",
     "Worker pool, merge, fetch URL с лимитом, rate limiter: в редакторе без запуска", "patterns"),
    ("review", 4, "Код-ревью: найди баги", "junior", "Чек-лист из шести пунктов на каждый чужой код", "livecoding"),
    ("sql-tasks", 5, "SQL-задачи", "junior", "10 типовых задач: дубли, без заказов, top-N, оконные", "sql"),
)

H853 = "https://habr.com/en/articles/853150"
H909 = "https://habr.com/ru/post/909158"
H945 = "https://habr.com/en/articles/945448"
H995 = "https://habr.com/ru/articles/995600/"
H1003 = "https://habr.com/en/articles/1003418"
H1006 = "https://habr.com/ru/articles/1006022/"
H1014 = "https://habr.com/en/articles/1014664"
H1100 = "https://habr.com/ru/companies/h3llo_cloud/articles/1100988/"
H993 = "https://habr.com/ru/articles/993674/"
ENIG = "https://enigmai.ru/prep/backend-go/middle/"
THECODE_PG = "https://thecode.media/postgresql-sobesedovanie-junior-middle/"
THECODE_SQL = "https://thecode.media/zadachi-po-sql-dlya-sobesedovaniya/"

# The bank: what is actually asked at Go interviews in the CIS in 2025-2026 (report «Вопросы на Go собесах 2026»).
# level: base = junior, deep = middle, tricky = middle+ (T-Bank, platform teams). freq: 3 often, 2 sometimes, 1 rarely.
QUESTIONS: tuple[Q, ...] = (
    # --- slices, maps, strings ---
    Q("slices-inside", "base", "Что выведет код?",
      "[1 2 3] и [1 2 3 4 5 6]: append в функции пишет в тот же массив (cap 1000), но len у вызывающего остался 3. "
      "s[:6] видит записанное, потому что cap позволяет.",
      "func add(s []int) { s = append(s, 4, 5, 6) }\n\ns := make([]int, 0, 1000)\ns = append(s, 1, 2, 3)\nadd(s)\n"
      "fmt.Println(s)\nfmt.Println(s[:6])", "code", 3, H853),
    Q("slices-inside", "deep", "Что выведет код и как защитить a от перезаписи?",
      "[1 9 3]: b делит массив с a, append пишет в a[1]. Защита: full slice expression a[:1:1] (cap = len), "
      "тогда append скопирует. Вопрос вдогонку: чем параметр []int отличается от *[]int.",
      "a := []int{1, 2, 3}\nb := a[:1]\nb = append(b, 9)\nfmt.Println(a)", "code", 3, H909),
    Q("collections", "base", "Чем массив отличается от слайса? Как устроен слайс и как растёт cap?",
      "Массив: фиксированная длина, часть типа, копируется целиком. Слайс: заголовок ptr/len/cap над массивом. "
      "При нехватке cap append выделяет новый массив: x2 до 256 элементов, дальше плавно ~x1.25.", freq=3,
      source="https://enigmai.ru/prep/backend-go/"),
    Q("slices-inside", "base", "Функция обнуляет элементы переданного слайса. Что увидит вызывающий код?",
      "[0 0 0]: копируется заголовок, массив общий. А если в функции сделать s = append(...) с переаллокацией, "
      "дальнейшие записи уже не видны.", "func zero(s []int) {\n\tfor i := range s {\n\t\ts[i] = 0\n\t}\n}\n\n"
      "s := []int{1, 2, 3}\nzero(s)\nfmt.Println(s)", "code", 3, H853),
    Q("collections", "base", "Почему порядок обхода map каждый раз разный?",
      "Рантайм намеренно рандомизирует старт итерации, чтобы на порядок не полагались. Нужен порядок: "
      "собрать ключи, отсортировать (slices.Sorted(maps.Keys(m))).", kind="code", freq=3,
      source="https://lab-career.ru/knowledge-base/sobesedovanie-golang-junior"),
    Q("collections", "base", "nil map: можно ли читать, делать range, писать?",
      "Читать и range можно (zero value, ноль итераций), запись — panic: assignment to entry in nil map.",
      "var m map[string]int\nfmt.Println(m[\"a\"], len(m))\nm[\"a\"] = 1", "code", 2, H853),
    Q("slices-inside", "deep", "Как устроена map? Почему нельзя взять &m[k]? Что поменялось в Go 1.24?",
      "До 1.24: бакеты по 8 пар, tophash, overflow-бакеты, load factor 6.5, постепенная эвакуация при росте. "
      "С 1.24 Swiss tables: группы по 8 слотов с контрольными байтами, открытая адресация, load factor 7/8. "
      "Адрес брать нельзя, потому что элементы переезжают при росте.", freq=3, source="https://go.dev/blog/swisstable"),
    Q("sync", "base", "Что будет при конкурентной записи в map из двух горутин? Как защитить?",
      "fatal error: concurrent map writes (не recover-ится). Mutex/RWMutex вокруг map или sync.Map "
      "(под много чтений и непересекающиеся ключи).", freq=1, source="https://enigmai.ru/blog/sobesedovanie-golang/"),
    Q("strings", "base", "Что выведет код? Скомпилируется ли s[0] = 'x'?",
      "13 и 7: len в байтах (кириллица по 2 байта), рун 7. range по строке идёт по рунам, индекс — байтовый. "
      "s[0] = 'x' не скомпилируется: строки неизменяемы.",
      "s := \"Привет!\"\nfmt.Println(len(s), utf8.RuneCountInString(s))\nfor i, r := range s {\n\tfmt.Print(i, \":\", string(r), \" \")\n}",
      "code", 2, H1014),
    Q("strings", "base", "Разверни юникод-строку. Посчитай частоту слов в тексте и выведи топ-3.",
      "Через []rune, а не байты. Частота: map[string]int, потом сортировка пар slices.SortFunc. "
      "Смотрим крайние случаи: пустая строка, регистр, пунктуация.", kind="live", freq=1,
      source="https://lab-career.ru/knowledge-base/sobesedovanie-golang-junior"),
    Q("memory", "deep", "Откуда утечка памяти, если хранить маленький подслайс большого слайса или подстроку?",
      "Подслайс держит весь исходный массив, GC его не освободит. Лечится копией: slices.Clone, strings.Clone.",
      freq=1, source=H1014),
    # --- interfaces, defer, errors ---
    Q("iface-inside", "deep", "Что выведет код и почему?",
      "false: интерфейс равен nil, только если и тип, и значение nil. Здесь тип *MyErr задан. "
      "Правильно: return nil явно.", "type MyErr struct{}\n\nfunc (*MyErr) Error() string { return \"x\" }\n\n"
      "func do() error {\n\tvar p *MyErr = nil\n\treturn p\n}\n\nfmt.Println(do() == nil)", "code", 3, H945),
    Q("iface-inside", "deep", "Как устроен интерфейс внутри? Чем iface отличается от eface?",
      "Пара (указатель на itab с типом и таблицей методов, указатель на данные). eface — пустой интерфейс any, "
      "в нём только тип и данные.", freq=2, source=H853),
    Q("interfaces", "deep", "Что выведет код?",
      "1: при присваивании в интерфейс значение копируется, дальнейшие изменения v его не трогают.",
      "type T struct{ n int }\n\nfunc (t T) Get() int { return t.n }\n\nv := T{1}\nvar g interface{ Get() int } = v\n"
      "v.n = 2\nfmt.Println(g.Get())", "code", 1, H945),
    Q("errors", "base", "Что вернут f1 и f2?",
      "0 и 1: defer меняет именованный результат после return, а неименованный уже скопирован. "
      "Вдогонку: defer fmt.Println(a) вычисляет a сразу, defer func(){ fmt.Println(a) }() — в момент выхода.",
      "func f1() int {\n\tx := 0\n\tdefer func() { x++ }()\n\treturn x\n}\n\n"
      "func f2() (x int) {\n\tdefer func() { x++ }()\n\treturn x\n}", "code", 2, H853),
    Q("errors", "base", "Что будет при panic в горутине, пока main ждёт? Можно ли поймать её из main?",
      "Падает весь процесс. recover работает только в defer той же горутины, поэтому recover нужен "
      "внутри каждой горутины, где возможна паника.", kind="code", freq=2, source=H945),
    Q("errors", "base", "Как в Go принято работать с ошибками? Чем errors.Is отличается от errors.As, зачем %w?",
      "error — интерфейс, возвращается последним значением. fmt.Errorf(\"...: %w\", err) оборачивает; "
      "Is сравнивает с sentinel-ошибкой по цепочке, As достаёт ошибку нужного типа. "
      "В разборах как отдельная задача не встречается, но устно спрашивают.", freq=1),
    Q("errors", "base", "Напиши свой тип ошибки с полями и проверь его через errors.As.",
      "type NotFound struct{ ID int } с методом Error() на указателе; var nf *NotFound; errors.As(err, &nf).",
      kind="live", freq=1, source="https://lab-career.ru/knowledge-base/sobesedovanie-golang-junior"),
    Q("basics", "base", "make против new, зачем init(), что такое встраивание структур?",
      "new(T) даёт *T на zero value; make создаёт и инициализирует slice, map, chan. init выполняется при "
      "загрузке пакета. Встраивание продвигает поля и методы, это не наследование.", freq=1,
      source="https://lab-career.ru/knowledge-base/sobesedovanie-golang-junior"),
    Q("generics", "deep", "Что такое constraints в дженериках? Напиши обобщённый merge каналов.",
      "Ограничения типа: интерфейсы с набором типов (~int | ~float64) или comparable / any. "
      "func Merge[T any](chs ...<-chan T) <-chan T. Спрашивают редко.", freq=1,
      source="https://enigmai.ru/blog/sobesedovanie-golang/"),
    # --- concurrency theory ---
    Q("goroutines", "base", "Что выведет код до Go 1.22 и после? Почему часто не выводит ничего?",
      "Чаще всего ничего: main выходит раньше горутин. С WaitGroup: до 1.22 обычно 3 3 3 (одна переменная i на цикл), "
      "с 1.22 0 1 2 в любом порядке (своя i на итерацию).",
      "for i := 0; i < 3; i++ {\n\tgo func() { fmt.Println(i) }()\n}", "code", 3, H1014),
    Q("goroutines", "base", "Чем горутина отличается от потока ОС? Какой у неё стартовый стек?",
      "Лёгкая (стек ~2 КБ, растёт), планируется рантаймом M:N, переключение дешевле системного.", freq=2,
      source="https://lab-career.ru/knowledge-base/sobesedovanie-golang-junior"),
    Q("goroutines", "deep", "Модель GMP: зачем нужен P, что такое work stealing, что будет при блокирующем syscall?",
      "G — горутина, M — поток ОС, P — контекст с локальной очередью, их GOMAXPROCS. Пустой P крадёт половину "
      "чужой очереди. При syscall M отпускает P, и тот уходит другому M. С 1.14 есть асинхронное вытеснение. "
      "Junior хватит одной фразы про M:N.", freq=2, source="https://enigmai.ru/interview/avito/backend-avito-guide/"),
    Q("channels", "base", "Чем буферизованный канал отличается от небуферизованного?",
      "Небуферизованный — синхронная передача: отправитель ждёт получателя. Буферизованный блокирует "
      "отправку только при полном буфере, чтение — при пустом.", freq=2,
      source="https://enigmai.ru/blog/sobesedovanie-golang/"),
    Q("channels", "base", "Закрытый канал: что вернёт чтение, что будет при записи и повторном close? Дочитается ли буфер?",
      "Чтение: сначала остаток буфера, потом zero value и ok=false. Запись и повторный close — panic. "
      "range завершится после закрытия и опустошения.",
      "ch := make(chan int, 2)\nch <- 1\nclose(ch)\nv, ok := <-ch\nfmt.Println(v, ok)\nv, ok = <-ch\nfmt.Println(v, ok)",
      "code", 3, H853),
    Q("channels", "deep", "Что делает nil-канал? Как с его помощью отключить ветку select?",
      "Чтение и запись блокируют навсегда. В select такая ветка никогда не выбирается: после закрытия входа "
      "ставят ch = nil, чтобы не крутиться на zero value.", freq=2, source=H1014),
    Q("channels", "base", "Что выведет код?",
      "\"нет места\": буфер полон, select с default не блокируется. Вдогонку: break внутри select в цикле "
      "выходит только из select, нужен label.",
      "ch := make(chan int, 1)\nch <- 1\nselect {\ncase ch <- 2:\n\tfmt.Println(\"отправили\")\ndefault:\n"
      "\tfmt.Println(\"нет места\")\n}", "code", 1,
      "https://h.careers/interview-guides/golang-developer/ozon-razrabotchik-golang"),
    Q("channels", "base", "Почему программа упадёт с «all goroutines are asleep»? Как починить?",
      "range ждёт закрытия канала, а его никто не закрывает. Закрыть после wg.Wait() в отдельной горутине.",
      "ch := make(chan int)\nvar wg sync.WaitGroup\nfor i := 0; i < 3; i++ {\n\twg.Add(1)\n"
      "\tgo func() { defer wg.Done(); ch <- i }()\n}\nfor v := range ch {\n\tfmt.Println(v)\n}\nwg.Wait()",
      "code", 2, H1003),
    Q("goroutines", "deep", "Что такое утечка горутин? Примеры и как найти.",
      "Горутина навсегда заблокирована: отправка в канал без получателя, нет выхода по ctx.Done(). "
      "Ищут через pprof goroutine-профиль, runtime.NumGoroutine, goleak в тестах.", freq=2,
      source="https://enigmai.ru/interview/ozon/backend-ozon/"),
    Q("sync", "base", "Почему счётчик не равен 1000? Исправь и докажи, что гонки нет.",
      "c++ не атомарен, плюс main не ждёт горутин. WaitGroup + sync.Mutex или atomic.Int64; "
      "проверка go run -race. По данным агрегатора ~70% забывают atomic на счётчике.",
      "c := 0\nfor i := 0; i < 1000; i++ {\n\tgo func() { c++ }()\n}\nfmt.Println(c)", "live", 3, H995),
    Q("sync", "base", "WaitGroup, Mutex, RWMutex: когда что? Что нового в Go 1.25 (wg.Go)?",
      "WaitGroup — дождаться группу, Mutex — эксклюзивный доступ, RWMutex — много читателей и редкая запись. "
      "wg.Go(f) сам делает Add/Done.", freq=2, source="https://habr.com/ru/articles/992284"),
    Q("context", "deep", "Зачем нужен context? Как работают отмена и WithTimeout? Что в него класть нельзя?",
      "Отмена и дедлайн по всей цепочке вызовов, первым аргументом. Горутины слушают ctx.Done(), cancel() "
      "вызывать всегда (defer). Значения — только request-scoped (trace id), не параметры функций.", freq=2,
      source=H909),
    Q("memory", "deep", "Как работает GC в Go? Зачем sync.Pool?",
      "Конкурентный трёхцветный mark-and-sweep с write barrier и короткими STW-паузами, темп задаёт GOGC "
      "(и GOMEMLIMIT). sync.Pool переиспользует временные объекты и снижает нагрузку на GC.", freq=2,
      source="https://enigmai.ru/prep/backend-go/"),
    Q("memory", "deep", "Стек или куча: как Go решает? Как это посмотреть?",
      "Escape analysis при компиляции: если значение переживает функцию или размер неизвестен, оно уходит в кучу. "
      "go build -gcflags=-m. В отчётах кандидатов встречается редко, чаще в гайдах.", freq=2,
      source="https://enigmai.ru/blog/sobesedovanie-golang/"),
    Q("memory", "tricky", "Как структуры данных Go лежат в памяти? Чем отличается поведение на 32 и 64 битах?",
      "Размер int и указателей, выравнивание полей, атомарные 64-битные операции на 32-битных платформах "
      "требуют выравнивания (atomic.Int64 решает). Уровень Т-Банка и платформенных команд.", freq=1, source=H1100),
    # --- live coding ---
    Q("livecoding", "base", "Worker pool: обработай слайс заданий N воркерами и собери результаты. "
      "Потом добавь остановку по ctx.Done().",
      "Канал jobs, N горутин, WaitGroup, close(results) после wg.Wait() в отдельной горутине. В каждой "
      "блокирующей отправке select с ctx.Done(). Ошибки: нет ожидания воркеров, range по незакрытому results, "
      "буфер под все задания как костыль.", kind="live", freq=3, source=H1003),
    Q("livecoding", "deep", "Напиши func merge(chs ...<-chan int) <-chan int.",
      "Горутина на каждый вход, WaitGroup, close(out) после wg.Wait() в отдельной горутине. Вдогонку (Озон): "
      "что если один вход не закроется никогда — добавить ctx.", kind="live", freq=2, source=H909),
    Q("livecoding", "deep", "Параллельно запроси список URL, выведи url и код ответа (или ошибку), "
      "остановись при отмене ctx. Бонус: не больше K запросов одновременно.",
      "http.NewRequestWithContext, горутина на URL, семафор chan struct{} размера K или errgroup.SetLimit. "
      "Вывод в stdout синхронизировать. Любимая задача пула МТС.", kind="live", freq=2, source=H909),
    Q("livecoding", "deep", "Оберни медленную функцию slow() так, чтобы она уважала ctx, не меняя её сигнатуру.",
      "Запустить slow в горутине, результат в канал с буфером 1, select на результат и ctx.Done(). "
      "Подвох: с небуферизованным каналом горутина утечёт после отмены.",
      "func slow() int { time.Sleep(5 * time.Second); return 42 }\n\nfunc withCtx(ctx context.Context) (int, error)",
      "live", 1, H909),
    Q("livecoding", "deep", "Напиши rate limiter (token bucket): не больше N запросов в секунду.",
      "Буферизованный канал токенов, пополняемый time.Ticker, или счётчик под мьютексом с временем последнего "
      "пополнения. Обсудить остановку тикера. Кандидаты часто знают идею, но не пишут.", kind="live", freq=2,
      source=H909),
    Q("livecoding", "deep", "Потокобезопасный кэш с TTL (вариант: LRU).",
      "map + RWMutex, при Get проверять срок, фоновая очистка по тикеру с остановкой по ctx. "
      "LRU: map + container/list.", kind="live", freq=1,
      source="https://enigmai.ru/interview/avito/backend-avito-guide/"),
    Q("livecoding", "deep", "Краулер: обойди сайт с N воркерами, не заходя дважды на одну страницу "
      "(даны GetPage, ParsePage). Код запустить нельзя.",
      "Очередь ссылок, visited под мьютексом, счётчик активных задач, чтобы понять, когда закончить. "
      "Формат Яндекса 2026: онлайн-редактор, ИИ нельзя, поиск можно.", kind="live", freq=1, source=H1006),
    Q("livecoding", "tricky", "Клиентский балансировщик: round-robin по бэкендам, потом retry с проверкой "
      "ctx.Done(), потом health check и circuit breaker.",
      "Минимум: atomic-счётчик по модулю. Хорошо: ретрай на другой бэкенд с учётом ctx. Отлично: исключение "
      "упавших по health check и circuit breaker. Middle+/Яндекс.", kind="live", freq=1, source=H995),
    Q("livecoding", "tricky", "Стриминговый pipeline «чтение → сжатие → запись» с воркерами.",
      "Стадии на каналах, пул на сжатии, сохранение порядка через номер блока, ограниченные буферы, "
      "остановка по ошибке любой стадии (errgroup с ctx).", kind="live", freq=1, source=H995),
    Q("livecoding", "deep", "In-memory сервис новостей: добавить, получить топ, обновить рейтинг, с HTTP-ручками.",
      "net/http, map + RWMutex, топ через сортировку или кучу. Проверка через curl. Формат VK 2026: писать в vim.",
      kind="live", freq=1, source=H1006),
    Q("livecoding", "deep", "Ответь за ~1 с, опросив 5 сервисов, каждый отвечает до 1 с.",
      "Параллельный fan-out с общим context.WithTimeout, сбор результатов через канал, частичный ответ "
      "при таймауте.", kind="live", freq=1, source="https://enigmai.ru/prep/backend-go/middle/?page=2"),
    Q("basics", "base", "Разминка на 20 минут: проверь, что слайс монотонный, за один проход. "
      "Является ли x степенью двойки?",
      "Два флага (не убывает / не возрастает). Степень двойки: x > 0 && x&(x-1) == 0. Подвох с math.MinInt.",
      kind="live", freq=1, source=H995),
    Q("basics", "base", "Two-sum: найди два числа с заданной суммой за O(n).",
      "map значение → индекс, один проход. Разминка VK.", kind="live", freq=2, source=H1006),
    # --- code review ---
    Q("review", "deep", "Найди все ошибки в коде.",
      "Гонка на max, печать до завершения горутин (нет WaitGroup), до Go 1.22 ещё и захват i. Исправить: "
      "WaitGroup + Mutex или каждый пишет свой максимум в канал. Встречается у WB и МТС.",
      "func maxEven(nums []int) int {\n\tmax := 0\n\tfor i := 0; i < len(nums); i++ {\n\t\tgo func() {\n"
      "\t\t\tif nums[i]%2 == 0 && nums[i] > max {\n\t\t\t\tmax = nums[i]\n\t\t\t}\n\t\t}()\n\t}\n\treturn max\n}",
      "review", 2, H995),
    Q("review", "deep", "Где дедлок?",
      "Канал никто не закрывает, range висит. close(ch) после wg.Wait() в отдельной горутине. "
      "Вдогонку: мьютекс тут не нужен.",
      "ch := make(chan int, 10)\nvar wg sync.WaitGroup\nvar mu sync.Mutex\nfor i := 0; i < 5; i++ {\n\twg.Add(1)\n"
      "\tgo func(n int) {\n\t\tdefer wg.Done()\n\t\tmu.Lock()\n\t\tch <- n\n\t\tmu.Unlock()\n\t}(i)\n}\n"
      "for v := range ch {\n\tfmt.Println(v)\n}\nwg.Wait()", "review", 1, H909),
    Q("review", "deep", "Ревью throttle-обёртки: что не так?",
      "Счётчик токенов без синхронизации, refill-горутина живёт по ctx первого вызова (после его отмены "
      "токены не пополняются), тикер не останавливается.", kind="review", freq=1, source=H909),
    Q("review", "deep", "Ревью HTTP-сервиса на 150 строк за 30 минут: какие классы ошибок искать?",
      "Запись в map без Lock, событие молча теряется в select с default, структура с мьютексом передаётся "
      "по значению, неограниченный рост памяти, check-then-act (TOCTOU) при дедупликации, "
      "go Publish() без ctx и обработки ошибки.", kind="review", freq=1,
      source="https://habr.com/ru/articles/1031010/"),
    Q("review", "base", "Ревью наивного worker pool: что сломано?",
      "Нет ожидания воркеров, results никто не закрывает (range висит), буфер results под все задания "
      "маскирует проблему.", kind="review", freq=1, source=H1003),
    Q("review", "base", "Списание с баланса: найди гонку и чего не хватает.",
      "Проверка и списание не атомарны (check-then-act); в БД нужна транзакция с SELECT ... FOR UPDATE "
      "или UPDATE ... WHERE balance >= x.",
      "func (s *Svc) Withdraw(id int, x int) error {\n\tb := s.repo.Balance(id)\n\tif b < x {\n"
      "\t\treturn ErrNoMoney\n\t}\n\treturn s.repo.SetBalance(id, b-x)\n}", "review", 1,
      "https://h.careers/interview-guides/golang-developer/ozon-razrabotchik-golang"),
    # --- databases ---
    Q("tx", "deep", "Уровни изоляции и аномалии. Чем Read Committed отличается от Repeatable Read в PostgreSQL?",
      "Dirty read, non-repeatable read, phantom, плюс lost update и write skew. В PG нет Read Uncommitted "
      "на деле; RC видит снимок на момент оператора, RR — на начало транзакции и в PG защищает и от фантомов. "
      "Serializable ловит write skew. Самый частый вопрос по БД.", freq=3, source=ENIG),
    Q("tx", "base", "Что такое ACID? Объясни на переводе денег.",
      "Atomicity: списание и зачисление вместе или никак. Consistency: инварианты (баланс ≥ 0). "
      "Isolation: параллельные переводы не мешают. Durability: после COMMIT не потеряется (WAL).", freq=3,
      source=H993),
    Q("indexes", "base", "Что такое индекс, какие бывают типы и когда индекс вредит?",
      "B-tree по умолчанию (=, <, ORDER BY), Hash, GIN (jsonb, массивы, полнотекст), GiST, BRIN (большие "
      "упорядоченные таблицы). Вредит: замедляет запись, занимает место.", freq=3, source=H993),
    Q("indexes", "deep", "Важен ли порядок полей в составном индексе? Почему индекс может не использоваться?",
      "Работает по левому префиксу: (a, b) поможет WHERE a и WHERE a AND b, но не WHERE b. Не используется: "
      "функция над колонкой, LIKE '%x', низкая селективность, неверная статистика, приведение типов.", freq=2,
      source=THECODE_PG),
    Q("indexes", "deep", "Прочитай EXPLAIN ANALYZE: чем отличаются Seq Scan, Index Scan, Index Only Scan, "
      "Bitmap Heap Scan?",
      "Seq — вся таблица; Index — по индексу с походом в таблицу; Index Only — всё в индексе (нужна "
      "видимость, VACUUM); Bitmap — много строк по индексу, читаем страницы пачкой. Смотреть estimated vs actual rows.",
      kind="sql", freq=3, source=THECODE_PG),
    Q("indexes", "deep", "Запрос стал медленным. Как ускоришь?",
      "EXPLAIN ANALYZE, найти Seq Scan / сортировку / неверную оценку, индекс под WHERE и ORDER BY, "
      "переписать (EXISTS вместо IN, убрать функцию над колонкой), денормализация, пагинация по ключу. "
      "На middle это частая «SQL-задача» вместо головоломки.",
      "SELECT * FROM orders\nWHERE user_id = 42 AND created_at > now() - interval '30 days'\n"
      "ORDER BY created_at DESC LIMIT 20;", "sql", 3, H993),
    Q("tx", "deep", "Что такое MVCC в PostgreSQL? Откуда bloat и зачем VACUUM?",
      "Каждая версия строки с xmin/xmax, читатели не блокируют писателей. UPDATE создаёт новую версию, "
      "старые копятся — bloat. VACUUM помечает место для переиспользования, autovacuum делает это сам.", freq=3,
      source="https://enigmai.ru/interview/t-bank/backend-tbank/"),
    Q("tx", "deep", "SELECT FOR UPDATE и SKIP LOCKED: зачем? Как возникает дедлок в БД?",
      "FOR UPDATE блокирует строки до конца транзакции; SKIP LOCKED — очередь задач из таблицы без "
      "толкотни воркеров. Дедлок: две транзакции берут строки в разном порядке; PG убьёт одну, лечится "
      "единым порядком блокировок.", freq=2,
      source="https://lenec.ru/p/sobesedovanie-na-midla-backend-chto-realno-sprashivayut-v-2026-060885/"),
    Q("sql", "base", "Какие бывают JOIN? WHERE против HAVING? Что такое PK и FK?",
      "INNER, LEFT, RIGHT, FULL, CROSS. WHERE фильтрует строки до группировки, HAVING — группы после.",
      freq=2, source=H993),
    Q("sql-tasks", "base", "Найди пользователей, у которых нет ни одного заказа.",
      "LEFT JOIN orders o ON o.user_id = u.id WHERE o.id IS NULL, или NOT EXISTS. Ловушка: NOT IN "
      "вернёт пусто, если в подзапросе есть NULL.", "users(id, name), orders(id, user_id, amount)", "sql", 1,
      THECODE_SQL),
    Q("sql-tasks", "base", "Найди email, которые встречаются больше одного раза. Удали дубли, оставив минимальный id.",
      "GROUP BY email HAVING COUNT(*) > 1. Удаление: DELETE ... WHERE id NOT IN (SELECT MIN(id) ... GROUP BY email) "
      "или через ROW_NUMBER().", "users(id, email)", "sql", 1, THECODE_SQL),
    Q("sql-tasks", "base", "Пользователи с более чем тремя заказами; процент отменённых заказов по городам.",
      "HAVING COUNT(*) > 3. Процент: AVG((status = 'cancelled')::int) * 100 или "
      "COUNT(*) FILTER (WHERE ...) / COUNT(*) GROUP BY city.", "orders(id, user_id, city, status)", "sql", 1,
      THECODE_SQL),
    Q("sql-tasks", "base", "Вторая по величине зарплата. Кто получает больше всех в своём отделе?",
      "MAX(salary) WHERE salary < (SELECT MAX...) или DENSE_RANK() = 2. По отделу: оконная функция "
      "RANK() OVER (PARTITION BY dept ORDER BY salary DESC) = 1 или JOIN с подзапросом MAX.",
      "employees(id, name, dept_id, salary)", "sql", 1, THECODE_SQL),
    Q("sql-tasks", "deep", "Последние 5 заказов каждого клиента (top-N в группе).",
      "ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY created_at DESC) в подзапросе, WHERE rn <= 5. "
      "Оконная функция была на языковой секции в Т-Банке.", "orders(id, user_id, created_at)", "sql", 1,
      THECODE_PG),
    Q("sql-tasks", "base", "Все пользователи и их оплаченные заказы. Почему этот запрос теряет пользователей?",
      "Условие на правую таблицу в WHERE превращает LEFT JOIN в INNER. Перенести в ON. Вдогонку: сколько "
      "строк будет после JOIN с двумя таблицами «один ко многим»?",
      "SELECT u.name, o.id FROM users u\nLEFT JOIN orders o ON o.user_id = u.id\nWHERE o.status = 'paid';",
      "sql", 1, THECODE_SQL),
    Q("sql-tasks", "deep", "Все подчинённые руководителя на любом уровне.",
      "WITH RECURSIVE: стартовая строка + JOIN employees e ON e.manager_id = sub.id.",
      "employees(id, name, manager_id)", "sql", 1, THECODE_SQL),
    Q("pg-go", "deep", "Репликация, шардирование, партиционирование: чем отличаются и когда что нужно?",
      "Репликация — копии для чтения и отказоустойчивости (лаг!). Партиционирование — таблица делится внутри "
      "одной БД. Шардирование — данные по разным серверам по ключу, сложнее JOIN и транзакции.", freq=3,
      source="https://enigmai.ru/interview/avito/backend-avito-guide/"),
    # --- brokers, network, infra, design ---
    Q("kafka", "base", "Kafka против RabbitMQ. С какими брокерами работал?",
      "Kafka — журнал с хранением, партиции, consumer group, повторное чтение, высокий поток. RabbitMQ — "
      "очереди с маршрутизацией, сообщение удаляется после ack. Спрашивают в ~17% интервью.", freq=3, source=H993),
    Q("kafka", "deep", "Партиции, ключ, consumer group, offset и commit. Какие гарантии доставки бывают?",
      "Порядок только внутри партиции, ключ выбирает партицию. В группе каждая партиция у одного консьюмера, "
      "ребаланс при изменении. At-most-once (commit до обработки), at-least-once (после) — нужен "
      "идемпотентный обработчик, exactly-once — транзакции Kafka, и то внутри Kafka.", freq=3, source=ENIG),
    Q("microservices", "deep", "Как атомарно сохранить платёж и опубликовать событие, если Kafka может быть недоступна?",
      "Transactional outbox: в одной транзакции запись платежа и строки в outbox, отдельный процесс "
      "публикует и помечает. Консьюмер идемпотентный (ключ события).", kind="design", freq=2,
      source="https://enigmai.ru/interview/ozon/backend-ozon/"),
    Q("microservices", "base", "Что такое микросервисы? Плюсы и минусы против монолита, как сервисы общаются?",
      "Независимый деплой и масштабирование против сетевых сбоев, распределённых транзакций и сложной "
      "отладки. Синхронно (HTTP/gRPC) или асинхронно (брокер). Один из самых частых вопросов.", freq=3,
      source=ENIG),
    Q("microservices", "deep", "Как правильно делать ретраи? Что такое circuit breaker?",
      "Только идемпотентные операции (или идемпотентный ключ), экспоненциальный backoff с jitter, лимит "
      "попыток, таймаут на попытку, DLQ. Circuit breaker перестаёт звать упавший сервис и даёт ему подняться.",
      freq=2, source="https://lenec.ru/p/sobesedovanie-na-midla-backend-chto-realno-sprashivayut-v-2026-060885/"),
    Q("network", "base", "Какие HTTP-методы идемпотентны? Основные коды ответов. HTTP/1.1 против HTTP/2.",
      "GET, PUT, DELETE, HEAD — да, POST — нет. 200/201/204, 301/302, 400/401/403/404/409/429, 500/502/503/504. "
      "HTTP/2: бинарный, мультиплексирование в одном соединении, сжатие заголовков.", freq=2, source=H993),
    Q("network", "base", "TCP против UDP, как работает DNS, процесс против потока.",
      "TCP — соединение, порядок, доставка; UDP — без гарантий, быстрее. DNS: резолвер, корень, TLD, "
      "авторитетный сервер, кэш и TTL. Процесс — своя память, потоки делят память процесса. VK спрашивает отдельно.",
      freq=2, source=H1006),
    Q("grpc", "base", "Что такое gRPC? Чем protobuf лучше JSON?",
      "RPC поверх HTTP/2 с контрактом в .proto, кодогенерация, стриминг. Protobuf бинарный, компактный, "
      "со схемой и обратной совместимостью по номерам полей.", freq=2, source=ENIG),
    Q("k8s", "deep", "Pod, liveness и readiness probe, OOMKilled, rolling / canary / blue-green. "
      "Как сделать graceful shutdown?",
      "Liveness — перезапуск, readiness — убрать из балансировки. OOMKilled — превысил limits памяти. "
      "Graceful: ловить SIGTERM, перестать принимать, server.Shutdown(ctx), дождаться воркеров. "
      "Внутренности control plane не спрашивают.", freq=2, source=H993),
    Q("redis", "deep", "Cache-aside против write-through, инвалидация, TTL и eviction. Распределённый лок на Redis.",
      "Cache-aside: читаем кэш, промах — из БД и кладём. Инвалидация при записи (удалить ключ). maxmemory-policy "
      "(allkeys-lru). Лок: SET key val NX PX ttl, снятие через Lua с проверкой владельца. Встречается в гайдах, "
      "в реальных отчётах реже.", freq=1, source="https://enigmai.ru/interview/avito/backend-avito-guide/"),
    Q("sysdesign", "deep", "Спроектируй сокращатель ссылок или rate limiter.",
      "Требования и RPS, API, хранилище, генерация ID (счётчик + base62 / хеш), кэш горячих ссылок, "
      "аналитика асинхронно. Rate limiter: token bucket в Redis, где хранить, что при падении. "
      "От middle ждут трейд-оффы, а не масштаб Netflix.", kind="design", freq=3, source=H993),
    Q("sysdesign", "deep", "Спроектируй уведомления для миллионов пользователей, ленту или чат.",
      "Очередь и воркеры, fan-out on write против on read для ленты, WebSocket для чата, идемпотентность "
      "доставки, ретраи. Промпты Яндекса, Озона, VK и Т-Банка 2025–2026.", kind="design", freq=3, source=H1006),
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
