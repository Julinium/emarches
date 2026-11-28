import csv
import os
import random
import re
import time
import traceback
import unicodedata
import shutil
import sys
import subprocess
import pytz
import socket
import platform
from pathlib import Path

from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from user_agents import parse

from scraper import constants as C


def printMessage(level='---', raiser='---', message='!!! Empty Message !!!', before=0, after=0):
    """
    # Synopsis:
    Prints a message to the stdout, tagged with a level and current datetime.

    # Params:
        # level:    Level of the message.
        # raiser:   Module or Function raising the message.
        # message:  Text to print.
        # before: Empty lines to print before the message.
        # after: Empty lines to print after the message.

    # Return: nothing
    """

    prefix = f'{before * "\n"}' if before > 0 else ""
    suffix = f'{after * "\n"}' if after > 0 else ""
    printout = False
    if level in C.LOGS_LEVELS: 
        if C.LOGS_LEVELS[level] >= C.VERBOSITY:
            printout = True
    else:
        printout = True

    if printout:
        print(f'{prefix}[{datetime.now(timezone.utc).strftime(C.LOG_TIME_FORMAT)}][{level}][{raiser}] {message}{suffix}')


def getAmount(texte: str) -> Decimal:
    """
    Converts a string containing a monetary amount to a Decimal.

    Args:
        texte: The text containing the amount (e.g., "1,234.56 DH", "123,123,45").

    Returns:
        Decimal: The parsed monetary value.
        Decimal('0'): For empty strings, "-", or "--".
        Decimal('-1'): If conversion fails.
    """
    if not texte or texte.strip() == "" or texte == "-":
        return Decimal('0')
    if "--" in texte:
        return Decimal('0')

    try:
        f = texte.strip().replace("\u202f", "").replace("\u00a0", "").replace(" ", "")
        f = f.replace("DH", "").replace("MAD", "").replace("TTC", "")

        if "/" in f:
            f = f.split("/")[0]
        if "par" in f:
            f = f.split("par")[0]

        if "," in f and "." in f:
            parts = f.rsplit(",", 1) if f.rfind(",") > f.rfind(".") else f.rsplit(".", 1)
            f = "".join(parts[0].replace(",", "").replace(".", "") + "." + parts[1])
        elif "," in f:
            parts = f.rsplit(",", 1)
            f = parts[0].replace(",", "") + "." + parts[1] if len(parts) == 2 else f.replace(",", ".")
        elif "." in f:
            parts = f.rsplit(".", 1)
            f = parts[0].replace(".", "") + "." + parts[1] if len(parts) == 2 else f

        return Decimal(f.strip())
    except (InvalidOperation, ValueError):
        printMessage('ERROR', 'h.getAmount', f'Could not get Amount from "{texte}". Set to 0')
        traceback.print_exc()
        return Decimal('0')


def text2Alphanum(text, allCapps=True, dash='-', minLen=8, firstAlpha='M', fillerChar='0'):
    printMessage('TRACE', 'h.text2Alphanum', f'Cleanung file name from: {text}.')
    normalized = unicodedata.normalize('NFKD', text).encode('ASCII', 'ignore').decode()
    cleaned = re.sub(r'[^A-Za-z0-9]', '-', normalized)
    cleaned = re.sub(r'-+', '-', cleaned)
    cleaned = cleaned.strip('-')
    cleaned = cleaned.upper()
    if len(cleaned) < minLen:
        cleaned = cleaned.ljust(minLen, fillerChar)
    if not cleaned[0].isalpha():
        cleaned = firstAlpha + cleaned[1:]
    printMessage('TRACE', 'h.text2Alphanum', f'Cleaned file name: {cleaned}.')
    return cleaned


