# keep_awake.py
# 2026-12-08  Jonghyun Park w/ Claude
# updated: 2026-12-08 — 지글을 절대 좌표 이동으로 변경(상대 이동은 포인터 속도/가속에 곱해져
#   지정 픽셀보다 덜 움직였음). 매 주기 방향 교대로 ±JIGGLE_DELTA_PX 유지. 기본값 5초·2px 로 조정.
# v1.0 (2026-12-08): keep_awake.cs 와 같은 동작을 Python ctypes 로 — 새 exe 실행이 막힌 PC 용.
#   SetThreadExecutionState 절전 금지 + 5초마다 2px 마우스 지글(기본 켜짐). 표준 라이브러리만 사용.
#   옵션: --stop / --no-jiggle / --no-display / --interval N / --until HH:MM / --help
#
# 실행: pythonw.exe keep_awake.py [옵션]   (pythonw = 콘솔 창 없음. python.exe 로 돌리면 창이 떠 있음)
# 종료: pythonw.exe keep_awake.py --stop   (exe 버전과 같은 Named Event 를 쓰므로 서로 종료·중복 방지가 통함)

import ctypes
import ctypes.wintypes as wt
import datetime as dt
import os
import sys

# ════ 사용자가 바꿔야 하는 부분 ════
DEFAULT_JIGGLE_INTERVAL_SEC = 5      # 마우스 지글 간격(초). --interval N 으로 덮어씀
JIGGLE_DELTA_PX = 2                  # 이동 픽셀(절대좌표라 정확히 이 값만큼). 매 주기 방향 교대
LOG_ENABLED = True                   # 스크립트 옆 keep_awake.log 에 시작/종료만 기록

# ════ 내부 사용 ════
ES_CONTINUOUS = 0x80000000
ES_SYSTEM_REQUIRED = 0x00000001
ES_DISPLAY_REQUIRED = 0x00000002

INPUT_MOUSE = 0
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_ABSOLUTE = 0x8000
MOUSEEVENTF_VIRTUALDESK = 0x4000
SM_XVIRTUALSCREEN = 76
SM_YVIRTUALSCREEN = 77
SM_CXVIRTUALSCREEN = 78
SM_CYVIRTUALSCREEN = 79

MB_ICONINFORMATION = 0x40
MB_ICONERROR = 0x10

ERROR_ALREADY_EXISTS = 183
WAIT_OBJECT_0 = 0x00000000
WAIT_TIMEOUT = 0x00000102
INFINITE = 0xFFFFFFFF

# keep_awake.cs 와 동일한 이름 — exe/py 어느 쪽이 떠 있어도 중복 방지·--stop 이 통한다
MUTEX_NAME = "Local\\keep_awake_single_instance"
STOP_EVENT_NAME = "Local\\keep_awake_stop"

USAGE = (
    "pythonw.exe keep_awake.py [옵션]\n\n"
    "  (없음)          절전·화면꺼짐 금지 + 10초마다 1px 지글, 종료할 때까지 유지\n"
    "  --stop          실행 중인 인스턴스 종료\n"
    "  --no-jiggle     마우스 지글 끄기 (절전 금지 요청만)\n"
    "  --no-display    화면은 꺼져도 됨 (시스템 절전만 금지)\n"
    "  --interval N    지글 간격 N초 (기본 10)\n"
    "  --until HH:MM   지정 시각까지만 유지 후 자동 종료 (지났으면 다음날)\n"
    "  --help          이 안내"
)

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_PATH = os.path.join(SCRIPT_DIR, "keep_awake.log")


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wt.LONG),
        ("dy", wt.LONG),
        ("mouseData", wt.DWORD),
        ("dwFlags", wt.DWORD),
        ("time", wt.DWORD),
        ("dwExtraInfo", ctypes.c_void_p),   # ULONG_PTR
    ]


