<div align="center">

<img src="assets/banner.svg" alt="ghostctl-desktop banner" width="100%"/>

<br/><br/>

<a href="https://github.com/k350m/ghostctl-desktop/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-MIT-00ff66?style=for-the-badge&labelColor=060a07" alt="MIT License"/></a>
<img src="https://img.shields.io/badge/platform-Linux-2ce66b?style=for-the-badge&labelColor=060a07" alt="Linux"/>
<img src="https://img.shields.io/badge/python-3.10%2B-38f2ff?style=for-the-badge&labelColor=060a07" alt="Python 3.10+"/>
<img src="https://img.shields.io/badge/target-ESP32--S3-7dff9b?style=for-the-badge&labelColor=060a07" alt="ESP32-S3"/>

<p><strong>Отдельное графическое окно для управления платами ESP32-S3 с прошивкой GhostESP по USB Serial.</strong></p>

<p>
  <a href="README.md">English version</a> ·
  <a href="#возможности">Возможности</a> ·
  <a href="#быстрый-старт">Быстрый старт</a> ·
  <a href="#управление">Управление</a>
</p>

</div>

---

## Возможности

- **Самостоятельное окно Linux** — запускается из меню приложений со своей SVG-иконкой без открытого эмулятора терминала.
- **Автопоиск порта** — сам находит подключённые USB CDC и UART устройства либо принимает путь к порту аргументом.
- **Фоновый приём данных** — очищает управляющие последовательности, проставляет время у каждой строки и считает отправленные команды и принятые байты без подвисаний.
- **Удобное копирование и дампы** — выделение обычной мышью, контекстное меню, копирование всего буфера в один клик и сохранение логов с меткой времени.
- **Вкладка готовых шаблонов** — 16 пронумерованных карточек: проверка платы, выбор региона каналов, поиск Wi-Fi сетей и клиентов, слежение за уровнем сигнала, probe-запросы и быстрая остановка.
- **Два языка и обновление** — переключение RU/EN и загрузка свежей версии из `k350m/ghostctl-desktop` с проверкой синтаксиса.

## Быстрый старт

```bash
git clone https://github.com/k350m/ghostctl-desktop.git
cd ghostctl-desktop
chmod +x install.sh && ./install.sh
```

Если система не даёт открыть порт, добавь пользователя в группу `dialout` и перезайди в сессию:

```bash
sudo usermod -aG dialout "$USER"
```

Запускай **GhostCTL** из меню приложений или командой `ghostctl` (при необходимости укажи порт, например `/dev/ttyACM1`).

## Управление

| Клавиши | Действие |
| :--- | :--- |
| `Enter` | Отправить команду или цепочку через `&&` |
| `↑` / `↓` | Переход по истории команд |
| `Ctrl+X` | Остановить активные задачи (`stop`) |
| `Ctrl+R` | Переподключиться к порту |
| `Ctrl+S` | Сохранить лог сессии на диск |
| `Ctrl+L` | Очистить окно вывода |
| `Ctrl+C` | Скопировать выделенный фрагмент |

## Структура проекта

```text
ghostctl-desktop/
├── assets/
│   ├── banner.svg
│   └── ghostctl.svg
├── ghostctl/
│   └── gui.py
├── install.sh
├── requirements.txt
├── README.md
├── README.ru.md
└── LICENSE
```

> **Важно:** сохранённые логи могут содержать имена ближайших сетей и аппаратные адреса — не публикуй их в открытом репозитории. Используй инструмент только со своим оборудованием и сетями или с разрешения владельца.
