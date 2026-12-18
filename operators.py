import os
import queue
import subprocess
import sys
import threading

import bpy
from bpy.app.handlers import persistent
from bpy.props import StringProperty
from bpy.types import Operator

from . import cli_bridge
from . import helpers
from . import node_builder
from .donate import GITHUB_URL, ITCH_URL, WALLETS
from .translations import tr


_ACTIVE_CANCEL_FLAG = None
_ACTIVE_THREAD = None


def _get_prefs(context):
    return context.preferences.addons[__package__].preferences


def _tag_redraw_all():
    try:
        for window in bpy.context.window_manager.windows:
            for area in window.screen.areas:
                area.tag_redraw()
    except Exception:
        pass


def _detect_preset_from_filename(filename, prefs, current):
    if not prefs.auto_detect_preset:
        return current
    return helpers.detect_preset_from_filename(filename, current)


def _claim_active(cancel_flag):
    global _ACTIVE_CANCEL_FLAG, _ACTIVE_THREAD
    if _ACTIVE_CANCEL_FLAG is not None:
        return False
    _ACTIVE_CANCEL_FLAG = cancel_flag
    _ACTIVE_THREAD = None
    return True


def _release_active(cancel_flag):
    global _ACTIVE_CANCEL_FLAG, _ACTIVE_THREAD
    if _ACTIVE_CANCEL_FLAG is cancel_flag:
        _ACTIVE_CANCEL_FLAG = None
        _ACTIVE_THREAD = None


def _set_active_thread(cancel_flag, thread):
    global _ACTIVE_THREAD
    if _ACTIVE_CANCEL_FLAG is cancel_flag:
        _ACTIVE_THREAD = thread


def _release_active_when_stopped(cancel_flag, thread):
    if cancel_flag is None:
        return
    if thread is None or not thread.is_alive():
        _release_active(cancel_flag)
        return

    def waiter():
        try:
            thread.join()
        finally:
            _release_active(cancel_flag)

    threading.Thread(target=waiter, name="AlbedolizerRelease", daemon=True).start()


def reset_generation_state(force=False):
    """Clear progress flags, e.g. after opening a file saved mid-generation."""
    global _ACTIVE_CANCEL_FLAG
    flag = _ACTIVE_CANCEL_FLAG
    if flag is not None:
        flag.set()
        if force:
            _release_active(flag)
        else:
            _release_active_when_stopped(flag, _ACTIVE_THREAD)
    for scene in bpy.data.scenes:
        props = getattr(scene, "albedolizer", None)
        if props is None:
            continue
        props.is_generating = False
        props.progress = 0.0
        props.progress_label = ""


@persistent
def on_load_post(*_args):
    reset_generation_state(force=False)


def _open_in_explorer(path):
    if not path or not os.path.isdir(path):
        return False
    try:
        if os.name == "nt":
            os.startfile(path)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])
        return True
    except Exception:
        return False


def _resolve_file(path):
    if not path:
        return ""
    try:
        path = bpy.path.abspath(path)
    except Exception:
        pass
    return os.path.abspath(path)


def _validate_generation_inputs(operator, context, prefs, props):
    ok, msg = cli_bridge.check_cli(prefs.cli_path)
    if not ok:
        operator.report({"ERROR"}, f"{tr(prefs, 'msg_cli_missing')}: {msg}")
        return None

    albedo_path = _resolve_file(props.pending_albedo)
    if not albedo_path or not os.path.isfile(albedo_path):
        operator.report({"ERROR"}, tr(prefs, "msg_no_albedo"))
        return None

    maps_string = props.get_maps_string()
    if not maps_string:
        operator.report({"ERROR"}, tr(prefs, "msg_no_maps"))
        return None

    try:
        output_dir = helpers.resolve_output_dir(albedo_path, prefs.output_subfolder)
    except ValueError:
        operator.report({"ERROR"}, tr(prefs, "msg_bad_output_subfolder"))
        return None

    if props.metallic_override == "custom":
        map_path = _resolve_file(props.custom_metallic_map)
        if not map_path or not os.path.isfile(map_path):
            operator.report({"ERROR"}, tr(prefs, "msg_custom_map_missing"))
            return None

    if props.custom_roughness_map:
        map_path = _resolve_file(props.custom_roughness_map)
        if not map_path or not os.path.isfile(map_path):
            operator.report({"ERROR"}, tr(prefs, "msg_custom_map_missing"))
            return None

    options = props.get_generation_options()
    for key in ("metallic_map", "roughness_map"):
        if options.get(key):
            options[key] = _resolve_file(options[key])

    return {
        "albedo_path": albedo_path,
        "maps_string": maps_string,
        "output_dir": output_dir,
        "options": options,
    }


