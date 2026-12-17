# TaskFlow

## О проекте

Учебное приложение на Flask для учёта проектов и задач. Данные хранятся в SQLite.

## Возможности

- Создание проектов, просмотр их задач и комментариев.
- Создание, изменение и удаление задач.
- Регистрация и проверка пароля через bcrypt. Вход не создаёт сессию и не ограничивает доступ к задачам.

## Установка

Для Python 3.11 и PowerShell выполните команды ниже.

```powershell
git clone https://github.com/dimavolskiy1032-byte/itvprfd.git
cd itvprfd
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

В Linux и macOS замените `.\venv\Scripts\python.exe` на `venv/bin/python`.

## Запуск

```powershell
.\venv\Scripts\python.exe backend/seed.py
.\venv\Scripts\python.exe backend/app.py
```

Откройте [список задач](http://127.0.0.1:5000/tasks). При первом запуске seed создаёт два проекта и пять задач. База и журнал находятся в `backend/instance/`. Сервер предназначен для локальной работы.

## API

[Справочник маршрутов](docs/API.md) содержит поля запросов и коды ответов.

## CI

[GitHub Actions](https://github.com/dimavolskiy1032-byte/itvprfd/actions) проверяет синтаксис, стиль и работу API. Для локального запуска тестов выполните `.\venv\Scripts\python.exe -m unittest discover -s tests`. Тесты работают с отдельной базой в памяти.
