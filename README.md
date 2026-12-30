# Concord OpenWrt

Статические ELF для [Concord Clash](https://github.com/daniil5uvorov/concord-clash/releases). Откройте мастер LuCI, чтобы подобрать файл автоматически. Для ручной установки смотрите [релизы](https://github.com/daniil5uvorov/concord-openwrt/releases). Сверьте SHA256SUMS, установите права на исполнение.

Основа [Concord 75f4014](https://github.com/concord-net/concord/tree/75f4014f32e149732979cf167485820199263400), GPLv3+. Скрипт `builder/core.py` ограничивает фабрику исходящих соединений и список протоколов в конфигурации перед LTO. Системные сертификаты берутся из ca-bundle. Внешние библиотеки EasyTier и Tailscale не включены.

## Матрица

Поддерживаются обе архитектуры Linux musl из релизов Concord, `aarch64` и `x86_64`. Для каждой выпускаются обычные файлы `raw` и сжатые `upx` для каждого из 20 отдельных исходящих протоколов и трёх профилей. Всего 92 файла. Каждый включает direct, reject, dns и rematch.

- **popular** включает VLESS, VMess, Trojan, Shadowsocks и Hysteria 2.
- **extended** добавляет AnyTLS, HTTP, SOCKS5, TUIC и WireGuard.
- **full** добавляет Gost Relay, Hysteria, MASQUE, Mieru, Naive, OpenVPN, ShadowQUIC, Snell, SSH и SSR.

Строка `catalog.txt` содержит архитектуру, список протоколов через запятую, вариант упаковки, размер в байтах, SHA-256 и HTTPS-ссылку на файл данной версии. При выборе нескольких протоколов LuCI берёт самый маленький файл, содержащий их все. Отдельные бинарники для всех подмножеств не выпускаются.

## Сборка

GitHub Actions запускает тесты на push. Тег `vX.Y.Z` запускает 16 параллельных заданий, сборку каталога и публикацию после проверки всей матрицы. Ручной запуск только проверяет сборку. Инструменты и версии указаны в `builder/install-ci.sh`. Для локального повтора с подготовленными инструментами выполните в этом каталоге

```sh
python3 -m unittest discover tests
python3 -m builder.release export aarch64 popular
```

Результат находится в cores/. При обычной сборке из репозитория git и скрипт автоматически получают исходники и применяют изменения. Используйте отдельный рабочий каталог для каждого параллельного задания.