def getDateTime(datetime_str):
    """
    # Synopsis:
    Extracts a datetime object from a string.

    # Params:
        # datetime_str: The string containing the datetime.
        Accepted formats: '19/09/2031 13:55' or '19/09/2031' or 'Mar 19 Sep 2031 13:55'

    # Return: None or a datetime object. Time may be set to 00:00 if not present.

    """

    rabat_tz = pytz.timezone("Africa/Casablanca")

    if len(datetime_str) == 16:
        naive_dt = datetime.strptime(datetime_str, '%d/%m/%Y %H:%M')
        return rabat_tz.localize(naive_dt)
    if len(datetime_str) == 10:
        return datetime.strptime(datetime_str, '%d/%m/%Y').date()
    if len(datetime_str) >= 17:
        months_map = {
                'Jan': 'Jan', 
                'Fév': 'Feb', 
                'Mar': 'Mar',
                'Avr': 'Apr',
                'Mai': 'May', 
                'Juin': 'Jun', 
                'Juil': 'Jul', 
                'Aoû': 'Aug', 
                'Sep': 'Sep', 
                'Oct': 'Oct', 
                'Nov': 'Nov', 
                'Dec': 'Dec',
            }
        parts = datetime_str[4:].split()
        if len(parts) > 1:
            parts[1] = months_map.get(parts[1], parts[1])
            cons_deadline = " ".join(parts)
            naive_dt = datetime.strptime(cons_deadline, '%d %b %Y %H:%M')
        return rabat_tz.localize(naive_dt)

    return None


def getDriver(url=''):
    """
    # Synopsis:
        Opens a web browser page, goes to the portal website and submits search form.
    # Params:
        url: The address to retrieve before returning. 
    # Return:
        None or the opened browser page. That is an instance of webdriver.
    """

    printMessage('DEBUG', 'h.getDriver', 'Setting up options for Chromium browser ...\n')
    options = webdriver.ChromeOptions()
    printMessage('DEBUG', 'h.getDriver', f'\tSetting headless mode to {C.HEADLESS_MODE}')

    # Handle platforms unsupported by Selenium Manager (like FreeBSD)
    service = None
    if sys.platform.startswith("freebsd"):
        chrome_bin = shutil.which("chrome")
        chromedriver_bin = shutil.which("chromedriver")
        if chrome_bin:
            options.binary_location = chrome_bin
        if chromedriver_bin:
            service = Service(executable_path=chromedriver_bin)
    
    if C.HEADLESS_MODE or not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        options.add_argument('--headless')

    options.timeouts = {'pageLoad': C.LOADING_TIMEOUT, 'implicit': 60000}
    options.add_argument("--window-size=1920,1080")
    printMessage('DEBUG', 'h.getDriver', 'Launching instance of Chromium browser ...\n')

    if service:
        driver = webdriver.Chrome(service=service, options=options)
    else:
        driver = webdriver.Chrome(options=options)
        
    if url == '' or url == None:
        printMessage('DEBUG', 'h.getDriver', 'Returning a driver with an empty url.\n')
        return driver
    printMessage('DEBUG', 'h.getDriver', f'Loading web address to driver ...')

    # Force a random User Agent to avoid 'HeadlessChrome' string in case '--headless' option is used.
    rua = getUa()
    driver.execute_cdp_cmd("Network.setUserAgentOverride", {
        "userAgent": rua
    })
    printMessage('DEBUG', 'h.getDriver', f'Selected UA: {humanUA(rua)}')

    try:
        driver.get(url)
        printMessage('DEBUG', 'h.getDriver', 'Chromium driver instance is setup and ready.')
    except:
        printMessage('ERROR', 'h.getDriver', 'Could not load address to Chromium driver.')
        traceback.print_exc()
    return driver


def importLinks(file=f'{C.SELENO_DIR}/exports/links.csv'):
    """
    # Synopsis:
        Imports a list of links from csv file.
    # Params:
        file: The file containing the links. 
    # Return:
        Links: List of the links contained in the file.
    """
    printMessage('INFO', 'h.importLinks', f'Importing links from file {file.replace(C.SELENO_DIR, "")}\n')
    links = []
    try:
        with open(file, newline='') as csvfile:
            reader = csv.reader(csvfile)
            for row in reader:
                links.append(row)
    except:
        printMessage('ERROR', 'h.importLinks', f'Exception while importing links from file:\n')
        traceback.print_exc()
    printMessage('INFO', 'h.importLinks', f'Imported {len(links)} links from file.\n')
    
    return links


def printBanner():
    aski = """
    ##############################
    ##                          ##
    ##    77777  77777  77777   ##
    ##      77     77     77    ##
    ##     77     77     77     ##
    ##    77     77     77      ##
    ##                          ##
    ##############################
    ##   ©2025 - MODE-777.COM   ##
    ############################## 
    """
    print(aski)


def getUa():
    rua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36"
    if len(C.USER_AGENTS) > 0 : rua = C.USER_AGENTS[random.randint(0, len(C.USER_AGENTS)-1)]
    return rua