# ═══════════════════════════════════════════════════════════
#  БАЗОВЫЕ ОПЕРАТОРЫ
# ═══════════════════════════════════════════════════════════
class ALBEDOLIZER_OT_check_path(Operator):
    bl_idname = "albedolizer.check_path"
    bl_label = "Check CLI"
    bl_description = "Verify that Albedolizer CLI is reachable"

    def execute(self, context):
        prefs = _get_prefs(context)
        ok, msg = cli_bridge.check_cli(prefs.cli_path)
        if ok:
            self.report({"INFO"}, f"CLI OK: {msg}")
        else:
            self.report({"ERROR"}, f"CLI failed: {msg}")
        _tag_redraw_all()
        return {"FINISHED"}


class ALBEDOLIZER_OT_copy_cli_path(Operator):
    bl_idname = "albedolizer.copy_cli_path"
    bl_label = "Copy CLI path"

    def execute(self, context):
        prefs = _get_prefs(context)
        try:
            context.window_manager.clipboard = prefs.cli_path
            self.report({"INFO"}, tr(prefs, "cli_copied"))
        except Exception as e:
            self.report({"ERROR"}, f"Clipboard error: {e}")
        return {"FINISHED"}


class ALBEDOLIZER_OT_open_cli_folder(Operator):
    bl_idname = "albedolizer.open_cli_folder"
    bl_label = "Open CLI folder"

    def execute(self, context):
        prefs = _get_prefs(context)
        if not prefs.cli_path:
            self.report({"ERROR"}, "CLI path is empty")
            return {"CANCELLED"}
        folder = os.path.dirname(_resolve_file(prefs.cli_path))
        if _open_in_explorer(folder):
            return {"FINISHED"}
        self.report({"ERROR"}, f"Cannot open: {folder}")
        return {"CANCELLED"}


class ALBEDOLIZER_OT_pick_albedo(Operator):
    bl_idname = "albedolizer.pick_albedo"
    bl_label = "Pick Albedo"
    bl_description = "Pick Albedo texture file"

    filepath: StringProperty(subtype="FILE_PATH")
    filter_glob: StringProperty(
        default="*.png;*.jpg;*.jpeg;*.tif;*.tiff;*.bmp",
        options={"HIDDEN"},
    )

    def execute(self, context):
        props = context.scene.albedolizer
        prefs = _get_prefs(context)
        props.pending_albedo = self.filepath
        detected = _detect_preset_from_filename(self.filepath, prefs, props.preset)
        if detected != props.preset:
            props.preset = detected
        return {"FINISHED"}

    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}


class ALBEDOLIZER_OT_clear_albedo(Operator):
    bl_idname = "albedolizer.clear_albedo"
    bl_label = "Clear Albedo"

    def execute(self, context):
        context.scene.albedolizer.pending_albedo = ""
        return {"FINISHED"}


class ALBEDOLIZER_OT_maps_all(Operator):
    bl_idname = "albedolizer.maps_all"
    bl_label = "All maps"

    def execute(self, context):
        p = context.scene.albedolizer
        for key in helpers.MAP_KEYS:
            setattr(p, f"maps_{key}", True)
        return {"FINISHED"}


class ALBEDOLIZER_OT_maps_none(Operator):
    bl_idname = "albedolizer.maps_none"
    bl_label = "No maps"

    def execute(self, context):
        p = context.scene.albedolizer
        for key in helpers.MAP_KEYS:
            setattr(p, f"maps_{key}", False)
        return {"FINISHED"}


