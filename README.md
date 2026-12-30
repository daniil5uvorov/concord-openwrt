# Concord OpenWrt

Статические ELF для [Concord Clash](https://github.com/daniil5uvorov/concord-clash/releases). Откройте мастер LuCI, чтобы подобрать файл автоматически. Для ручной установки смотрите [релизы](https://github.com/daniil5uvorov/concord-openwrt/releases). Сверьте SHA256SUMS, установите права на исполнение.

Основа [Concord 75f4014](https://github.com/concord-net/concord/tree/75f4014f32e149732979cf167485820199263400), GPLv3+. Скрипт `builder/core.py` ограничивает фабрику исходящих соединений и список протоколов в конфигурации перед LTO. Системные сертификаты берутся из ca-bundle. Внешние библиотеки EasyTier и Tailscale не включены.

## Матрица

| Процессор | Профили | Упаковка |
| --- | --- | --- |
| ARM64 / ARMv8, x86-64 | Popular, Extended, Full | raw и UPX |
| ARMv7 с VFPv3, i686 с SSE2 | Popular, Extended, Full | UPX |

18 бинарников. Каждый включает direct, reject, dns и rematch.

- **Popular** включает VLESS, Hysteria 2, AnyTLS, Naive и WireGuard, включая AmneziaWG через `amnezia-wg-option`.
- **Extended** добавляет Shadowsocks, TUIC, OpenVPN, Mieru и MASQUE.
- **Full** содержит все 20 поддерживаемых исходящих протоколов. К Extended добавляются VMess, Trojan, HTTP, SOCKS5, SSH, SSR, Hysteria, Gost Relay, Snell и ShadowQUIC.

Во всех трёх наборах VLESS поддерживает REALITY и XHTTP одновременно. Проверка `python3 tests/xhttp.py <путь-к-ядру>` запускает локальные клиент и сервер, проверяет передачу данных в режиме stream-one и отказ при остановке сервера. Для проверки нужны Python с TLS 1.3, OpenSSL и curl. Режим XHTTP через HTTP/3 с REALITY в этой ревизии несовместим.

При сборке 32-битных файлов используется штатная функция bindgen для QuickJS. Не все прошивки OpenWrt совместимы с Concord. В частности, MIPS32 не поддерживает необходимые ядру AtomicU64 в стандартной библиотеке Rust.

Строка `catalog.txt` содержит архитектуру, список протоколов через запятую, вариант упаковки, размер в байтах, SHA-256 и HTTPS-ссылку на файл данной версии. При выборе нескольких протоколов LuCI берёт самый маленький файл, содержащий их все. Отдельные бинарники для всех подмножеств не выпускаются.

## Сборка

GitHub Actions запускает тесты на push. Тег `vX.Y.Z` запускает 12 параллельных заданий, сборку каталога и публикацию после проверки всей матрицы. Ручной запуск только проверяет сборку. Инструменты и версии указаны в `builder/install-ci.sh`. Для локального повтора с подготовленными инструментами выполните в этом каталоге

```sh
python3 -m unittest discover tests
python3 -m builder.release export aarch64 popular
```

Результат находится в cores/. При обычной сборке из репозитория git и скрипт автоматически получают исходники и применяют изменения. Используйте отдельный рабочий каталог для каждого параллельного задания.
