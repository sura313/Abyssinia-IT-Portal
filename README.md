# Abyssinia IT Incident Portal 🚀

A Flask-based administrative dashboard designed to synchronize live incident data from Google Sheets and monitor ATM network connectivity.

## 🌟 Key Features
- **Live Data Sync**: Fetches real-time terminal inventory and incident logs.
- **Smart Filtering**: Automatically skips spreadsheet headers and removes duplicate entries.
- **Network Diagnostic**: Integrated Ping utility to check ATM status (Online/Offline).
- **Critical Analysis**: Automatically flags incidents older than 3 days.

## 🛠️ Tech Stack
- **Backend**: Python (Flask, Pandas, Requests)
- **Frontend**: HTML5, CSS3, JavaScript (Fetch API)
- **Deployment**: Optimized for Windows Server with Nginx.

## 📝 Usage Note
The **Ping Tool** requires access to the internal bank network. While the logic is fully functional, connectivity checks will fail if accessed outside the corporate LAN.