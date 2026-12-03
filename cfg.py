import json
import os
import sys
from datetime import datetime
from pathlib import Path


import os
import sys
from pathlib import Path


def _resources_root() -> Path:
    """Папка ресурсов.

    В собранном .app модули лежат в Contents/Resources/lib/python311.zip,
    поэтому ищем папку Resources среди родителей файла модуля.
    При запуске из исходников возвращаем папку проекта.
    """
    here = Path(os.path.abspath(__file__))
    for parent in here.parents:
        if parent.name == "Resources" and parent.parent.name == "Contents":
            return parent

    exe = Path(os.path.abspath(sys.executable))
    if exe.parent.name == "MacOS" and exe.parent.parent.name == "Contents":
        return exe.parent.parent / "Resources"

    return here.parent


RES = _resources_root()


class Themes:
    theme_auto = "auto"
    theme_dark = "dark"
    theme_light = "light"


class Static:
    APP_VERSION = 1.0
    APP_NAME = "Inout"
    
    # 1. Базовая папка приложения (сразу делаем объектом Path)
    APP_DATA_DIR = Path(os.path.expanduser("~")) / "Library" / "Application Support" / APP_NAME

    # 2. Файлы и папки внутри APP_DATA_DIR (используем оператор /)
    CFG_JSON = APP_DATA_DIR / "cfg.json"
    DB_FILE = APP_DATA_DIR / "db.db"

    ICONS = RES / "icons"

    THEMES = RES / "themes"
    THEME_DARK_QSS = THEMES / "dark.qss"
    THEME_LIGHT_QSS = THEMES / "light.qss"

    # Подпапки для иконок (красиво собираются от базовой папки icons)
    APP_ICONS = ICONS / "app_icons"
    JPEG_ICONS = ICONS / "jpeg_icons"
    GRAY_ICONS = ICONS / "gray"
    COLOR_ICONS = ICONS / "color"


class Dynamic:
    pass

class JsonData:
    app_ver = Static.APP_VERSION
    lng_index = 0
    theme = Themes.theme_auto

    @classmethod
    def get_data(cls):
        return {
            "app_ver": cls.app_ver,
            "lng_index": cls.lng_index,
            "theme": cls.theme,
            "scaner_minutes": cls.scaner_minutes,
            "hide_digits_mf_lst": cls.hide_digits_mf_lst,
            "square_thumbs": cls.square_thumbs
        }
    
    @classmethod
    def json_to_app(cls):
        try:
            with open(Static.CFG_JSON, "r", encoding="utf-8") as file:
                data: dict = json.load(file)
            for k, v in data.items():
                setattr(cls, k, v) if hasattr(cls, k) else None
            if JsonData.theme not in (Themes.theme_auto, Themes.theme_dark, Themes.theme_light):
                JsonData.theme = Themes.theme_auto
        except Exception as e:
            print("Cfg json to app error",e)
    
    @classmethod
    def write_json_data(cls):
        with open(Static.CFG_JSON, "w", encoding="utf-8") as file:
            json.dump(cls.get_data(), file, ensure_ascii=False, indent=4)
