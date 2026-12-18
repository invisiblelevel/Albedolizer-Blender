import collections
import json
import os
import queue
import signal
import subprocess
import tempfile
import threading
import time


CLI_TIMEOUT = 600
CREATE_NO_WINDOW = 0x08000000
CANCEL_MESSAGE = "Cancelled by user"

_POLL_INTERVAL = 0.1
_ADVANCED_FLOAT_FLAGS = {
    "height_blur": "--height-blur",
    "normal_strength": "--normal-strength",
    "normal_smooth": "--normal-smooth",
    "normal_high_pass": "--normal-high-pass",
    "normal_threshold": "--normal-threshold",
    "ao_radius": "--ao-radius",
    "ao_intensity": "--ao-intensity",
    "rough_base": "--rough-base",
    "rough_var": "--rough-var",
    "rough_detail": "--rough-detail",
}


def _platform_process_kwargs():
    if os.name == "nt":
        return {"creationflags": CREATE_NO_WINDOW}
    # A separate process group lets us stop the whole CLI process tree.
    return {"start_new_session": True}


def _run(cmd, timeout):
    try:
        return subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            encoding="utf-8",
            errors="replace",
            **_platform_process_kwargs(),
        )
    except FileNotFoundError:
        raise RuntimeError(f"Executable not found: {cmd[0]}")
    except PermissionError as e:
        raise RuntimeError(f"Permission denied (antivirus?): {e}")
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"CLI timeout after {timeout}s")
    except OSError as e:
        raise RuntimeError(f"OS error: {e}")


def check_cli(cli_path):
    if not cli_path or not os.path.isfile(cli_path):
        return False, f"CLI not found: {cli_path}"

    try:
        result = _run([cli_path, "--version"], timeout=10)
        if result.returncode == 0:
            version = result.stdout.strip() or result.stderr.strip()
            return True, version or "Albedolizer CLI"
        return False, f"CLI returned code {result.returncode}"
    except Exception as e:
        return False, f"{type(e).__name__}: {e}"


def _as_csv(value):
    if isinstance(value, (list, tuple)):
        return ",".join(str(item) for item in value if item)
    return str(value or "").strip()


def _build_cmd(cli_path, albedo_path, output_dir, preset, correct_mode,
               ai_model, maps_string, engine, seamless, seamless_hipass,
               report_path, metallic_override="preset", options=None):
    """Build the CLI command. Extra generation options live in ``options``."""
    options = options or {}
    cmd = [
        cli_path,
        "-i", albedo_path,
        "-o", output_dir,
        "--preset", preset,
        "--maps", maps_string,
        "--json-report", report_path,
    ]

    if correct_mode == "none":
        cmd += ["--correct", "none"]
    elif correct_mode == "ai":
        cmd += ["--correct", "ai", "--ai-model", ai_model]
    elif correct_mode == "math":
        cmd += ["--correct", "math"]

    # Without this flag the CLI uses the corrected pixels for derived maps but
    # never saves them, so the material would still show the uncorrected image.
    if options.get("corrected_albedo") and correct_mode in ("ai", "math"):
        cmd.append("--corrected-albedo")

    if seamless:
        cmd.append("--seamless")
        if not seamless_hipass:
            cmd.append("--seamless-no-hipass")

    if metallic_override == "black":
        cmd += ["--metallic", "black"]
    elif metallic_override == "white":
        cmd += ["--metallic", "white"]
    elif metallic_override == "custom":
        metallic_map = options.get("metallic_map", "")
        if not metallic_map:
            raise ValueError("Custom metallic mode requires a metallic map")
        cmd += ["--metallic", "custom", "--metallic-map", metallic_map]

    roughness_map = options.get("roughness_map", "")
    if roughness_map:
        cmd += ["--roughness", "custom", "--roughness-map", roughness_map]

    for key, flag in _ADVANCED_FLOAT_FLAGS.items():
        value = options.get(key)
        if value is not None:
            cmd += [flag, str(value)]

    bit_8 = _as_csv(options.get("bit_8"))
    bit_16 = _as_csv(options.get("bit_16"))
    if bit_8:
        cmd += ["--bit-8", bit_8]
    if bit_16:
        cmd += ["--bit-16", bit_16]

    normal_format = options.get("normal_format")
    if normal_format in ("opengl", "directx"):
        cmd += ["--normal-format", normal_format]

    cmd.append("--pbr")

    if engine and engine != "none":
        cmd += ["--engine", engine]

    return cmd


