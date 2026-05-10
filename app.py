import io
import os
import subprocess
import platform
import pandas as pd
import requests
from flask import Flask, render_template, jsonify
from dotenv import load_dotenv

# 1. Initialize environment variables from your .env file
load_dotenv()

app = Flask(__name__)

# 2. Fetch the private URLs (GitHub will never see these now)
PENDING_URL = os.getenv("PENDING_URL")
TERMINAL_URL = os.getenv("TERMINAL_URL")

def get_inventory():
    """Fetches the Master Terminal list and maps IPs to TIDs."""
    try:
        # Added a 30s timeout to handle slow spreadsheet responses
        r = requests.get(TERMINAL_URL, timeout=30)
        r.raise_for_status()
        
        # Read the Inventory CSV
        df = pd.read_csv(io.StringIO(r.text), skiprows=1)
        df.columns = ['tid', 'site', 'branch', 'district', 'hpr', 'load', 'ip', 'port']
        df['tid'] = df['tid'].astype(str).str.strip()
        
        # Drop duplicate TIDs to ensure a clean mapping
        return df.drop_duplicates(subset=['tid']).set_index('tid').to_dict('index')
    except Exception as e:
        print(f"Inventory Sync Error: {e}")
        return {}

def fetch_data_logic():
    """Cleans the incident data: skips headers and filters duplicates."""
    try:
        inventory = get_inventory()
        r = requests.get(PENDING_URL, timeout=30)
        r.raise_for_status()
        
        # Skip top 12 rows to bypass the spreadsheet's built-in filters/headers
        df = pd.read_csv(io.StringIO(r.text), skiprows=12)
        df = df.iloc[:, 0:11]
        df.columns = ['no', 'callId', 'tid', 'site', 'type', 'fault', 'status', 'date', 'closeDate', 'days', 'remark']
        
        res = []
        seen_tids = set() 
        for _, row in df.iterrows():
            t_id = str(row['tid']).strip()
            
            # Logic to skip empty rows, headers, or 'Black Row' duplicates
            if t_id in ['nan', 'Terminal ID', '#N/A', ''] or t_id in seen_tids: 
                continue
            
            seen_tids.add(t_id)
            
            # Convert 'Days' to integer for the Critical Case analysis
            try:
                days_val = int(float(str(row['days']).replace(',', '')))
            except:
                days_val = 0

            res.append({
                "callId": str(row['callId']),
                "tid": t_id,
                "site": str(row['site']),
                "fault": str(row['fault']),
                "days": days_val,
                "district": inventory.get(t_id, {}).get('district', 'N/A'),
                "ip": inventory.get(t_id, {}).get('ip', 'N/A')
            })
        return res
    except Exception as e:
        print(f"Live Sync Error: {e}")
        return []

# --- ROUTES ---

@app.route('/')
def index():
    """Renders the main dashboard interface."""
    return render_template('index.html')

@app.route('/api/data/pending')
def get_pending():
    """API endpoint for the main incident table."""
    return jsonify(fetch_data_logic())

@app.route('/api/stats')
def get_stats():
    """API endpoint for the Dashboard charts and summary cards."""
    data = fetch_data_logic()
    if not data: 
        return jsonify({"total": 0, "critical": 0, "districts": {}})
    
    df = pd.DataFrame(data)
    districts = df['district'].value_counts().to_dict()
    return jsonify({
        "total": len(df),
        "critical": len(df[df['days'] >= 3]),
        "districts": districts
    })

@app.route('/api/ping/<tid>')
def ping_terminal(tid):
    """Network utility to check real-time terminal status."""
    inventory = get_inventory()
    terminal = inventory.get(str(tid).strip())
    
    if not terminal or str(terminal.get('ip')) in ['nan', 'N/A']:
        return jsonify({"status": "Offline", "ip": "No IP Found"})

    ip = terminal.get('ip')
    
    # Detect OS to use correct ping parameters (-n for Windows, -c for Linux)
    param = '-n' if platform.system().lower() == 'windows' else '-c'
    command = ['ping', param, '1', '-w', '1000', ip]
    
    try:
        # Run the ping command in the background
        success = subprocess.call(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        status = "Online" if success == 0 else "Offline"
    except:
        status = "Error"
    
    return jsonify({"status": status, "ip": ip})

if __name__ == '__main__':
    # host='0.0.0.0' makes the app accessible on your server IP (10.101.14.200)
    app.run(host='0.0.0.0', port=5050, debug=False)