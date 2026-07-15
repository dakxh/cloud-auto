import os
import sys
import json
import time
import re
import threading
import email.utils
from datetime import datetime, timezone
from bs4 import BeautifulSoup
from curl_cffi import requests
import webview

# --- Constants ---
BROWSER_TOKEN = "3f132a0c3d414a8fb4a02775f61b6a04|7e902b4485babe129208d474402e921516f2f0d8b2b98cd23fb8a2e226bef6d3"
CONFIG_FILE = "scloudx_config.json"

# --- HTML/CSS/JS Frontend ---
HTML_CONTENT = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>SCloudX Riddle Solver</title>
    <style>
        :root {
            --bg-color: #0f0a10; /* Dark maroon/purple tint */
            --card-color: #161b22;
            --accent: #d32f2f; /* Red search button */
            --accent-hover: #b71c1c;
            --text-main: #f0f6fc;
            --text-muted: #8b949e;
            --success: #2ea043;
            --error: #f85149;
            --font-family: system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
            --panel-bg: #140d16;
            --border-color: #2a212c;
        }
        body {
            font-family: var(--font-family);
            background-color: var(--bg-color);
            color: var(--text-main);
            margin: 0;
            overflow-x: hidden;
            user-select: none;
            display: flex;
            align-items: center;
            justify-content: center;
            min-height: 100vh;
            transition: all 0.3s ease;
        }

        body.search-mode {
            align-items: flex-start;
            padding-top: 50px;
        }
        
        /* --- NEW SEARCH UI STYLES --- */
        #view-verified {
            width: 100vw;
            max-width: 1000px;
            padding: 0 20px;
            box-sizing: border-box;
        }
        .search-bar-container {
            display: flex;
            background-color: #000000;
            border: 1px solid var(--border-color);
            border-radius: 12px;
            overflow: hidden;
            height: 60px;
            max-width: 700px;
            margin: 0 auto 40px auto; /* Centers the bar horizontally */
        }
        .search-input {
            flex-grow: 1;
            background: transparent;
            border: none;
            color: white;
            padding: 0 25px;
            font-size: 16px;
            outline: none;
        }
        .search-btn {
            background-color: var(--accent);
            width: 140px;
            border-radius: 0;
            font-size: 16px;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 8px;
        }
        .results-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 20px;
        }
        .results-header-left { display: flex; align-items: center; gap: 15px; }
        .results-header-right { display: flex; align-items: center; gap: 10px; }
        .results-count { font-weight: bold; font-size: 16px; }
        
        .btn-sm {
            background-color: #1a141c;
            border: 1px solid var(--border-color);
            padding: 8px 12px;
            font-size: 13px;
            border-radius: 6px;
            width: auto;
            color: white;
        }
        .btn-sm:hover { background-color: #2a212c; transform: none; font-weight: bold}
        .btn-red { background-color: var(--accent); border-color: var(--accent); }
        .btn-red:hover { background-color: var(--accent-hover); }
        
        /* Results List placeholder */
        /* --- RESULT CARDS --- */
        .result-card {
            display: flex;
            align-items: center;
            background-color: #120e14;
            border: 1px solid var(--border-color);
            border-radius: 12px;
            padding: 16px 20px;
            gap: 15px;
            transition: background-color 0.2s;
            margin-bottom: 10px;
        }
        .result-card:hover { background-color: #1a141c; }
        
        .custom-checkbox {
            width: 18px;
            height: 18px;
            cursor: pointer;
            accent-color: var(--accent); /* Makes native checkbox red when checked */
        }
        
        .result-content {
            flex-grow: 1;
            display: flex;
            flex-direction: column;
            gap: 8px;
            text-align: left;
        }
        .result-title {
            font-size: 15px;
            font-weight: 500;
            color: #ffffff;
            word-break: break-all;
        }
        
        .size-badge {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            background-color: rgba(211, 47, 47, 0.1);
            color: #ef5350;
            border: 1px solid rgba(211, 47, 47, 0.3);
            padding: 4px 10px;
            border-radius: 6px;
            font-size: 12px;
            font-weight: 600;
            width: fit-content;
        }
        
        .chevron {
            color: var(--text-muted);
            width: 20px;
            height: 20px;
        }
        #results-list { display: flex; flex-direction: column; gap: 10px; }
        .hidden-layout { visibility: hidden; opacity: 0; }

        .card {
            background-color: var(--card-color);
            padding: 40px;
            border-radius: 16px;
            box-shadow: 0 10px 40px rgba(0, 0, 0, 0.5);
            width: 100%;
            max-width: 600px;
            text-align: center;
            border: 1px solid #30363d;
        }
        h2 { margin-top: 0; font-size: 28px; }
        .text-muted { color: var(--text-muted); font-size: 15px; margin-bottom: 25px; }
        button {
            background-color: var(--accent);
            color: white;
            border: none;
            padding: 14px 28px;
            border-radius: 8px;
            font-size: 16px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.2s;
            width: 100%;
        }
        button:hover:not(:disabled) { background-color: var(--accent-hover); transform: translateY(-1px); }
        button:disabled { background-color: #30363d; color: #8b949e; cursor: not-allowed; }
        
        .progress-container { margin-top: 25px; display: none; text-align: left; }
        #progress-text { font-size: 13px; color: var(--text-muted); margin-bottom: 5px; display: block; }
        progress { width: 100%; height: 8px; border-radius: 4px; overflow: hidden; appearance: none; -webkit-appearance: none; }
        progress::-webkit-progress-bar { background-color: #21262d; border-radius: 4px; }
        progress::-webkit-progress-value { background-color: var(--accent); border-radius: 4px; transition: width 0.3s; }
        
        #logs {
            background-color: #010409; border: 1px solid #30363d; padding: 12px; border-radius: 8px;
            height: 180px; overflow-y: auto; text-align: left; font-family: ui-monospace, 'Cascadia Code', Consolas, monospace;
            font-size: 13px; color: #58a6ff; margin-top: 15px; display: none; line-height: 1.5;
        }
        .data-box {
            background-color: #010409; border: 1px solid #30363d; padding: 15px; border-radius: 8px;
            text-align: left; margin: 25px 0; word-break: break-all;
        }
        .data-label { color: var(--accent); font-weight: 600; margin-bottom: 5px; font-size: 14px; }
        .data-value { font-family: ui-monospace, Consolas, monospace; color: var(--text-main); font-size: 13px; }
        .hidden { display: none !important; }
        
        ::-webkit-scrollbar { width: 8px; }
        ::-webkit-scrollbar-track { background: transparent; }
        ::-webkit-scrollbar-thumb { background: #30363d; border-radius: 4px; }
        ::-webkit-scrollbar-thumb:hover { background: #484f58; }
    </style>
</head>
<body>
    <div class="card" id="main-card">
        <div id="loading">Initializing System...</div>

        <div id="view-needs-verify" class="hidden">
            <svg style="width:50px; height:50px; color:var(--error); margin-bottom:15px;" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"></path></svg>
            <h2>Verification Needed</h2>
            <p class="text-muted">Your session token has expired or is missing.</p>
            <button id="btn-start" onclick="startVerification()">Start Auto Verify</button>
            
            <div class="progress-container" id="progress-container">
                <span id="progress-text"></span>
                <progress id="progress-bar" max="100" value="0"></progress>
            </div>
            <div id="logs"></div>
        </div>
       </div>

        <div id="view-verified" class="hidden">
            <!-- Search Bar -->
            <div class="search-bar-container">
                <input type="text" id="search-input" class="search-input" placeholder="Search..." autocomplete="off">
                <button id="search-btn" class="search-btn" onclick="performSearch()">
                    <svg style="width:20px; height:20px;" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"></path></svg>
                    Search
                </button>
            </div>

            <!-- Results Section (Hidden initially) -->
            <div id="results-container" class="hidden-layout">
                <div class="results-header">
                    <div class="results-header-left">
                        <span class="results-count" id="results-count-text">0 Results</span>
                        <button class="btn-sm" onclick="sortResults('asc')">
                            Size ↑
                        </button>
                        <button class="btn-sm" onclick="sortResults('desc')">
                            Size ↓
                        </button>
                    </div>
                    <div class="results-header-right">
                        <button class="btn-sm" onclick="selectAll()">Select All</button>
                        <button class="btn-sm btn-red" onclick="copySelected()">Copy Selected</button>
                    </div>
                </div>
                
                <div id="results-list">
                    <!-- Cards will be injected here in the next step -->
                </div>
            </div>
        </div>
    </div>

    <script>
        let pollTimer = null;

        window.addEventListener('pywebviewready', function() {
            pywebview.api.get_state().then(updateUI);
        });

        function startVerification() {
            document.getElementById('btn-start').disabled = true;
            document.getElementById('btn-start').innerText = 'Verifying...';
            document.getElementById('logs').style.display = 'block';
            document.getElementById('logs').innerHTML = '';
            document.getElementById('progress-container').style.display = 'block';
            
            // Tell python to start the thread
            pywebview.api.start_verify(); 

            // JS polls python for updates, avoiding thread crashes!
            pollTimer = setInterval(pollUpdates, 500);
        }

        async function pollUpdates() {
            let data = await pywebview.api.get_updates();
            
            // Append logs
            if (data.logs.length > 0) {
                const logsBox = document.getElementById('logs');
                data.logs.forEach(log => {
                    logsBox.innerHTML += log + '<br>';
                });
                logsBox.scrollTop = logsBox.scrollHeight;
            }

            // Update Progress
            document.getElementById('progress-bar').value = data.percent;
            document.getElementById('progress-text').innerText = data.text;

            // Handle Completion
            if (data.status === 'complete') {
                clearInterval(pollTimer);
                setTimeout(async () => {
                    let state = await pywebview.api.finalize_and_get_state(data.token, data.expiry);
                    updateUI(state);
                }, 1500);
            } 
            // Handle Error
            else if (data.status === 'error') {
                clearInterval(pollTimer);
                document.getElementById('btn-start').disabled = false;
                document.getElementById('btn-start').innerText = 'Retry Auto Verify';
            }
        }
        function updateUI(state) {
            document.getElementById('loading').classList.add('hidden');
            
            if (state.needs_verify) {
                document.body.classList.remove('search-mode');
                document.getElementById('main-card').classList.remove('hidden'); 
                document.getElementById('view-needs-verify').classList.remove('hidden');
                document.getElementById('view-verified').classList.add('hidden');
            } else {
                document.body.classList.add('search-mode');
                document.getElementById('main-card').classList.add('hidden'); // Completely hide the auth card
                document.getElementById('view-verified').classList.remove('hidden');
                
                // Focus the search bar on load
                setTimeout(() => document.getElementById('search-input').focus(), 100);
            }
        }

        // Trigger search on Enter key
        document.addEventListener("DOMContentLoaded", () => {
            document.getElementById("search-input").addEventListener("keypress", function(event) {
                if (event.key === "Enter") {
                    event.preventDefault();
                    performSearch();
                }
            });
        });

        async function performSearch() {
            const query = document.getElementById('search-input').value.trim();
            if (!query) return;

            const btn = document.getElementById('search-btn');
            btn.innerHTML = 'Searching...';
            btn.disabled = true;

            const res = await pywebview.api.search(query);
            
            btn.innerHTML = `<svg style="width:20px; height:20px;" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"></path></svg> Search`;
            btn.disabled = false;
            
            const resultsContainer = document.getElementById('results-container');
            const resultsList = document.getElementById('results-list');
            const resultsCountText = document.getElementById('results-count-text');
            
            resultsList.innerHTML = ''; // Clear previous results

            if (res.status === 'success') {
                resultsCountText.innerText = `${res.count} Results`;
                
                // Inject newly generated cards
                res.results.forEach(item => {
                    const card = document.createElement('div');
                    card.className = 'result-card';
                    card.setAttribute('data-size', item.size); // Save size for sorting
                    card.innerHTML = `
                        <input type="checkbox" class="custom-checkbox result-checkbox" data-url="${item.url}">
                        <div class="result-content">
                            <div class="result-title">${item.title}</div>
                        </div>
                        <div class="size-badge">
                            ${item.size}
                        </div>
                    `;
                    resultsList.appendChild(card);
                });
                
                resultsContainer.classList.remove('hidden-layout');
            } else {
                resultsCountText.innerText = `Error processing results`;
                resultsContainer.classList.remove('hidden-layout');
            }
        }
        
        function selectAll() {
            const checkboxes = document.querySelectorAll('.result-checkbox');
            if (checkboxes.length === 0) return;
            
            // If all are checked, uncheck them. Otherwise, check them all.
            const allChecked = Array.from(checkboxes).every(cb => cb.checked);
            checkboxes.forEach(cb => cb.checked = !allChecked);
        }

        function copySelected() {
            const checkboxes = document.querySelectorAll('.result-checkbox:checked');
            if (checkboxes.length === 0) return;
            
            // Extract urls and join with a comma
            const urls = Array.from(checkboxes).map(cb => cb.getAttribute('data-url')).filter(url => url);
            const combinedUrls = urls.join(',');
            
            // Use fallback textarea method for guaranteed clipboard copy in Webview
            const textarea = document.createElement('textarea');
            textarea.value = combinedUrls;
            textarea.style.position = 'fixed';
            textarea.style.opacity = '0';
            document.body.appendChild(textarea);
            textarea.select();
            
            try {
                document.execCommand('copy');
                // Temporary visual feedback
                const copyBtn = document.querySelector('.btn-red');
                const originalText = copyBtn.innerText;
                copyBtn.innerText = 'Copied!';
                setTimeout(() => { copyBtn.innerText = originalText; }, 2000);
            } catch (err) {
                console.error('Failed to copy', err);
            } finally {
                document.body.removeChild(textarea);
            }
        }
        function parseSizeToBytes(sizeStr) {
            if (!sizeStr) return 0;
            const match = sizeStr.trim().match(/^([\\d.]+)\\s*(KB|MB|GB|TB)?$/i);
            if (!match) return 0;
            
            const value = parseFloat(match[1]);
            const unit = match[2] ? match[2].toUpperCase() : '';
            
            const multipliers = {
                'KB': 1024,
                'MB': 1024 ** 2,
                'GB': 1024 ** 3,
                'TB': 1024 ** 4
            };
            
            return value * (multipliers[unit] || 1);
        }

        // Main sorting function triggered by the buttons
        function sortResults(order) {
            const list = document.getElementById('results-list');
            const cards = Array.from(list.querySelectorAll('.result-card'));
            
            // Sort the array of DOM nodes
            cards.sort((a, b) => {
                const sizeA = parseSizeToBytes(a.getAttribute('data-size'));
                const sizeB = parseSizeToBytes(b.getAttribute('data-size'));
                
                if (order === 'asc') {
                    return sizeA - sizeB;
                } else {
                    return sizeB - sizeA;
                }
            });
            
            // Re-append them to the DOM in the new order
            // (Re-appending existing elements automatically moves them without losing checkbox states)
            cards.forEach(card => list.appendChild(card));
        }
        function forceReverify() {
            pywebview.api.force_reverify().then(updateUI);
            document.getElementById('btn-start').disabled = false;
            document.getElementById('btn-start').innerText = 'Start Auto Verify';
            document.getElementById('logs').style.display = 'none';
            document.getElementById('progress-container').style.display = 'none';
        }
    </script>
</body>
</html>
"""

# --- Backend Logic & Utils ---
def load_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r') as f:
                return json.load(f)
        except json.JSONDecodeError:
            pass
    return {}

def save_config(ad_verified, expires_at):
    state = {
        "ad_verified": ad_verified,
        "expires_at": expires_at,
        "last_verified_at": datetime.now(timezone.utc).isoformat()
    }
    with open(CONFIG_FILE, 'w') as f:
        json.dump(state, f, indent=4)

def needs_verification(expires_at_str):
    if not expires_at_str:
        return True
    try:
        expiry_dt = email.utils.parsedate_to_datetime(expires_at_str)
        current_dt = datetime.now(timezone.utc)
        return current_dt > expiry_dt
    except Exception:
        return True

# --- Thread-Safe API Bridge ---
class Api:
    def __init__(self):
        # We store updates here. JS will fetch them.
        self.logs_queue = []
        self.progress_percent = 0
        self.progress_text = ""
        self.scraper_status = "idle"  # idle | verifying | complete | error
        self.final_token = ""
        self.final_expiry = ""

    def get_state(self):
        config = load_config()
        token = config.get("ad_verified", "")
        expiry = config.get("expires_at", "")
        needs = needs_verification(expiry)
        return {"needs_verify": needs, "token": token, "expiry": expiry}

    def force_reverify(self):
        return {"needs_verify": True, "token": "", "expiry": ""}

    def start_verify(self):
        # Reset variables
        self.logs_queue = []
        self.progress_percent = 0
        self.progress_text = "Starting..."
        self.scraper_status = "verifying"
        
        # Start thread
        thread = threading.Thread(target=self._run_scraper, daemon=True)
        thread.start()

    def get_updates(self):
        data = {
            "logs": self.logs_queue.copy(),
            "percent": self.progress_percent,
            "text": self.progress_text,
            "status": self.scraper_status,
            "token": self.final_token,
            "expiry": self.final_expiry
        }
        self.logs_queue.clear() # Clear logs after they are pulled
        return data
    
    def finalize_and_get_state(self, token, expiry):
        save_config(token, expiry)
        return {"needs_verify": False, "token": token, "expiry": expiry}

    # Internal helper to add log
    def _log(self, msg):
        self.logs_queue.append(msg)

    # Scraper runs entirely isolated in its background thread
    def _run_scraper(self):
        try:
            session = requests.Session(impersonate="chrome")

            self._log("> [STEP 1] Fetching ad token from scloudx.lol...")
            temp_ad_code = self._get_temp_ad_code(session)
            if not temp_ad_code:
                self._log("[ERROR] Failed to retrieve temp_ad_code.")
                self.scraper_status = "error"
                return
            self._log(f"> Extracted Code: {temp_ad_code}")
            time.sleep(2)

            self._log("> [STEP 2] Fetching ad_form_data from tpi.li...")
            ad_form_data = self._get_temp_ad_string(session, temp_ad_code)
            if not ad_form_data:
                self._log("[ERROR] Failed to retrieve ad_form_data.")
                self.scraper_status = "error"
                return
            self._log(f"> Data Found: {ad_form_data[:30]}...")

            self._log("> [WAIT] Mandatory cooldown")
            for i in range(90, 0, -1):
                self.progress_percent = ((90 - i) / 90) * 100
                self.progress_text = f"Bypassing timer... {i}s remaining"
                time.sleep(1)
            
            self.progress_percent = 100
            self.progress_text = "Timer bypassed!"

            self._log("> [STEP 3] Fetching verify URL from links/go...")
            verify_url = self._get_verify_url(session, temp_ad_code, ad_form_data)
            if not verify_url:
                self._log("[ERROR] Failed to retrieve verify_url.")
                self.scraper_status = "error"
                return

            self._log("> [STEP 4] Obtaining ad_verified clearance cookie...")
            ad_verified_token, expires_at = self._submit_verify_url(session, verify_url)
            if not ad_verified_token:
                self._log("[ERROR] Failed to extract 'ad_verified' cookie.")
                self.scraper_status = "error"
                return
                
            self._log(f"> [SUCCESS] Final Token: {ad_verified_token[:25]}...")
            self._log(f"> [SUCCESS] Valid until: {expires_at}")
            
            # Save to internal variables so JS can read them on next poll
            self.final_token = ad_verified_token
            self.final_expiry = expires_at
            self.scraper_status = "complete"
            
        except Exception as e:
            self._log(f"[FATAL ERROR] {e}")
            self.scraper_status = "error"

    def _get_temp_ad_code(self, session):
        url = "https://scloudx.lol/get-search-token"
        headers = {
            "Cookie": f"browser_token={BROWSER_TOKEN};",
            "Content-Type": "application/x-www-form-urlencoded",
            "Referer": "https://scloudx.lol/",
            "Origin": "https://scloudx.lol",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "same-origin",
            "Sec-Fetch-User": "?1",
            "Te": "trailers",
        }
        response = session.post(url, headers=headers, data={"search_query": "anything+at+all"})
        if response.status_code == 200:
            match = re.search(r'https://(?:tpi\.li|lnbz\.la)/([a-zA-Z0-9]+)', response.text)
            if match: return match.group(1)
        return None

    def _get_temp_ad_string(self, session, temp_ad_code):
        # --- Primary Attempt (tpi.li) ---
        url_tpi = f"https://tpi.li/{temp_ad_code}"
        headers_tpi = {
            "Cache-Control": "max-age=0",
            "Origin": "https://devsoftwr.com",
            "Content-Type": "application/x-www-form-urlencoded",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Site": "cross-site",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Dest": "document",
            "Referer": "https://devsoftwr.com/",
            "Priority": "u=0, i",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36",
        }
        try:
            response = session.post(url_tpi, headers=headers_tpi, allow_redirects=False)
            if response.status_code in [200, 302]:
                soup = BeautifulSoup(response.text, 'html.parser')
                input_tag = soup.find('input', {'name': 'ad_form_data'})
                if input_tag and input_tag.get('value'): 
                    return input_tag['value']
        except Exception:
            pass # Suppress error and proceed to fallback

        # --- Fallback Attempt (lnbz.la) ---
        url_lnbz = f"https://lnbz.la/{temp_ad_code}"
        headers_lnbz = {
            "Cache-Control": "max-age=0",
            "Origin": "https://avnsgames.com",
            "Content-Type": "application/x-www-form-urlencoded",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Site": "cross-site",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Dest": "document",
            "Referer": "https://avnsgames.com/",
            "Priority": "u=0, i",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36",
        }
        try:
            response = session.post(url_lnbz, headers=headers_lnbz, allow_redirects=False)
            if response.status_code in [200, 302]:
                soup = BeautifulSoup(response.text, 'html.parser')
                input_tag = soup.find('input', {'name': 'ad_form_data'})
                if input_tag and input_tag.get('value'): 
                    return input_tag['value']
        except Exception:
            pass
            
        return None

    def search(self, query):
        config = load_config()
        ad_verified = config.get("ad_verified", "")
        
        # Replace spaces with +
        search_query = query.replace(" ", "+")
        
        url = "https://scloudx.lol/get-search-token"
        
        # EXACT headers specified
        headers = {
            "Host": "scloudx.lol",
            "Cookie": f"browser_token={BROWSER_TOKEN}; ad_verified={ad_verified};",
            "Cache-Control": "max-age=0",
            "Sec-Ch-Ua": '"Not-A.Brand";v="24", "Chromium";v="146"',
            "Sec-Ch-Ua-Mobile": "?0",
            "Sec-Ch-Ua-Platform": '"Windows"',
            "Accept-Language": "en-US,en;q=0.9",
            "Origin": "https://scloudx.lol",
            "Content-Type": "application/x-www-form-urlencoded",
            "Upgrade-Insecure-Requests": "1",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
            "Sec-Fetch-Site": "same-origin",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-User": "?1",
            "Sec-Fetch-Dest": "document",
            "Referer": "https://scloudx.lol/",
            "Accept-Encoding": "gzip, deflate, br",
            "Priority": "u=0, i"
        }
        
        payload = {"search_query": search_query}
        
        session = requests.Session(impersonate="chrome")
        try:
            response = session.post(url, headers=headers, data=payload)
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Find all result item divs
            items = soup.find_all('div', class_='result-item')
            results = []
            
            for item in items:
                title = item.get('data-title', 'Unknown Title')
                size = item.get('data-size', 'Unknown Size')
                
                # Extract URL from the nested checkbox
                checkbox = item.find('input', class_='copy-checkbox')
                url_val = checkbox.get('data-url', '') if checkbox else ''
                
                results.append({
                    "title": title,
                    "size": size,
                    "url": url_val
                })
            
            return {"status": "success", "results": results, "count": len(results)}
            
        except Exception as e:
            print(f"Search request failed: {e}")
            return {"status": "error", "message": str(e)}

    def _get_verify_url(self, session, temp_ad_code, ad_form_data):
        # --- Primary Attempt (tpi.li) ---
        url_tpi = "https://tpi.li/links/go"
        headers_tpi = {
            "X-Requested-With": "XMLHttpRequest",
            "Accept": "application/json, text/javascript, */*; q=0.01",
            "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
            "Origin": "https://tpi.li",
            "Sec-Fetch-Site": "same-origin",
            "Sec-Fetch-Mode": "cors",
            "Sec-Fetch-Dest": "empty",
            "Referer": f"https://tpi.li/{temp_ad_code}",
            "Priority": "u=1, i",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36",
        }
        try:
            response = session.post(url_tpi, headers=headers_tpi, data={"_method": "POST", "ad_form_data": ad_form_data})
            if response.status_code == 200:
                url_result = response.json().get("url", "").replace("\\", "")
                if url_result: 
                    return url_result
        except (ValueError, Exception):
            pass # Suppress json parse or network errors and proceed to fallback
            
        # --- Fallback Attempt (lnbz.la) ---
        url_lnbz = "https://lnbz.la/links/go"
        headers_lnbz = {
            "X-Requested-With": "XMLHttpRequest",
            "Accept": "application/json, text/javascript, */*; q=0.01",
            "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
            "Origin": "https://lnbz.la",
            "Sec-Fetch-Site": "same-origin",
            "Sec-Fetch-Mode": "cors",
            "Sec-Fetch-Dest": "empty",
            "Referer": f"https://lnbz.la/{temp_ad_code}",
            "Priority": "u=1, i",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36",
        }
        try:
            response = session.post(url_lnbz, headers=headers_lnbz, data={"_method": "POST", "ad_form_data": ad_form_data})
            if response.status_code == 200:
                url_result = response.json().get("url", "").replace("\\", "")
                if url_result: 
                    return url_result
        except (ValueError, Exception):
            pass
            
        return None

    def _submit_verify_url(self, session, verify_url):
        headers = {
            "Cookie": f"browser_token={BROWSER_TOKEN}",
            "Upgrade-Insecure-Requests": "1",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
            "Sec-Fetch-Site": "cross-site",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Dest": "document",
            "Referer": "https://tpi.li/",
            "Accept-Encoding": "gzip, deflate, br",
            "Priority": "u=0, i",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36",
            "Sec-Ch-Ua-Platform": '"Windows"',
            "Accept-Language": "en-US,en;q=0.9",
        }
        response = session.get(verify_url, headers=headers, allow_redirects=False)
        cookie_header = response.headers.get("Set-Cookie", "")
        
        ad_verified, expires_at = None, None
        if "ad_verified=" in cookie_header:
            segment = cookie_header[cookie_header.find("ad_verified="):]
            v_match = re.search(r'ad_verified=([^;]+)', segment)
            e_match = re.search(r'Expires=([^;]+)', segment, re.IGNORECASE)
            if v_match: ad_verified = v_match.group(1)
            if e_match: expires_at = e_match.group(1)
                
        return ad_verified, expires_at

if __name__ == "__main__":
    api = Api()

    # The window creation no longer needs a reference passed into the API class
    window = webview.create_window(
        title="SCloudX Riddle Solver",
        html=HTML_CONTENT,
        js_api=api,
        width=1366,
        height=768
    )

    webview.start()
