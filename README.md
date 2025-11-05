# Grass Bot - WebSocket Proxy Bot

A robust, well-structured bot for managing multiple WebSocket proxy connections with Grass Network.

## Features

- ✅ **Default User ID Support**: Set default userId in config.json, skip manual input
- ✅ **10+ Concurrent Connections**: Optimized for handling 10 or more simultaneous proxy connections
- ✅ **Thread-Safe Proxy Management**: Smart proxy rotation and failure handling
- ✅ **Graceful Shutdown**: Proper cleanup on exit (Ctrl+C)
- ✅ **Structured & Organized**: Clean separation of concerns (config, utils, core)
- ✅ **Comprehensive Logging**: File rotation and colored console output
- ✅ **Auto-Reconnection**: Smart retry logic with exponential backoff
- ✅ **Error Recovery**: Automatic proxy replacement on failure

## Project Structure

```
grass-bot/
├── config/
│   ├── __init__.py
│   ├── settings.py          # Configuration management
│   └── config.json          # Main configuration file
├── utils/
│   ├── __init__.py
│   ├── logger.py            # Logging setup
│   └── proxy_manager.py     # Thread-safe proxy management
├── core/
│   ├── __init__.py
│   └── websocket_client.py  # WebSocket connection logic
├── logs/                     # Auto-generated log files
├── main.py                   # Entry point
├── proxy.txt                 # Your proxy list
├── requirements.txt
└── README.md

```

## Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

## Configuration

### 1. Set Your User ID
Edit `config.json` and set your default user ID:
```json
{
  "default_user_id": "YOUR_USER_ID_HERE"
}
```

**How to get User ID:**
1. Open Grass extension in browser
2. Open DevTools (F12) → Network tab
3. Connect to the extension
4. Look for WebSocket connection payload
5. Find `user_id` field

### 2. Add Proxies
Create/edit `proxy.txt` with your proxies (one per line):
```
socks5://username:password@ip:port
http://username:password@ip:port
socks4://ip:port
```

## Usage

Run the bot:
```bash
python main.py
```

You'll be prompted:
1. **User ID**: Press Enter to use default from config.json, or enter a different one
2. **Proxy Count**: Press Enter for default (10), or specify custom amount

The bot will:
- Load proxies from `proxy.txt`
- Start concurrent connections (default: 10)
- Auto-replace failed proxies
- Log everything to console and `logs/` directory
- Handle graceful shutdown on Ctrl+C

## Configuration Options

Edit `config.json` to customize:

```json
{
  "default_user_id": "YOUR_ID",           // Your default user ID
  "websocket": {
    "server_hostname": "proxy2.wynd.network",
    "ports": [4444, 4650],                // Ports to try
    "ping_interval": 10,                   // Seconds between pings
    "reconnect_delay_min": 0.1,
    "reconnect_delay_max": 1.0,
    "version": "4.26.2",
    "extension_id": "lkbnfiajjmbhnfledhphioinpickokdi"
  },
  "proxy": {
    "file": "proxy.txt",
    "default_count": 10,                   // Default concurrent connections
    "max_concurrent": 100                  // Maximum allowed
  },
  "logging": {
    "level": "INFO",                       // DEBUG, INFO, WARNING, ERROR
    "rotation": "10 MB",
    "retention": "7 days"
  }
}
```

## Key Improvements from Original

### 🐛 **Bug Fixes**
- Fixed ineffective `break` statement in connection loop
- Fixed race condition in proxy file writing (now thread-safe)
- Fixed potential infinite loop with same failed proxy
- Fixed nested try-except making errors hard to debug

### 🏗️ **Architecture**
- Modular structure: config, utils, core separation
- Proper use of config.json (was unused before)
- Clean separation of concerns
- Type hints throughout codebase

### 🚀 **Features**
- Default userId support (auto-use from config)
- Thread-safe proxy management with locking
- Graceful shutdown with signal handlers
- Smart proxy replacement on failure
- Comprehensive logging with rotation
- Connection statistics tracking

### 📊 **Reliability**
- Better error categorization (fatal vs. retryable)
- Automatic proxy blacklisting on fatal errors
- Connection state tracking
- Proper async task cleanup

## Logging

Logs are saved to `logs/` directory:
- Filename: `grass_bot_YYYY-MM-DD.log`
- Auto-rotation at 10 MB
- Retained for 7 days
- Compressed to ZIP after rotation

Console output uses colored formatting for easy monitoring.

## Troubleshooting

**No proxies available:**
- Check `proxy.txt` exists and has valid proxies
- Ensure proxy format is correct

**Connection failures:**
- Verify proxies are working
- Check user ID is valid
- Review logs in `logs/` directory

**Import errors:**
- Run: `pip install -r requirements.txt`

## License

This is a refactored version optimized for stability and concurrent connections.
