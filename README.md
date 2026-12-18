# Albedolizer-Blender

Generate production-ready PBR maps from Albedo textures — right inside Blender.

Генерация готовых PBR-карт из Albedo-текстур — прямо внутри Blender.

**Free & open-source (GPL-3.0).**

**Бесплатно и с открытым исходным кодом (GPL-3.0).**

---

![Panel](screenshots/cover1.jpg)

## 🇬🇧 English

### Features

- 🎨 **7 PBR maps** from a single Albedo texture:
  Height, Normal, AO, Roughness, Metallic, Edge, ORM
- ✨ **AI color correction** — Autolevels or LUTwithBGrid; the corrected Albedo is saved and wired into Base Color
- 🧮 **Math fallback** — CLAHE + soft-clip (no AI required)
- 🎯 **50 material presets** — metal, rust, wood, brick, concrete, fabric, fauna, and more
- 🤖 **Auto-detect preset from filename** — `brick_wall.png` → preset `brick`
- 🔲 **Seamless generation** — GIMP tile-seamless algorithm with optional hi-pass
- 🔗 **Smart PBR wiring** — AO multiply, ORM channel fallback, Height → Bump fallback, Non-Color data maps
- ♻️ **Safe regeneration** — add-on nodes are reused instead of piling up duplicates
- 🗂 **Batch mode** — generate for all selected objects at once
- 🎮 **Engine packing** — Unity HDRP, Unity URP, Unreal, Godot
- 🛠 **Advanced controls** — override preset tuning, custom Metallic/Roughness maps
- 💾 **Per-map bit depth** — 8-bit or 16-bit for each map
- 🛑 **Cancellable generation** — Cancel button or `Esc` stops the CLI process tree and resets progress
- 🌐 **RU / EN interface**
- ⚡ **Works offline** — CLI is bundled inside the add-on

### Installation

