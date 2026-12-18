"""
translations.py — RU/EN strings для аддона.
"""

T = {
    "ru": {
        "panel_title": "Albedolizer PBR",
        "cli_section": "CLI",
        "cli_status_ok": "✅ CLI OK",
        "cli_status_missing": "❌ CLI не найден",
        "cli_status_unknown": "⚠ CLI не проверен",
        "cli_check": "Проверить",
        "cli_copy": "Копировать путь",
        "cli_open_folder": "Открыть папку CLI",
        "cli_copied": "Путь скопирован в буфер",

        "albedo_section": "Albedo текстура",
        "albedo_pick": "Выбрать файл",
        "albedo_clear": "Очистить",
        "no_file": "(нет файла)",

        "preset_section": "Пресет материала",
        "autodetect_preset": "Автоопределение из имени файла",
        "autodetect_hint": "Например, brick_wall.png → пресет brick",

        "metallic_section": "Metallic-карта",
        "custom_metallic_map": "Своя Metallic-карта",
        "custom_roughness_map": "Своя Roughness-карта (опционально)",
        "save_corrected_albedo": "Сохранить исправленный Albedo",
        "wire_ao": "Умножать Albedo на AO",

        "correction_section": "Коррекция",
        "correction_none": "Без коррекции",
        "correction_ai": "AI",
        "correction_math": "Математика",
        "ai_model": "AI модель",

        "seamless_section": "Бесшовность",
        "seamless_enable": "Сделать бесшовной",
        "seamless_hipass": "Hi-pass (выровнять яркость)",

        "maps_section": "Карты",
        "maps_all": "Все",
        "maps_none": "Ничего",
        "maps_height": "Height",
        "maps_normal": "Normal",
        "maps_ao": "AO",
        "maps_roughness": "Roughness",
        "maps_metallic": "Metallic",
        "maps_edge": "Edge",
        "maps_orm": "ORM",

        "engine_section": "Упаковка под движок",
        "engine_none": "Без упаковки",

        "tuning_enable": "Переопределить параметры пресета",
        "tuning_section": "Параметры генерации",
        "tune_height_blur": "Размытие Height",
        "tune_normal_strength": "Сила Normal",
        "tune_normal_smooth": "Сглаживание Normal",
        "tune_normal_high_pass": "High-pass для Normal",
        "tune_normal_threshold": "Порог Normal",
        "tune_ao_radius": "Радиус AO",
        "tune_ao_intensity": "Интенсивность AO",
        "tune_rough_base": "Базовая Roughness",
        "tune_rough_var": "Вариация Roughness",
        "tune_rough_detail": "Детализация Roughness",
        "bit_depth_section": "Битность карт (Default = настройка CLI)",

        "prefs_cli_path": "Путь к Albedolizer CLI",
        "prefs_output_subfolder": "Подпапка для результата",
        "prefs_output_hint": "Относительная папка рядом с Albedo: _pbr или maps/pbr",

        "generate_btn": "🎨 Сгенерировать PBR",
        "generate_batch_btn": "🗂 Batch (все выделенные)",
        "open_folder_btn": "📁 Открыть папку с PBR",
        "cancel_btn": "Отменить",

        "progress_generating": "Генерация PBR...",
        "progress_seamless": "Бесшовность...",
        "progress_cancelling": "Отмена генерации...",
        "progress_cancelled": "Генерация отменена",

        "msg_no_albedo": "Сначала выбери Albedo-текстуру",
        "msg_no_material": "У объекта нет материала — создаю новый",
        "msg_material_created": "Создан материал",
        "msg_no_object": "Выдели объект",
        "msg_no_mesh_object": "Активный объект не поддерживает материалы — выбери mesh или curve",
        "msg_object_removed": "Объект удалён во время генерации: карты готовы, но ноды не собраны",
        "msg_cli_missing": "CLI не найден. Проверь путь в настройках аддона",
        "msg_generating": "Генерация PBR для",
        "msg_generated": "PBR готов",
        "msg_failed": "Ошибка генерации",
        "msg_wiring_failed": "Не удалось собрать PBR-ноды",
        "msg_worker_stopped": "Фоновый процесс завершился без результата",
        "msg_no_maps": "Не выбрано ни одной карты",
        "msg_batch_no_objects": "Выдели хотя бы один объект с материалами",
        "msg_batch_done": "Batch готов",
        "msg_batch_partial": "Batch завершён с ошибками",
        "msg_batch_failed": "Batch не удался",
        "msg_folder_missing": "Папка не найдена — сгенерируй PBR сначала",
        "msg_bad_output_subfolder": "Подпапка результата должна быть относительной и без '..'",
        "msg_custom_map_missing": "Указанная пользовательская карта не найдена",
        "msg_nothing_to_cancel": "Сейчас ничего не генерируется",
        "msg_already_running": "Генерация уже идёт — дождись завершения или нажми «Отменить»",

        "batch_progress": "Batch: объект",
        "batch_of": "из",

        "support_section": "Поддержать проект",
        "support_btn": "💛 Поддержать",
        "support_title": "Поддержать Albedolizer",
        "support_text": (
            "Аддон бесплатный. Если он экономит тебе время —\n"
            "можешь закинуть на папиросы. Спасибо!"
        ),
        "support_copied": "✅ Адрес скопирован",
        "support_close": "Закрыть",
        "github_btn": "GitHub проекта",
        "itch_btn": "Скачать полную прогу",
    },

    "en": {
        "panel_title": "Albedolizer PBR",
        "cli_section": "CLI",
        "cli_status_ok": "✅ CLI OK",
        "cli_status_missing": "❌ CLI not found",
        "cli_status_unknown": "⚠ CLI not checked",
        "cli_check": "Check",
        "cli_copy": "Copy path",
        "cli_open_folder": "Open CLI folder",
        "cli_copied": "Path copied to clipboard",

        "albedo_section": "Albedo Texture",
        "albedo_pick": "Pick file",
        "albedo_clear": "Clear",
        "no_file": "(no file)",

        "preset_section": "Material Preset",
        "autodetect_preset": "Auto-detect from filename",
        "autodetect_hint": "e.g. brick_wall.png → brick preset",

        "metallic_section": "Metallic Map",
        "custom_metallic_map": "Custom Metallic map",
        "custom_roughness_map": "Custom Roughness map (optional)",
        "save_corrected_albedo": "Save corrected Albedo",
        "wire_ao": "Multiply Albedo by AO",

        "correction_section": "Correction",
        "correction_none": "None",
        "correction_ai": "AI",
        "correction_math": "Math",
        "ai_model": "AI model",

        "seamless_section": "Seamless",
        "seamless_enable": "Make seamless",
        "seamless_hipass": "Hi-pass (even brightness)",

        "maps_section": "Maps",
        "maps_all": "All",
        "maps_none": "None",
        "maps_height": "Height",
        "maps_normal": "Normal",
        "maps_ao": "AO",
        "maps_roughness": "Roughness",
        "maps_metallic": "Metallic",
        "maps_edge": "Edge",
        "maps_orm": "ORM",

        "engine_section": "Engine Packing",
        "engine_none": "None",

        "tuning_enable": "Override preset parameters",
        "tuning_section": "Generation parameters",
        "tune_height_blur": "Height blur",
        "tune_normal_strength": "Normal strength",
        "tune_normal_smooth": "Normal smoothing",
        "tune_normal_high_pass": "Normal high-pass",
        "tune_normal_threshold": "Normal threshold",
        "tune_ao_radius": "AO radius",
        "tune_ao_intensity": "AO intensity",
        "tune_rough_base": "Roughness base",
        "tune_rough_var": "Roughness variation",
        "tune_rough_detail": "Roughness detail",
        "bit_depth_section": "Map bit depth (Default = CLI setting)",

        "prefs_cli_path": "Albedolizer CLI path",
        "prefs_output_subfolder": "Output subfolder",
        "prefs_output_hint": "Relative to Albedo: _pbr or maps/pbr",

        "generate_btn": "🎨 Generate PBR",
        "generate_batch_btn": "🗂 Batch (all selected)",
        "open_folder_btn": "📁 Open PBR folder",
        "cancel_btn": "Cancel",

        "progress_generating": "Generating PBR...",
        "progress_seamless": "Seamless...",
        "progress_cancelling": "Cancelling generation...",
        "progress_cancelled": "Generation cancelled",

        "msg_no_albedo": "Pick an Albedo texture first",
        "msg_no_material": "Object has no material — creating a new one",
        "msg_material_created": "Material created",
        "msg_no_object": "Select an object",
        "msg_no_mesh_object": "The active object cannot hold materials — select a mesh or curve",
        "msg_object_removed": "Object was removed during generation: maps are saved, but nodes were not built",
        "msg_cli_missing": "CLI not found. Check the path in add-on preferences",
        "msg_generating": "Generating PBR for",
        "msg_generated": "PBR ready",
        "msg_failed": "Generation failed",
        "msg_wiring_failed": "Could not build PBR nodes",
        "msg_worker_stopped": "Background worker stopped without a result",
        "msg_no_maps": "No maps selected",
        "msg_batch_no_objects": "Select at least one object with material data",
        "msg_batch_done": "Batch done",
        "msg_batch_partial": "Batch finished with errors",
        "msg_batch_failed": "Batch failed",
        "msg_folder_missing": "Folder not found — generate PBR first",
        "msg_bad_output_subfolder": "Output subfolder must be relative and must not contain '..'",
        "msg_custom_map_missing": "The selected custom map was not found",
        "msg_nothing_to_cancel": "Nothing is generating right now",
        "msg_already_running": "Generation is already running — wait or press Cancel",

        "batch_progress": "Batch: object",
        "batch_of": "of",

        "support_section": "Support the project",
        "support_btn": "💛 Support",
        "support_title": "Support Albedolizer",
        "support_text": (
            "This add-on is free. If it saves your time —\n"
            "drop some smokes for uncle. Thank you!"
        ),
        "support_copied": "✅ Address copied",
        "support_close": "Close",
        "github_btn": "Project on GitHub",
        "itch_btn": "Get the full app",
    },
}


def get_lang(prefs):
    """Возвращает строку языка: 'ru' или 'en'."""
    return prefs.language if hasattr(prefs, "language") else "en"


def tr(prefs, key):
    """Возвращает перевод по ключу."""
    lang = get_lang(prefs)
    return T.get(lang, T["en"]).get(key, key)
