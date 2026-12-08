# keep_awake — 창 없는 경량 절전 방지 도구  
<sub>2026-12-08  Jonghyun Park w/ Claude</sub>  
PC 가 Idle Timeout 으로 모던 스탠바이에 들어가 예약 작업이 밀리는 문제를 막는 Windows 전용 상주 스크립트. Win32 `SetThreadExecutionState` 로 "절전·화면 꺼짐 금지" 를 요청하고, 기본으로 **5초마다 2px 마우스 지글**(절대 좌표로 정확히 2px 이동, 방향을 번갈아 커서는 제자리 근처 ±2px 유지)을 보내 자리비움 판정도 막는다. 창 없음, 메모리 약 10MB.

**새 exe 실행이 막히는 PC 용으로 Python(ctypes) 단일 파일만 쓴다.** 별도 설치·exe·빌드가 없고, 이미 허용된 `python`/`pythonw` 로만 돌아간다(파이썬 예약 작업이 이미 도는 환경을 전제). 실행되는 순간 바로 지글이 켜져, 부팅/로그인 자동시작에 그대로 맞는다.

---

## 구성

| 파일 | 역할 |
|---|---|
| `keep_awake.py` | 본체. 표준 라이브러리 ctypes 만 사용 |
| `install_startup_py.bat` | 시작프로그램 바로가기 등록(pythonw + 스크립트) → 즉시 실행 |
| `uninstall_startup.bat` | 실행 중인 인스턴스 종료 + 자동시작(바로가기/작업) 제거 |
| `keep_awake.log` | 스크립트 옆에 생성. 시작/종료만 기록 (지글은 기록 안 함) |

`.bat` 는 cp949 콘솔에서 한글이 깨지므로 영문만 쓴다.

---

## 파일 올리기 (git pull 이 막힌 PC)

`git pull` 이 막히면 브라우저로 파일 하나만 내려받으면 된다.

1. 브라우저에서 이 레포 → `keep_awake.py` → **Raw** 화면에서 `Ctrl+S`. (릴리스의 Source code zip 을 받아도 된다.)
2. 폴더 하나에 저장. 예: `C:\Users\본인\keep_awake\keep_awake.py`.

(옵션을 bat 로 등록하고 싶으면 `install_startup_py.bat` 도 같은 방식으로 받아 같은 폴더에 둔다. 아래 작업 스케줄러 방법은 bat 없이 명령만으로도 된다.)

---

## 자동시작 등록

목표 = **매일 부팅(로그인) 때 자동으로 켜지기.** 두 방법 중 PC 정책에 맞는 쪽을 쓴다.

### A. 작업 스케줄러 (권장) — 이미 파이썬 예약 작업이 도는 PC

파이썬 작업이 작업 스케줄러로 이미 돌고 있으면 같은 방식이라 보안에 안 걸린다. cmd 에서:

```bat
where pythonw
schtasks /create /tn keep_awake /sc onlogon /tr "\"<위 pythonw 경로>\" \"C:\Users\본인\keep_awake\keep_awake.py\"" /f
```

- `/sc onlogon` = 로그인할 때마다(=매일 부팅 후) 창 없이 자동 실행.
- 재부팅 없이 지금 바로 테스트: `"<pythonw 경로>" "C:\Users\본인\keep_awake\keep_awake.py"`
- 끄기: `schtasks /delete /tn keep_awake /f` (실행 중인 것은 `"<pythonw>" keep_awake.py --stop`)

### B. 시작프로그램 폴더 — 작업 스케줄러가 막힐 때

```bat
git pull                 :: 또는 위 "파일 올리기" 로 받은 폴더에서
install_startup_py.bat   :: pythonw 찾기 → Startup 바로가기 → 지금 바로 실행
```

