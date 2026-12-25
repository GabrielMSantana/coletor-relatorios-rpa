# Setup e controle do Chrome real (produção)
"""Abre o Chrome instalado na máquina e conecta o Playwright por CDP.

Por que Chrome real e não o Chromium do Playwright: o portal se comporta melhor
com o navegador "de verdade" e o processo roda como tarefa agendada no Windows.
Cuidados de operação:
- perfil temporário por execução (e limpeza dos que sobraram há mais de 24 h);
- porta de depuração livre escolhida na hora (permite execuções paralelas);
- Job Object do Windows com KILL_ON_JOB_CLOSE: se o Python morrer, o Chrome morre junto
  e não fica processo órfão preso no servidor.
"""
import atexit
import os
import shutil
import signal
import socket
import subprocess
import tempfile
import time
from types import FrameType
from typing import Any

from playwright.sync_api import sync_playwright

from src.config.settings import CHROME_PATH, HEADLESS
from src.infrastructure.browser.login_portal import NavegadorComLoginPortal
from src.interfaces.inavegador import CredenciaisInvalidasError  # noqa: F401  (reexportado)
from src.utils.log_utils import obter_logger

log = obter_logger()

# Perfil mais novo que isso pode ser de outra execução em andamento
IDADE_MINIMA_PERFIL_ORFAO_S = 24 * 60 * 60