class _INPUT_UNION(ctypes.Union):
    # 실제 union 은 MOUSEINPUT/KEYBDINPUT/HARDWAREINPUT 이지만 MOUSEINPUT 이 가장 크므로 이것만으로 크기가 맞음
    _fields_ = [("mi", MOUSEINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wt.DWORD), ("u", _INPUT_UNION)]


def log(message):
    if not LOG_ENABLED:
        return
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S") + "  " + message + "\n")
    except OSError:
        pass   # 읽기 전용 폴더 등 — 로그 실패는 동작에 영향 없음


def msgbox(text, icon):
    ctypes.windll.user32.MessageBoxW(None, text, "keep_awake", icon)


def fail(text):
    msgbox(text, MB_ICONERROR)
    return 1


def parse_args(argv):
    """반환: (stop, jiggle, display, interval_sec, until(datetime|None)) 또는 오류 문자열"""
    stop, jiggle, display = False, True, True
    interval = DEFAULT_JIGGLE_INTERVAL_SEC
    until = None
    i = 0
    while i < len(argv):
        a = argv[i].lower()
        if a == "--stop":
            stop = True
        elif a == "--no-jiggle":
            jiggle = False
        elif a == "--no-display":
            display = False
        elif a == "--interval" and i + 1 < len(argv):
            i += 1
            try:
                interval = int(argv[i])
            except ValueError:
                interval = 0
            if interval < 1:
                return "--interval 값이 올바르지 않습니다: " + argv[i]
        elif a == "--until" and i + 1 < len(argv):
            i += 1
            try:
                t = dt.datetime.strptime(argv[i], "%H:%M").time()
            except ValueError:
                return "--until 은 HH:MM 형식입니다: " + argv[i]
            d = dt.datetime.combine(dt.date.today(), t)
            if d <= dt.datetime.now():
                d += dt.timedelta(days=1)
            until = d
        elif a in ("--help", "-h", "/?"):
            return "help"
        else:
            return "알 수 없는 인자: " + argv[i] + "\n\n" + USAGE
        i += 1
    return (stop, jiggle, display, interval, until)


def jiggle_once(user32, dx):
    # 절대 좌표 이동 — 포인터 속도/가속 설정에 영향받지 않아 화면에서 정확히 dx 픽셀 움직인다.
    # 주입 입력이라 유휴 타이머도 리셋된다. 다음 주기엔 반대 방향(-dx)이라 ±dx 범위를 유지.
    pt = wt.POINT()
    if not user32.GetCursorPos(ctypes.byref(pt)):
        return
    vx = user32.GetSystemMetrics(SM_XVIRTUALSCREEN)
    vy = user32.GetSystemMetrics(SM_YVIRTUALSCREEN)
    vw = user32.GetSystemMetrics(SM_CXVIRTUALSCREEN)
    vh = user32.GetSystemMetrics(SM_CYVIRTUALSCREEN)
    if vw <= 1 or vh <= 1:
        return
    tx = min(max(pt.x + dx, vx), vx + vw - 1)   # 화면 밖으로 안 나가게 클램프
    ty = pt.y
    nx = (tx - vx) * 65535 // (vw - 1)
    ny = (ty - vy) * 65535 // (vh - 1)
    inputs = (INPUT * 1)()
    inputs[0].type = INPUT_MOUSE
    inputs[0].u.mi.dx = nx
    inputs[0].u.mi.dy = ny
    inputs[0].u.mi.dwFlags = MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK
    # 관리자 권한 창·보안 데스크톱이 앞에 있으면 0 을 반환할 수 있음 — 다음 주기에 다시 시도하므로 무시
    user32.SendInput(1, inputs, ctypes.sizeof(INPUT))


