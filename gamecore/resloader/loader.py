"""Простой загрузчик текстовых ресурсов без внешних зависимостей."""

from __future__ import annotations

from pathlib import Path


class ResourceLoader:
    def __init__(self, resources_dir: str = "res") -> None:
        self.resources_dir = Path(resources_dir)
        self.resources: dict[str, str] = {}
        self.cache: dict[str, str] = {}

    def add_resource(self, filename: str, short_name: str | None = None) -> None:
        self.resources[short_name or filename.lower()] = filename

    def load_resource(self, short_name: str) -> str | None:
        if short_name in self.cache:
            return self.cache[short_name]
        filename = self.resources.get(short_name)
        if not filename:
            return None
        path = self.resources_dir / filename
        if not path.exists():
            return None
        content = path.read_text(encoding="utf-8")
        self.cache[short_name] = content
        return content

    def print_resource_content(
        self, short_name: str, colors: dict | None = None, background: str | None = None
    ) -> None:
        """Печатает ресурс. Аргументы оставлены для совместимости.

        Цвета ANSI не навязываются: современный интерфейс рисует ресурсы
        самостоятельно, а консольный вывод должен оставаться читаемым.
        """
        content = self.load_resource(short_name)
        if content is None:
            print(f"Ресурс {short_name} не найден")
            return
        print(content)