# ═══════════════════════════════════════════════════════════
#  MODAL GENERATION BASE
# ═══════════════════════════════════════════════════════════
class _ModalGenerateBase(Operator):
    bl_options = {"REGISTER"}

    _timer = None
    _thread = None
    _queue = None
    _cancel_flag = None
    _scene = None
    _done = False
    _cancel_label = ""

    def execute(self, context):
        return {"CANCELLED"}

    def _start_task(self, context, label, cancel_label, launch):
        prefs = _get_prefs(context)
        self._scene = context.scene
        self._cancel_flag = threading.Event()
        if not _claim_active(self._cancel_flag):
            self._cancel_flag = None
            self.report({"WARNING"}, tr(prefs, "msg_already_running"))
            return False

        self._done = False
        self._queue = queue.Queue()
        self._cancel_label = cancel_label
        props = self._scene.albedolizer
        props.progress = 0.0
        props.progress_label = label
        props.is_generating = True
        _tag_redraw_all()

        try:
            self._thread = launch(self._queue, self._cancel_flag)
        except Exception as exc:
            _release_active(self._cancel_flag)
            self._cancel_flag = None
            self._stop_progress(context)
            self.report({"ERROR"}, f"{tr(prefs, 'msg_failed')}: {type(exc).__name__}: {exc}")
            return False

        _set_active_thread(self._cancel_flag, self._thread)
        window_manager = context.window_manager
        try:
            self._timer = window_manager.event_timer_add(0.1, window=context.window)
            modal_result = window_manager.modal_handler_add(self)
            if isinstance(modal_result, set) and "CANCELLED" in modal_result:
                raise RuntimeError("Blender refused the modal handler")
        except Exception as exc:
            if self._cancel_flag is not None:
                self._cancel_flag.set()
            self._stop_progress(context)
            self.report({"ERROR"}, f"{tr(prefs, 'msg_failed')}: {type(exc).__name__}: {exc}")
            return False
        return True

    def _stop_progress(self, context):
        flag = self._cancel_flag
        if flag is not None:
            _release_active_when_stopped(flag, self._thread)
            self._cancel_flag = None

        if self._timer is not None:
            try:
                context.window_manager.event_timer_remove(self._timer)
            except Exception:
                try:
                    bpy.context.window_manager.event_timer_remove(self._timer)
                except Exception:
                    pass
            self._timer = None

        props = None
        if self._scene is not None:
            try:
                props = self._scene.albedolizer
            except Exception:
                props = None
        if props is None:
            try:
                props = context.scene.albedolizer
            except Exception:
                props = None
        if props is not None:
            try:
                props.is_generating = False
                props.progress = 0.0
                props.progress_label = ""
            except Exception:
                pass
        _tag_redraw_all()

    def _request_cancel(self):
        flag = self._cancel_flag
        if flag is None:
            return
        flag.set()
        if self._cancel_label:
            try:
                self._scene.albedolizer.progress_label = self._cancel_label
            except Exception:
                pass
            _tag_redraw_all()

    def modal(self, context, event):
        if event.type == "ESC" and event.value == "PRESS":
            self._request_cancel()
            return {"RUNNING_MODAL"}
        if event.type != "TIMER":
            return {"PASS_THROUGH"}
        if self._done:
            return {"RUNNING_MODAL"}

        try:
            props = self._scene.albedolizer
        except Exception:
            if self._cancel_flag is not None:
                self._cancel_flag.set()
            self._stop_progress(context)
            return {"CANCELLED"}

        try:
            while True:
                msg = self._queue.get_nowait()
                if msg[0] == "progress":
                    _, pct, stage = msg
                    props.progress = max(0.0, min(1.0, pct / 100.0))
                    props.progress_label = f"Albedolizer: {stage} ({pct}%)"
                    _tag_redraw_all()
                elif msg[0] == "done":
                    _, ok, result = msg
                    self._done = True
                    self._stop_progress(context)
                    success = False
                    try:
                        success = bool(self._on_done(context, ok, result))
                    except Exception as exc:
                        prefs = _get_prefs(context)
                        self.report(
                            {"ERROR"},
                            f"{tr(prefs, 'msg_wiring_failed')}: {type(exc).__name__}: {exc}",
                        )
                    _tag_redraw_all()
                    return {"FINISHED"} if success else {"CANCELLED"}
        except queue.Empty:
            pass

        if self._thread is not None and not self._thread.is_alive() and self._queue.empty():
            self._done = True
            prefs = _get_prefs(context)
            self._stop_progress(context)
            self.report({"ERROR"}, tr(prefs, "msg_worker_stopped"))
            return {"CANCELLED"}

        return {"RUNNING_MODAL"}

    def cancel(self, context):
        if self._cancel_flag is not None:
            self._cancel_flag.set()
        self._stop_progress(context)

    def _on_done(self, context, ok, result):
        return False