def main(argv):
    parsed = parse_args(argv)
    if parsed == "help":
        msgbox(USAGE, MB_ICONINFORMATION)
        return 0
    if isinstance(parsed, str):
        return fail(parsed)
    stop, jiggle, display, interval, until = parsed

    kernel32 = ctypes.windll.kernel32
    user32 = ctypes.windll.user32
    kernel32.SetThreadExecutionState.restype = wt.DWORD
    kernel32.CreateEventW.restype = wt.HANDLE
    kernel32.CreateMutexW.restype = wt.HANDLE
    kernel32.WaitForSingleObject.argtypes = [wt.HANDLE, wt.DWORD]
    kernel32.WaitForSingleObject.restype = wt.DWORD
    user32.SendInput.argtypes = [wt.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
    user32.SendInput.restype = wt.UINT
    user32.GetCursorPos.argtypes = [ctypes.POINTER(wt.POINT)]
    user32.GetCursorPos.restype = wt.BOOL
    user32.GetSystemMetrics.argtypes = [ctypes.c_int]
    user32.GetSystemMetrics.restype = ctypes.c_int

    # ─── --stop: 실행 중인 인스턴스에 종료 신호 ───
    stop_event = kernel32.CreateEventW(None, True, False, STOP_EVENT_NAME)   # manual reset, 초기 non-signaled
    event_existed = (kernel32.GetLastError() == ERROR_ALREADY_EXISTS)
    if not stop_event:
        return fail("종료 이벤트를 만들 수 없습니다 (Win32 오류 %d)" % kernel32.GetLastError())
    if stop:
        if event_existed:
            kernel32.SetEvent(stop_event)
            log("stop: 종료 신호 전송")
        else:
            log("stop: 실행 중인 인스턴스 없음")
        kernel32.CloseHandle(stop_event)
        return 0

    # ─── 중복 실행 방지 ───
    mutex = kernel32.CreateMutexW(None, True, MUTEX_NAME)
    if kernel32.GetLastError() == ERROR_ALREADY_EXISTS:
        log("이미 실행 중 → 이번 실행은 종료")
        kernel32.CloseHandle(stop_event)
        if mutex:
            kernel32.CloseHandle(mutex)
        return 0

    # ─── 절전 금지 요청 (이 스레드가 살아 있는 동안 유지, 프로세스 종료 시 Windows 가 자동 해제) ───
    flags = ES_CONTINUOUS | ES_SYSTEM_REQUIRED | (ES_DISPLAY_REQUIRED if display else 0)
    if kernel32.SetThreadExecutionState(flags) == 0:
        log("SetThreadExecutionState 실패 (Win32 오류 %d)" % kernel32.GetLastError())

    log("start pid=%d display=%s jiggle=%s interval=%ds until=%s" % (
        os.getpid(), "on" if display else "off", "on" if jiggle else "off", interval,
        until.strftime("%Y-%m-%d %H:%M") if until else "-"))

    # ─── 대기 루프: stop 신호 / until 도달 / 지글 주기 ───
    reason = ""
    jiggle_dir = 1
    while True:
        wait_ms = interval * 1000 if jiggle else INFINITE
        if until is not None:
            remain_ms = (until - dt.datetime.now()).total_seconds() * 1000.0
            if remain_ms <= 0:
                reason = "until 도달"
                break
            if wait_ms == INFINITE or remain_ms < wait_ms:
                wait_ms = max(1, int(remain_ms))
        if kernel32.WaitForSingleObject(stop_event, wait_ms) == WAIT_OBJECT_0:
            reason = "stop 신호 수신"
            break
        if jiggle:
            jiggle_once(user32, JIGGLE_DELTA_PX * jiggle_dir)
            jiggle_dir = -jiggle_dir

    kernel32.SetThreadExecutionState(ES_CONTINUOUS)   # 요청 해제 (종료 시 자동이지만 명시)
    log("exit: " + reason)
    kernel32.ReleaseMutex(mutex)
    kernel32.CloseHandle(mutex)
    kernel32.CloseHandle(stop_event)
    return 0


if __name__ == "__main__":
    if sys.platform != "win32":
        sys.stderr.write("Windows 전용 스크립트입니다.\n")
        sys.exit(1)
    sys.exit(main(sys.argv[1:]))