- `where pythonw.exe` 로 찾는다. PATH 에 없으면 안내대로 `set PYW=<pythonw 경로>` 후 재실행.
- bat 도 막히면 수동: `Win + R` → `shell:startup` → 새 바로가기 대상에 `"<pythonw 경로>" "<폴더>\keep_awake.py"`.

기존에 다른 절전 방지 도구를 시작프로그램에 등록해 뒀다면, 중복되지 않게 그 바로가기/작업은 제거한다.

---

## 동작 확인

```bat
tasklist /fi "imagename eq pythonw.exe"
```

- 목록에 `pythonw.exe` 가 보이면 실행 중. 스크립트 옆 `keep_awake.log` 에 `start` 줄도 남는다.
- 관리자 PowerShell: `powercfg /requests` → SYSTEM, DISPLAY 에 python 프로세스 표시.
- 다음날 System 로그에 밤사이 스탠바이 진입(Kernel-Power 506)이 없는지:
  ```powershell
  Get-WinEvent -FilterHashtable @{LogName='System'; ProviderName='Microsoft-Windows-Kernel-Power'; Id=506; StartTime=(Get-Date).Date.AddDays(-1)}
  ```
- 재부팅 후 자동 시작되고 `keep_awake.log` 에 `start` 가 바로 남는지.

---

## 옵션

```
pythonw.exe keep_awake.py [옵션]

  (없음)          절전·화면꺼짐 금지 + 5초마다 2px 지글, 종료할 때까지 유지
  --stop          실행 중인 인스턴스 종료
  --no-jiggle     마우스 지글 끄기 (SetThreadExecutionState 요청만)
  --no-display    화면은 꺼져도 됨 (시스템 절전만 금지)
  --interval N    지글 간격 N초 (기본 5)
  --until HH:MM   지정 시각까지만 유지 후 자동 종료 (이미 지난 시각이면 다음날)
  --help          안내 메시지 박스
```

- 기본값(간격 5초, 2px, 로그 on)은 `keep_awake.py` 상단 `사용자가 바꿔야 하는 부분` 상수. 픽셀 수는 상수로만 바꾼다(간격은 `--interval` 로도 가능). 바꾸면 재시작만 하면 된다.
- 중복 실행은 Named Mutex 로 막는다. 두 번째 실행은 조용히 종료되고 로그에만 남는다.
- `--stop` 은 Named Event 로 기존 인스턴스에 신호를 보낸다.
- 작업 스케줄러로 띄운 경우, SendInput(지글)은 로그인 세션에서만 전달된다. "사용자가 로그온할 때만 실행" 기본 작업이면 문제없다. 지글이 안 먹어도 `SetThreadExecutionState` 의 시스템 절전 금지는 세션과 무관하게 동작하므로, 예약 작업 밀림 방지라는 본래 목적은 유지된다(그 경우 `--no-jiggle` 로 지글만 꺼도 됨).

---

## 동작 원리

1. `SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED)` 를 1회 호출. 프로세스가 살아 있는 동안 절전·화면 끄기를 보류하고, 종료되면 자동 해제돼 전원 설정에 흔적이 남지 않는다.
2. `interval` 초마다 `SendInput` 으로 커서를 **절대 좌표**로 `JIGGLE_DELTA_PX` 만큼 이동한다(상대 이동과 달리 포인터 속도·가속에 영향받지 않아 화면에서 정확히 그만큼 움직인다). 다음 주기엔 반대 방향으로 되돌려 제자리 근처(±N px)를 유지하며, 주입 입력이라 Windows 의 마지막 입력 시각이 갱신돼 자리비움·화면 잠금 타이머가 리셋된다.
3. `--until` 이 있으면 남은 시간과 지글 간격 중 짧은 쪽으로 대기하다 시각 도달 시 종료.

**막을 수 없는 것**: 노트북 덮개 닫기·전원 버튼, 그룹 정책으로 강제되는 화면 잠금, 관리자 권한 창이 전면일 때의 입력 주입(그 주기만 건너뛰고 다음 주기에 재시도).