class Navegador(NavegadorComLoginPortal):
    def __init__(self) -> None:
        self.playwright: Any = None
        self.browser: Any = None
        self.context: Any = None
        self.page: Any = None
        self.chrome_process: subprocess.Popen[bytes] | None = None
        self.user_data_dir: str | None = None
        self._job_handle: Any = None
        self.headless = False
        self._diretorio_perfis = os.path.join(tempfile.gettempdir(), "ColetorRelatorios")
        atexit.register(self.encerrar)
        signal.signal(signal.SIGINT, self._handle_sigint)
        signal.signal(signal.SIGTERM, self._handle_sigint)

    def _handle_sigint(self, signum: int, frame: FrameType | None) -> None:
        self.encerrar()
        raise KeyboardInterrupt

    def iniciar(self, diretorio_download: str) -> Any:
        os.makedirs(diretorio_download, exist_ok=True)
        self.playwright = sync_playwright().start()
        chrome_path = self._encontrar_chrome()
        self._limpar_perfis_antigos()
        os.makedirs(self._diretorio_perfis, exist_ok=True)
        self.user_data_dir = tempfile.mkdtemp(prefix="playwright_profile_", dir=self._diretorio_perfis)
        port = self._proxima_porta_livre(9222)
        self.headless = HEADLESS
        args = [
            chrome_path,
            f"--remote-debugging-port={port}",
            f"--user-data-dir={self.user_data_dir}",
            "--profile-directory=Default",
            "--start-maximized",
            "--no-first-run",
            "--no-default-browser-check",
        ]
        if self.headless:
            args.append("--headless=new")
            args.append("--window-size=1920,1080")
        self.chrome_process = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self._associar_job_kill_on_close(self.chrome_process.pid)
        self._aguardar_cdp(port)
        self.browser = self.playwright.chromium.connect_over_cdp(f"http://127.0.0.1:{port}")
        self.context = self.browser.contexts[0]
        self.page = self.context.new_page()
        self.page.bring_to_front()
        if self.headless:
            self.page.set_viewport_size({"width": 1920, "height": 1080})
        return self.page

    def _encontrar_chrome(self) -> str:
        candidatos = [
            CHROME_PATH,
            os.path.join(os.environ.get("PROGRAMFILES", r"C:\Program Files"), "Google", "Chrome", "Application", "chrome.exe"),
            os.path.join(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)"), "Google", "Chrome", "Application", "chrome.exe"),
        ]
        for caminho in candidatos:
            if caminho and os.path.isfile(caminho):
                return caminho
        raise FileNotFoundError("Chrome nao encontrado. Defina CHROME_PATH.")

    def _proxima_porta_livre(self, porta_inicial: int) -> int:
        porta = porta_inicial
        while porta < porta_inicial + 50:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                if sock.connect_ex(("127.0.0.1", porta)) != 0:
                    return porta
            porta += 1
        raise RuntimeError("Nenhuma porta livre para CDP.")

    def _aguardar_cdp(self, porta: int, timeout: float = 10) -> None:
        limite = time.time() + timeout
        while time.time() < limite:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                if sock.connect_ex(("127.0.0.1", porta)) == 0:
                    return
            time.sleep(0.2)
        raise RuntimeError("CDP nao respondeu a tempo.")

    def _associar_job_kill_on_close(self, pid: int) -> None:
        if os.name != "nt":
            return
        try:
            import ctypes
            import ctypes.wintypes as wintypes

            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)  # type: ignore[attr-defined]

            JobObjectExtendedLimitInformation = 9
            JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x00002000

            class JOBOBJECT_BASIC_LIMIT_INFORMATION(ctypes.Structure):
                _fields_ = [
                    ("PerProcessUserTimeLimit", wintypes.LARGE_INTEGER),
                    ("PerJobUserTimeLimit", wintypes.LARGE_INTEGER),
                    ("LimitFlags", wintypes.DWORD),
                    ("MinimumWorkingSetSize", ctypes.c_size_t),
                    ("MaximumWorkingSetSize", ctypes.c_size_t),
                    ("ActiveProcessLimit", wintypes.DWORD),
                    ("Affinity", ctypes.c_size_t),
                    ("PriorityClass", wintypes.DWORD),
                    ("SchedulingClass", wintypes.DWORD),
                ]

            class IO_COUNTERS(ctypes.Structure):
                _fields_ = [
                    ("ReadOperationCount", wintypes.ULARGE_INTEGER),
                    ("WriteOperationCount", wintypes.ULARGE_INTEGER),
                    ("OtherOperationCount", wintypes.ULARGE_INTEGER),
                    ("ReadTransferCount", wintypes.ULARGE_INTEGER),
                    ("WriteTransferCount", wintypes.ULARGE_INTEGER),
                    ("OtherTransferCount", wintypes.ULARGE_INTEGER),
                ]

            class JOBOBJECT_EXTENDED_LIMIT_INFORMATION(ctypes.Structure):
                _fields_ = [
                    ("BasicLimitInformation", JOBOBJECT_BASIC_LIMIT_INFORMATION),
                    ("IoInfo", IO_COUNTERS),
                    ("ProcessMemoryLimit", ctypes.c_size_t),
                    ("JobMemoryLimit", ctypes.c_size_t),
                    ("PeakProcessMemoryUsed", ctypes.c_size_t),
                    ("PeakJobMemoryUsed", ctypes.c_size_t),
                ]

            CreateJobObjectW = kernel32.CreateJobObjectW
            CreateJobObjectW.restype = wintypes.HANDLE
            CreateJobObjectW.argtypes = [wintypes.LPVOID, wintypes.LPCWSTR]

            SetInformationJobObject = kernel32.SetInformationJobObject
            SetInformationJobObject.restype = wintypes.BOOL
            SetInformationJobObject.argtypes = [
                wintypes.HANDLE,
                wintypes.INT,
                wintypes.LPVOID,
                wintypes.DWORD,
            ]

            OpenProcess = kernel32.OpenProcess
            OpenProcess.restype = wintypes.HANDLE
            OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]

            AssignProcessToJobObject = kernel32.AssignProcessToJobObject
            AssignProcessToJobObject.restype = wintypes.BOOL
            AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]

            CloseHandle = kernel32.CloseHandle
            CloseHandle.restype = wintypes.BOOL
            CloseHandle.argtypes = [wintypes.HANDLE]

            PROCESS_ALL_ACCESS = 0x1F0FFF

            job = CreateJobObjectW(None, None)
            if not job:
                return

            info = JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
            info.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            if not SetInformationJobObject(
                job,
                JobObjectExtendedLimitInformation,
                ctypes.byref(info),
                ctypes.sizeof(info),
            ):
                CloseHandle(job)
                return

            process_handle = OpenProcess(PROCESS_ALL_ACCESS, False, pid)
            if process_handle:
                AssignProcessToJobObject(job, process_handle)
                CloseHandle(process_handle)

            self._job_handle = job
        except Exception:
            self._job_handle = None

    def _limpar_perfis_antigos(self) -> None:
        try:
            diretorios = []
            if os.path.isdir(os.getcwd()):
                diretorios.append(os.getcwd())
            if os.path.isdir(self._diretorio_perfis):
                diretorios.append(self._diretorio_perfis)

            for diretorio in diretorios:
                for nome in os.listdir(diretorio):
                    if nome.startswith("playwright_profile_"):
                        caminho = os.path.join(diretorio, nome)
                        idade_s = time.time() - os.path.getmtime(caminho)
                        if os.path.isdir(caminho) and idade_s > IDADE_MINIMA_PERFIL_ORFAO_S:
                            shutil.rmtree(caminho, ignore_errors=True)
        except OSError:
            pass

    def encerrar(self) -> None:
        try:
            if self.context:
                self.context.close()
            if self.browser:
                self.browser.close()
            if self.chrome_process:
                self.chrome_process.terminate()
                try:
                    self.chrome_process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    self.chrome_process.kill()
            if self.user_data_dir and os.path.isdir(self.user_data_dir):
                shutil.rmtree(self.user_data_dir, ignore_errors=True)
            if self._job_handle:
                try:
                    import ctypes

                    ctypes.WinDLL("kernel32", use_last_error=True).CloseHandle(self._job_handle)  # type: ignore[attr-defined]
                except Exception:
                    pass
            if self.playwright:
                self.playwright.stop()
        except Exception as e:
            log.error(f"Erro ao encerrar navegador: {e}")
        finally:
            self.playwright = None
            self.browser = None
            self.context = None
            self.page = None
            self.chrome_process = None
            self.user_data_dir = None
            self._job_handle = None