def _remove_created_material(mat):
    try:
        bpy.data.materials.remove(mat)
    except Exception:
        pass


def _report_cli_failure(operator, prefs, result):
    if result == cli_bridge.CANCEL_MESSAGE:
        operator.report({"INFO"}, tr(prefs, "progress_cancelled"))
    else:
        operator.report({"ERROR"}, f"{tr(prefs, 'msg_failed')}: {result}")
    return False


# ═══════════════════════════════════════════════════════════
#  GENERATE PBR
# ═══════════════════════════════════════════════════════════
class ALBEDOLIZER_OT_generate_pbr(_ModalGenerateBase):
    bl_idname = "albedolizer.generate_pbr"
    bl_label = "Generate PBR"
    bl_description = "Run Albedolizer CLI and build PBR nodes"

    def invoke(self, context, event):
        prefs = _get_prefs(context)
        props = context.scene.albedolizer

        if _ACTIVE_CANCEL_FLAG is not None:
            self.report({"WARNING"}, tr(prefs, "msg_already_running"))
            return {"CANCELLED"}

        obj = context.active_object
        if not obj:
            self.report({"ERROR"}, tr(prefs, "msg_no_object"))
            return {"CANCELLED"}
        if not node_builder.supports_materials(obj):
            self.report({"ERROR"}, tr(prefs, "msg_no_mesh_object"))
            return {"CANCELLED"}

        inputs = _validate_generation_inputs(self, context, prefs, props)
        if inputs is None:
            return {"CANCELLED"}

        self._obj = obj
        self._existing_material = obj.active_material
        self._base_name = os.path.splitext(os.path.basename(inputs["albedo_path"]))[0]
        self._out_dir = inputs["output_dir"]
        self._wire_ao = props.wire_ao

        label = f"{tr(prefs, 'msg_generating')} {self._base_name}..."

        def launch(result_queue, cancel_flag):
            thread, _ = cli_bridge.run_generate_async(
                cli_path=prefs.cli_path,
                albedo_path=inputs["albedo_path"],
                output_dir=self._out_dir,
                preset=props.preset,
                correct_mode=props.correct_mode,
                ai_model=props.ai_model,
                maps_string=inputs["maps_string"],
                engine="" if props.engine == "none" else props.engine,
                seamless=props.seamless,
                seamless_hipass=props.seamless_hipass,
                metallic_override=props.metallic_override,
                result_queue=result_queue,
                cancel_flag=cancel_flag,
                options=inputs["options"],
            )
            return thread

        if not self._start_task(
            context, label, tr(prefs, "progress_cancelling"), launch
        ):
            return {"CANCELLED"}
        return {"RUNNING_MODAL"}

    def _on_done(self, context, ok, result):
        prefs = _get_prefs(context)
        if not ok:
            return _report_cli_failure(self, prefs, result)

        try:
            obj = self._obj
            _ = obj.name
            mat, created = node_builder.ensure_material(
                obj, preferred=self._existing_material
            )
            try:
                built = node_builder.build_pbr_nodes(
                    mat, result, self._out_dir, self._base_name,
                    wire_ao=self._wire_ao,
                )
            except Exception:
                if created:
                    _remove_created_material(mat)
                raise
        except ReferenceError:
            self.report({"ERROR"}, tr(prefs, "msg_object_removed"))
            return False

        self._scene.albedolizer.last_output_dir = self._out_dir
        self.report(
            {"INFO"},
            f"{tr(prefs, 'msg_generated')}: {len(built)} maps -> {self._out_dir}",
        )
        return True