1. Blender **4.2 LTS** or newer (verified on 4.2.9 LTS)
2. Download the full ZIP from [Releases](https://github.com/invisiblelevel/Albedolizer-Blender/releases)
3. Use `Edit → Preferences → Add-ons → Install from Disk` (or `Get Extensions → Install from Disk`)
4. Enable **Albedolizer-Blender**
5. Done — the full ZIP contains `cli/` and the path is set automatically.

### Usage

1. Open the **N-Panel** in the 3D Viewport (press `N`)
2. Go to the **Albedolizer** tab
3. Pick your **Albedo texture**
4. Choose:
   - **Material preset** — or let auto-detect guess from the filename
   - **Correction** — `AI` (recommended) / `Math` / `None`
   - **AI model** — Autolevels / LUTwithBGrid (if AI is selected)
   - **Seamless** — optional, for tiling textures
   - **Maps** — tick what you need
   - **Engine packing** — if you're exporting to a game engine
   - **Save corrected Albedo** — on by default for AI/Math, so the correction is visible in Blender
   - **PBR Settings** — AO toggle, custom Roughness map, advanced overrides and bit depth per map
5. Hit **🎨 Generate PBR**

The maps are saved to a `_pbr` subfolder next to your texture, and wired into the active material.

**How the material is wired**

- Base Color uses the corrected Albedo when it was saved, otherwise the source image. AO is multiplied into Base Color by default.
- Roughness and Metallic use their own maps when present. If either is missing, the matching channel of ORM is used (`R=AO`, `G=Roughness`, `B=Metallic`).
- Normal drives a Normal Map node. If Normal was not generated, Height drives a Bump node instead. Edge, ORM and Height stay available as image nodes for your own setup.
- Albedo is loaded as `sRGB`; all PBR data maps are loaded as `Non-Color`.
- Re-running generation reuses nodes created by the add-on. Engine-packed files are for export and do not replace the individual maps used inside Blender.
- Cancel with the panel button or `Esc`. The CLI process tree is stopped, progress is cleared, and a material is not created on a failed/cancelled first run.

### Batch mode

1. Select multiple mesh objects in the viewport
2. Pick an Albedo texture
3. Hit **🗂 Batch (all selected)**

One CLI run, all selected materials get their PBR nodes. Fast.

### Requirements

- Blender 4.2 LTS or newer
- Windows 10/11 (64-bit)
- No Python, no pip, no external dependencies — everything is bundled

### 💛 Support

This add-on is free. If it saves your time — drop some smokes:

- **BTC**: `bc1q2ka70s4vtmrskandqj8l4d6n3kdxyxa7kf3wf7`
- **USDT (TRC-20)**: `TUjY9p6oxKmeCQwNZwMfHqHdXuabaHpgT7`
- **GRAM**: `UQDWumGNNlnITx48WBzyI7Clb5wrpFRlJ3Se7xhfVKY5E2ad`

### About Albedolizer

This add-on is the Blender bridge for **Albedolizer** — a free desktop tool for 3D artists that checks Albedo textures, corrects color with AI, generates PBR maps and packs them for game engines.

**The full desktop app is free and open-source (MIT).** It adds a 3D preview, batch processing, texture compression, and a full GUI:

- 🌐 **GitHub**: [github.com/invisiblelevel/Albedolizer](https://github.com/invisiblelevel/Albedolizer)
- 🎮 **itch.io**: [invlvl.itch.io/albedolizer](https://invlvl.itch.io/albedolizer)
- 🗡 **Nexus Mods** (Skyrim SE): [nexusmods.com/skyrimspecialedition/mods/192671](https://www.nexusmods.com/skyrimspecialedition/mods/192671)

The add-on uses the same core engine — identical results, just inside Blender.

### Support & Feedback

Found a bug? Have an idea? Open an issue:
[github.com/invisiblelevel/Albedolizer-Blender/issues](https://github.com/invisiblelevel/Albedolizer-Blender/issues)

### License

- Add-on code: **GPL-3.0-or-later**
- Bundled CLI binaries (`cli/`): proprietary, distributed as part of this product.

See [`LICENSE`](LICENSE) for details.

---

## 🇷🇺 Русский

### Возможности

- 🎨 **7 PBR-карт** из одной Albedo-текстуры:
  Height, Normal, AO, Roughness, Metallic, Edge, ORM
- ✨ **AI-коррекция цвета** — Autolevels или LUTwithBGrid; исправленный Albedo сохраняется и подключается к Base Color
- 🧮 **Математический fallback** — CLAHE + soft-clip (без AI)
- 🎯 **50 пресетов материалов** — металл, ржавчина, дерево, кирпич, бетон, ткань, фауна и т.д.
- 🤖 **Автоопределение пресета из имени файла** — `brick_wall.png` → пресет `brick`
- 🔲 **Бесшовность** — алгоритм GIMP tile-seamless с опциональным hi-pass
- 🔗 **Умная сборка PBR** — умножение AO, fallback на каналы ORM, Height → Bump, корректный Non-Color для карт данных
- ♻️ **Безопасная регенерация** — ноды аддона переиспользуются и не плодят дубли
- 🗂 **Batch-режим** — генерация для всех выделенных объектов сразу
- 🎮 **Упаковка под движки** — Unity HDRP, Unity URP, Unreal, Godot
- 🛠 **Расширенные настройки** — переопределение параметров пресета, свои Metallic/Roughness карты
- 💾 **Битность на карту** — 8 или 16 бит для каждой отдельно
- 🛑 **Отменяемая генерация** — кнопка «Отменить» или `Esc` останавливает дерево процессов CLI и сбрасывает прогресс
- 🌐 **Русский / English интерфейс**
- ⚡ **Работает офлайн** — CLI встроен в аддон

### Установка

1. Blender **4.2 LTS** или новее (проверено на 4.2.9 LTS)
2. Скачай полный ZIP со страницы [Releases](https://github.com/invisiblelevel/Albedolizer-Blender/releases)
3. Используй `Edit → Preferences → Add-ons → Install from Disk` (или `Get Extensions → Install from Disk`)
4. Включи **Albedolizer-Blender**
5. Готово — в полном ZIP уже есть `cli/`, путь прописывается автоматически.

### Как пользоваться

1. Открой **N-панель** в 3D Viewport (клавиша `N`)
2. Перейди на вкладку **Albedolizer**
3. Выбери **Albedo-текстуру**
4. Настрой:
   - **Пресет материала** — или оставь автоопределение из имени файла
   - **Коррекция** — `AI` (рекомендуется) / `Math` / `None`
   - **AI-модель** — Autolevels / LUTwithBGrid (если выбрана AI)
   - **Бесшовность** — опционально, для тайлящихся текстур
   - **Карты** — отметь нужные
   - **Упаковка под движок** — если экспортируешь в игровой движок
   - **Сохранить исправленный Albedo** — включено для AI/Math, чтобы коррекция была видна в Blender
   - **PBR Settings** — переключатель AO, своя Roughness-карта, параметры генерации и битность каждой карты
5. Жми **🎨 Сгенерировать PBR**

Карты сохраняются в подпапку `_pbr` рядом с текстурой и подключаются к активному материалу.

**Как собирается материал**

- Base Color берёт исправленный Albedo, если он сохранён, иначе исходное изображение. AO по умолчанию умножается на Base Color.
- Roughness и Metallic берут собственные карты. Если какой-то карты нет, используется нужный канал ORM (`R=AO`, `G=Roughness`, `B=Metallic`).
- Normal подключается через Normal Map. Если Normal не генерировался, Height подключается через Bump. Edge, ORM и Height остаются нодами-картинками для ручной настройки.
- Albedo загружается как `sRGB`, все PBR-карты данных — как `Non-Color`.
- Повторная генерация переиспользует созданные аддоном ноды. Упакованные под движок файлы предназначены для экспорта и не заменяют отдельные карты внутри Blender.
- Отмена — кнопкой в панели или `Esc`: дерево процессов CLI останавливается, прогресс очищается, а материал не создаётся, если первый запуск не удался или был отменён.

### Batch-режим

1. Выдели несколько mesh-объектов во вьюпорте
2. Выбери Albedo-текстуру
3. Жми **🗂 Batch (все выделенные)**

Один прогон CLI — все выделенные материалы получают PBR-ноды. Быстро.

### Требования

- Blender 4.2 LTS или новее
- Windows 10/11 (64-bit)
- Никакого Python, pip и внешних зависимостей — всё внутри

### 💛 Поддержать

Аддон бесплатный. Если экономит время — закинь на папиросы:

- **BTC**: `bc1q2ka70s4vtmrskandqj8l4d6n3kdxyxa7kf3wf7`
- **USDT (TRC-20)**: `TUjY9p6oxKmeCQwNZwMfHqHdXuabaHpgT7`
- **GRAM**: `UQDWumGNNlnITx48WBzyI7Clb5wrpFRlJ3Se7xhfVKY5E2ad`

### Про Albedolizer

Этот аддон — мост в Blender для **Albedolizer** — бесплатной десктопной утилиты для 3D-художников. Проверяет Albedo-текстуры, корректирует цвет через AI, генерирует PBR-карты и упаковывает их под игровые движки.

**Полная десктопная версия бесплатна и с открытым исходным кодом (MIT).** В ней есть 3D-превью, пакетная обработка, сжатие текстур и полноценный GUI:

- 🌐 **GitHub**: [github.com/invisiblelevel/Albedolizer](https://github.com/invisiblelevel/Albedolizer)
- 🎮 **itch.io**: [invlvl.itch.io/albedolizer](https://invlvl.itch.io/albedolizer)
- 🗡 **Nexus Mods** (Skyrim SE): [nexusmods.com/skyrimspecialedition/mods/192671](https://www.nexusmods.com/skyrimspecialedition/mods/192671)

Аддон использует то же ядро — результат идентичный, просто внутри Blender.

### Баги и идеи

Нашёл баг? Есть идея? Открой issue:
[github.com/invisiblelevel/Albedolizer-Blender/issues](https://github.com/invisiblelevel/Albedolizer-Blender/issues)

### Лицензия

- Код аддона: **GPL-3.0-or-later**
- Встроенные CLI-бинарники (`cli/`): проприетарные, распространяются как часть продукта.

Подробности в [`LICENSE`](LICENSE).

---

## License / Лицензия

- Add-on code: **GPL-3.0-or-later**
- Bundled CLI binaries (`cli/`): proprietary, distributed as part of this product.

- Код аддона: **GPL-3.0-or-later**
- Встроенные CLI-бинарники (`cli/`): проприетарные, часть продукта.

See [`LICENSE`](LICENSE) for details. / Подробности в [`LICENSE`](LICENSE).

### Development & tests / Разработка и тесты

Run the standard-library test suite (CLI integration tests are skipped automatically when `cli/` is absent):

```powershell
python -m unittest discover -s tests -v
```

After installing the add-on in Blender, the node/material integration test can be run with:

```powershell
blender --background --python tests/blender_smoke_test.py -- `
  --module albedolizer_blender --cli path/to/albedolizer_cli.exe `
  --asset path/to/albedo.png --workdir path/to/temp-output
```

`cli/` is intentionally ignored by git because of its size; a full release ZIP combines it with the add-on sources.