def _make_report_path():
    fd, path = tempfile.mkstemp(prefix="albedolizer_report_", suffix=".json")
    os.close(fd)
    return path


def _remove_quietly(path):
    if not path:
        return
    try:
        os.remove(path)
    except OSError:
        pass


def _read_report(path):
    with open(path, "r", encoding="utf-8") as handle:
        report = json.load(handle)
    if not isinstance(report, dict):
        raise ValueError("The CLI report is not a JSON object")
    return report


def _report_error(report, fallback="Unknown CLI error"):
    if not isinstance(report, dict):
        return fallback
    message = report.get("message") or report.get("error") or fallback
    return str(message)


def _tail_text(tail, limit=600):
    text = "\n".join(tail).strip()
    if len(text) > limit:
        text = "..." + text[-limit:]
    return text


def _spawn(cmd):
    return subprocess.Popen(
        cmd,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        # Merge stderr into stdout: this prevents a full stderr pipe from
        # deadlocking the CLI while still letting us show the final lines.
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
        **_platform_process_kwargs(),
    )


def _kill_process_tree(proc):
    if proc is None:
        return

    if os.name == "nt":
        try:
            subprocess.run(
                ["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=CREATE_NO_WINDOW,
                timeout=10,
            )
        except Exception:
            pass
    else:
        try:
            # start_new_session made the child a process-group leader.
            os.killpg(proc.pid, signal.SIGKILL)
        except Exception:
            pass

    if proc.poll() is None:
        try:
            proc.kill()
        except OSError:
            pass
        try:
            proc.wait(timeout=10)
        except Exception:
            pass


def _parse_progress(line):
    if not line.startswith("PROGRESS:"):
        return None
    payload = line[len("PROGRESS:"):]
    parts = payload.split(":", 1)
    try:
        pct = int(parts[0])
    except (ValueError, IndexError):
        return None
    stage = parts[1].strip() if len(parts) > 1 else ""
    return max(0, min(100, pct)), stage


def _stream_process(proc, timeout, progress_callback=None, cancel_flag=None):
    """Read process output while enforcing timeouts and cancellation.

    ``for line in proc.stdout`` blocks until output arrives, so a CLI that is
    stuck or produces nothing would ignore both timeout and cancel. A small
    reader thread feeds a queue while this function polls the deadline and the
    cancel flag.
    """
    line_queue = queue.Queue()

    def reader():
        try:
            for line in iter(proc.stdout.readline, ""):
                line_queue.put(line)
        except Exception as exc:  # pragma: no cover - defensive platform path
            line_queue.put(exc)
        finally:
            try:
                proc.stdout.close()
            except Exception:
                pass
            line_queue.put(None)

    reader_thread = threading.Thread(target=reader, daemon=True)
    reader_thread.start()

    tail = collections.deque(maxlen=30)
    started = time.monotonic()
    status = None
    reader_error = None

    while True:
        if cancel_flag is not None and cancel_flag.is_set():
            status = "cancelled"
            _kill_process_tree(proc)
            break
        if timeout is not None and time.monotonic() - started >= timeout:
            status = "timeout"
            _kill_process_tree(proc)
            break

        try:
            item = line_queue.get(timeout=_POLL_INTERVAL)
        except queue.Empty:
            if proc.poll() is not None and not reader_thread.is_alive():
                break
            continue

        if item is None:
            break
        if isinstance(item, BaseException):
            reader_error = item
            status = "read_error"
            _kill_process_tree(proc)
            break

        line = item.rstrip("\r\n")
        progress = _parse_progress(line)
        if progress is not None:
            if progress_callback:
                try:
                    progress_callback(*progress)
                except Exception as exc:
                    tail.append(f"Progress callback error: {exc}")
        elif line:
            tail.append(line)

    if status is None:
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            status = "timeout"
            _kill_process_tree(proc)

    return {
        "status": status or "completed",
        "returncode": proc.poll(),
        "tail": list(tail),
        "error": reader_error,
    }


def _execute(cli_path, albedo_path, output_dir, preset, correct_mode,
             ai_model, maps_string, engine, seamless, seamless_hipass,
             metallic_override="preset", timeout=CLI_TIMEOUT,
             progress_callback=None, cancel_flag=None, options=None):
    if not os.path.isfile(albedo_path):
        return False, f"Albedo not found: {albedo_path}"

    try:
        os.makedirs(output_dir, exist_ok=True)
    except OSError as e:
        return False, f"Cannot create output dir: {e}"

    report_path = None
    try:
        report_path = _make_report_path()
        try:
            cmd = _build_cmd(
                cli_path, albedo_path, output_dir, preset, correct_mode,
                ai_model, maps_string, engine, seamless, seamless_hipass,
                report_path, metallic_override, options=options,
            )
        except (TypeError, ValueError) as e:
            return False, str(e)

        try:
            proc = _spawn(cmd)
        except FileNotFoundError:
            return False, f"Executable not found: {cli_path}"
        except PermissionError as e:
            return False, f"Permission denied (antivirus?): {e}"
        except OSError as e:
            return False, f"OS error: {e}"

        outcome = _stream_process(
            proc, timeout=timeout,
            progress_callback=progress_callback,
            cancel_flag=cancel_flag,
        )
        status = outcome["status"]
        tail = _tail_text(outcome["tail"])

        if status == "cancelled":
            return False, CANCEL_MESSAGE
        if status == "timeout":
            return False, f"CLI timeout after {timeout}s"
        if status == "read_error":
            return False, f"CLI output error: {outcome['error']}"

        report = None
        report_parse_error = ""
        if os.path.isfile(report_path) and os.path.getsize(report_path) > 0:
            try:
                report = _read_report(report_path)
            except Exception as e:
                report_parse_error = f"Report parse error: {e}"

        returncode = outcome["returncode"]
        if returncode != 0:
            detail = _report_error(report, "") if report else (report_parse_error or tail)
            return False, f"CLI exit {returncode}: {detail or 'no error details'}"

        if report is None:
            return False, report_parse_error or "CLI completed without a JSON report"
        if not report.get("ok"):
            return False, _report_error(report)

        return True, report
    finally:
        _remove_quietly(report_path)


def run_generate(cli_path, albedo_path, output_dir, preset,
                 correct_mode, ai_model, maps_string, engine="",
                 seamless=False, seamless_hipass=True,
                 metallic_override="preset",
                 timeout=CLI_TIMEOUT, progress_callback=None,
                 options=None, cancel_flag=None):
    """Synchronous generation, useful from scripts and tests."""
    return _execute(
        cli_path, albedo_path, output_dir, preset, correct_mode, ai_model,
        maps_string, engine, seamless, seamless_hipass, metallic_override,
        timeout, progress_callback, cancel_flag, options,
    )


def run_generate_async(cli_path, albedo_path, output_dir, preset,
                       correct_mode, ai_model, maps_string, engine="",
                       seamless=False, seamless_hipass=True,
                       metallic_override="preset",
                       timeout=CLI_TIMEOUT, result_queue=None,
                       cancel_flag=None, options=None):
    """Run the CLI in a daemon thread.

    The queue receives ``("progress", pct, stage)`` messages and exactly one
    final ``("done", ok, report_or_error)`` message.
    """
    if result_queue is None:
        result_queue = queue.Queue()

    def worker():
        try:
            ok, result = _execute(
                cli_path, albedo_path, output_dir, preset, correct_mode,
                ai_model, maps_string, engine, seamless, seamless_hipass,
                metallic_override, timeout,
                lambda pct, stage: result_queue.put(("progress", pct, stage)),
                cancel_flag, options,
            )
        except Exception as exc:  # always report completion to the modal timer
            ok, result = False, f"{type(exc).__name__}: {exc}"
        result_queue.put(("done", ok, result))

    thread = threading.Thread(target=worker, daemon=True)
    thread.start()
    return thread, result_queue