# ═══════════════════════════════════════════════════════════
#  BATCH GENERATE
# ═══════════════════════════════════════════════════════════
class ALBEDOLIZER_OT_batch_generate(_ModalGenerateBase):
    bl_idname = "albedolizer.batch_generate"
    bl_label = "Batch Generate"
    bl_description = "Generate PBR for all selected objects (using one Albedo source)"

    def invoke(self, context, event):
        prefs = _get_prefs(context)
        props = context.scene.albedolizer

        if _ACTIVE_CANCEL_FLAG is not None:
            self.report({"WARNING"}, tr(prefs, "msg_already_running"))
            return {"CANCELLED"}

        selected = [
            obj for obj in context.selected_objects
            if node_builder.supports_materials(obj)
        ]
        if not selected:
            self.report({"ERROR"}, tr(prefs, "msg_batch_no_objects"))
            return {"CANCELLED"}

        inputs = _validate_generation_inputs(self, context, prefs, props)
        if inputs is None:
            return {"CANCELLED"}

        self._batch_targets = [(obj, obj.active_material) for obj in selected]
        self._base_name = os.path.splitext(os.path.basename(inputs["albedo_path"]))[0]
        self._out_dir = inputs["output_dir"]
        self._wire_ao = props.wire_ao

        label = f"{tr(prefs, 'msg_generating')} {self._base_name}..."

        def launch(result_queue, cancel_flag):
            thread, _ = cli_bridge.run_generate_async(
                cli_path=prefs.cli_path,
                albedo_path=inputs["albedo_path"],
                output_dir=self._out_dir,
                preset=props.preset,
                correct_mode=props.correct_mode,
                ai_model=props.ai_model,
                maps_string=inputs["maps_string"],
                engine="" if props.engine == "none" else props.engine,
                seamless=props.seamless,
                seamless_hipass=props.seamless_hipass,
                metallic_override=props.metallic_override,
                result_queue=result_queue,
                cancel_flag=cancel_flag,
                options=inputs["options"],
            )
            return thread

        if not self._start_task(
            context, label, tr(prefs, "progress_cancelling"), launch
        ):
            return {"CANCELLED"}
        return {"RUNNING_MODAL"}

    def _on_done(self, context, ok, result):
        prefs = _get_prefs(context)
        if not ok:
            return _report_cli_failure(self, prefs, result)

        self._scene.albedolizer.last_output_dir = self._out_dir
        total = len(self._batch_targets)
        succeeded = 0
        failures = []

        for obj, existing_material in self._batch_targets:
            try:
                _ = obj.name
                mat, created = node_builder.ensure_material(
                    obj, preferred=existing_material
                )
                try:
                    node_builder.build_pbr_nodes(
                        mat, result, self._out_dir, self._base_name,
                        wire_ao=self._wire_ao,
                    )
                except Exception:
                    if created:
                        _remove_created_material(mat)
                    raise
                succeeded += 1
            except Exception as exc:
                try:
                    name = obj.name
                except Exception:
                    name = "?"
                failures.append(f"{name}: {exc}")

        if failures:
            preview = "; ".join(failures[:3])
            if len(failures) > 3:
                preview += f"; +{len(failures) - 3}"
            if succeeded == 0:
                self.report(
                    {"ERROR"},
                    f"{tr(prefs, 'msg_batch_failed')}: {preview}",
                )
                return False
            self.report(
                {"WARNING"},
                f"{tr(prefs, 'msg_batch_partial')}: {succeeded}/{total} — {preview}",
            )
            return True

        self.report({"INFO"}, f"{tr(prefs, 'msg_batch_done')}: {succeeded} objects")
        return True