def sleepRandom(Fm=35, To=65, reason=None, level='DEBUG'):
    rint = random.randint(Fm, To)
    s = f'Sleeping for {rint}s.'
    if reason: s += f' Reason: {reason}'
    printMessage(level, 'h.sleepRandom', s)
    # time.sleep(1)
    time.sleep(rint)
    return 0


def syncDir(
    local_dir: str, 
    remote_dir: str = C.REMOTE_MEDIA_ROOT + f"/tenders/dce/", 
    remote_user: str = C.REMOTE_USER, 
    remote_host: str = C.SSH_HOST,
    port: int = C.SSH_PORT,
    remove_source: bool = True):

    """
        Transfers a local directory to a remote server using rsync over SSH. 
        SSH uses crendentials from the config file .env and identity key from standard location like ~/.ssh/id_rsa.
        The function constructs the rsync command and executes it, optionally removing the source files after a successful transfer.
    """

    printMessage('DEBUG', 'h.syncDir', f'Started syncing DCE files to remote server ...')
    try:
        local_dir = os.path.abspath(local_dir)
        source_path = local_dir if local_dir.endswith("/") else local_dir + "/"
        printMessage('TRACE', 'h.syncDir', f'Syncing local [{source_path.split("/")[-2]}] to remote [{remote_dir.split("/")[-1]}] ...')

        target_path = f"{remote_user}@{remote_host}:{remote_dir}"

        rsync_cmd = ["rsync", "-avuhP"]
        rsync_cmd.extend(["-e", f"ssh -p {port}", source_path, target_path])

        printMessage('DEBUG', 'h.syncDir', f'Executing rsync command ...')
        lp = f"\n{20*'='}\n"
        printMessage('TRACE', 'h.syncDir', f'{lp}Command to execute:\n{rsync_cmd}{lp}', 2, 2)
        result = subprocess.run(
            rsync_cmd, 
            check=True,
            stdout=subprocess.DEVNULL, 
            stderr=subprocess.DEVNULL, 
            timeout=120
            )
        printMessage('DEBUG', 'h.syncDir', f'Successfully saved DCE files to server.')
        if remove_source:
            local_leaf = Path(local_dir).name
            try:
                shutil.rmtree(local_dir)
                printMessage('DEBUG', 'h.syncDir', f'Successfully deleted local dir: {local_leaf}')
            except OSError as e:
                printMessage('ERROR', 'h.syncDir', f'Error deleting local dir {local_leaf}: {str(e)}')
            except Exception as x:
                printMessage('ERROR', 'h.syncDir', f'Error deleting local dir {local_leaf}: {str(x)}')

        if result.stderr: 
            printMessage('WARN', 'h.syncDir', f'{lp}Command error output: \n{result.stderr}{lp}', 3, 3)
            printMessage('TRACE', 'h.syncDir', f'{lp}Command output: \n{result.stdout}{lp}', 3, 3)
            return None
        return 1 #result.stdout

    except subprocess.CalledProcessError as e:
        printMessage('ERROR', 'h.syncDir', f'Error during rsync: {e}')
        print("STDOUT:", e.stdout)
        print("STDERR:", e.stderr)
        traceback.print_exc()
        return None

    except Exception as xc:
        printMessage('ERROR', 'h.syncDir', f'Unexpected error: {xc}')
        traceback.print_exc()
        return None

    return None


def humanUA(ua_string):
    ua = parse(ua_string)

    browser = ua.browser.family
    version = ua.browser.version_string

    os = ua.os.family
    os_version = ua.os.version_string

    browser_name = f"{browser}-{version}".strip()

    # Simplify operating system names
    if os == "Mac OS X":
        os = "macOS"
    elif os == "Windows":
        os = f"Windows-{os_version}".strip()
    elif os == "Ubuntu":
        os = "Ubuntu"
    elif os == "Linux":
        os = "Linux"

    return f"{browser_name}@{os}"


def get_system_info():
    hostname = socket.gethostname()
    try:
        ip_address = socket.gethostbyname(hostname)
    except socket.gaierror:
        ip_address = "127.0.0.1"

    info = {
        "hostname": hostname,
        "ip_address": ip_address,
        "os_family": platform.system(),
        "os_version": platform.version(),
        "os_release": platform.release(),
        "architecture": platform.machine(),
        "processor": platform.processor(),
        "python_version": platform.python_version()
    }
    return info

