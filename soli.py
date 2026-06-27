# buap_final_with_logic.py
"""
BUAP - Final with Success/Failure Logic
"""

import os
import time
import re
import random
import requests
from pathlib import Path
from seleniumwire import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

# ============================================================
# PATH HANDLING
# ============================================================
SCRIPT_DIR = Path(__file__).parent.absolute()
os.chdir(SCRIPT_DIR)

PROXY_FILE = SCRIPT_DIR / "proxies.txt"
PDF_NAME = "fnf6.pdf"
PDF_PATH = SCRIPT_DIR / PDF_NAME
RESULT_FILE = SCRIPT_DIR / "buap_result.txt"

# ============================================================
# CONFIGURATION
# ============================================================
TARGET_URL = "https://comunicacion.buap.mx/?q=webform/solicitud-de-servicio"

# ============================================================
# PROXY FUNCTIONS
# ============================================================
def load_proxies():
    proxies = []
    if PROXY_FILE.exists():
        with open(PROXY_FILE, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    proxies.append(line)
        print(f"✅ Loaded {len(proxies)} proxies")
    return proxies

def parse_proxy(proxy_str):
    proxy_str = proxy_str.replace('http://', '').replace('https://', '')
    parts = proxy_str.split(':')
    if len(parts) == 4:
        host, port, username, password = parts
        return {
            "host": host,
            "port": port,
            "username": username,
            "password": password,
            "label": f"{host}:{port}",
            "requests": {
                "http": f"http://{username}:{password}@{host}:{port}",
                "https": f"http://{username}:{password}@{host}:{port}",
            }
        }
    return None

def test_proxy(proxy_config):
    try:
        proxy_url = proxy_config["requests"]["http"]
        test_proxies = {"http": proxy_url, "https": proxy_url}
        response = requests.get("https://api.ipify.org?format=json", proxies=test_proxies, timeout=10)
        if response.status_code == 200:
            print(f"   ✅ Proxy working: {response.json().get('ip')}")
            return True
        return False
    except:
        print(f"   ❌ Proxy failed")
        return False

def get_first_working_proxy():
    proxies = load_proxies()
    if not proxies:
        return None
    
    random.shuffle(proxies)
    
    for proxy_str in proxies[:30]:
        proxy_config = parse_proxy(proxy_str)
        if proxy_config:
            print(f"🔄 Testing: {proxy_config['label']}")
            if test_proxy(proxy_config):
                print(f"✅ Found working proxy: {proxy_config['label']}")
                return proxy_config
    
    print("❌ No working proxy found!")
    return None

# ============================================================
# PDF CREATION
# ============================================================
def create_pdf():
    if PDF_PATH.exists():
        return PDF_PATH
    
    try:
        c = canvas.Canvas(str(PDF_PATH), pagesize=letter)
        c.setFont("Helvetica", 12)
        c.drawString(100, 750, "BUAP - TEST PDF")
        c.drawString(100, 730, "=" * 50)
        c.drawString(100, 710, f"Date: {time.strftime('%Y-%m-%d')}")
        c.save()
        print(f"✅ Created PDF: {PDF_NAME}")
        return PDF_PATH
    except Exception as e:
        print(f"❌ PDF creation error: {e}")
        return None

# ============================================================
# EXTRACT PDF URL
# ============================================================
def extract_pdf_url_from_response(driver, timeout=30):
    print("⏳ Waiting for AJAX response...")
    start_time = time.time()
    
    while time.time() - start_time < timeout:
        try:
            # Check page source for uploaded file
            html = driver.page_source
            match = re.search(r'https://comunicacion\.buap\.mx/sites/default/files/webform/[^"\']+\.pdf', html)
            if match:
                pdf_url = match.group(0)
                print(f"✅ PDF URL found: {pdf_url}")
                return pdf_url
            
            # Check network requests
            for request in driver.requests:
                if request.response:
                    try:
                        response_body = request.response.body.decode('utf-8', errors='ignore')
                        match = re.search(r'https://comunicacion\.buap\.mx/sites/default/files/webform/[^"\']+\.pdf', response_body)
                        if match:
                            pdf_url = match.group(0)
                            print(f"✅ PDF URL found in network: {pdf_url}")
                            return pdf_url
                    except:
                        pass
            
            time.sleep(2)
            
        except Exception as e:
            print(f"⚠️ Error: {e}")
            time.sleep(2)
    
    print("❌ PDF URL not found")
    return None

# ============================================================
# MAIN FUNCTION
# ============================================================
def upload_to_buap():
    print("\n" + "=" * 60)
    print("🏛️ BUAP - Final Uploader")
    print("=" * 60)
    print(f"📄 PDF: {PDF_NAME}")
    print("=" * 60)
    
    # ===== PROXY =====
    proxy_config = get_first_working_proxy()
    if not proxy_config:
        return False, None, "No working proxy found!"
    
    print(f"🌐 Using proxy: {proxy_config['label']}")
    
    # ===== PDF =====
    pdf_path = create_pdf()
    if not pdf_path:
        return False, None, "PDF creation failed"
    
    # ===== CHROME =====
    chrome_paths = [
        "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
        "C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe",
        os.path.expanduser("~") + "\\AppData\\Local\\Google\\Chrome\\Application\\chrome.exe"
    ]
    chrome_path = next((p for p in chrome_paths if os.path.exists(p)), None)
    if not chrome_path:
        return False, None, "Chrome not found"
    
    # ===== DRIVER =====
    options = Options()
    options.binary_location = chrome_path
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--start-maximized")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    
    seleniumwire_options = {
        "proxy": {
            "http": proxy_config["requests"]["http"],
            "https": proxy_config["requests"]["https"],
        },
        "verify_ssl": False,
        "connection_timeout": 60,
        "read_timeout": 60,
    }
    
    try:
        driver = webdriver.Chrome(options=options, seleniumwire_options=seleniumwire_options)
    except Exception as e:
        return False, None, f"ChromeDriver error: {e}"
    
    try:
        # ===== STEP 1: LOAD PAGE =====
        print("🌐 Loading page...")
        driver.get(TARGET_URL)
        time.sleep(5)
        
        # ===== STEP 2: FIND FILE INPUT =====
        print("🔍 Finding file input...")
        file_input = WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, 'input[type="file"]'))
        )
        print("✅ File input found")
        
        # ===== STEP 3: SELECT FILE =====
        print(f"📎 Selecting file: {PDF_NAME}")
        file_input.send_keys(str(pdf_path))
        print("✅ File selected")
        time.sleep(2)
        
        # ===== STEP 4: CLICK UPLOAD BUTTON =====
        print("🔍 Finding upload button...")
        upload_button = driver.find_element(By.CSS_SELECTOR, 'input[value="Subir al servidor"]')
        if upload_button:
            print("✅ Upload button found")
            upload_button.click()
            print("✅ Upload button clicked")
        else:
            print("❌ Upload button not found")
            driver.quit()
            return False, None, "Upload button not found"
        
        # ===== STEP 5: WAIT FOR PDF URL =====
        pdf_url = extract_pdf_url_from_response(driver, timeout=30)
        
        # ===== STEP 6: SUCCESS/FAILURE LOGIC =====
        if pdf_url:
            print(f"✅ PDF URL: {pdf_url}")
            with open(RESULT_FILE, "w", encoding="utf-8") as f:
                f.write(f"Status: SUCCESS\nPDF URL: {pdf_url}\nProxy: {proxy_config['label']}\n")
            
            driver.save_screenshot(str(SCRIPT_DIR / "buap_success.png"))
            print("📸 Screenshot saved")
            
            driver.quit()
            return True, pdf_url, "Success"
        else:
            print("❌ PDF URL not found")
            driver.save_screenshot(str(SCRIPT_DIR / "buap_failed.png"))
            driver.quit()
            return False, None, "URL not found"
        
    except Exception as e:
        print(f"❌ Error: {e}")
        driver.quit()
        return False, None, f"Error: {e}"

# ============================================================
# RUN
# ============================================================
if __name__ == "__main__":
    success, result, message = upload_to_buap()
    if success:
        print(f"\n✅ {message}\n🔗 URL: {result}")
    else:
        print(f"\n❌ FAILED: {message}")