# ═══════════════════════════════════════════════════════════
#  CANCEL / OUTPUT / DONATE
# ═══════════════════════════════════════════════════════════
class ALBEDOLIZER_OT_cancel_generation(Operator):
    bl_idname = "albedolizer.cancel_generation"
    bl_label = "Cancel generation"
    bl_description = "Stop the running Albedolizer CLI process"

    def execute(self, context):
        prefs = _get_prefs(context)
        flag = _ACTIVE_CANCEL_FLAG
        if flag is None:
            self.report({"INFO"}, tr(prefs, "msg_nothing_to_cancel"))
            return {"CANCELLED"}
        flag.set()
        try:
            context.scene.albedolizer.progress_label = tr(prefs, "progress_cancelling")
        except Exception:
            pass
        self.report({"INFO"}, tr(prefs, "progress_cancelling"))
        _tag_redraw_all()
        return {"FINISHED"}


class ALBEDOLIZER_OT_open_output_folder(Operator):
    bl_idname = "albedolizer.open_output_folder"
    bl_label = "Open Output Folder"
    bl_description = "Open the PBR output folder in the system file browser"

    def execute(self, context):
        prefs = _get_prefs(context)
        props = context.scene.albedolizer

        folder = props.last_output_dir

        if (not folder or not os.path.isdir(folder)) and props.pending_albedo:
            albedo_path = _resolve_file(props.pending_albedo)
            albedo_dir = os.path.dirname(albedo_path)
            try:
                candidate = helpers.resolve_output_dir(
                    albedo_path, prefs.output_subfolder
                )
            except ValueError:
                candidate = ""
            if candidate and os.path.isdir(candidate):
                folder = candidate
            elif os.path.isdir(albedo_dir):
                folder = albedo_dir

        if not folder or not os.path.isdir(folder):
            self.report({"ERROR"}, tr(prefs, "msg_folder_missing"))
            return {"CANCELLED"}

        if _open_in_explorer(folder):
            self.report({"INFO"}, f"Opened: {folder}")
            return {"FINISHED"}

        self.report({"ERROR"}, f"Cannot open: {folder}")
        return {"CANCELLED"}


class ALBEDOLIZER_OT_show_donate(Operator):
    bl_idname = "albedolizer.show_donate"
    bl_label = "Support"
    bl_description = "Show donation wallets"

    def invoke(self, context, event):
        return context.window_manager.invoke_popup(self, width=440)

    def draw(self, context):
        prefs = _get_prefs(context)
        layout = self.layout

        layout.label(text=tr(prefs, "support_title"), icon="FUND")
        layout.separator()
        for line in tr(prefs, "support_text").split("\n"):
            layout.label(text=line)

        layout.separator()
        for wallet in WALLETS:
            row = layout.row(align=True)
            row.label(text=wallet["label"])
            sub = row.row(align=True)
            sub.label(text=wallet["address"])
            op = sub.operator("albedolizer.copy_wallet", text="", icon="COPYDOWN")
            op.address = wallet["address"]

        layout.separator()
        row = layout.row()
        row.operator("wm.url_open", text=tr(prefs, "github_btn"), icon="URL").url = GITHUB_URL
        row.operator("wm.url_open", text=tr(prefs, "itch_btn"), icon="URL").url = ITCH_URL

    def execute(self, context):
        return {"FINISHED"}


class ALBEDOLIZER_OT_copy_wallet(Operator):
    bl_idname = "albedolizer.copy_wallet"
    bl_label = "Copy wallet"

    address: StringProperty(default="")

    def execute(self, context):
        prefs = _get_prefs(context)
        try:
            context.window_manager.clipboard = self.address
            self.report({"INFO"}, tr(prefs, "support_copied"))
        except Exception as e:
            self.report({"ERROR"}, f"Clipboard error: {e}")
        return {"FINISHED"}


class ALBEDOLIZER_OT_open_github(Operator):
    bl_idname = "albedolizer.open_github"
    bl_label = "Open GitHub"

    def execute(self, context):
        bpy.ops.wm.url_open(url=GITHUB_URL)
        return {"FINISHED"}


class ALBEDOLIZER_OT_open_itch(Operator):
    bl_idname = "albedolizer.open_itch"
    bl_label = "Open itch.io"

    def execute(self, context):
        bpy.ops.wm.url_open(url=ITCH_URL)
        return {"FINISHED"}
