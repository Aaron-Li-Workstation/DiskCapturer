# -*- coding: gbk -*-
import subprocess
import re
import sys
import ctypes
import os

_current_process = None
_cancelled = False

def getverinfo():
    return {
        "Channel": "Pre",
        "Ver": "Pre CN_1.2",
        "VerCode": "CN120",
        "VerNote": ""    # 留空
    }

def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except:
        return False

def run_as_admin():
    if is_admin():
        return True
    script = os.path.abspath(sys.argv[0])
    params = ' '.join([f'"{arg}"' for arg in sys.argv[1:]])
    ret = ctypes.windll.shell32.ShellExecuteW(
        None, "runas", sys.executable, f'"{script}" {params}', None, 1
    )
    if ret <= 32:
        print("提权失败，请手动以管理员身份运行")
        return False
    return False

def stop_current_process():
    global _current_process, _cancelled
    if _current_process:
        _cancelled = True
        try:
            _current_process.terminate()
        except:
            pass

def create_media(from_path, to_path, image_name="", compress="max", verify=True, progress_callback=None):
    if not is_admin():
        print("不是管理员，即将请求管理员权限")
        if not run_as_admin():
            print("请求失败，可能本用户不是管理员。")
            return False, "admin_failed"

    if not to_path.lower().endswith(".wim"):
        to_path += ".wim"

    from_path = os.path.normpath(from_path)
    to_path = os.path.normpath(to_path)

    cmd = [
        "Dism",
        "/Capture-Image",
        f"/ImageFile:{to_path}",
        f"/CaptureDir:{from_path}",
        "/EA"
    ]

    # 映像名称
    if image_name:
        cmd.append(f"/Name:{image_name}")
    else:
        # 若为空，DISM 需要 Name 参数，否则报错，故强制设一个默认名
        cmd.append("/Name:DefaultImage")

    if compress and compress.lower() in ("max", "fast", "none"):
        cmd.append(f"/Compress:{compress.lower()}")

    if verify:
        cmd.append("/Verify")

    print("Will run:", " ".join(cmd))
    return run_progress(cmd, progress_callback=progress_callback)

def run_progress(command_args, progress_callback=None):
    global _current_process, _cancelled
    _cancelled = False
    _current_process = None

    if isinstance(command_args, str):
        import shlex
        command_args = shlex.split(command_args)

    process = subprocess.Popen(
        command_args,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        bufsize=0
    )
    _current_process = process

    pattern = re.compile(rb'(\d+\.?\d*)%')
    last_progress = -1.0

    try:
        for raw_line in iter(process.stdout.readline, b''):
            try:
                utf8_bytes = raw_line.decode('gbk').encode('utf-8')
            except UnicodeDecodeError:
                utf8_bytes = raw_line.decode('gbk', errors='replace').encode('utf-8')
            sys.stdout.buffer.write(utf8_bytes)
            sys.stdout.buffer.flush()

            match = pattern.search(raw_line)
            if match:
                pct = float(match.group(1))
                if 0 <= pct <= 100 and abs(pct - last_progress) > 0.01:
                    last_progress = pct
                    if progress_callback:
                        progress_callback(pct / 100.0)
    except Exception:
        pass
    finally:
        _current_process = None

    returncode = process.wait()
    if _cancelled:
        return False, "cancelled"
    else:
        return returncode == 0, "success" if returncode == 0 else "failed"