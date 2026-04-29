"""
Eva AI - Console Display
Colored terminal output for Eva's interface.
"""

import sys
import os

try:
    from colorama import init, Fore, Style
    init(autoreset=True)
except ImportError:
    class _Dummy:
        CYAN = YELLOW = GREEN = RED = MAGENTA = WHITE = BLUE = RESET = ""
        BRIGHT = DIM = RESET_ALL = ""
    Fore = _Dummy()
    Style = _Dummy()


def banner():
    art = f"""{Fore.CYAN}{Style.BRIGHT}
    ███████╗██╗   ██╗ █████╗
    ██╔════╝██║   ██║██╔══██╗
    █████╗  ██║   ██║███████║
    ██╔══╝  ╚██╗ ██╔╝██╔══██║
    ███████╗ ╚████╔╝ ██║  ██║
    ╚══════╝  ╚═══╝  ╚═╝  ╚═╝
    {Fore.WHITE}Your Personal AI Assistant
    {Style.DIM}Type 'help' for commands | Say "Eva" to activate voice
{Style.RESET_ALL}{"─" * 55}"""
    print(art)


def info(msg):
    print(f"{Fore.CYAN}[Eva] {Style.RESET_ALL}{msg}")


def success(msg):
    print(f"{Fore.GREEN}[OK] {Style.RESET_ALL}{msg}")


def warning(msg):
    print(f"{Fore.YELLOW}[!] {Style.RESET_ALL}{msg}")


def error(msg):
    print(f"{Fore.RED}[ERROR] {Style.RESET_ALL}{msg}")


def user_input(msg):
    print(f"{Fore.MAGENTA}[You] {Style.RESET_ALL}{msg}")


def thinking():
    print(f"{Fore.YELLOW}[Eva] {Style.DIM}Thinking...{Style.RESET_ALL}", end="\r")


def listening():
    print(f"{Fore.GREEN}[Eva] {Style.BRIGHT}Listening...{Style.RESET_ALL}", end="\r")


def wake_word_waiting():
    print(f"{Fore.BLUE}[Eva] {Style.DIM}Say 'Eva' to activate...{Style.RESET_ALL}", end="\r")


def transcription(text):
    print(f"{Fore.WHITE}[STT] {Style.BRIGHT}\"{text}\"{Style.RESET_ALL}")


def response(text):
    print(f"{Fore.CYAN}[Eva] {Style.RESET_ALL}{text}")


def command_exec(cmd):
    print(f"{Fore.YELLOW}[CMD] {Style.DIM}$ {cmd}{Style.RESET_ALL}")


def command_output(output):
    if output.strip():
        for line in output.strip().split("\n"):
            print(f"  {Style.DIM}{line}{Style.RESET_ALL}")


def api_status(status_dict):
    print(f"\n{Fore.CYAN}{'─' * 45}")
    print(f"  API Status:")
    print(f"{'─' * 45}{Style.RESET_ALL}")
    for provider, info_data in status_dict.items():
        if info_data["configured"]:
            remaining = info_data["remaining"]
            color = Fore.GREEN if remaining > 20 else Fore.YELLOW if remaining > 5 else Fore.RED
            print(f"  {provider:15s} {color}{remaining:4d} remaining{Style.RESET_ALL}")
        else:
            print(f"  {provider:15s} {Fore.RED}not configured{Style.RESET_ALL}")
    print(f"{Fore.CYAN}{'─' * 45}{Style.RESET_ALL}\n")


def prompt():
    try:
        return input(f"{Fore.GREEN}You > {Style.RESET_ALL}")
    except (EOFError, KeyboardInterrupt):
        return None


def countdown(seconds, label="Executing in"):
    for i in range(seconds, 0, -1):
        sys.stdout.write(f"\r{Fore.YELLOW}  {label} {i}s (press Enter to skip)...{Style.RESET_ALL}  ")
        sys.stdout.flush()
        import time
        time.sleep(1)
    sys.stdout.write("\r" + " " * 60 + "\r")
    sys.stdout.flush()
